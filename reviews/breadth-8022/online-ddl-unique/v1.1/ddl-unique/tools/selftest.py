"""Synthetic records in a temporary directory only. Never writes a real run."""
import json
import tempfile
import contextlib
import io
import shutil
import desk

def reject(fn):
    try:fn()
    except (ValueError, FileExistsError):return
    raise AssertionError('Expected rejection')

def sample(key,branch='published'):
    """Shape tests only. Identical placeholder values are not database evidence."""
    r=desk.correctness.example(desk.validation[key],branch)
    names=list(r['expected_indexes'])
    if not names:names=['PRIMARY']
    idx={k:'fixture '+k for k in names}
    cols=r['columns'] or ['id']
    arr=[list(range(n,n+len(cols))) for n in (1,11)]
    r.update(round=branch,ledger='fixture steps',structure='fixture schema',
             transaction='fixture tx',cleanup_checks='fixture clean',columns=cols,
             expected=arr,base=arr,reread=arr,expected_indexes=idx,actual_indexes=idx)
    for read in r['reads']:
        read.update(predicate='fixture values',base_key='PRIMARY' if 'PRIMARY' in names else 'ALL',
                    key=read['target'],plan='fixture plan',expected=arr,actual=arr,base=arr,default=arr,reread=arr)
    for other in r['related'].values():other.update(proof='fixture auxiliary',expected=arr,actual=arr,reread=arr)
    for w in r['writes']:
        result=[0,1,None] if w['kind']=='legal' else [1062,None,w['expected'][2].split('|')[0]]
        w.update(sql='fixture write',expected=result,actual=result,read_sql='fixture read',after_expected=arr,after_actual=arr)
    return r

def observations(key):
    if key.startswith('HP-'):
        checks=[sample(key,'retained'),sample(key),sample(key),sample(key)]
        for i in (1,2):
            x=checks[i]
            x['round']='stage'+str(i)
            x['actual_indexes'].pop('ix')
            x['reads']=[r for r in x['reads'] if r['target']!='ix']
        return checks
    return [sample(key,'retained' if key in ('D15','A21','C03','C21','HC04-full-abort') else 'published')]

def test_comparison():
    from copy import deepcopy
    def check(key,record):
        desk.correctness.compare(key,record,desk.validation[key])
    obj=json.loads((desk.ROOT/'session/example/A02.json').read_text())
    check('A02',obj)
    reject(lambda:check('A02',{'check':'OK'}))
    reject(lambda:check('A02',{'validation':[desk.correctness.example(desk.validation['A02'])]}))
    for change in (
        lambda x:x.update(ledger='OK'),
        lambda x:x.update(branch='retained'),
        lambda x:x['columns'].reverse(),
        lambda x:x['base'][1].__setitem__(2,100),
        lambda x:x['base'][0].__setitem__(3,'11'),
        lambda x:x['base'].__setitem__(1,x['base'][0]),
        lambda x:x['reread'][0].__setitem__(4,'alph'),
        lambda x:x['actual_indexes'].update(ub='NONUNIQUE BTREE (b ASC) VISIBLE'),
        lambda x:x['actual_indexes'].pop('ub'),
        lambda x:x['reads'].pop(1),
        lambda x:x['reads'][0].update(base_key='ua'),
        lambda x:x['reads'][2].update(key='ib'),
        lambda x:x['reads'][2].update(actual=[[100,2],[200,1]]),
        lambda x:x['reads'][1].update(default=[[100,1],[100,1]]),
        lambda x:x['reads'][0].update(expected=[],base=[],actual=[],default=[]),
        lambda x:x['reads'][3].update(actual=[[300,3]]),
        lambda x:x['reads'][1].update(reread=[[100,3]]),
        lambda x:x['writes'][2].update(after_actual=[]),
        lambda x:x['writes'][3]['after_actual'][1].__setitem__(2,100),
        lambda x:x['writes'][0].update(actual=[0,1,None]),
        lambda x:x['writes'][0].update(actual=[1062,None,'ua']),
        lambda x:x.update(writes=x['writes'][1:3]),
        lambda x:x.update(writes=x['writes'][:2]),
    ):
        bad=deepcopy(obj)
        change(bad['validation'][0])
        reject(lambda:check('A02',bad))
    nulls=deepcopy(obj)
    for field in ('expected','base','reread'):nulls['validation'][0][field][0][3]=None
    nulls['validation'][0]['base'][0][3]=''
    reject(lambda:check('A02',nulls))
    for key in ('D15','A21','C03','C21','HC04-full-abort','B09','HP-inplace','S-R22-BASE'):
        check(key,dict(validation=observations(key)))
    other=sample('B09')
    other['related']['trace_t']['actual']=[]
    reject(lambda:check('B09',dict(validation=[other])))
    reject(lambda:check('HP-inplace',dict(validation=[sample('HP-inplace')])))
    for key in desk.lookup:
        if not key.startswith('HP-'):
            check(key,dict(validation=[sample(key,'retained')]))


