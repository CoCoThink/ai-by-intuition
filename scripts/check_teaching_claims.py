#!/usr/bin/env python3
"""Recompute published teaching claims and compare them with canonical prose.

This is the numerical counterpart to check_book_contract.py. Install the declared
book dependencies before running either source contracts or numerical checks.
"""
from __future__ import annotations
import json
from fractions import Fraction
from itertools import product
import math
from pathlib import Path
import re
import numpy as np
from cache_budget_demo import kv_bytes,run_checks as check_cache
from context_contrast_demo import run_checks as check_context
from attention_selection_demo import run_checks as check_selection
from beginner_training_demo import run_checks as check_beginner
from claude_function_call_demo import run_checks as check_function_call
from icl_policy_demo import run_checks as check_icl_policy
from chinese_tokenizer_demo import run_checks as check_tokenizer
from mini_transformer_demo import run_checks as check_mini
from pretraining_data_demo import run_checks as check_data
from teaching_reference import parameters,forward,backward,softmax,LR
from check_agent_loop import run_checks as check_agent_loop
from memory_demo import main as check_memory

ROOT=Path(__file__).resolve().parents[1]


def matrix_after(body, marker):
    """Read the displayed numeric matrix, not a second hard-coded answer."""
    tail=body.split(marker,1)[1]
    match=re.search(r'\\begin\{bmatrix\}(.*?)\\end\{bmatrix\}',tail,re.S)
    if match is None:
        raise ValueError(f'Missing numeric matrix after {marker}')
    return np.array([[float(cell.strip()) for cell in row.split('&')]
                     for row in re.split(r'\\\\',match[1].strip())])


def position_example_errors(body):
    try:
        weights=parameters()
        x=weights['E'][[1,3]]
        for key,marker in [('Wq','W_Q='),('Wk','W_K='),('Wv','W_V=')]:
            np.testing.assert_allclose(matrix_after(body,marker),weights[key],atol=0,rtol=0)
        pos=matrix_after(body,r'{P_{\rm pos}}_{1:2}=')
        np.testing.assert_allclose(pos,weights['P'][:2],atol=0,rtol=0)
        def read(value):
            return softmax((value@weights['Wq'])@(value@weights['Wk']).T/math.sqrt(3))@(value@weights['Wv'])
        np.testing.assert_allclose(read(x[::-1]),read(x)[::-1],atol=1e-14,rtol=0)
        assert not np.allclose(read(x[::-1]+pos),read(x+pos)[::-1])
        for marker,value in [('O(X)=',x),('O(X_+)\\approx',x+pos),("O(X'_+)\\approx",x[::-1]+pos)]:
            np.testing.assert_allclose(matrix_after(body,marker),read(value),atol=5.01e-5,rtol=0)
    except (AssertionError,ValueError,IndexError,TypeError) as error:
        return [f'Position swap example disagrees with canonical parameters or rounding: {error}']
    return []


def scaling_example_errors(body):
    try:
        example=body.split(r'\subsection{缩放分数会怎样改变读取？}',1)[1].split(r'\subsection',1)[0]
        pairs=re.findall(r'\$\(([\d.]+),([\d.]+)\)\$',example)
        raw,scaled=(np.array(pair,dtype=float) for pair in pairs)
        dim,divisor=re.search(r'\\sqrt\{(\d+)\}=([\d.]+)',example).groups()
        assert math.isclose(float(divisor),math.sqrt(int(dim)))
        np.testing.assert_allclose(raw/float(divisor),scaled,atol=0,rtol=0)
        printed=[float(value) for value in re.findall(r'\$([01]\.\d+)\$',example)]
        for probability,value in zip(printed,[raw,scaled],strict=True):
            digits=len(str(probability).split('.')[1])
            assert abs(probability-softmax(value)[0])<=.501*10**(-digits)
    except (AssertionError,ValueError,IndexError,AttributeError) as error:
        return [f'Scaling example scores, dimension and displayed probabilities disagree: {error}']
    return []


def check_position_and_scaling_examples():
    errors=position_example_errors((ROOT/'book/chapters/16-position-and-multihead.tex').read_text())
    errors+=scaling_example_errors((ROOT/'book/chapters/15-self-attention.tex').read_text())
    assert not errors,errors
    print('Position swap and score scaling examples match canonical parameters and Softmax')


# Stand-alone reproduction scripts named in Appendix B; each asserts its own results.
REPRODUCTION_SCRIPTS=('memory_demo.py','bpe_demo.py','rag_demo.py','agent_loop.py',
                      'review_exercises_demo.py','gpt2_demo.py','config_table.py',
                      'architecture_demo.py','vision_bridge_demo.py','check_p2_notebook.py')


def run_reproduction_scripts():
    import subprocess
    import sys
    for script in REPRODUCTION_SCRIPTS:
        result=subprocess.run([sys.executable,str(ROOT/'scripts'/script)],cwd=ROOT,capture_output=True,text=True)
        assert result.returncode==0,f'{script} failed:\n{result.stdout}{result.stderr}'
    print(f'Reproduction scripts passed: {len(REPRODUCTION_SCRIPTS)} offline examples')


