#!/usr/bin/env python3
"""Check section/page navigation and generic layout rules in the rendered PDF.

Rules here apply to every figure, exercise, chapter or TOC entry. Do not add
checks that pin one sentence, one text box or one figure's geometry: review the
rendered page instead.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import re
import subprocess
from textwrap import dedent
from unicodedata import normalize
from check_chapter_crossrefs import uncomment
from generate_chapter_navigation import argument

ROOT=Path(__file__).resolve().parents[1]


def section_targets(sources):
    result=set()
    for body in sources.values():
        for match in re.finditer(r'\\subsection\{', body):
            _,end=argument(body,match.end()-1)
            remainder=body[end:]
            prefix=re.match(r'(?:\s|\\phantomsection|\\label\{[^}]+\})*',remainder)[0]
            result.update(re.findall(r'\\label\{([^}]+)\}',prefix))
    return result


def source_errors(body, targets):
    errors=[]
    for target in re.findall(r'\\sectionentry\{([^}]+)\}',body):
        if '#' not in target and target not in targets:
            errors.append(f'Section entry points to a non-section: {target}')
    # Regression shape: referring to an elective but printing a figure's page.
    for match in re.finditer(r'(?:节|选读)[^。\n]{0,45}?\\pageref\*?\{([^}]+)\}',body):
        if match[1].startswith('fig:'):
            errors.append('Section/elective page reference points to a figure instead of its heading')
    if re.search(r'第[\s~]*\d+[\s~]*页',body):
        errors.append('Literal page number: use an automatic page reference')
    if re.search(r'\\hyperref\[app:[^]]+\]\{附录[\s~]*[A-G]\.\d+',body):
        errors.append('Appendix link prints a literal subsection number: use the target label')
    for match in re.finditer(r'\\hyperref\[(app:[^]]+)\]\{附录[\s~]*\\ref\*?\{([^}]+)\}',body):
        if match[1]!=match[2]:
            errors.append(f'Appendix link prints a different target number: {match[1]}/{match[2]}')
    return errors


def figure_page_sets(reader):
    """Resolve actual MCR page associations, including inherited /Pg entries."""
    page_numbers={page.indirect_reference.idnum:i+1 for i,page in enumerate(reader.pages)}
    def pages(obj):
        if hasattr(obj,'get_object'):obj=obj.get_object()
        if isinstance(obj,list):return set().union(*(pages(child) for child in obj))
        if not isinstance(obj,dict):return set()
        found=set()
        if '/Pg' in obj:
            ref=obj.raw_get('/Pg')
            if hasattr(ref,'idnum'):found.add(page_numbers[ref.idnum])
        return found | pages(obj.get('/K',[]))
    def walk(obj):
        if hasattr(obj,'get_object'):obj=obj.get_object()
        if isinstance(obj,list):
            for child in obj:yield from walk(child)
        elif isinstance(obj,dict):
            if obj.get('/S')=='/Figure':yield (str(obj.get('/Alt','')), pages(obj))
            yield from walk(obj.get('/K',[]))
    return list(walk(reader.trailer['/Root']['/StructTreeRoot']))


def caption_errors(figures):
    return [f'Figure/caption split across PDF pages {sorted(pages)}: {alt[:70]}'
            for alt,pages in figures if len(pages)!=1]


def caption_structure_errors(root, roles=None):
    """Check actual caption ownership, including transparent layout wrappers.

    Custom unbreakable tcolorboxes once leaked their titles into the enclosing
    section through a Div. Same-page figure checks could not detect that error.
    """
    roles=roles or {}
    def resolve(obj):
        return obj.get_object() if hasattr(obj,'get_object') else obj
    def children(obj):
        kids=resolve(obj.get('/K',[]))
        if not isinstance(kids,list):kids=[kids]
        for child in kids:
            child=resolve(child)
            if not isinstance(child,dict) or '/S' not in child:continue
            role=str(roles.get(child['/S'],child['/S']))
            if role in ('/Div','/NonStruct'):yield from children(child)
            else:yield child
    errors=[]
    def walk(obj):
        obj=resolve(obj)
        if isinstance(obj,list):
            for child in obj:walk(child)
        elif isinstance(obj,dict):
            kids=list(children(obj))
            for i,child in enumerate(kids):
                role=str(roles.get(child['/S'],child['/S']))
                if role=='/Caption' and i not in (0,len(kids)-1):
                    errors.append(f'Caption must be the first or last semantic child of {obj.get("/S")}; found child {i+1}/{len(kids)}')
            walk(obj.get('/K',[]))
    walk(root)
    return errors


def exercise_code_errors(pages, exercises):
    """Each short runnable answer must be readable on one actual PDF page."""
    def canonical(text):
        # PDF math fonts encode M/V as mathematical-alphabet Unicode letters.
        # Compare their textual content while retaining the page boundary.
        return re.sub(r'\s+','',normalize('NFKC',text)).replace('−','-')
    normalized=[canonical(page) for page in pages]
    errors=[]
    for row in exercises:
        for code in re.findall(r'\\begin\{verbatim\}(.*?)\\end\{verbatim\}',row['solution'],re.S):
            lines=[re.sub(r'\s+','',line) for line in code.splitlines() if line.strip()]
            if not 1<=len(lines)<=10:continue
            source_prefix=row['solution'].split(r'\begin{verbatim}',1)[0]
            source_prefix=re.sub(r'\\par\\nobreak\s*$','',source_prefix)
            source_prefix=re.sub(r'\\Needspace\{[^}]*\}','',source_prefix)
            intro=re.sub(r'\\[A-Za-z]+','',source_prefix)
            intro=canonical(re.sub(r'[{}$^_\s]+','',intro))[-24:]
            lines=[canonical(line) for line in lines]
            matches=[i+1 for i,page in enumerate(normalized)
                     if intro and intro in page and all(line in page for line in lines)]
            if len(matches)!=1:
                errors.append(f"{row['id']}: short answer program or its lead-in split/missing; complete pages {matches}")
    return errors


def toc_folio_errors(entries, folio_targets):
    return [f'TOC page number is not independently linked to {target} (page {page})'
            for page,target in entries if target not in folio_targets]


def check_toc_folios(reader, aux, labels):
    """Require right-column folio links, not merely clickable TOC titles."""
    reading=labels['front:reading-routes'][3]
    reading_page=reader.get_destination_page_number(reader.named_destinations[reading])
    entries=[]
    for line in aux.with_suffix('.toc').read_text().splitlines():
        match=re.match(r'\\contentsline\s*\{',line)
        if not match:continue
        pos=match.end()-1;fields=[]
        for _ in range(4):
            while line[pos].isspace():pos+=1
            value,pos=argument(line,pos);fields.append(value)
        kind,_,page,target=fields
        if kind not in ('section','part'):continue
        actual=reader.get_destination_page_number(reader.named_destinations[target])+1
        if actual!=int(page):raise SystemExit(f'TOC folio {page} does not match actual {actual}: {target}')
        entries.append((int(page),target))
    folio_targets=set()
    # Resolve the TOC itself: the copyright footer shares the cover.
    toc_page=reader.get_destination_page_number(reader.named_destinations[labels['front:toc'][3]])
    for page in reader.pages[toc_page:reading_page]:
        for ref in page.get('/Annots',[]):
            annot=ref.get_object();action=annot.get('/A')
            if not action:continue
            action=action.get_object()
            if action.get('/S')=='/GoTo' and float(annot['/Rect'][0])>.80*float(page.mediabox.width):
                folio_targets.add(str(action.get('/D')))
    errors=toc_folio_errors(entries,folio_targets)
    if len(entries)<45:errors.append('TOC audit expected at least 45 chapter/part entries')
    if errors:raise SystemExit('\n'.join(errors))
    print(f'TOC folio QA: all {len(entries)} printed page numbers have their own correct destination link')


def page_span_union(spans):
    pages=set()
    for first,last in spans:
        if not 1<=first<=last:raise ValueError(f'Invalid reading page span: {first}/{last}')
        pages.update(range(first,last+1))
    return pages


def reading_ranges(source):
    return {key:[pair.split('/') for pair in ranges.split(',')]
            for key,ranges in re.findall(r'\\setroutebudget\{(quick|standard|hands)\}\{([^{}]+)\}',source)}


def check_reading_budgets(reader,labels):
    """Count actual PDF destination spans and compare with the printed budgets."""
    ranges=reading_ranges((ROOT/'book/chapters/front-reading-routes.tex').read_text())
    failures=[];counts={}
    for key,pairs in ranges.items():
        spans=[]
        for pair in pairs:
            pages=[]
            for label in pair:
                fields=labels[label]
                actual=reader.get_destination_page_number(reader.named_destinations[fields[3]])+1
                if actual!=int(fields[1]):failures.append(f'Reading endpoint {label}: label/destination mismatch')
                pages.append(actual)
            spans.append(pages)
        counts[key]=len(page_span_union(spans))
    first=reader.get_destination_page_number(reader.named_destinations[labels['front:reading-routes'][3]])
    text=re.sub(r'\s+','',reader.pages[first].extract_text())
    for key,title in [('quick','速读'),('standard','标准'),('hands','动手')]:
        found=re.findall(title+r'，约(\d+)页',text)
        if found!=[str(counts[key])]:failures.append(f'{title}: printed budget {found} differs from actual deduplicated {counts[key]} pages')
    visits=re.findall(r'按每次读5页安排，速读约需(\d+)次，标准约需(\d+)次',text)
    expected=(str((counts['quick']+4)//5),str((counts['standard']+4)//5))
    if visits!=[expected]:failures.append(f'Reading schedule must use ceil(actual page budget / 5): {visits} != {expected}')
    if counts['quick']>=counts['standard']:failures.append('Quick reading route must cover fewer pages than standard reading')
    if not failures:print(f'Reading budget QA: printed quick/standard/hands match actual deduplicated page spans {counts}')
    return failures


def printed_exercise_errors(found, expected):
    return [] if found==expected else [f'Printed exercise sequence differs: {found[:8]} ... (expected {len(expected)} entries, found {len(found)})']


def check_exercise_destinations(reader,path,labels):
    from generate_exercise_bank import load_exercises,printed_regular
    data,_,titles=load_exercises()
    rows=printed_regular(data,titles)
    failures=[]
    pages=subprocess.check_output(['pdftotext','-layout',str(path),'-'],text=True).split('\f')
    for prefix in ('exercise:','solution:'):
        first=reader.get_destination_page_number(reader.named_destinations[labels[prefix+rows[0]['id']][3]])
        last=reader.get_destination_page_number(reader.named_destinations[labels[prefix+rows[-1]['id']][3]])
        found=re.findall(r'(?m)^\s*(C-\d{3})\.', '\n'.join(pages[first:last+1]))
        failures.extend(printed_exercise_errors(found,[r['id'] for r in rows]))
        # Check the actual destination page for each question/answer, not only the labels' existence.
        for row in rows:
            key=prefix+row['id'];fields=labels[key]
            page=reader.get_destination_page_number(reader.named_destinations[fields[3]])
            if page+1!=int(fields[1]) or not re.search(r'(?m)^\s*'+re.escape(row['id'])+r'\.',pages[page]):
                failures.append(f'{key}: destination does not show the matching printed exercise')
    if not failures:print(f'Printed exercise QA: {len(rows)} continuous C numbers and matching actual question/answer destinations')
    return failures


def parameter_literal_code(page_text):
    """Keep the code's indentation when copying from one rendered PDF page."""
    start=re.search(r'(?m)^ *import numpy as np *$',page_text)
    if not start:raise ValueError('parameter code does not start on this page')
    end=re.search(r'(?m)^ *\} *$',page_text[start.start():])
    if not end:raise ValueError('parameter code is split across pages')
    return dedent(page_text[start.start():start.start()+end.end()])


