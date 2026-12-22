#!/usr/bin/env python3
"""Semantic and pedagogical source gates, independent of TeX compilation.

Existence of a reference is insufficient: validate the training/generation roles,
chapter ownership, unique self-checks, notation, source dates and question/answer
bijections. All cardinalities derive from the canonical inventories where possible.
"""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re
from check_chapter_crossrefs import uncomment
from generate_chapter_navigation import argument, lesson_metadata, validate_navigation

ROOT=Path(__file__).resolve().parents[1]
BOOK=ROOT/'book'


def read_sources():
    main=uncomment((BOOK/'main.tex').read_text())
    names=re.findall(r'\\input\{chapters/([^}]+)\}',main)
    return main,{name:uncomment((BOOK/'chapters'/f'{name}.tex').read_text()) for name in names}


def core_groups():
    main,sources=read_sources(); groups=[]; current=None
    for name in re.findall(r'\\input\{chapters/([^}]+)\}', main.split(r'\appendix',1)[0]):
        for m in re.finditer(r'\\section(\*)?\{|\\chapterchecktasks\{([^}]+)\}',sources[name]):
            if m[2]:
                if current is None:raise ValueError(f'{name}: self-check has no chapter')
                current['checks'].append(m[2])
            elif not m[1] or name=='00-prologue':
                title,_=argument(sources[name],m.end()-1)
                current=dict(title=title,numbered=not bool(m[1]),checks=[])
                groups.append(current)
    return groups


# Part titles and the chapter count come from main.tex, the single source of order.
PART_TITLES=re.findall(r'\\part\{([^}]+)\}',read_sources()[0])
CHAPTER_COUNT=sum(g['numbered'] for g in core_groups())


def source_layout_errors(main, sources):
    """A numbered chapter has one file whose prefix matches compilation order."""
    errors=[];number=0
    unnumbered={'front-colophon','front-reading-routes','00-prologue','epilogue'}
    core,_,appendices=main.partition(r'\appendix')
    names=re.findall(r'\\input\{chapters/([^}]+)\}',main)
    if len(names)!=len(set(names)):
        errors.append('Chapter sources must be included exactly once')
    for name in re.findall(r'\\input\{chapters/([^}]+)\}',core):
        headings=re.findall(r'\\section\s*\{',sources[name])
        numbered_file=bool(re.fullmatch(r'(?!00-)\d{2}-[a-z]+(?:-[a-z]+)*',name))
        if not headings and not numbered_file:
            if name not in unnumbered:
                errors.append(f'{name}: chapter continuations must be kept in their numbered chapter file')
            continue
        number+=1
        if len(headings)!=1:
            errors.append(f'{name}: each numbered chapter needs one section in one file')
        if not numbered_file or not name.startswith(f'{number:02d}-'):
            errors.append(f'{name}: source filename must start with current chapter number {number:02d}-')
    letter=ord('a')-1
    for event in re.finditer(r'\\section\s*\{|\\input\{chapters/([^}]+)\}',appendices):
        if event[1]:
            if not event[1].startswith(f'appendix-{chr(letter)}-'):
                errors.append(f'{event[1]}: source filename must match appendix {chr(letter).upper()}')
        else:letter+=1
    return errors


def semantic_anchor_errors(body):
    if re.search(r'\b(?:intro|check|answer):\d|\bexercise:linked-|\\chapter(?:checktasks|practicejump)\{\d',body):
        return ['Chapter labels and practice slugs must use semantic names without chapter-number prefixes']
    return []