def check_rebalanced_exercises():
    """Check the new worked answers, including finite-difference branch gradients."""
    exercises={r['key']:r for r in json.loads((ROOT/'book/exercises.json').read_text())}
    def number(value):return f'{round(float(value),6):g}'
    def row(values):return '('+','.join(number(v) for v in values)+')'
    def published(key,*results):
        for result in results:
            text=result if isinstance(result,str) else number(result)
            assert r'\answerresult{'+text+'}' in exercises[key]['solution'], (key,text)
    def difference(function,point):
        point=np.array(point,dtype=float);result=[]
        for i in range(len(point)):
            delta=np.zeros_like(point);delta[i]=1e-5
            result.append((function(point+delta)-function(point-delta))/(2e-5))
        return np.array(result)

    scalar=lambda p:.5*(p[0]-3)**2
    derivative=difference(scalar,[1])[0]
    published('local-derivative-change',derivative,.1*derivative)
    x=np.array([-1.,0.,1.]);y=np.array([-1.,2.,2.])
    mse=lambda p:np.mean((x*p[0]+p[1]-y)**2)
    updated=np.array([1.,1.])-.3*difference(mse,[1,1])
    published('synchronous-gradient-step',row(updated),mse(updated))
    gradients=[difference(lambda p:(xi*p[0]+p[1]-yi)**2,[1,0])
               for xi,yi in zip(x[[0,2]],y[[0,2]])]
    batch=np.mean(gradients,axis=0)
    published('mini-batch-gradient-average',row(batch),row(np.array([1.,0.])-.1*batch))

    # Independent loss functions catch a missed branch or a missing zero ReLU derivative.
    published('local-chain-gradient',difference(lambda p:-2*3*p[0],[1])[0],
              difference(lambda p:-2*3*(p[0]*2),[1])[0])
    published('branch-gradient-sum',difference(lambda p:.5*(2*p[0]+3*p[0]-4)**2,[1])[0])
    relu_loss=lambda p:.5*(3*max(0,2*p[0])-1)**2
    published('relu-blocked-gradient',difference(relu_loss,[-1])[0])
    assert np.isclose(relu_loss([-1]),.5)

    a=np.array([[1,2],[3,0]]);b=np.array([[2,-1,1],[1,3,0]])
    published('matrix-single-entry',(a@b)[0,1],(a@b)[1,2])
    batch_x=np.array([[1,-1],[2,1]]);weights=np.array([[1,2],[3,0]])
    result=batch_x@weights
    matrix=r'\begin{bmatrix}'+r'\\'.join('&'.join(number(v) for v in r) for r in result)+r'\end{bmatrix}'
    published('matrix-batch-calculation',matrix)
    changed=batch_x.copy();changed[0]=0
    assert np.array_equal((changed@weights)[1],result[1])
    hidden=np.maximum(0,np.array([1,-2])@np.array([[2,-1],[1,1]])+np.array([1,0]))
    published('mlp-activation-forward',row(hidden),hidden@np.array([2,-1])+.5)
    parameters=[np.zeros(shape) for shape in ((2,3),(1,3),(3,1),(1,1))]
    published('mlp-parameter-count',sum(p.size for p in parameters))
    image=np.array([[1,2,0],[0,1,3],[2,1,1]])
    kernel=np.array([[1,0],[0,-1]])
    windows=np.lib.stride_tricks.sliding_window_view(image,(2,2))
    conv=(windows*kernel).sum(axis=(-2,-1))
    published('convolution-shared-kernel',*conv[0])

    key=np.array([.6,.8]);value=np.array([2,-1])
    published('memory-single-write',row(key@np.outer(key,value)))
    ka=np.array([1,0]);va=np.array([1,0]);vb=np.array([0,1])
    state=np.outer(ka,va)+np.outer(key,vb)
    published('memory-cross-talk',row(ka@state))
    values=np.array([[2,1],[0,3]])
    published('weighted-value-read',row(np.array([.8,.2])@values),row(np.array([.25,.75])@values))
    published('memory-selectivity',','.join(number(.5**n) for n in (1,2,3)))
    published('memory-random-capacity',1/np.sqrt(64),1/np.sqrt(1024))
    print('Exercise QA: new gradient answers match finite differences; batch, matrix, MLP, convolution and memory results match printed answers')