def check_parameter_literal(reader,path,labels):
    """The PDF, not only the TeX source, must provide executable initial weights."""
    import numpy as np
    from teaching_reference import parameters
    dest=reader.named_destinations[labels['app:parameter-literal'][3]]
    first=reader.get_destination_page_number(dest)+1
    for page in range(first,min(first+2,len(reader.pages))+1):
        text=subprocess.check_output(['pdftotext','-f',str(page),'-l',str(page),'-layout',str(path),'-'],text=True)
        if not re.search(r'(?m)^ *import numpy as np *$',text):continue
        try:
            namespace={}
            exec(compile(parameter_literal_code(text),'PDF:parameter-literal','exec'),namespace)
            actual,expected=namespace['parameters'](),parameters()
            assert actual.keys()==expected.keys()
            assert all(np.array_equal(actual[key],expected[key]) for key in expected)
        except (ValueError,SyntaxError,NameError,KeyError,AssertionError) as error:
            return [f'Parameter literal on page {page} cannot be copied verbatim: {error}']
        print(f'PDF parameter QA: executable code on page {page}; all 99 initial values match the canonical arrays')
        return []
    return [f'Parameter literal code missing after actual destination page {first}']


def check_code_link_provenance(reader,labels):
    """Versioned notebook/script links must name the commit printed on the copyright page."""
    failures=[]
    code_targets={
        'https://colab.research.google.com/github/CoCoThink/ai-by-intuition/blob/':'notebooks/pytorch_starter.ipynb',
        'https://github.com/CoCoThink/ai-by-intuition/blob/':'scripts/pytorch_starter.py',
    }
    links={suffix:[] for suffix in code_targets.values()}
    for page in reader.pages:
        for ref in page.get('/Annots',[]):
            action=ref.get_object().get('/A')
            if action is not None:
                uri=str(action.get_object().get('/URI',''))
                for prefix,suffix in code_targets.items():
                    if uri.startswith(prefix) and uri.endswith('/'+suffix):
                        links[suffix].append(uri[len(prefix):-(len(suffix)+1)])
    copyright_page=reader.get_destination_page_number(reader.named_destinations[labels['front:colophon'][3]])
    copyright_text=re.sub(r'\s+','',reader.pages[copyright_page].extract_text())
    for suffix,revisions in links.items():
        if revisions:
            if len(revisions)!=1:failures.append(f'Expected one versioned code destination: {suffix}')
            for sha in revisions:
                if not re.fullmatch(r'[0-9a-f]{40}',sha) or sha[:12] not in copyright_text:
                    failures.append(f'Code revision differs from PDF copyright source: {suffix}: {sha}')
        elif '编译来源为Git提交' in copyright_text:
            failures.append(f'PDF has Git provenance but lacks a matching versioned code link: {suffix}')
    if not failures:print('Code link QA: Notebook/script SHAs match the copyright page')
    return failures