def notation_errors(body):
    errors=[]
    row_vector=r'\\vect(?:\{[A-Za-z]+\}|\s+[A-Za-z])(?:_\{[^{}]+\}|_[A-Za-z0-9])?\^\\top'
    if re.search(row_vector+r'\s*\\cdot\s*'+row_vector,body):
        errors.append('Use row-column dot products consistently, including the first definition')
    if re.search(r'\\\|\s*'+row_vector+r'\s*\\\|',body):
        errors.append('Use the common norm notation without a transpose on a named vector')
    if re.search(r'\\log(?![A-Za-z])',body):errors.append('Natural logarithms must use ln consistently')
    if re.search(r'W_\{\\rm vocab\}|\\(?:widehat|hat)\s*(?:\{P\}|P\b)',body):
        errors.append('Use W_out and Pi, not W_vocab/hat P')
    if re.search(r'\\(?:widehat|hat)(?![A-Za-z])\s*(?!\s*\{)',body):
        errors.append('Accents require a braced argument')
    for m in re.finditer(r'\\(?:widehat|hat)\s*\{',body):
        value,_=argument(body,m.end()-1)
        if re.search(r'=|\\(?:approx|to|in)(?![A-Za-z])',value):
            errors.append('Accent scope contains a relation instead of a symbol')
    if re.search(r'\\to L:T\\times\|',body):errors.append('Logits must be Z; L is loss')
    if re.search(r'A\^\{\(\\ell\)\}',body):errors.append('MLP activations must be F, not attention A')
    if re.search(r'(?<![A-Za-z])P\s*&:',body):errors.append('Position parameter counts must use P_pos')
    if re.search(r'Best-of-(?:\$N\$|N\b)',body):errors.append('Candidate counts must use Best-of-n')
    if re.search(r'\\(?:nolinkurl|url)\{python3\s',body):errors.append('Typeset shell commands with texttt; URL macros discard spaces')
    if re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]',body):errors.append('Control character in TeX')
    return errors


def visible_exercise_errors(body, valid_ids=()):
    """A hidden compatibility label may exist while its printed ID is obsolete."""
    import re
    visible=re.sub(r'\\label\{[^}]+\}|\\hyperref\[[^]]+\]', '', body)
    errors=[]
    if re.search(r'(?<![A-Za-z0-9])C[1-4]-\d+(?!\d)',visible):
        errors.append('Visible legacy exercise ID: use the canonical C-xxx or R-xx label')
    if valid_ids:
        missing=set(re.findall(r'(?<![A-Za-z0-9])(?:C-\d{3}|R-\d{2})(?!\d)',visible))-set(valid_ids)
        if missing:errors.append(f'Unknown printed exercise IDs: {sorted(missing)}')
    return errors


def exercise_link_text_errors(body, aliases):
    errors=[]
    for match in re.finditer(r'\\hyperref\[exercise:([^]]+)\]\{',body):
        text,_=argument(body,match.end()-1)
        printed=re.findall(r'(?<![A-Za-z0-9])(?:C-\d{3}|R-\d{2})(?!\d)',text)
        if printed and (match[1] not in aliases or printed!=[aliases[match[1]]]):
            errors.append(f'Exercise link {match[1]} prints the wrong canonical ID: {printed}')
    return errors


def review_ownership_errors(data, navigation):
    reviews={r['id'] for r in data if r.get('part_review')}
    errors=[]
    if len(reviews)!=18 or any(not re.fullmatch(r'R-\d{2}',x) for x in reviews):
        errors.append('Cumulative reviews require 18 independent R IDs')
    if reviews & set(re.findall(r'R-\d{2}',navigation)):
        errors.append('Cumulative review must not also be assigned as last-chapter practice')
    return errors


def route_caption_errors(body):
    return ['Route micro-map must have an unnumbered semantic caption'] if (
        r'\captionof{figure}' in body or r'tag=Caption' not in body) else []


def part_bookend_errors(main, sources):
    """Each part opens and closes with its own key; the opener's think-first
    answer (partq:<key>) must be taught inside that same part."""
    errors=[];core=main.split(r'\appendix',1)[0]
    first=core.find(r'\part{')
    if first<0 or core.find(r'\input{chapters/00-prologue}') not in range(0,first):
        errors.append('Prologue must precede Part 1')
    for seg in re.split(r'(?=\\part\{)',core[first:]):
        label=re.search(r'\\label\{part:([^}]+)\}',seg)
        if not label:continue
        key=label[1]
        entries=re.findall(r'(?m)^\\partentry([a-z]+)\s*$',seg);exits=re.findall(r'(?m)^\\partexit([a-z]+)\s*$',seg)
        if entries!=[key] or exits!=[key]:errors.append(f'part:{key}: needs one \\partentry{key} and one \\partexit{key}, found {entries}/{exits}')
        owners=[n for n in re.findall(r'\\input\{chapters/([^}]+)\}',seg) if r'\label{partq:'+key+'}' in sources.get(n,'')]
        if len(owners)!=1:errors.append(f'part:{key}: think-first answer partq:{key} must sit in exactly one chapter of this part, found {owners}')
    return errors


