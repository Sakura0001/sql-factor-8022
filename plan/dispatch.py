"""Read-only work order lookup. The build command only regenerates plan files."""
from pathlib import Path
import argparse
import json
import re
from collections import Counter

ROOT = Path(__file__).resolve().parent
VERSION = "8.0.22"
DOMAINS = dict(E="environment", T="types", O="objects", F="functions", S="statements")
PILOT = set("""T-value-empty T-binary-padding T-binary-width T-binary-varwidth
T-charset-inventory T-charset-alias T-charset-pairs O-gen-target O-gen-index-pilot
O-trigger-read-new-gen F-str-substring S-prepare-context""".split())
SPECIAL = {
    "O-gen-index-pilot": "O-gen-target", "O-trigger-read-new-gen":"O-gen-target",
    "T-charset-pairs":"T-charset-alias", "T-charset-alias":"T-charset-inventory",
    "F-str-substring":"T-binary-padding",
    "O-trigger-read-after-gen":"O-trigger-read-new-gen",
    "O-trigger-update-gen":"O-trigger-read-new-gen",
    "O-trigger-delete-gen":"O-trigger-read-new-gen",
    "T-binary-padding":"T-value-empty"
}
RULES = [
    "唯一目标 MySQL 8.0.22。现有 8.0.45 只读，禁止复制其结论、枚举数量或诊断作为目标基线。未取到正确实例时实测任务报 blocked。",
    "先读 plan/README.md 和依赖产物。只做本卡，限写 outputs 和 handoff，目录以 / 结尾。共享契约变更另提，保留已有内容。禁止自行批准。",
    "仅用自建隔离实例、合成数据和短超时，正常及异常路径均清理。禁止改宿主配置、使用真实凭据或日志泄露信息。",
    "交付可复制验证命令、预期与实际、变更文件、证据路径和回退方式。没有独立依据标观察，分歧保留。"
]
STAGE = {
"D":("设计因子和取值", "核对目标版本资料与前置条件。标出固定项、变动项、单位和对象别名；为各取值记录来源、适用约束及未知项。", "每个候选维度有稳定 ID、来源定位和作用域；公用因子引用已有 ID。只有候选，不写实测事实。"),
"C":("编写可执行对照", "根据设计和插件契约写独立场景、确定用例 ID、预期依据与清理。列出完整分母，每一对照明确唯一改动；多维交叉逐格列出。", "静态校验、试生成与去重通过。预期成功、拒绝、无判据分开，覆盖每个指定对照或明确缺口。每批最多 32 例，大清单分片。"),
"E":("实测并封存", "用已验收执行器核对目标构建，在新隔离实例按计划执行。记录设置、SQL、实测、逐步诊断和清理，封存 run_id 与哈希。", "可核对计划数与各类终态，重要对照在第二个新实例复跑；差异原样交回，未执行不计通过。不得修改预期迁就结果。"),
"R":("独立复核及结论", "由规划方复查设计、对照、来源及原始证据，核对全部诊断与分母，复跑关键正反例和分歧。只起草有条件的结论与证据引用。", "给出接受、退回或受阻理由，指明具体问题、修复卡和再验步骤。结论逐项引用构建、run_id、case_id、step_id，无依据和矛盾单列。")
}


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def records(name, sep):
    for n, line in enumerate((ROOT / 'source' / name).read_text(encoding='utf8').splitlines(),1):
        fields=line.split(sep)
        require(len(fields)==6 and all(s.strip()==s and s for s in fields), f"{name}:{n} 格式错误")
        yield fields