def rendered_line_segments(reader,page):
    """Read stroked lines after applying the actual PDF coordinate transforms."""
    from pypdf.generic import ContentStream
    matrix=(1,0,0,1,0,0);width=1;stack=[];point=None;lines=[];found=[]
    def transform(x,y):
        a,b,c,d,e,f=matrix
        return a*x+c*y+e,b*x+d*y+f
    for values,op in ContentStream(page.get_contents(),reader).operations:
        if op==b'q':stack.append((matrix,width))
        elif op==b'Q':matrix,width=stack.pop()
        elif op==b'cm':
            a,b,c,d,e,f=matrix;aa,bb,cc,dd,ee,ff=map(float,values)
            matrix=(a*aa+c*bb,b*aa+d*bb,a*cc+c*dd,b*cc+d*dd,a*ee+c*ff+e,b*ee+d*ff+f)
        elif op==b'w':width=float(values[0])
        elif op==b'm':point=transform(*map(float,values));lines=[]
        elif op==b'l':
            end=transform(*map(float,values))
            if point is not None:lines.append((point,end))
            point=end
        elif op in (b'S',b's'):
            for (x0,y0),(x1,y1) in lines:
                found.append((width,x0,y0,x1,y1))
            lines=[]
        elif op in (b'n',b'f',b'f*',b'B',b'B*'):lines=[]
    return found