# Reading routes that include a consumer chapter must include its prerequisite.
ROUTE_PREREQUISITES=[('intro:language-model-task','intro:classification-loss'),
                     ('intro:context-gap','intro:attention-qkv')]


def route_prerequisite_errors(main, sources, dependencies):
    """Use source spans, not PDF pages: skipped chapters may share a page."""
    from check_section_navigation import reading_ranges
    positions={};ends={};offset=0
    for name in re.findall(r'\\input\{chapters/([^}]+)\}',main):
        body=sources[name]
        for match in re.finditer(r'\\label\{([^}]+)\}',body):
            positions[match[1]]=offset+match.start()
            ends[match[1]]=offset+len(body.rstrip())
        offset+=len(body)+1
    errors=[]
    for route,pairs in reading_ranges(sources['front-reading-routes']).items():
        if any(label not in positions for pair in pairs for label in pair):
            errors.append(f'{route}: missing reading-range destination')
            continue
        # The printed page budget counts start..end; a reversed pair counts nothing.
        if any(positions[start]>positions[end] for start,end in pairs):
            errors.append(f'{route}: reading range ends before it starts')
            continue
        spans=[(positions[start],positions[end]) for start,end in pairs]
        def selected(label):
            # A route may start at an alias after the chapter's intro label.
            return label in positions and any(a<ends[label] and positions[label]<b for a,b in spans)
        for prerequisite,consumer in dependencies:
            if selected(consumer) and not (prerequisite in positions and any(
                    a<=positions[prerequisite] and ends[prerequisite]<=b for a,b in spans)):
                errors.append(f'{route}: {consumer} requires the full {prerequisite} chapter')
    return errors


def chapter_source_errors(main, sources):
    """Whole-book source rules: self-check placement, tagged diagrams, concept links."""
    errors=[]
    chapters=re.findall(r'\\input\{chapters/([^}]+)\}',main)
    seen=set()
    for name in chapters:
        body=sources[name]
        # A self-check closes the core chapter; only electives (★) and their
        # unnumbered guide heading may follow it.
        markers=list(re.finditer(r'\\chapterchecktasks\{',body))
        headings=[m for m in re.finditer(r'\\subsection\{',body)
                  if '★' not in body[m.end():body.find('\n',m.end())]]
        if len(markers)>1 or (markers and headings and markers[0].start()<headings[-1].start()):
            errors.append(f'{name}: self-check must follow the final core subsection')
        # The PDF audit only sees tagged figures, so an untagged diagram would pass there.
        for match in re.finditer(r'\\begin\{tikzpicture\}',body):
            if body.rfind(r'\tagstructbegin{tag=Figure',0,match.start())<=body.rfind(r'\tagstructend',0,match.start()):
                line=body.count('\n',0,match.start())+1
                errors.append(f'{name}.tex:{line}: TikZ diagram is not inside a tagged Figure with alt text')
        # A concept back-link points to a lesson that has already been taught.
        for ref in re.findall(r'\\conceptlink\{([a-z0-9-]+)\}',body):
            if 'concept:'+ref not in seen:
                errors.append(f'{name}: concept back-link has no earlier lesson: {ref}')
        seen.update(re.findall(r'\\label\{(concept:[a-z0-9-]+)\}',body))
    modern=uncomment((BOOK/'chapters/glossary-source-modern.tex').read_text())
    if any(not ref.startswith('concept:') for ref in re.findall(r'\\termref\{([^}]+)\}',modern)):
        errors.append('Modern glossary must link to concept definitions, not chapter introductions')
    return errors


def ending_order_errors(body):
    errors=[]
    for chunk in re.split(r'\\section\*?\{',body):
        check=chunk.find(r'\chapterchecktasks{')
        recap=chunk.find(r'\begin{conclusion}')
        if check>=0 and 0<=recap<check:
            errors.append('Chapter ending must place self-check before recap')
    return errors


def chapter_opening_errors(destination_top, page_height, text, boilerplate_han_count=0):
    errors=[]
    # PDF coordinates grow upwards: reserve one-third of the printable body.
    if destination_top-65 < .32*(page_height-120):
        errors.append('Chapter starts in the bottom third of the printable page')
    # Count the actual body after excluding the title and any optional route box.
    # A prose opener and a route box must both leave room for substantive text.
    han_count=len(re.findall(r'[\u4e00-\u9fff]',text))
    if han_count < boilerplate_han_count+30:
        errors.append('Chapter opener strands its heading without substantive text')
    return errors