def compile_plan():
    tasks={}
    def add(uid,title,deps,outputs,how,check,batch,owner="实施",**scope):
        require(uid not in tasks,uid)
        tasks[uid]=dict(id=uid,target=VERSION,batch=batch,owner=owner,title=title,
                        depends_on=deps,outputs=outputs,how=how,acceptance=check,
                        handoff=f"handoff/{uid}.json",**scope)
    for uid,title,deps,out,how,check in records("core.psv","|"):
        batch = "A" if uid.startswith(("B","I")) else ("D" if uid.startswith("W") else "B")
        add(uid,title,[] if deps=="-" else deps.split(","),[out],how,check,batch,
            "规划方复核" if uid.startswith("G") else "实施")
    for dom,name in DOMAINS.items():
        for slug,title,fixed,examples,observe,bound in records(name+'.tsv','\t'):
            require(re.fullmatch('[a-z0-9]+(-[a-z0-9]+)*',slug),slug)
            key=dom+"-"+slug
            prev='F-str-substring' if slug.startswith('fn-') else SPECIAL.get(key)
            if slug.startswith(('charset-','collation-')) and slug!='charset-inventory':
                prev=prev or 'T-charset-inventory'
            if slug.startswith('gen-index-') and key!='O-gen-index-pilot':
                prev='O-gen-index-pilot'
            deps={'D':['B05','B09']+(['B04'] if dom=='F' else []),
                  'C':[key+'-D','B14','B34','B12'],
                  'E':[key+'-C','B18'], 'R':[key+'-E']}
            if slug.startswith('collation-') or slug in ('charset-connection','charset-results','charset-default','charset-mismatch'):
                deps['E'].append('T-charset-alias-R')
            if prev:
                deps['C'].append(prev+'-C')
                deps['E'].append(prev+'-R')
            if key not in PILOT:
                deps['E'].append('G01')
            if slug in {"table-temporary-scope","charset-connection"} or slug.startswith('tx-') or re.search("两连接|两个连接|两条新连接|两条连接|第二连接|双会话|两会话|另一会话|新会话|双连接|独立会话|会话隔离|跨会话",title+fixed+examples+bound):
                deps['E'].append('B19')
            if slug.startswith('prepare-') or slug in {'env-escape','value-escapes','fn-bind'}:
                deps['E'].append('B20')
            out={'D':[f'catalog/8022/{key}.json'],
                 'C':[f'scenarios/8022/{key}/',f'plans/8022/{key}.json'],
                 'E':[f'evidence/mysql-8.0.22/{key}/'],
                 'R':[f'reviews/8022/{key}.md',f'claims/draft/8022/{key}.jsonl']}
            for stage,(label,how,check) in STAGE.items():
                add(key+'-'+stage,title+' · '+label,list(dict.fromkeys(deps[stage])),out[stage],how,check,
                    'B' if key in PILOT else 'C','规划方复核' if stage=='R' else '实施',
                    package=key,domain=name,stage=stage,baseline=fixed,
                    contrasts=examples,observe=observe,exclude=bound)
        reviews=[t["id"] for t in tasks.values() if t.get("domain")==name and t.get("stage")=="R"]
        add("A-"+dom, name+" 分域清点与未覆盖项",reviews+['I10'],[f"reviews/areas/{name}.md"],
            "汇总各包审核结果，与目标版本清单反查遗漏；清点重复角色、已验证、未执行、受阻、冲突和适用范围。",
            "逐项能追溯至原始运行，按计划去重；每个未覆盖项给出下一张具体补充卡，不能用总例数代替覆盖。","D","规划方复核")
        add("P-"+dom, name+" 发布已获批准的结论",["A-"+dom,"B35"],[f"claims/published/8022/{name}/"],
            "只选择复核明确同意的结论，依据证据摘要发布并用临时索引复查。单列冲突和受阻项，不得改动源快照。",
            "发布数量和已批准 ID 集合完全一致，每条可回链至步骤；重复运行不重复发布。","D")
    add("FINAL","目标版交付审计",["P-"+d for d in DOMAINS]+["G02","G03","W06"],
        ["reviews/acceptance-8.0.22.md"],"在空索引上重建并复查检索题、工作包状态、覆盖报告、缺口和保留的反例。",
        "以 8.0.22 同构建真实证据核对发布清单，公布分母和剩余缺口，所有争议与未知项不进入已验证事实。","D","规划方复核")
    return tasks


def validate(tasks):
    require(len({t.get('package') for t in tasks.values() if t['batch']=='B' and 'package' in t}) == len(PILOT), "试点 ID 缺失")
    paths=set()
    for k,t in tasks.items():
        require(k==t['id'] and t['target']==VERSION and t['title'] and t['acceptance'], k)
        for path in t['outputs']+[t['handoff']]:
            require(not Path(path).is_absolute() and '..' not in Path(path).parts, path)
            require(path not in paths and not any(parent.as_posix()+'/' in paths for parent in Path(path).parents),path)
            if path.endswith('/'):
                require(not any(p.startswith(path) for p in paths),path)
            paths.add(path)
        for d in t['depends_on']:
            require(d in tasks, f"{k} 未知依赖 {d}")
    seen=set()
    def visit(uid, active):
        require(uid not in active,"循环依赖 "+uid)
        if uid in seen:
            return
        for d in tasks[uid]["depends_on"]:
            visit(d,active|{uid})
        seen.add(uid)
    visit('FINAL',set())
    require(len(tasks)==len(seen),f"未关联最终验收 {set(tasks)-seen}")