def chapter_divider_positions(reader,page):
    """Find the actual full-width .55pt chapter rules in PDF coordinates."""
    return [float(page.mediabox.height)-(y0+y1)/2
            for width,x0,y0,x1,y1 in rendered_line_segments(reader,page)
            if abs(width-.548)<.01 and abs(y0-y1)<.1 and abs(x1-x0)>.7*float(page.mediabox.width)]


def check_chapter_dividers(reader,labels):
    failures=[];seen=set();top_count=0;mixed_count=0
    for label,fields in labels.items():
        if not label.startswith('intro:') or not re.fullmatch(r'section\.\d+',fields[3]):continue
        target=fields[3]
        if target in seen:continue
        seen.add(target)
        dest=reader.named_destinations[target];page_number=reader.get_destination_page_number(dest)
        page=reader.pages[page_number];heading_top=float(page.mediabox.height)-float(dest.top)
        rules=chapter_divider_positions(reader,page)
        above=[y for y in rules if y<=heading_top+2]
        body_baselines=[]
        def collect(text,cm,tm,font,size):
            if text.strip():body_baselines.append(float(page.mediabox.height)-(cm[1]*tm[4]+cm[3]*tm[5]+cm[5]))
        page.extract_text(visitor_text=collect)
        # Use actual earlier body text, not a heading-height threshold: the
        # redundant rule itself used to push a fresh-page heading downward.
        # The 22mm text margin is the geometry setting in book/main.tex.
        mixed=any(22*72/25.4-1<=y<heading_top-2 for y in body_baselines)
        if not mixed:
            top_count+=1
            if above:failures.append(f'{label}: redundant chapter divider above page-opening heading on page {page_number+1}')
        else:
            mixed_count+=1
            if not any(0<=heading_top-y<=60 for y in above):
                failures.append(f'{label}: missing divider before mixed-page chapter heading on page {page_number+1}')
    if not failures:print(f'Chapter divider QA: {top_count} page-opening headings have no duplicate rule; {mixed_count} mixed-page headings retain separation')
    return failures