def check_exercise_warmups():
    """Recompute new entry tasks and run the code actually printed in R answers."""
    import subprocess
    import sys
    exercises={r['key']:r for r in json.loads((ROOT/'book/exercises.json').read_text())}
    expected={
        'token-id-lookup':'[4,5,3]',
        'rnn-one-step':f'{3+.5*2:g}',
        'probability-row-greedy':str(int(np.argmax([.05,.15,.10,.60,.10]))+1),
        'generation-prefix-append':str([2,4]+[5]).replace(' ',''),
        'real-embedding-shape':r'50{,}257\times768',
        'icl-context-budget':str(8+2*6),
        'metric-percentage-points':f'{100*(820-800)/1000:g}',
        'rectangular-patch-count':str((48//8)*(32//8)),
    }
    for key,result in expected.items():
        assert r'\answerresult{'+result+'}' in exercises[key]['solution'],key
    weight_table=(ROOT/'book/chapters/22-real-models.tex').read_text()
    assert '50{,}257' in weight_table and '768' in weight_table
    for key in ('review-matrix-nonlinearity','review-cache-output-head'):
        code=re.search(r'\\begin\{verbatim\}\n(.*?)\\end\{verbatim\}',exercises[key]['solution'],re.S)[1]
        assert len(code.strip().splitlines())<=10,(key,'question promises at most ten lines')
        if key=='review-matrix-nonlinearity':
            checks="\nassert np.array_equal(linear,[[-1,1]])\nassert np.array_equal(nonlinear,[[0,1]])\n"
        else:
            checks="\nassert (w['Wout']==parameters()['Wout']).all()\nassert abs(w['E']-parameters()['E']).max()>1e-6\n"
        result=subprocess.run([sys.executable,'-c',code+checks],cwd=ROOT,capture_output=True,text=True,check=True)
        if key=='review-cache-output-head':assert len(result.stdout.splitlines())==40
    print('Exercise warmup QA: eight new results and both printed <=10-line programs passed')


def check_open_exercises():
    from advanced_exercise_demo import run_checks,verifier_switch_rate
    trace,interventions,coarse,strict,rewards=run_checks()
    rows={r['key']:r for r in json.loads((ROOT/'book/exercises.json').read_text())}
    results={
        'joint-prefix-loss-floor':[f"{trace[200]['loss']:.6f}"],
        'attention-causal-intervention':[f'{number:.6f}' for pair in interventions.values() for number in pair],
        'verifier-budget-design':[f'{number:.6f}' for number in
                                  (coarse[0],coarse[1],strict[0],verifier_switch_rate())],
        'reward-verifier-audit':[f"{rewards[mode]['probabilities'][i]:.6f}"
                                 for mode,i in (('correct',0),('buggy',0),('buggy',1))],
        'optimizer-basic-step':[f'{2-.1*(-3):g}'],
        'rag-versioned-evidence-audit':[f'{100*((12500/100)/100-1):g}'+r'\%',
                                        f'{100*((13200/100)/(12500/100)-1):g}'+r'\%'],
    }
    for key,numbers in results.items():
        for number in numbers:
            assert r'\answerresult{'+number+'}' in rows[key]['solution'],(key,number)
    assert r'\answerresult{\ln2/3}' in rows['joint-prefix-loss-floor']['solution']
    print('Open exercise answers match the actual numerical experiments and unit conversions')


def article_feature_table(source):
    rows=re.findall(r'\$\\vect (q|x_[ABC])\^\\top\$ & \$([\d.]+)\$ & \$([\d.]+)\$',source)
    names={'q':'q','x_A':'a','x_B':'b','x_C':'c'}
    return {names[name]:np.array([float(x),float(y)]) for name,x,y in rows}


def check_article_matching():
    """Recompute the printed ranking, scaling counterexample and plotted projection."""
    vectors=(ROOT/'book/chapters/06-vectors-and-dot-products.tex').read_text()
    source=(ROOT/'book/chapters/06-vectors-and-dot-products.tex').read_text()
    data=article_feature_table(vectors)
    assert set(data)==set('qabc'), 'Missing article feature-table rows'
    scores={name:float(data['q']@data[name]) for name in 'abc'}
    printed=re.findall(r'^([ABC]) & \$([^$]+)\$ & \$([\d.]+)\$',source,re.M)
    assert len(printed)==3
    for name,expression,result in printed:
        expression=expression.replace(r'\times','*')
        assert re.fullmatch(r'[\d.*+]+',expression)
        evaluated=eval(expression,{'__builtins__':{}},{})
        assert np.isclose(evaluated,scores[name.lower()])
        assert np.isclose(float(result),evaluated), (name,result,evaluated)
    assert sorted(scores,key=scores.get,reverse=True)==list('acb')
    assert all(np.isclose(np.linalg.norm(row),1) for row in data.values())
    scaled=3*data['b'];raw=float(data['q']@scaled)
    cosine=raw/(np.linalg.norm(data['q'])*np.linalg.norm(scaled))
    assert raw>scores['a'] and f'={raw:g}.' in source
    assert np.isclose(cosine,scores['b'])
    def coordinates(name):
        figure=(ROOT/'book/figures'/name).read_text()
        return {key:np.array([float(x),float(y)]) for key,x,y in
                re.findall(r'\\coordinate \((\w+)\) at \(([\d.]+),([\d.]+)\)',figure)}
    plotted=coordinates('article-match-vectors.tex')
    assert set(plotted)==set(data)
    for name,row in data.items():assert np.allclose(plotted[name],row),name
    length=coordinates('dot-product-length.tex')
    for name in ('q','b'):assert np.allclose(length[name],data[name])
    assert np.allclose(length['scaled'],scaled)
    assert np.allclose(length['unitq'],data['q']/np.linalg.norm(data['q']))
    assert np.allclose(length['unitb'],scaled/np.linalg.norm(scaled))
    projection=coordinates('dot-product-projection.tex')
    for name in ('q','a'):assert np.allclose(projection[name],data[name])
    foot=(data['a']@data['q'])/(data['q']@data['q'])*data['q']
    assert np.allclose(projection['p'],foot), 'Projection foot differs from printed vectors'
    assert np.isclose(np.linalg.norm(foot),scores['a'])
    assert np.isclose((data['a']-foot)@data['q'],0)
    exercises={item['key']:item for item in json.loads((ROOT/'book/exercises.json').read_text())}
    # Check the notation at its first definition, not merely its numerical value.
    # The old row-dot-row formula was valid but differed from every later q^T k.
    figure=(ROOT/'book/figures/dot-product-projection.tex').read_text()
    for body in (source,figure,exercises['vector-coordinate-operations']['question'],exercises['vector-coordinate-operations']['solution'],exercises['article-query-ranking']['solution']):
        assert not re.search(r'\\vect [a-z]\^\\top\\cdot',body), 'Use the same row-column dot-product notation from its first definition'
        assert not re.search(r'\\\|[^\n]*?\^\\top[^\n]*?\\\|',body), 'Vector lengths must use the common norm notation'
    assert r'\boxed{\vect u^\top\vect v=u_1v_1+u_2v_2.}' in source
    assert r'\vect v=\begin{bmatrix}v_1\\v_2\end{bmatrix}' in source
    assert r'\boxed{\|\vect u\|=\sqrt{u_1^2+u_2^2}.}' in source
    changed=data['q'][::-1]
    assert all(f'{{{changed@data[name]:g}}}' in exercises['article-query-ranking']['solution'] for name in 'abc')
    assert f'{{{(5*data["q"])@(5*data["a"]):g}}}' in exercises['cosine-rescaling']['solution']
    assert f'{{{scores["a"]:g}}}' in exercises['cosine-rescaling']['solution']
    print('Article matching QA: actual table/three figures agree; ranking A,C,B, scaled score 1.8, cosine 0.6 and projection 0.96 passed')


def check_matrix_training_bridges():
    """Follow the printed article data through matrices and the complete MLP update."""
    matrix_source=(ROOT/'book/chapters/07-matrix-multiplication.tex').read_text()
    candidates,transposed=numeric_matrices(matrix_source)[:2]
    feature_source=(ROOT/'book/chapters/06-vectors-and-dot-products.tex').read_text()
    features=article_feature_table(feature_source)
    assert np.allclose(candidates,[features[name] for name in 'abc'])
    assert np.array_equal(transposed,candidates.T)
    batch=matrix_source.split(r'\label{sec:matrix-article-batch}',1)[1].split(r'\subsection{',1)[0]
    queries,printed_scores=numeric_matrices(batch)
    assert np.allclose(queries[0],features['q'])
    assert np.allclose(printed_scores,queries@candidates.T)
    single=re.search(r'\\boxed\{\(([^()]+)\)\}',matrix_source)
    assert single and np.allclose([float(v) for v in single[1].split(',')],printed_scores[0])
    figure=(ROOT/'book/figures/row-column-intuition.tex').read_text()
    cells=[float(v) for v in re.findall(r'\\node at \([^()]+\)\{\\sffamily ([0-9.]+)\}',figure)]
    assert np.allclose(cells[:6],candidates.ravel())
    assert np.allclose(cells[6:],transposed.ravel())
    pairing=(ROOT/'book/figures/matrix-row-column-pairing.tex').read_text()
    cells=[float(v) for v in re.findall(r'\\node at \([^()]+\) \{\$([0-9.]+)\$\}',pairing)]
    assert np.allclose(cells[:4],queries.ravel())
    assert np.allclose(cells[4:10],transposed.T.ravel())  # Diagram lists whole columns.
    assert np.allclose(cells[10:],printed_scores.ravel())

    source=(ROOT/'book/chapters/08-mlp.tex').read_text()
    forward_part=source.split(r'\subsection{按行向量约定',1)[1].split(r'\subsection{',1)[0]
    w1,w2=numeric_matrices(forward_part)
    shared=(ROOT/'book/figures/batch-linear-map.tex').read_text()
    assert np.array_equal(numeric_matrices(shared)[0],w1)
    rows={name:np.array([float(value) for value in values.split(',')])
          for name,values in re.findall(r'\(([xy][123])\) at [^;]*?\{\$\(([-\d.,]+)\)\$\}',shared)}
    assert len(rows)==6
    for i in (1,2,3):assert np.allclose(rows[f'x{i}']@w1,rows[f'y{i}'])
    x=np.array([2.,-1.]);target=np.array([2.,2.])
    def objective():
        predicted=np.maximum(x@w1,0)@w2
        return np.sum((predicted-target)**2)/2
    h=np.maximum(x@w1,0);delta=h@w2-target
    gradient2=np.outer(h,delta)
    gradient1=np.outer(x,(delta@w2.T)*(x@w1>0))
    gradients=source.split(r'\label{sec:mlp-matrix-gradient}',1)[1].split(r'\subsection{',1)[0]
    printed=numeric_matrices(gradients)
    assert np.allclose(printed[1],gradient2) and np.allclose(printed[-1],gradient1)
    for weight,gradient in ((w1,gradient1),(w2,gradient2)):
        for index in np.ndindex(weight.shape):
            old=weight[index];eps=1e-6
            weight[index]=old+eps;hi=objective()
            weight[index]=old-eps;lo=objective()
            weight[index]=old
            assert abs((hi-lo)/(2*eps)-gradient[index])<1e-7
    update=source.split(r'\label{sec:mlp-update-check}',1)[1].split(r'\subsection{',1)[0]
    new1,new2=numeric_matrices(update)
    assert np.allclose(new1,w1-.1*gradient1) and np.allclose(new2,w2-.1*gradient2)
    predicted=np.maximum(x@new1,0)@new2
    assert np.allclose(predicted,[2.1,1.4]) and np.isclose(np.sum((predicted-target)**2)/2,.185)
    assert '(2.1,1.4)' in update and r'\boxed{0.185}' in update
    print('Matrix bridges QA: article table/transpose/two figures, all twelve MLP weight derivatives and updated prediction/loss passed')


def check_learning_rate_comparison():
    """Compare convergent steps on the original data, catching the faster-if-larger claim."""
    from beginner_training_demo import loss, gradient
    results=[]
    for eta in (.75,.9):
        w,b=1.,0.
        for _ in range(10):
            gw,gb=gradient(w,b);w,b=w-eta*gw,b-eta*gb
        results.append(loss(w,b))
    assert .5<results[0]<results[1]
    chapter=(ROOT/'book/chapters/02-gradient-descent.tex').read_text()
    exercise=next(row for row in json.loads((ROOT/'book/exercises.json').read_text()) if row['key']=='training-rate-transfer')
    for result in results:
        assert f'{result:.6f}' in chapter and f'{result:.6f}' in exercise['solution']
    print('Learning-rate QA: both stable, eta .75 beats .9 at step 10 on the actual three-point loss')


def check_mlp_nonlinearity():
    """Recompute every row of the same-weight linear/nonlinear contrast."""
    source=(ROOT/'book/chapters/08-mlp.tex').read_text()
    forward=source.split(r'\label{sec:mlp-forward}',1)[1].split(r'\subsection{',1)[0]
    w1,w2=numeric_matrices(forward)
    contrast=source.split(r'\label{sec:mlp-nonlinearity}',1)[1].split(r'\subsection{',1)[0]
    assert np.array_equal(numeric_matrices(contrast)[0],w1@w2)
    rows=re.findall(r'^\$\(([-\d,]+)\)\$ & \$\(([-\d,]+)\)\$ & \$\(([-\d,]+)\)\$',contrast,re.M)
    assert len(rows)==3
    results=[]
    for given,linear,nonlinear in rows:
        x=np.fromstring(given,sep=',');linear=np.fromstring(linear,sep=',');nonlinear=np.fromstring(nonlinear,sep=',')
        assert np.array_equal((x@w1)@w2,linear)
        assert np.array_equal(np.maximum(x@w1,0)@w2,nonlinear)
        results.append((x,linear,nonlinear))
    assert np.array_equal(results[0][0],-results[1][0])
    assert np.array_equal(results[0][1]+results[1][1],results[2][1])
    assert not np.array_equal(results[0][2]+results[1][2],results[2][2])
    print('MLP activation QA: all three printed contrasts use original weights and disprove a single linear map')


def check_core_cache_review():
    """R-13 supplies toy inputs AND a pinned real-config transfer without an elective prerequisite."""
    from config_table import load_rows
    row=next(r for r in json.loads((ROOT/'book/exercises.json').read_text()) if r['id']=='R-13')
    toy,real=row['question'].split(r'\textbf{再读真实配置：}',1)
    layers,q_heads,kv_heads,width,batch,positions,element_bytes,mha_heads=map(int,re.findall(r'\$(\d+)\$',toy))
    assert q_heads==mha_heads and q_heads%kv_heads==0
    gqa=kv_bytes(layers,kv_heads,width,positions,element_bytes,batch)
    mha=kv_bytes(layers,mha_heads,width,positions,element_bytes,batch)
    answers=re.findall(r'\\answerresult\{([\d{},]+)\}',row['solution'])
    for requests in (1,2,5):
        assert kv_bytes(layers,mha_heads,width,positions,element_bytes,requests)/kv_bytes(layers,kv_heads,width,positions,element_bytes,requests)==mha/gqa
    snapshot=next(obj for obj,_ in load_rows() if obj['config']['model_type']=='qwen2')
    fields=('num_hidden_layers','hidden_size','num_attention_heads','num_key_value_heads')
    expected={name:snapshot['config'][name] for name in fields}
    for body in (real,row['review_prompt']):
        published={name.replace(r'\_','_'):int(value) for name,value in
                   re.findall(r'\\texttt\{([a-z\\_]+)=(\d+)\}',body)
                   + re.findall(r'\\texttt\{([a-z\\_]+)\} & \$(\d+)\$',body)}
        assert published==expected, 'R-13 must contain the four actual pinned fields in both printed questions'
    runtime=real.split(r'\end{center}',1)[1]
    assert list(map(int,re.findall(r'\$(\d+)\$',runtime)))==[positions,element_bytes]
    assert expected['hidden_size']%expected['num_attention_heads']==0
    real_width=expected['hidden_size']//expected['num_attention_heads']
    real_gqa=kv_bytes(expected['num_hidden_layers'],expected['num_key_value_heads'],real_width,positions,element_bytes,batch)
    ratio=expected['num_attention_heads']//expected['num_key_value_heads']
    assert [int(v.replace('{,}','')) for v in answers]==[gqa,mha,mha//gqa,real_width,real_gqa,ratio]
    core=(ROOT/'book/chapters/29-modern-transformers.tex').read_text().split(r'\label{sec:modern-gqa}',1)[1].split(r'\label{route:modern-core-end}',1)[0]
    assert all(name.replace('_',r'\_') in core for name in fields), 'Field-reading prerequisites must stay on the required route'
    assert r'd_k=d_{\rm model}/H_Q' in core
    assert all(name in row['solution'] for name in (r'config\_table.py',r'cache\_budget\_demo.py'))
    print(f'Core cache review QA: toy {gqa}/{mha} bytes; supplied pinned config gives width {real_width}, {real_gqa} bytes and {ratio}x MHA')


def check_cnn_channels():
    source=(ROOT/'book/chapters/31-cnn.tex').read_text()
    kernel=numeric_matrices(source.split(r'\subsection{小区域扫描',1)[1])[1]
    channels=source.split(r'\label{sec:cnn-channel-sum}',1)[1].split(r'\subsection{',1)[0]
    windows=numeric_matrices(channels)
    responses=[float(np.sum(window*kernel)) for window in windows]
    assert responses==[1.,1.,-1.] and sum(responses)==1
    assert kernel.size*len(windows)==12 and 2*kernel.size*len(windows)==24
    assert r'\boxed{1}' in channels
    print('CNN channel QA: all three printed RGB windows, shared initial slices, response 1 and 12/24 weights passed')


def check_motivation_examples():
    """Recompute the added bridges using their actual data and matrix shapes."""
    general=(ROOT/'book/chapters/05-generalization.tex').read_text()
    x=np.array([-1.,0.,1.]);y=np.array([-1.5,2.,2.5])
    linear=np.column_stack([x,np.ones(3)])
    quadratic=np.column_stack([x*x,x,np.ones(3)])
    line=np.linalg.lstsq(linear,y,rcond=None)[0]
    curve=np.linalg.solve(quadratic,y)
    scores=[np.mean((linear@line-y)**2),
            np.mean((quadratic@curve-y)**2)+.25*curve[0]**2]
    assert np.allclose(scores,[.5,.5625]) and scores[0]<scores[1]
    assert all(f'{score:g}' in general for score in scores)
    # The original generic drawing had six unrelated points; the prose had three.
    # Compare actual plotted coordinates and functions with the fitted models.
    figure=(ROOT/'book/figures/generalization-three-fits.tex').read_text()
    point_sets=re.findall(r'\\foreach \\px/\\py in \{([^}]+)\}',figure)
    plotted=[np.array([[float(Fraction(v)) for v in pair.split('/')]
                       for pair in group.split(',')]) for group in point_sets]
    validation_x=np.array([-.5,.5]);validation_y=np.array([1/8,17/8])
    assert len(plotted)==2
    assert np.array_equal(plotted[0],np.column_stack([x,y]))
    assert np.array_equal(plotted[1],np.column_stack([validation_x,validation_y]))
    assert all(x.min()<value<x.max() for value in validation_x)
    predictions=[np.column_stack([validation_x,np.ones(2)])@line,
                 np.column_stack([validation_x**2,validation_x,np.ones(2)])@curve]
    mse=[np.mean((pred-validation_y)**2) for pred in predictions]
    assert np.allclose(mse,[1/64,1/4]) and '$1/64$' in general and '$1/4$' in general
    expressions=re.findall(r'\(\\x,\{([^}]+)\}\)',figure)
    assert len(expressions)==2
    for expression,expected in zip(expressions,predictions):
        expression=expression.replace(r'\x','x')
        assert re.fullmatch(r'[x0-9.*+ /()-]+',expression)
        assert np.allclose(eval(expression,{'__builtins__':{}},{'x':validation_x}),expected)
    post=(ROOT/'book/chapters/24-post-training-and-inference.tex').read_text()
    new=np.array([.7,.3]);reference=np.array([.5,.5])
    kl=np.sum(new*np.log(new/reference))
    assert f'{kl:.4f}' in post
    modern=(ROOT/'book/chapters/29-modern-transformers.tex').read_text()
    vector=np.array([3.,4.])
    rms=vector/np.sqrt(np.mean(vector**2))
    assert np.allclose(rms,10*vector/np.sqrt(np.mean((10*vector)**2)))
    assert all(f'{value:.3f}' in modern for value in rms)
    assert np.allclose((vector-vector.mean())/vector.std(),[-1,1])
    assert np.allclose(np.array([2,3])*[.5,2],[1,6]) and '(1,6)' in modern
    deployment=(ROOT/'book/chapters/28-training-and-deployment.tex').read_text()
    row=np.array([1,2]);weight=np.eye(2)
    up=np.array([[1],[0]]);down=np.array([[0,1]])
    assert up.shape==(2,1) and down.shape==(1,2)
    assert np.array_equal(row@up@down,[0,1])
    assert np.array_equal(row@(weight+up@down),[1,3]) and '(1,3)' in deployment
    assert 1000*8+8*1000==16000 and 16000/1000**2==.016
    print('Motivation examples QA: regularized candidate ranking, KL, RMS scaling, gates and additive LoRA path passed')


def numeric_matrices(source):
    return [np.array([[float(Fraction(cell.strip())) for cell in row.split('&')]
                      for row in body.split(r'\\')])
            for body in re.findall(r'\\begin\{bmatrix\}(.*?)\\end\{bmatrix\}',source,re.S)]


def attention_maximum_errors(source):
    """Compare the printed winner sets with Softmax of the actual printed scores.

    The old checks did not inspect which positions shared a row maximum; a
    correct score matrix could therefore accompany a misleading prose claim.
    """
    # Select the zero-parameter example, not the later Q/K projection matrices
    # that now share the same chapter source file.
    source=source.split(r'\subsection{分数从哪里来？',1)[1].split(r'\subsection{',1)[0]
    x,scores=numeric_matrices(source)
    assert np.array_equal(scores,x@x.T), 'Zero-projection score matrix differs from XX^T'
    exponentials=np.exp(scores-scores.max(axis=1,keepdims=True))
    weights=exponentials/exponentials.sum(axis=1,keepdims=True)
    claims=re.findall(r'第([一二三])行对位置 \$([\d,]+)\$ 给出(并列|唯一)最大权重',source)
    if len(claims)!=len(weights):return ['Missing explicit maximum positions for each attention row']
    errors=[]
    for name,positions,kind in claims:
        index='一二三'.index(name)
        expected=(np.flatnonzero(np.isclose(weights[index],weights[index].max()))+1).tolist()
        actual=[int(value) for value in positions.split(',')]
        if actual!=expected or (kind=='唯一')!=(len(expected)==1):
            errors.append(f'Attention row {index+1}: printed {actual}/{kind}, computed {expected}')
    return errors


def check_attention_maxima():
    source=(ROOT/'book/chapters/14-attention-qkv.tex').read_text()
    assert not attention_maximum_errors(source)
    # Reproduce the misleading unique-winner reading of the former sentence.
    bad=source.replace('第一行对位置 $1,3$ 给出并列最大权重',
                       '第一行对位置 $3$ 给出唯一最大权重')
    assert attention_maximum_errors(bad), 'Maximum-position gate accepted the original confusion'
    print('Attention maximum QA: first/second rows tie at [1,3]/[2,3]; only the third has unique winner [3]')


def check_distance_reading():
    """Run the printed recurrence and a full Softmax for each printed distance."""
    rnn=(ROOT/'book/chapters/13-context-and-rnn.tex').read_text()
    coefficient=float(re.search(r'h_t=x_t\+([\d.]+)h_',rnn)[1])
    source=(ROOT/'book/chapters/14-attention-qkv.tex').read_text()
    example=source.split(r'\label{experiment:distance-reading}',1)[1].split(r'\subsection{',1)[0]
    target_score=np.log(float(re.search(r's_1=\\ln(\d+)',example)[1]))
    setting='固定上述匹配分数，不训练 $Q、K$，只改变距离'
    assert setting in example
    assert example.index(setting) < example.index(r'\begin{tabularx}')
    assert '直接读取（手设分数）' in example
    rows=re.findall(r'^\$(\d+)\$ & \$([\d.]+)\$ & \$([\d.]+)\$',example,re.M)
    assert [int(row[0]) for row in rows]==[1,2,4,8]
    for distance,printed_rnn,printed_attention in rows:
        distance=int(distance)
        state=1.
        for _ in range(distance):state=coefficient*state
        scores=np.zeros(distance+1);scores[0]=target_score
        weights=np.exp(scores-scores.max());weights/=weights.sum()
        values=np.zeros(distance+1);values[0]=1.
        readout=float(weights@values)
        assert f'{state:.4f}'==printed_rnn,(distance,state,printed_rnn)
        assert f'{readout:.4f}'==printed_attention,(distance,readout,printed_attention)
        assert np.isclose(readout,9/(9+distance))
    # Check the stated counterexample to universal decay: coefficient 1 preserves the signal.
    state=1.
    for _ in range(8):state=1.*state
    assert state==1. and np.isclose(coefficient**8,1/256)
    # A non-decaying sum still loses order: the next question can distinguish
    # histories that the printed scalar state has already merged.
    histories=((1.,0.),(0.,1.))
    states=[]
    for history in histories:
        state=0.
        for value in history:state=value+state
        states.append(state)
    assert states[0]==states[1] and histories[0][0]!=histories[1][0]
    print('Distance reading QA: four recurrence/Softmax rows and coefficient-1 counterexample passed')


def check_feedback_examples():
    """Recompute the new statistical, loss-baseline, and activation examples."""
    security=(ROOT/'book/chapters/27-protocols-and-multi-agent.tex').read_text()
    n=int(re.search(r'假设用 \$(\d+)\$ 份夹带',security)[1])
    exact=1-.05**(1/n)
    assert np.isclose((1-exact)**n,.05)
    assert f'{100*exact:.1f}'+r'\%' in security
    assert f'{300/n:g}'+r'\%' in security
    assert f'0.05^{{1/{n}}}' in security
    training=(ROOT/'book/chapters/20-language-model-training.tex').read_text()
    state=forward(parameters())
    gradient=backward(parameters(),state)
    updated=forward({k:v-LR*gradient[k] for k,v in parameters().items()})
    assert state['loss'] > updated['loss'] > np.log(5)
    assert f"{updated['loss']-np.log(5):.5f}" in training
    deployment=(ROOT/'book/chapters/28-training-and-deployment.tex').read_text()
    hidden=2*2048*1024*2
    attention=2*16*2048**2*2
    assert f'{hidden:,}' in deployment.replace('{,}',',')
    assert f'{24*hidden//2**20}' in deployment
    assert f'{(24//4)*hidden//2**20}' in deployment
    assert f'{attention//2**20}' in deployment
    assert 2*16*(2*2048)**2*2 == 4*attention
    # PPO clipping caps this sample's positive-advantage surrogate incentive.
    post=(ROOT/'book/chapters/24-post-training-and-inference.tex').read_text()
    ratio=.3/.2
    clipped=min(ratio,np.clip(ratio,.8,1.2))
    assert np.isclose(clipped,1.2) and '$1.5$ 和 $1.2$' in post
    from numpy_exercise_demo import run_checks
    run_checks()
    print('Feedback examples: zero-event probability bound, uniform baseline, activation bytes and PPO clipping passed')


def check_immediate_retrieval_and_serving():
    """Audit the printed two-record read and the new service calculations."""
    source=(ROOT/'book/chapters/14-attention-qkv.tex').read_text()
    section=source.split(r'\label{experiment:record-query-handcalc}',1)[1].split(r'\subsection{',1)[0]
    def matrix(body):
        def scalar(value):
            if value==r'\ln3':return np.log(3)
            if '/' in value:
                n,d=value.split('/');return float(n)/float(d)
            return float(value)
        return np.array([[scalar(v) for v in row.split('&')]
                         for row in body.split(r'\\')])
    score,attention,va,ya,vb,yb=[matrix(s) for s in re.findall(
        r'\\begin\{bmatrix\}(.*?)\\end\{bmatrix\}',section,re.S)]
    weights=np.exp(score-score.max(axis=1,keepdims=True))
    weights/=weights.sum(axis=1,keepdims=True)
    assert np.allclose(weights,attention)
    assert np.allclose(weights@va,ya) and np.allclose(weights@vb,yb)
    assert np.allclose(np.full((2,2),.5)@va,0)
    assert np.allclose(np.full((2,2),.5)@vb,0)
    deployment=(ROOT/'book/chapters/28-training-and-deployment.tex').read_text()
    alpha=float(re.search(r'接受率均为 \$\\alpha=([\d.]+)',deployment)[1])
    k=int(re.search(r'草稿长度 \$k=(\d+)',deployment)[1])
    # Enumerate the capped geometric distribution, independently of the tail sum.
    probabilities=[alpha**j*(1-alpha) for j in range(k)]+[alpha**k]
    expectation=np.dot(np.arange(1,k+2),probabilities)
    assert np.isclose(sum(probabilities),1) and f'{expectation:.4f}' in deployment
    assert np.isclose(expectation,sum(alpha**j for j in range(k+1)))
    assert f'{expectation/(1+k*.05):.2f}' in deployment
    # Compare every printed speedup with the capped geometric distribution.
    speed_table=deployment.split('接受率 $\\alpha$ &',1)[1].split(r'\end{tabular}',1)[0]
    rows=re.findall(r'^(0\.\d+) & ([\d.]+) & ([\d.]+) & ([\d.]+) & ([\d.]+)\\\\',speed_table,re.M)
    assert len(rows)==4
    for row in rows:
        acceptance=float(row[0])
        for length,published in zip((1,2,4,8),row[1:]):
            mass=[acceptance**j*(1-acceptance) for j in range(length)]+[acceptance**length]
            outputs=np.dot(np.arange(1,length+2),mass)
            assert published==f'{outputs/(1+.05*length):.2f}'
    for cost in (.05,.2,.5):
        lo,hi=0.,1.
        for _ in range(60):
            mid=(lo+hi)/2
            if sum(mid**j for j in range(5))<1+4*cost:lo=mid
            else:hi=mid
        assert f'{(lo+hi)/2:.3f}' in deployment
    speed=lambda length: sum(alpha**j for j in range(length+1))/(1+.05*length)
    assert max(range(1,100),key=speed)==8 and speed(12)<speed(8)
    assert f'{speed(12):.2f}' in deployment
    assert sum(.1**j for j in range(5))/1.2<1
    # Two service slots, one exclusive Prefill round, lengths A=1, B=4, C=2.
    expected_static=[('A','B'),('B',),('B',),('B',),('P',),('C',),('C',)]
    expected_dynamic=[('A','B'),('P',),('B','C'),('B','C'),('B',)]
    for schedule, first_c, last_b, end in ((expected_static,6,4,7),(expected_dynamic,3,5,5)):
        assert {name:sum(row.count(name) for row in schedule) for name in 'ABC'}==dict(A=1,B=4,C=2)
        assert next(i for i,row in enumerate(schedule,1) if 'C' in row)==first_c
        assert max(i for i,row in enumerate(schedule,1) if 'B' in row)==last_b
        assert len(schedule)==end
    table=deployment.split(r'\label{concept:continuous-batching}',1)[1].split(r'\end{tabularx}',1)[0]
    rows=re.findall(r'^(\d+) & (.*?) & (.*?)\\\\',table,re.M)
    assert [int(r[0]) for r in rows]==list(range(1,8))
    for col,schedule in ((1,expected_static),(2,expected_dynamic)):
        for i,row in enumerate(rows):
            actual=tuple(name for name in 'ABC' if name+' 第' in row[col])
            if 'Prefill' in row[col]:actual=('P',)
            assert actual==(schedule[i] if i<len(schedule) else ()),(i,col,actual)
    print('Immediate examples QA: two-record selection, all seven scheduling rows, '
          'all 16 speculative speedups, three break-even rates and best draft length passed')


def check_scaling_budget():
    """Recompute the assumed FLOP example and the separately reported Chinchilla ratio."""
    source=(ROOT/'book/chapters/30-evaluating-new-models.tex').read_text()
    example=source.split(r'\label{sec:scaling-compute-budget}',1)[1].split(r'\subsection{',1)[0]
    def scientific(pattern):
        match=re.search(pattern,example)
        assert match,pattern
        return float(match[1])*10**int(match[2])
    parameters=scientific(r'N=([\d.]+)\\times10\^(\d+)')
    budget=scientific(r'C=([\d.]+)\\times10\^\{(\d+)\}')
    tokens=scientific(r'&=([\d.]+)\\times10\^(\d+)')
    assert np.isclose(tokens,budget/(6*parameters))
    assert np.isclose(tokens/parameters,9.6)
    assert np.isclose(tokens/1e8,12)
    assert np.isclose(budget/(6*2*parameters)/1e8,6)
    assert np.isclose(6*(2*parameters)*(2*tokens)/budget,4)
    # N comes from GPT-2 small, so the budget must be stated as an assumption.
    assert '假设训练预算为' in example
    assert '验证损失' in example and '近似按幂律下降' in example and '更小的损失改善' in example
    assert '通用配方' in example and '不是由上面的假设预算推出的' in example
    assert r'\hyperref[source:scaling-laws]' in example and r'\hyperref[source:chinchilla]' in example
    numerator,denominator=re.search(
        r'\\frac\{D\}\{N\}=\\frac\{([\d.]+)\\times10\^\{12\}\}\{([\d.]+)\\times10\^\{10\}\}',example).groups()
    assert np.isclose(float(numerator)*1e12/(float(denominator)*1e10),20)
    for exponent in (.73,.27,.50):
        assert f'{100**exponent:.1f}'.removesuffix('.0') in example
    assert np.isclose(100**.73*100**.27,100)
    alternate_parameters=np.sqrt(budget/(6*20))
    alternate_tokens=20*alternate_parameters
    assert np.isclose(6*alternate_parameters*alternate_tokens,budget)
    assert f'{alternate_parameters/1e7:.1f}'+r'\times10^7' in example
    assert f'{alternate_tokens/1e9:.1f}'+r'\times10^9' in example
    assert 'source:scaling-reconciliation' in example and 'source:scaling-discrepancies' in example
    print('Scaling QA: same-budget allocations, 100x-compute exponents and separately attributed reconciliation studies passed')


def check_model_comparison():
    """Recompute comparison-table dimensions and count shared GPT-2 weights once."""
    source=(ROOT/'book/chapters/22-real-models.tex').read_text()
    table=source.split(r'\label{sec:toy-real-model-comparison}',1)[1].split(r'\end{tabularx}',1)[0]
    rows={name.strip():(left,right) for name,left,right in
          re.findall(r'^([^&\n]+) & (.*?) & (.*?)\\\\',table,re.M)}
    cfg=json.loads((ROOT/'scripts/model_configs/gpt2.json').read_text())['config']
    w=parameters();width=cfg['n_embd'];layers=cfg['n_layer']
    # Each block: 12*d^2 projection weights, 9*d biases, 4*d Norm coefficients.
    # Token/position embeddings and final Norm are outside the blocks; Wout is tied.
    gpt_count=(cfg['vocab_size']+cfg['n_positions'])*width+layers*(12*width**2+13*width)+2*width
    expected={
        '可训练参数':(sum(value.size for value in w.values()),gpt_count),
        '词表大小':(w['E'].shape[0],cfg['vocab_size']),
        '隐藏宽度':(w['E'].shape[1],width),
        'Block 层数':(1,layers),
        '注意力头数':(1,cfg['n_head']),
        'FFN 中间宽度':(w['Wup'].shape[1],4*width),
        '可处理的位置数':(w['P'].shape[0],cfg['n_positions']),
    }
    for name,pair in expected.items():
        printed=tuple(int(re.search(r'\d+',cell.replace('{,}',''))[0]) for cell in rows[name])
        assert printed==pair,(name,printed,pair)
    ratio=gpt_count/expected['可训练参数'][0]
    assert round(ratio/10000)==126 and '$126$ 万倍' in source
    print(f'Model comparison QA: seven numeric rows match canonical toy/pinned GPT-2; {gpt_count:,} parameters, ratio {ratio:.3f}')


def check_published_forward():
    """Check printed parameters and real intermediate matrices, not label presence."""
    w=parameters();state=forward(w)
    position=(ROOT/'book/chapters/16-position-and-multihead.tex').read_text()
    projections=numeric_matrices(position)[:5]
    for printed,expected in zip(projections,[w['E'][[1,3]],w['E'][[3,1]],w['Wq'],w['Wk'],w['Wv']]):
        assert np.array_equal(printed,expected)
    source=(ROOT/'book/chapters/19-transformer-forward-pass.tex').read_text()
    expected=[w['Wq'],w['Wk'],w['Wv'],state['k'][:2],state['v'][:2],w['Wo'],w['Wup'],w['Wdown'],w['Wout'],
              state['x'],state['a'],state['h'],state['probs']]
    printed=numeric_matrices(source)
    assert len(printed)==len(expected)
    for actual,wanted in zip(printed,expected):
        assert actual.shape==wanted.shape and np.allclose(actual,wanted,atol=5.1e-5,rtol=0),(actual,wanted)
    # A quick-reference definition omitting nonidentity Wo silently changes the model.
    card=(ROOT/'book/chapters/appendix-a-core-formulas.tex').read_text()
    assert r'R_{\rm raw}=AV' in card and r'X_{\rm att}=X+R_{\rm raw}W_O' in card
    assert np.allclose(state['r'],state['x']+state['a']@state['v']@printed[5])
    assert not np.allclose(state['r'],state['x']+state['a']@state['v'])
    # Verify each newly printed second-position result at its own stage.
    for key,section in [('q','第二步'),('raw','第三步'),('r','第三步'),('b','第四步'),
                        ('pre','第四步'),('h','第四步'),('logits','第五步')]:
        stage=source.split(r'\subsection{'+section,1)[1].split(r'\subsection{',1)[0]
        assert all(value==0 or f'{value:.4f}' in stage for value in state[key][1]),(key,state[key][1])
    print('Published forward QA: projection/FFN/output weights, thirteen matrices, second-position trace and Wo residual match canonical computation')


def check_new_supplements():
    pair_probability=np.exp(2)/(np.exp(2)+1)
    pair_loss=-np.log(pair_probability)
    swapped_loss=-np.log(1-pair_probability)
    vision=(ROOT/'book/chapters/32-vit.tex').read_text()
    for number in (pair_probability,pair_loss,swapped_loss):
        assert f'{number:.3f}' in vision, number
    assert abs(swapped_loss-pair_loss-2)<1e-12
    calibration=(ROOT/'book/chapters/25-rag.tex').read_text()
    assert '6/10=0.6' in calibration and abs(.8-6/10-.2)<1e-12
    print('Supplement QA: paired/incorrect CLIP toy losses and confidence-bin calibration arithmetic match prose')


def check_dropout():
    source=(ROOT/'book/chapters/05-generalization.tex').read_text()
    figure=(ROOT/'book/figures/dropout-training-evaluation.tex').read_text()
    values=(2,1,3,4);keep=Fraction(1,2)
    def tex_tuple(row):return '('+','.join(str(int(value)) for value in row)+')'
    assert tex_tuple(values) in source and tex_tuple(values) in figure
    for mask in ((1,0,1,0),(0,1,0,1)):
        masked=tuple(x*m for x,m in zip(values,mask))
        scaled=tuple(x/keep for x in masked)
        assert tex_tuple(masked) in figure and tex_tuple(scaled) in figure
        if mask==(1,0,1,0):
            assert tex_tuple(masked) in source and tex_tuple(scaled) in source
    # All sixteen independent masks are equiprobable, including zero/four kept entries.
    masks=list(product((0,1),repeat=len(values)))
    assert {sum(mask) for mask in masks}==set(range(5))
    means=tuple(sum(Fraction(x)*mask[j]/keep for mask in masks)/len(masks)
                for j,x in enumerate(values))
    assert means==values
    assert '0.5\\times2+0.5\\times0=1' in source
    assert '0.5\\times4+0.5\\times0=2' in source
    print('Dropout QA: both printed masks/scaled outputs, unscaled mean and exact mean over all sixteen masks passed')


def check_simplified_gradient(item):
    a=np.array([.330,.670]);x=np.array([0.,1.]);wv=np.eye(2);wd=.5*np.eye(2)
    gh=np.array([.09716,.72516])
    def objective():
        r=x+a@wv;h=r+np.maximum(r,0)@wd
        return float(h@gh)
    gr=gh@(np.eye(2)+wd.T)
    expected={'Wdown':np.outer(x+a@wv,gh),'Wv':np.outer(a,gr)}
    for name,array in [('Wdown',wd),('Wv',wv)]:
        gradient=expected[name]
        for index in np.ndindex(array.shape):
            old=array[index];eps=1e-6
            array[index]=old+eps;hi=objective()
            array[index]=old-eps;lo=objective()
            array[index]=old
            assert abs((hi-lo)/(2*eps)-gradient[index])<1e-8,(name,index)
        for number in gradient.flat:
            assert f'{number:.5f}' in item['solution'],(name,number)
    print('Simplified Block exercise: explicit model, all 8 parameter derivatives match published matrices')


def check_printed_mini(c, gradients):
    text=(ROOT/'book/chapters/appendix-b-transformer-intermediates.tex').read_text()
    text=text.split(r'\label{app:rational-mini}',1)[1].split(r'\subsection{',1)[0]
    printed=[]
    for body in re.findall(r'\\begin\{bmatrix\}(.*?)\\end\{bmatrix\}',text,re.S):
        printed.append(np.array([[float(Fraction(cell.strip())) for cell in row.split('&')]
                                 for row in body.split(r'\\')]))
    expected=[c['w']['Wq'],c['w']['Wk'],c['w']['Wout'],
              gradients['Wout'],gradients['Wdown'],gradients['Wo']]
    assert len(printed)==len(expected), 'Mini example printed matrix inventory changed'
    for published,computed in zip(printed,expected):
        assert published.shape==computed.shape and np.allclose(published,computed), (published,computed)
    print('Rational mini Block: all six printed parameter/gradient matrices match the computation')


def main():
    check_rebalanced_exercises()
    check_exercise_warmups()
    check_open_exercises()
    check_article_matching()
    check_matrix_training_bridges()
    check_mlp_nonlinearity()
    check_core_cache_review()
    check_learning_rate_comparison()
    check_cnn_channels()
    check_memory()
    check_motivation_examples()
    check_attention_maxima()
    check_distance_reading()
    check_feedback_examples()
    check_immediate_retrieval_and_serving()
    check_scaling_budget()
    check_position_and_scaling_examples()
    check_model_comparison()
    check_published_forward()
    check_agent_loop()
    data=json.loads((ROOT/'book/exercises.json').read_text())
    exercises={r['key']:r for r in data}
    byte_answer=kv_bytes(2,2,8,10,2)
    assert re.search(r'\\answerresult\{'+str(byte_answer)+r'\}',exercises['kv-cache-bytes']['solution'])
    cache=check_cache()
    modern=(ROOT/'book/chapters/29-modern-transformers.tex').read_text().replace('{,}', '')
    assert all(str(value) in modern for value in cache), 'Printed real KV budget differs from pinned configuration'
    c,gradients=check_mini();check_printed_mini(c,gradients)
    check_new_supplements();check_dropout();check_beginner();check_function_call();check_data();check_simplified_gradient(exercises['simplified-block-gradient'])
    local,context=check_context()
    training=(ROOT/'book/chapters/20-language-model-training.tex').read_text()
    assert f'{local:.6f}' in training and f'{context:.6f}' in training
    uniform, learned, restored = check_selection()
    selection = training.split(r'\label{experiment:attention-selection}', 1)[1]
    figure = (ROOT/'book/figures/learned-attention-selection.tex').read_text()
    for state in (uniform, learned, restored):
        assert f'{state["loss"]:.6f}' in selection
        assert f'{state["correct_probs"][0]:.6f}' in selection
    for value in learned['weights'][0]:
        assert f'{value:.6f}' in selection, 'Printed selection weight differs from trained Q/K'
        assert f'{value:.6f}' in figure or f'{value:.6f}'.lstrip('0') in figure
    _,_,icl_p,_,_,policy_p=check_icl_policy()
    icl=(ROOT/'book/chapters/23-pretraining-and-icl.tex').read_text()
    post=(ROOT/'book/chapters/24-post-training-and-inference.tex').read_text()
    assert f'{icl_p[0]:.6f}' in icl and f'{policy_p[0]:.6f}' in post
    check_tokenizer()
    trained=parameters();a0=forward(trained)['a']
    for _ in range(20):
        st=forward(trained);gr=backward(trained,st)
        for name in trained:trained[name]-=LR*gr[name]
    a20=forward(trained)['a']
    attention_table=training.split('训练前后，Attention 究竟怎样变化？',1)[1].split(r'\subsection{',1)[0]
    for array in (a0,a20):
        for value in array[1:,:][array[1:,:]>0]:assert f'{value:.6f}' in attention_table
    # Attribution of A[3,2]: frozen/only-Q/K and frozen-E/P ablations printed in prose.
    from teaching_trace import NAMES,train,greedy_generate
    for trainable in (tuple(n for n in NAMES if n not in ('Wq','Wk')),('Wq','Wk'),
                      tuple(n for n in NAMES if n not in ('E','P'))):
        value=forward(train(trainable=trainable))['a'][2,1]
        assert f'{value:.6f}' in attention_table,('A32 ablation',trainable,value)
    # Greedy generation with the 20-step weights, KV-cache row and context window.
    generation=(ROOT/'book/chapters/21-autoregressive-generation.tex').read_text()
    ids,trace=greedy_generate(train())
    assert ids==[2,4,5,3] and len(ids)>trained['P'].shape[0]
    for item in trace:
        assert f"{item['prob']:.4f}" in generation,('generation prob',item['prob'])
        assert np.allclose(item['k'][0],trace[0]['k'][0])
    assert all(f'{v:.4f}' in generation for v in trace[-1]['attention'])
    assert all(f'{v:.4f}' in generation for v in trace[0]['k'][0])
    assert np.allclose(trace[-1]['attention'],a20[2])
    w=parameters();state=forward(w);g=backward(w,state)
    updated=forward({k:v-LR*g[k] for k,v in w.items()})
    assert f"{state['loss']:.6f}" in training
    assert f"{updated['loss']:.6f}" in training
    assert abs(g['Wout'][0,3]+.8595)<.00005
    assert abs(state['probs'][0,3]-.2617)<.00005
    run_reproduction_scripts()
    print('Published numeric claims passed: byte units, rational reverse pass, context ablation, 3D baseline unchanged')


if __name__=='__main__':main()