def test():
    with tempfile.TemporaryDirectory() as tmp:
        original=desk.ROOT
        try:
            for name in ['pack','source','session']:
                shutil.copytree(original/name,desk.Path(tmp)/name)
            desk.ROOT=desk.Path(tmp)
            run='test'
            gate=lambda:desk.summary(run,True)
            desk.init(run)
            reject(lambda:desk.init(run))
            reject(lambda:desk.root('../path'))
            base=desk.root(run)
            reject(gate)
            (base/'contract.md').write_text('Synthetic self-test only')
            for lane in 'ABCD':
                (base/lane/'handoff.md').write_text('test')
            for key,item in desk.lookup.items():
                folder=base/item['组']
                evidence=key+'.md'
                (folder/evidence).write_text('test')
                (folder/(key+'.json')).write_text(json.dumps(dict(status='PASS',build='test',route=item['DDL'],phase=item['阶段'],hit=True,
                    baseline='test',ledger='test',path_evidence='test',window='test',replay='test',ddl='test',dml='test',check='test',reason='test',cleanup='OK',evidence=evidence,validation=observations(key))))
            reject(gate)
            (base/'STOP').unlink()
            gate()
            proof=base/'C/HC04-tail-abort.json'
            full=json.loads(proof.read_text())
            for field in ('baseline','ledger','path_evidence','window','replay'):
                proof.write_text(json.dumps({**full,field:''}))
                reject(gate)
            proof.write_text(json.dumps(full))
            target=base/'A/A01.json'
            prev=json.loads(target.read_text())
            for k,v in [('status','FAIL'),('status','MISS'),('status','BLOCKED'),('status','REVIEW'),('status','NA'),
                        ('phase','wrong'),('hit',False),('cleanup','PENDING'),('evidence','../contract.md'),('reason',''),('validation',[])]:
                target.write_text(json.dumps({**prev,k:v}))
                reject(gate)
            target.write_text(json.dumps(prev))
            shutil.move(str(target),str(base/'C/A01.json'))
            reject(gate)
            (base/'C/A01.json').unlink()
            reject(gate)
            target.write_text(json.dumps(prev))
            gate()
            (base/'A/queue.tsv').write_text('bad queue')
            reject(gate)
            desk.init('delta','extra')
            side=desk.root('delta')
            assert sum(len((side/g/'queue.tsv').read_text().splitlines())-1 for g in 'ABCD')==384
            desk.summary('delta')
            (side/'A/A01.json').write_text(json.dumps(prev))
            reject(lambda:desk.summary('delta'))
            (side/'A/A01.json').unlink()
            (side/'scope').write_text('full')
            reject(lambda:desk.summary('delta'))
        finally:
            desk.ROOT=original

if __name__=='__main__':
    with contextlib.redirect_stdout(io.StringIO()):
        test_comparison()
        test()
        for key in desk.lookup:desk.show(key)
        desk.reference("natural-first-1-auto-rows")
    print('OK: 1084 task lookups, isolated queues, stop, missing/invalid evidence and status controls, full rows, index paths, constraints and rereads')