def check_pdf(path, aux, used):
    from pypdf import PdfReader
    reader=PdfReader(path)
    failures=caption_errors(figure_page_sets(reader))
    root=reader.trailer['/Root']['/StructTreeRoot']
    failures.extend(caption_structure_errors(root,root.get('/RoleMap',{})))
    raw_text=subprocess.check_output(['pdftotext',str(path),'-'],text=True)
    from generate_exercise_bank import load_exercises
    failures.extend(exercise_code_errors(raw_text.split('\f'),load_exercises()[0]))
    text=re.sub(r'\s+','',raw_text)
    labels={}
    for line in aux.read_text().splitlines():
        match=re.match(r'\\newlabel\{([^}]+)\}\{',line)
        if not match:continue
        args,_=argument(line,match.end()-1)
        fields=[];start=0
        while start<len(args) and args[start]=='{':
            value,start=argument(args,start);fields.append(value)
        if len(fields)>=4:labels[match[1]]=fields
    failures.extend(check_exercise_destinations(reader,path,labels))
    failures.extend(check_parameter_literal(reader,path,labels))
    failures.extend(check_code_link_provenance(reader,labels))
    failures.extend(check_chapter_dividers(reader,labels))
    failures.extend(check_reading_budgets(reader,labels))
    check_toc_folios(reader,aux,labels)
    for target,count in used.items():
        if target not in labels:
            failures.append(f'Missing built label: {target}');continue
        number,page,_,dest=labels[target][:4]
        if not re.fullmatch(r'\d+\.\d+',number) or not dest.startswith('subsection.'):
            failures.append(f'Wrong section destination type: {target}: {number}/{dest}');continue
        target_page=reader.get_destination_page_number(reader.named_destinations[dest])+1
        if target_page!=int(page):failures.append(f'{target}: label page {page} != actual destination {target_page}')
        printed=re.findall(re.escape(number)+r'节[（(]第(\d+)页[）)]',text)
        if len(printed)<count or any(int(x)!=target_page for x in printed):
            failures.append(f'{target}: expected {count} consistent section/page entries for {number}/{target_page}, found {printed}')
    if failures:raise SystemExit('\n'.join(failures))
    print(f'Section/PDF QA: {len(used)} heading targets have matching automatic folios; all {len(figure_page_sets(reader))} diagrams and captions share a page')


