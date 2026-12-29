"""Offline dispatch and evidence validation. No network, SQL execution or secrets."""
import argparse, csv, hashlib, json, re, sys
from collections import Counter
from pathlib import Path
import correctness
ROOT=Path(__file__).resolve().parents[1]
def read(name):
    with (ROOT/'pack'/name).open(encoding='utf8') as f:
        return list(csv.DictReader(f,delimiter='\t'))
jobs=read('jobs.tsv')
lookup={r['任务']:r for r in jobs}
extras={r['任务']:r for r in read('history.tsv')}
validation={r['任务']:r for r in read('validation.tsv')}
def selected(scope):
    require(scope in ('full','extra'),'unknown scope')
    return jobs if scope=='full' else [r for r in jobs if r['任务'] in extras]
def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def verify():
    from build import build
    generated=build()
    for name,rows in generated.items():
        if isinstance(rows,str):
            require((ROOT/'pack'/name).read_text(encoding='utf8')==rows,name)
        else:
            with (ROOT/'pack'/(name+'.tsv')).open(encoding='utf8') as f:
                require(list(csv.reader(f,delimiter='\t'))==[list(map(str,r)) for r in rows],name)
    require(len(read('validation.tsv'))==len(validation)==len(lookup) and set(validation)==set(lookup),'missing validation')
    require(len(jobs)==len(lookup)==1084 and len(extras)==384,'job count')
    require(set(extras)=={k for k in lookup if k.startswith('H')},'history IDs')
    require(Counter(r['阶段'] for r in extras.values())=={'CONTROL':110,'APPLY':16,'SCAN':258},'history phases')
    require(Counter(r['级别'] for r in jobs)=={'P0':80,'P1':988,'P2':16},'priorities')
    for k,r in extras.items():
        require(all(r[f]==lookup[k][f] for f in ('组','级别','阶段','场景')) and r['目标状态']=='未执行', k+' mismatch')
        require(all(r[f] for f in ('需求','原始条目','独立初态','会话A','调度','终态与判据','新会话核对','清理')), k+' empty')
        if r['族'] in ('HB','HN','HW','HU','HC06','HR','HV') or k.startswith('HQ-first-1'):
            sql=r['独立初态']+';'+r['会话A']
            require(re.search(r'UNIQUE (?:KEY um|INDEX um ON t)\([^;]*CAST\([^;]* ARRAY\)',sql),k+' unique array key')
        require(all(q.startswith(('SHOW ','EXPLAIN ','SELECT ')) for q in r['新会话核对'].split('; ')),k+' non-read query')
        for who in ('B','C'):
            active=False
            for step in r['调度'].split(' ｜ '):
                instruction=step.split('. ',1)[1]
                if instruction.startswith(who+' START TRANSACTION'):
                    require(not active,k+' nested transaction')
                    active=True
                if instruction in (who+' COMMIT',who+' ROLLBACK') or instruction.startswith(who+' COMMIT 〔'):
                    require(active,k+' missing transaction start')
                    active=False
            require(not active,k+' missing transaction end')
    require(len(read('pairs.tsv'))==271,'pairs')
    for name,starts in [('paths','S-'),('inject','J-'),('cross','X-')]:
        ids=[i['任务'] for i in read(name+'.tsv')]
        require(len(set(ids))==len(ids) and set(ids)=={k for k in lookup if k.startswith(starts)},name)
    for item in read('cross.tsv')+read('inject.tsv'):
        require(item.get('路径',item.get('优先路径')) in lookup,'missing SQL reference')
    from itertools import product
    for lane,keys,ops in [('A','K01 K02 K13 K21','undo remove transfer fix'),('B','R01 R04 R06 R08 R28','reject reuse swap save'),('C','K01 P14','t1 t2 r1 r2')]:
        expected={'-'.join(['X',lane,*v]) for v in product(keys.split(),ops.split(),['SCAN','APPLY','PUBLISH'],['RC','RR'])}
        require({k for k in lookup if k.startswith('X-'+lane+'-')}==expected,lane)
    require(len(read('trace.tsv'))==48,'traceability')
    for name,col,count in [('topics','主题',89),('factors','原ID',1250)]:
        with (ROOT/'source'/(name+'.tsv')).open(encoding='utf8') as f:
            rs=list(csv.DictReader(f,delimiter='\t'))
            require(len(rs)==len(set(x[col] for x in rs))==count,name)
    print('OK 1084 unique tasks = 700 original + 384 new (274 concurrent, 110 controls), 23 families, 271 pairs')