def validate_contract():
    errors=[]
    main,sources=read_sources()
    def require(condition,message):
        if not condition:errors.append(message)
    errors.extend(source_layout_errors(main,sources))
    glossary_sources={'glossary-source-core','glossary-source-modern','glossary-source-english'}
    require({p.stem for p in (BOOK/'chapters').glob('*.tex')}==set(sources)|glossary_sources,
            'Every chapter source must be included in main.tex or be declared glossary input data')
    groups=core_groups()
    for g in groups:require(len(g['checks'])==1,f"{g['title']}: needs one self-check, found {g['checks']}")
    require(len(groups)==CHAPTER_COUNT+1,'One unnumbered prelude must have a self-check')
    allchecks=[slug for g in groups for slug in g['checks']]
    require(len(set(allchecks))==len(allchecks),'Repeated self-check slug')
    # Section links must resolve to the chapter that contains their content,
    # and each part map must contain one entry per actual chapter.
    owners,_=lesson_metadata()
    part_maps=(BOOK/'part-maps.tex').read_text()
    entries=re.findall(r'\\mapchapter\{([^}]+)\}',part_maps)
    mapped=[owners.get('intro:'+entry) for entry in entries]
    require(len(mapped)==CHAPTER_COUNT and len(set(mapped))==CHAPTER_COUNT,
            'Part maps must list each merged chapter once')
    errors.extend(route_prerequisite_errors(main,sources,ROUTE_PREREQUISITES))
    errors.extend(chapter_source_errors(main,sources))
    combined={'main':main,**sources,'part-maps':(BOOK/'part-maps.tex').read_text(),
              'part-reviews':(BOOK/'part-reviews.tex').read_text()}
    for p in (BOOK/'figures').glob('*.tex'):combined['figures/'+p.name]=uncomment(p.read_text())
    for name,body in combined.items():
        errors.extend(f'{name}: {e}' for e in semantic_anchor_errors(body))
        errors.extend(f'{name}: {e}' for e in notation_errors(body))
        errors.extend(f'{name}: {e}' for e in ending_order_errors(body))
    for name in ('appendix-a-symbols','15-self-attention',
                 '33-linear-associative-memory','34-nonlinear-memory'):
        body=sources[name].replace(r'\mathcal{M}','')
        require(not re.search(r'(?<![A-Za-z])M(?![A-Za-z])',body),f'{name}: KV/memory counts must use T_k, not M')
    require('d_h' not in sources['29-modern-transformers'],'Modern head widths must use d_k; d_h is the RNN state width')
    require(not re.search(r'(?<![A-Za-z])N(?![A-Za-z_])', sources['24-post-training-and-inference'].split(r'\label{intro:test-time-compute}',1)[1]),
            'Test-time candidate counts must use n')
    for name in ('33-linear-associative-memory','34-nonlinear-memory'):
        require(not re.search(r'(?<![A-Za-z\\])S(?![A-Za-z])', sources[name]),
                f'{name}: memory state must be mathcal M, not attention score S')
    # Explicit source graph and virtual macro labels; check both ref existence and uniqueness.
    label_list=[]
    for name,body in combined.items():
        for label in re.findall(r'\\label\{([^}]+)\}',body):
            if '#' not in label:label_list.append(label)
    label_list+=['check:'+s for s in allchecks]
    duplicates=[x for x,n in Counter(label_list).items() if n>1]
    require(not duplicates,f'Duplicate source labels: {duplicates}')
    labels=set(label_list)
    for name,body in combined.items():
        targets=re.findall(r'\\(?:page)?ref\*?\{([^}]+)\}|\\hyperref\[([^]]+)\]|\\(?:termref|conceptlink)\{([^}]+)\}',body)
        for values in targets:
            target=next(v for v in values if v)
            if '#' in target:continue
            # conceptlink uses an abbreviated concept namespace.
            if target not in labels and 'concept:'+target not in labels:
                errors.append(f'{name}: undefined semantic target {target}')
    require('tagging=on' in main and 'pdfstandard=ua-2' in main and 'mathml-AF' in main,'Keep tagged PDF/UA-2 with MathML AF')
    require('local-build' not in main,'Unknown SHA must not be printed')
    for fragment in ('P_{\\rm pos}',r'\Pi',r'W_{\rm out}',r'\mathcal{M}',r'N_{\rm layer}'):
        require(fragment in sources['appendix-a-symbols'],f'Symbol table missing {fragment}')
    for fragment in ('T_q','T_k','Best-of-$n$',r'\beta_1,\beta_2','LayerNorm',r'\texttt{loss}',r'\texttt{logits}'):
        require(fragment in sources['appendix-a-symbols'],f'Symbol/code table missing {fragment}')
    # One canonical JSON bank; every published ID and answer uses the same value.
    from generate_exercise_bank import load_exercises,render
    data,_,_=load_exercises()
    for path,expected in render().items():require(path.read_text()==expected,f'Stale generated bank/review: {path}')
    require(len([r for r in data if r.get('part_review')])==2*len(PART_TITLES),'Each part needs two cumulative exercises')
    for name,body in combined.items():errors.extend(f'{name}: {e}' for e in visible_exercise_errors(body,[r['id'] for r in data]))
    aliases={}
    for row in data:
        for anchor in [row['id'],row['key'],*re.findall(r'\\label\{exercise:([^}]+)\}',row['question'])]:
            if anchor:aliases[anchor]=row['id']
    for name,body in combined.items():errors.extend(f'{name}: {e}' for e in exercise_link_text_errors(body,aliases))
    errors.extend(review_ownership_errors(data,(BOOK/'chapter-practice.tex').read_text()))
    errors.extend(route_caption_errors(combined['part-maps']))
    errors.extend(part_bookend_errors(main,sources))
    chart_font=re.search(r'\\renewcommand\{\\scriptsize\}\{\\fontsize\{([.0-9]+)\}',main)
    require(bool(chart_font) and float(chart_font[1])>=8.5,'Chart annotations must be at least 8.5 pt')
    errors.extend(validate_navigation())
    # Self-check/answer bijection follows the actual learning goals of each chapter.
    ans=sources['appendix-d-self-check-solutions']
    require(not re.search(r'\\textbf\{(?:第一步|解答|解题过程|核对)：\}',ans),
            'Self-check solutions must not reintroduce the retired answer template')
    # Reserve room for the heading, all hints and the start of the first answer.
    groups=re.findall(r'\\par\\Needspace\{(\d+)\\baselineskip\}\n(.*?)\\end\{answerhints\}',ans,re.S)
    room=[(int(n),body.count(r'\phantomsection\label{hint:')) for n,body in groups]
    require(len(room)==len(allchecks) and all(n>=(8 if h<5 else h+6) for n,h in room),'Every answer heading must stay with its optional hints')
    for name,body in sources.items():
        for m in re.finditer(r'\\chapterchecktasks\{',body):
            slug,e=argument(body,m.end()-1);_,e=argument(body,e);questions,_=argument(body,e)
            count=len(re.findall(r'\\item\b',questions))
            require(count>0,f'{slug}: expected substantive self-check questions')
            require(questions.count(r'\chapterinlinehint{')==count,f'{slug}: source clues and questions must match')
            marker=r'\label{answer:'+slug+'}'
            require(marker in ans,f'{slug}: missing self-check answers')
            if marker in ans:
                section=ans.split(marker,1)[1].split(r'\item[\textbf{',1)[0]
                ids=re.findall(r'\\checkanswer\{([^}]+)\}',section)
                require(ids==[str(i) for i in range(1,count+1)],f'{slug}: answer numbering differs from questions: {ids}')
    # Canonical glossary defines its own count; both generated indices must match.
    from generate_bilingual_glossary import generate,entries,EXTRA_REFERENCES
    require(sources['appendix-e-glossary'].strip()==uncomment(generate()).strip(),'Stale generated glossary')
    total=len(entries('glossary-source-core.tex'))+len(entries('glossary-source-modern.tex'))
    require(f'全量中英对照：{total} 项' in sources['appendix-e-glossary'],'Glossary count must be generated')
    expected_links=sum(line.count(r'\hyperref[') for line in generate().splitlines() if ' & ' in line and r'\hyperref[' in line)
    def lookup_entries(name):
        """Each glossary row is one entry; the English lookup prints two
        (English, 中文, 页码) triples per source row."""
        found=[]
        for line in sources[name].splitlines():
            if ' & ' not in line or r'\hyperref[' not in line:
                continue
            cells=line.rstrip().removesuffix('\\\\').split(' & ')
            if name=='appendix-e-english-index':
                # A group's first entry is prefixed by its printed initial.
                cells=[re.sub(r'^\{\\sffamily\\bfseries\\color\{blue\}[A-Z]\}\\enspace ','',c) for c in cells]
                found += [cells[i:i+3] for i in range(0,len(cells),3) if cells[i].strip()]
            else:
                found.append(cells)
        return found
    for name in ('appendix-e-glossary','appendix-e-english-index'):
        rows=lookup_entries(name)
        require(len(rows)==total,f'{name}: glossary row count mismatch')
        require(all(r'\hyperref[' in ' & '.join(row) for row in rows),f'{name}: glossary entry without a link')
        require(sum(' & '.join(row).count(r'\hyperref[') for row in rows)==expected_links,f'{name}: glossary reference count mismatch')
    index_rows=[]
    for name in ('appendix-e-glossary','appendix-e-english-index'):
        index_rows.append({tuple(sorted(row[:2])): tuple(re.findall(r'\\hyperref\[([^]]+)\]',' & '.join(row)))
                           for row in lookup_entries(name)})
    require(index_rows[0]==index_rows[1],'English and pinyin lookup destinations differ')
    # Per-link UTC audit records. Accessibility is deliberately distinct from content verification.
    manifest={r['url']:r for r in json.loads((BOOK/'source-audit.json').read_text())}
    source=sources['appendix-f-sources']
    require('台北' not in source,'Source dates must use UTC')
    urls=re.findall(r'\\sourceurl\{([^}]+)\}',source)
    for url in urls:
        escaped=re.escape(url)
        m=re.search(r'\\sourceurl\{'+escaped+r'\}\s*\\sourcecheck\{(\d{4}-\d{2}-\d{2})\}\{([^}]+)\}',source)
        require(bool(m),f'Missing per-source UTC date: {url}')
        if m:
            date.fromisoformat(m[1]);require(url in manifest and manifest[url]['checked_utc']==m[1],f'Audit manifest/date mismatch: {url}')
    require(set(urls)==set(manifest),'Source audit manifest and printed URLs differ')
    # No screen-only navigation wording in the printable active edition.
    for name,body in combined.items():
        if re.search(r'点击题目标题|（返回正文）',body):errors.append(f'{name}: replace screen-only navigation with page references')
    for name in ('beginner_training_demo','claude_function_call_demo','context_contrast_demo','attention_selection_demo','mini_transformer_demo','cache_budget_demo','pretraining_data_demo','pytorch_starter','teaching_trace','chinese_tokenizer_demo','icl_policy_demo'):
        spelling=name.replace('_',r'\_')
        # The reproduction table lives in Appendix B beside the experiments it reruns.
        require(spelling in sources['appendix-b-pytorch-lab'] or name in sources['appendix-b-pytorch-lab'],f'Missing reproduction entry: {name}')
    from check_section_navigation import section_targets,source_errors
    heading_targets=section_targets(combined)
    for name,body in combined.items():errors.extend(f'{name}: {e}' for e in source_errors(body,heading_targets))
    # Content-review dates and version evidence belong to the central manifest,
    # not repeated chapter stamps.
    from check_dated_claims import validate as validate_dated_claims
    errors.extend(validate_dated_claims())
    return errors