def self_test():
    printed_code='    import numpy as np\n\n    def parameters():\n        return {\n            "E": np.array([[1., 2., 3.]]),\n        }'
    namespace={}
    exec(parameter_literal_code('Page heading\n'+printed_code+'\nPage footer'),namespace)
    assert namespace['parameters']()['E'].tolist()==[[1.,2.,3.]]
    for truncated in (printed_code.rsplit('\n',1)[0], 'def parameters():\n    return {}'):
        try:parameter_literal_code(truncated)
        except ValueError:pass
        else:raise AssertionError('Missing or split PDF parameter code must fail')
    assert page_span_union([(3,5),(5,7),(3,3)])==set(range(3,8))
    assert reading_ranges(r'\setroutebudget{quick}{a/b,c/d}')=={'quick':[['a','b'],['c','d']]}
    assert not printed_exercise_errors(['C-001','C-002'],['C-001','C-002'])
    assert printed_exercise_errors(['C-001','C-120','C-002'],['C-001','C-002','C-003'])
    source=r'\subsection{Elective}\label{elective:test}\begin{center}\captionof{figure}{Image}\label{fig:test}'
    targets=section_targets({'demo':source})
    assert targets=={'elective:test'}
    assert not source_errors(r'\sectionentry{elective:test}',targets)
    assert source_errors(r'\sectionentry{fig:test}',targets)
    assert source_errors(r'选读（第~\pageref*{fig:test}~页）',targets)
    assert source_errors('见第 65 页',targets)
    assert source_errors(r'\hyperref[app:full]{附录 B.1 的参数}',targets)
    assert not source_errors(r'\hyperref[app:full]{附录~\ref*{app:full} 的参数}',targets)
    assert source_errors(r'\hyperref[app:rational-mini]{附录~\ref*{app:transformer-intermediates}}',targets)
    assert not caption_errors([('kept together',{50})])
    assert caption_errors([('split diagram',{50,51})])
    leaked={'/S':'/Sect','/K':[{'/S':'/H2'},{'/S':'/Div','/K':[{'/S':'/Caption'}]},{'/S':'/P'}]}
    assert caption_structure_errors(leaked)
    owned={'/S':'/Sect','/K':[{'/S':'/H2'},{'/S':'/Sect','/K':[{'/S':'/Caption'},{'/S':'/P'}]},{'/S':'/P'}]}
    assert not caption_structure_errors(owned)
    assert not caption_structure_errors({'/S':'/Figure','/K':[{'/S':'/P'},{'/S':'/Caption'}]})
    program='import numpy as np\nx = np.eye(2)\nassert x.shape == (2, 2)'
    exercise={'id':'R-test','solution':r'Lead-in sentence is sufficiently long here.\par\nobreak'+'\n'+r'\begin{verbatim}'+program+r'\end{verbatim}'}
    assert not exercise_code_errors(['Lead-in sentence is sufficiently long here.'+program],[exercise])
    assert exercise_code_errors(['Lead-in sentence is sufficiently long here.import numpy as np\nx = np.eye(2)','assert x.shape == (2, 2)'],[exercise])
    assert exercise_code_errors(['Lead-in sentence is sufficiently long here.import numpy as np'],[exercise])
    assert not toc_folio_errors([(64,'subsection.21.7')],{'subsection.21.7'})
    assert toc_folio_errors([(64,'subsection.21.7')],set())
    print('Section/PDF self-test passed: wrong targets, literal folios, split captions, caption ownership, split answer code and TOC folio links')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--pdf',type=Path);p.add_argument('--aux',type=Path);a=p.parse_args()
    if a.self_test:self_test()
    main=uncomment((ROOT/'book/main.tex').read_text());sources={'main':main}
    for name in re.findall(r'\\input\{chapters/([^}]+)\}',main):sources[name]=uncomment((ROOT/'book/chapters'/f'{name}.tex').read_text())
    targets=section_targets(sources);used={};errors=[]
    ranges=reading_ranges(sources['front-reading-routes'])
    if set(ranges)!={'quick','standard','hands'}:
        errors.append('All three reading routes need explicit page ranges and a printed budget')
    for name,body in sources.items():
        # Source diagrams and bibliography page ranges are not section entries.
        errors.extend(f'{name}: {e}' for e in source_errors(body,targets))
        for target in re.findall(r'\\sectionentry\{([^}]+)\}',body):
            if '#' not in target:used[target]=used.get(target,0)+1
    if errors:raise SystemExit('\n'.join(errors))
    print('Section navigation source QA passed')
    if a.pdf:
        if not a.aux:p.error('--pdf requires the final --aux')
        check_pdf(a.pdf,a.aux,used)


if __name__=='__main__':main()