def root(run):
    require(re.fullmatch('[a-z][a-z0-9]{0,15}',run),'run id must match [a-z][a-z0-9]{0,15}')
    return ROOT/'work'/run
def digest():
    files=[p for d in ('pack','source') for p in (ROOT/d).rglob('*') if p.is_file() and not p.name.startswith('.')]
    return hashlib.sha256(b''.join(p.read_bytes() for p in sorted(files))).hexdigest()
def init(run,scope="full"):
    verify()
    base=root(run)
    active=selected(scope)
    base.mkdir(parents=True,exist_ok=False)
    (base/"scope").write_text(scope)
    (base/'digest').write_text(scope+':'+digest())
    (base/'waivers').mkdir()
    (base/'contract.md').write_bytes((ROOT/'session/CONTRACT.md').read_bytes())
    (base/'STOP').write_text('等待主会话完成准入。\n')
    for lane in 'ABCD':
        directory=base/lane
        directory.mkdir()
        rows=[r for r in active if r['组']==lane]
        with (directory/'queue.tsv').open('x',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t')
            w.writeheader()
            w.writerows(rows)
        print(lane,len(rows),'schema = du_'+run+'_'+lane.lower())
    print('STOP is set. Confirm contract and isolated schemas before releasing.')
def summary(run,strict=False):
    base=root(run)
    scope=(base/'scope').read_text()
    active=selected(scope)
    print('Scope:',scope,len(active))
    require((base/'digest').read_text()==scope+':'+digest(),'plan modified after initialization')
    counts=Counter()
    allowed={j['任务'] for j in active}
    seen=set()
    report=[]
    for lane in 'ABCD':
        folder=base/lane
        with (folder/'queue.tsv').open(encoding='utf8') as f:
            require(list(csv.DictReader(f,delimiter='\t'))==[j for j in active if j['组']==lane],lane+' queue changed')
        for file in sorted(folder.glob('*.json')):
            k=file.stem
            require(k in allowed and lookup[k]['组']==lane and k not in seen,'wrong task '+k)
            obj=json.loads(file.read_text(encoding='utf8'))
            state=obj['status']
            require(state in ('PASS','FAIL','MISS','BLOCKED','NA','REVIEW'),k+' status')
            for field in ('build','route','phase','ddl','dml','check','cleanup','reason','evidence'):
                require(isinstance(obj.get(field),str) and obj[field].strip(),k+' missing '+field)
            require(obj['phase']==lookup[k]['阶段'],k+' wrong target phase')
            if state=='PASS':
                require(obj.get('hit') is True and obj['cleanup']=='OK',k+' unconfirmed phase or cleanup')
                correctness.compare(k,obj,validation[k])
                if k in extras:
                    for name in ('ledger','path_evidence','baseline'):
                        require(isinstance(obj.get(name),str) and obj[name].strip(),k+' missing '+name)
                    if obj['phase']!='CONTROL':
                        require(isinstance(obj.get('window'),str) and obj['window'].strip(),k+' missing window')
                    if obj['phase']=='APPLY':
                        require(isinstance(obj.get('replay'),str) and obj['replay'].strip(),k+' missing replay')
            if state=='NA':
                require((base/'waivers'/(k+'.md')).is_file() and (base/'waivers'/(k+'.md')).read_text().strip(),k+' missing main waiver')
            evidence=(folder/obj['evidence']).resolve()
            require(folder.resolve() in evidence.parents and evidence.is_file() and evidence.stat().st_size and evidence.suffix=='.md',k+' evidence must be a local nonempty Markdown file')
            require(evidence.name==k+'.md',k+' evidence name mismatch')
            if obj['cleanup']!='OK':counts['UNCLEAN']+=1
            seen.add(k)
            counts[state]+=1
            report.append((lane,k,state))
        print(lane,dict(Counter(state for group,k,state in report if group==lane)), 'pending',sum(j['组']==lane and j['任务'] not in seen for j in active))
    pending=allowed-seen
    counts['PENDING']=len(pending)
    print(dict(counts),'P0 pending',sum(lookup[k]['级别']=='P0' for k in pending))
    missing=sorted(pending)
    print('Next pending IDs:',', '.join(sorted(missing,key=lambda k: (lookup[k]['级别'],k))[:12]))
    for phase in ('SCAN','APPLY','CONTROL'):
        group={k for k in allowed if k in extras and extras[k]['阶段']==phase}
        print('H',phase,len(group),dict(Counter(state for _,k,state in report if k in group)), 'pending',len(group & pending))
    if strict:
        require('【待填】' not in (base/'contract.md').read_text(),'contract incomplete')
        require((base/'contract.md').stat().st_size>0,'empty contract')
        require(all((base/l/'handoff.md').is_file() and (base/l/'handoff.md').stat().st_size>0 for l in 'ABCD'),'handoff missing')
        require(not (base/'STOP').exists(),'STOP still present')
        require(not any(counts[s] for s in ('PENDING','FAIL','MISS','BLOCKED','REVIEW','UNCLEAN')),'open findings')
        require(counts['PASS']>0,'nothing passed')
        print('Records complete for',scope,'only. Review evidence, waivers and acceptance contract manually.')
def reference(key):
    if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
    from lanes.history import REF,line
    r=REF[key]
    print('8.0.22 历史参考，不能登记为目标通过',key,r['factors'],r['state'])
    print(r['conditions'])
    for i,item in enumerate(r['steps'],1):
        print(i,item['conn'],line(item))
    if r['failure']:print('历史首差，后续步骤可能未执行',r['failure'])
    print('清理',r['cleanup'])

def show(key):
    job=lookup[key]
    print(json.dumps(job,ensure_ascii=False,indent=2))
    print('【清理前必验】仅返回 OK 不得通过。先对独立账本，再比每把索引与基表，探针回滚后换连接复查。')
    for title,value in validation[key].items():
        if title in ('任务','组','级别','阶段','目标','通过前必验') or not value:continue
        print('【'+title+'】',value)
    print('变更未生效时按原结构查，确认未发布的索引确实不存在。证据模板用 desk.py template '+key+'。详见 CORRECTNESS.md。')
    if key in extras:
        row=extras[key]
        print('先读 HISTORY.md。调度中的前置动作先于会话 A。只运行当前分支已存在对象的核对语句。')
        for label,value in row.items():
            if not value or label in ('任务','组','级别','阶段','场景','标题','族'):continue
            print('【'+label+'】')
            if label=='调度':print(*value.split(' ｜ '),sep=chr(10))
            elif label in ('独立初态','新会话核对','清理'):print(value.replace('; ',';'+chr(10))+';')
            else:print(value)
        return
    source='inject' if key.startswith('J-') else 'cross' if key.startswith('X-') else ''
    if source:
        row=next(x for x in read(source+'.tsv') if x['任务']==key)
        print(json.dumps(row,ensure_ascii=False,indent=2))
        key=row.get('路径',row.get('优先路径'))
    if key.startswith('S-'):
        print(json.dumps(next(x for x in read('paths.tsv') if x['任务']==key),ensure_ascii=False,indent=2))
    else:
        print((ROOT/'pack'/(key[0]+'.md')).read_text().split('## '+key+' ',1)[1].split('\n## ',1)[0])
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('op',choices=['verify','init','init-extra','summary','gate','show','ref','template','check'])
    parser.add_argument('value',nargs='?')
    parser.add_argument('--branch',choices=['published','retained'],default='published')
    args=parser.parse_args()
    try:
        if args.op=='verify':verify()
        elif args.op=='show':show(args.value)
        elif args.op=='ref':reference(args.value)
        elif args.op=='template':
            print(json.dumps({'validation':[correctness.example(validation[args.value],args.branch)]},ensure_ascii=False,indent=2))
        elif args.op=='check':
            file=Path(args.value)
            correctness.compare(file.stem,json.loads(file.read_text(encoding='utf8')),validation[file.stem])
            print('Matched supplied data for',file.stem,'only. Review actual execution plans and evidence separately.')
        elif args.op=='init':init(args.value)
        elif args.op=='init-extra':init(args.value,'extra')
        else:summary(args.value,args.op=='gate')
    except (TypeError,KeyError,ValueError,OSError) as e:
        sys.exit('ERROR '+str(e))