def render(tasks):
    keys=['id','target','batch','owner','title','depends_on','outputs']
    lines=['\t'.join(keys)]
    cards=[]
    for row in tasks.values():
        lines.append('\t'.join(','.join(row[k]) if isinstance(row[k],list) else row[k] for k in keys))
        cards.append(json.dumps(row,ensure_ascii=False,separators=(',',':')))
    return {'index.tsv':'\n'.join(lines)+'\n','tasks.jsonl':'\n'.join(cards)+'\n'}


def progress(tasks,path):
    if path is None:
        return {}
    states=json.loads(path.read_text(encoding='utf8'))
    require(isinstance(states,dict),"进度须为对象")
    for key,value in states.items():
        require(key in tasks and isinstance(value,dict),key)
        require(value.get('status') in ('assigned','submitted','blocked','rework','accepted'), key)
        require(isinstance(value.get("ref"),str) and value["ref"].strip(), key+" 缺交接或审核引用")
        if value["status"]=="accepted":
            require(value.get("reviewer"),key+" 缺复核人")
    return states


def eligibility(tasks,states):
    approved=set()
    # A returned prerequisite suspends all dependent approvals without deleting evidence.
    while True:
        n=len(approved)
        for key,row in states.items():
            if row["status"]=="accepted" and set(tasks[key]['depends_on'])<=approved:
                approved.add(key)
        if len(approved)==n:
            break
    def missing(t):
        return [d for d in t['depends_on'] if d not in approved]
    def state(t):
        key=t['id']
        if key in states:
            s=states[key]['status']
            return 'suspended' if s=='accepted' and key not in approved else s
        return "waiting" if missing(t) else "ready"
    return state, missing


def main():
    p=argparse.ArgumentParser(description="MySQL 8.0.22 任务编排，不连接数据库。")
    p.add_argument("action",choices=["build","check","ready","show","status"])
    p.add_argument("id",nargs="?")
    p.add_argument("--state",type=Path,default=ROOT/"progress.json",help="可选，只读的规划方审核进度 JSON")
    p.add_argument("--batch", choices=['A','B','C','D'])
    p.add_argument("--owner",choices=['实施','规划方复核'])
    p.add_argument("--limit",type=int,default=20)
    args=p.parse_args()
    tasks=compile_plan()
    validate(tasks)
    for name,s in render(tasks).items():
        file=ROOT/name
        if args.action=='build':
            file.write_text(s,encoding='utf8')
        else:
            require(file.read_text(encoding='utf8')==s,"清单与源表不一致 "+name)
    states=progress(tasks,args.state)
    if args.action in ('build','check'):
        print('OK',VERSION,len(tasks),'cards', Counter(t['owner'] for t in tasks.values()))
        return
    state,missing=eligibility(tasks,states)
    if args.action=='show':
        if args.id not in tasks:
            p.error("请指定 index.tsv 中的任务 ID")
        t=tasks[args.id]
        inputs={d:tasks[d]['outputs'] for d in t['depends_on']}
        if 'package' in t:
            for stage in 'DCE':
                if stage==t['stage']:
                    break
                k=t['package']+'-'+stage
                inputs[k]=tasks[k]['outputs']
        if 'package' in t:
            inputs['scope_file']=['plan/source/'+t['domain']+'.tsv']
        print(json.dumps(dict(t,dispatch_status=state(t),unmet=missing(t),inputs=inputs,
                              rules=RULES,guide='plan/README.md'),ensure_ascii=False,indent=2))
        return
    filtered=[t for t in tasks.values() if (not args.batch or t['batch']==args.batch)
              and (not args.owner or t['owner']==args.owner)]
    if args.action=='status':
        print(json.dumps(dict(total=len(filtered),counts=Counter(state(t) for t in filtered)),ensure_ascii=False))
        return
    require(args.limit>0,"limit 应为正数")
    ready=[t for t in filtered if state(t)=='ready']
    for t in sorted(ready,key=lambda t:t['batch'])[:args.limit]:
        print(t['id'],t['batch'],t['owner'],t['title'],sep='\t')


if __name__=="__main__":
    main()