def self_test():
    main=''.join(r'\input{chapters/'+name+'}' for name in ('prereq','consumer','front-reading-routes'))
    sources={'prereq':r'\label{pre} actual explanation',
             'consumer':r'\label{use} depends on explanation \label{end}',
             'front-reading-routes':r'\setroutebudget{hands}{pre/end}'}
    assert not route_prerequisite_errors(main,sources,[('pre','use')])
    # All destinations still exist, yet the prerequisite was skipped.
    sources['front-reading-routes']=r'\setroutebudget{hands}{use/end}'
    assert route_prerequisite_errors(main,sources,[('pre','use')])
    sources['prereq']=r'\label{pre}\label{cut} explanation after cut'
    sources['front-reading-routes']=r'\setroutebudget{hands}{pre/cut,use/end}'
    assert route_prerequisite_errors(main,sources,[('pre','use')])
    sources['front-reading-routes']=r'\setroutebudget{hands}{end/pre}'
    assert route_prerequisite_errors(main,sources,[])==['hands: reading range ends before it starts']
    layout=(r'\input{chapters/01-first}' r'\input{chapters/02-second}'
            r'\appendix\section{A}\input{chapters/appendix-a-formulas}')
    sources={'01-first':r'\section{First}','02-second':r'\section{Second}',
             'appendix-a-formulas':r'\subsection{Formulas}'}
    assert not source_layout_errors(layout,sources)
    assert source_layout_errors(layout.replace('01-first','03-first'),
                                {**sources,'03-first':sources['01-first']})
    assert source_layout_errors(layout,{**sources,'01-first':r'\section{First}\section{Second}'})
    assert source_layout_errors(layout.replace(r'\appendix',r'\input{chapters/continuation}\appendix'),
                                {**sources,'continuation':r'\subsection{More}'})
    assert source_layout_errors(layout.replace('appendix-a-formulas','appendix-b-formulas'),sources)
    assert source_layout_errors(layout+r'\input{chapters/02-second}',sources)
    from generate_exercise_bank import printed_regular,validate_keys,validate_progression,validate_answer
    progression=[dict(slug='first',difficulty='基础'),dict(slug='first',difficulty='标准')]
    validate_progression(progression,{'first'})
    for invalid,required in ((progression[::-1],{'first'}),
                             ([dict(slug='first',difficulty='标准')],{'first'}),
                             (progression+[dict(slug='optimizer-details',difficulty='标准')],
                              {'first','optimizer-details'}),
                             (progression+[dict(slug='rational-mini',difficulty='挑战')],
                              {'first','rational-mini'})):
        try:validate_progression(invalid,required)
        except ValueError:pass
        else:raise AssertionError('Challenge-first order and chapters without a basic entry must be rejected')
    validate_keys([dict(key='matrix-single-entry'),dict(key='branch-gradient-sum')])
    for invalid in ([dict(key='same-key'),dict(key='same-key')], [dict(id='C-001')],
                    [dict(key='matrix-single-entry',legacy_id='retired')],
                    [dict(key='matrix-single-entry',legacy_answer_anchor='retired')],
                    [dict(key='matrix-single-entry',slug='99-obsolete')],
                    [dict(key='matrix-single-entry',owner='intro:99-obsolete')],
                    [dict(key='matrix-single-entry',question=r'\label{exercise:linked-99-obsolete}')]):
        try:validate_keys(invalid)
        except ValueError:pass
        else:raise AssertionError('Missing/duplicate keys and retired fields must be rejected')
    assert not semantic_anchor_errors(r'\label{intro:dot-product}\chapterchecktasks{vectors}')
    assert semantic_anchor_errors(r'\label{intro:99-obsolete}')
    assert semantic_anchor_errors(r'\hyperref[answer:99-obsolete]{解答}')
    assert semantic_anchor_errors(r'\chapterchecktasks{99-obsolete}')
    assert semantic_anchor_errors(r'\label{exercise:linked-99-obsolete}')
    worked=dict(id='C-001',question='计算题。',hint='先展开两个因子的乘积。',solution=r'\textbf{展开与合并：}$(x+1)^2=x^2+2x+1$。')
    validate_answer(worked)
    for changes in (dict(hint=''),dict(solution=''),dict(solution=r'\textbf{第一步：}展开。\textbf{解题过程：}计算。'),
                    dict(solution=worked['solution']+r'\textbf{核对：}相等。')):
        try:validate_answer({**worked,**changes})
        except ValueError:pass
        else:raise AssertionError('Empty hints/answers and the retired fixed template must be rejected')
    rows=[dict(id='C-001',slug='first'),dict(id='C-002',slug='second')]
    assert [r['id'] for r in printed_regular(rows,{'first':'A','second':'B'})]==['C-001','C-002']
    try:printed_regular(rows,{'second':'B','first':'A'})
    except ValueError:pass
    else:raise AssertionError('Storage-contiguous IDs must not hide noncontiguous printed chapter order')
    assert not notation_errors(r'\widehat{y}_i+\Pi_{1,4}')
    for bad in (r'\vect a^\top\cdot\vect b^\top',r'\vect{q}_i^\top\cdot\vect{k}_j^\top',
                r'\|\vect a^\top\|',r'\|\vect{k}^\top\|^2'):
        assert notation_errors(bad),bad
    for good in (r'\vect a^\top\vect b',r'\|\vect{k}\|^2',r'\|\vect k_t^\top\mathcal{M}-\vect v_t^\top\|^2'):
        assert not notation_errors(good),good
    assert notation_errors(r'L=-\log p') and not notation_errors(r'L=-\ln p')
    for bad in (r'\widehat y',r'\widehat{P}',r'\widehat{y\approx0}',r'W_{\rm vocab}',r'A^{(\ell)}',r'\to L:T\times|\mathcal V|'):
        assert notation_errors(bad),bad
    assert not notation_errors('Best-of-$n$') and notation_errors('Best-of-$N$')
    assert notation_errors(r'\nolinkurl{python3 scripts/example.py}')
    assert not ending_order_errors(r'\chapterchecktasks{x}{}{}\begin{conclusion}')
    assert ending_order_errors(r'\begin{conclusion}x\end{conclusion}\chapterchecktasks{x}{}{}')
    assert not visible_exercise_errors(r'\label{exercise:stable-key}\hyperref[exercise:stable-key]{C-045}', {'C-045'})
    for old in ('C2-21','C3-12','C1-17、C1-18','做C2-21题'):
        assert visible_exercise_errors(r'\hyperref[exercise:valid]{附录 C 的 '+old+'}')
    assert visible_exercise_errors('C-999', {'C-001'})
    assert visible_exercise_errors('做C-999题', {'C-001'})
    assert not exercise_link_text_errors(r'\hyperref[exercise:alias]{C-001}',{'alias':'C-001'})
    assert exercise_link_text_errors(r'\hyperref[exercise:alias]{C-002}',{'alias':'C-001'})
    reviews=[{'id':f'R-{i:02d}','part_review':'learning'} for i in range(1,19)]
    assert not review_ownership_errors(reviews,'C-001')
    assert review_ownership_errors(reviews,'C-001、R-01')
    assert not route_caption_errors(r'\tagstructbegin{tag=Caption}')
    assert route_caption_errors(r'\captionof{figure}{全书路线}')
    book=('\\input{chapters/00-prologue}\n\\part{A}\\label{part:context}\n\\partentrycontext\n\\input{chapters/21a}\n\\partexitcontext\n'
          '\\part{B}\\label{part:transformer}\n\\partentrytransformer\n\\input{chapters/22b}\n\\partexittransformer\n')
    taught={'21a':r'\label{partq:context}','22b':r'\label{partq:transformer}'}
    assert not part_bookend_errors(book,taught)
    # The answer to Part 5's question may not be taught in Part 4.
    assert part_bookend_errors(book,{'21a':r'\label{partq:context}\label{partq:transformer}','22b':''})
    assert part_bookend_errors(book.replace('\\partexittransformer','\\partexitcontext'),taught)
    assert part_bookend_errors(book.replace('\\input{chapters/00-prologue}\n','')+'\\input{chapters/00-prologue}\n',taught)
    opener='参数／是否训练：'+('这是连续的正文内容'*5)
    assert not chapter_opening_errors(740,842,opener)
    assert chapter_opening_errors(180,842,opener)
    assert chapter_opening_errors(740,842,'参数／是否训练：冻结权重')
    assert chapter_opening_errors(740,842,'参数／是否训练：'+('参数说明'*10),50)
    assert not chapter_opening_errors(740,842,'正文内容'*20,10)
    assert chapter_opening_errors(740,842,'只有章标题',5)
    print('Book contract self-test passed: reading-route prerequisites, source layout, exercise keys, notation, printed exercise IDs, review ownership, map captions, part bookends and chapter openings')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');args=p.parse_args()
    if args.self_test:self_test();return
    errors=validate_contract()
    if errors:raise SystemExit('\n'.join('CONTRACT ERROR: '+e for e in errors))
    print(f'Book source contract passed: {CHAPTER_COUNT} chapters, unique self-checks, unified bank, notation and dated sources')


if __name__=='__main__':main()
