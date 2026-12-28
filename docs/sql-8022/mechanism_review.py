"""M1R1 and M2R1 offline reading edition. SQL is documentation, never executed."""
import hashlib
import json
import os
from pathlib import Path

import session_cases
from transaction_cases import CASES, LOCK, RULE, SEED
MAP_HASH = '38e792f50783f2aeb28efc5fb3db8cc41ec4f51e3ca3e6a79e24961bc96de5fb'
NOTES = {'15.3-'+k:v[0] for k,v in CASES.items()}

NOTES.update({k:v[0] for k,v in session_cases.CASES.items()})

def render(root, folder, files):
    batch = {'m1r1':'M1','m2r1':'M2'}[Path(folder).name]
    session = batch == 'M2'
    digest = 'f006aabefdae5821b079e07b6be77be8ca0a70823aac27d6b433dbfb80661d0d' if session else MAP_HASH
    keys = set(session_cases.CASES) if session else {'15.3-'+name for name in CASES}
    base = root / folder
    target = root / 'docs/sql-8022/core' / Path(folder).name
    data = (root/f'reviews/breadth-8022/core-loop/{batch}/step-map.jsonl').read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'{batch} 步骤表已变化，请复核')
    histories = {r['branch_id']:r for r in map(json.loads, data.splitlines())}
    def read(path):
        return list(map(json.loads, path.read_text().splitlines()))
    entries = read(base/'index.jsonl')
    rows = read(base/'branches.jsonl')
    branches = {r['branch_id']:r for r in rows}
    catalog = {r['id']:r for r in read(root/'breadth-8022/data/catalog.jsonl') if r['id'] in keys}
    assert set(catalog)==keys=={e['id'] for e in entries}
    assert len(rows)==(65 if session else 49) and histories.keys()==branches.keys()
    def save(rel, lines):
        path = target / rel
        assert str(Path(folder)/rel) in files and path.resolve().is_relative_to(target)
        path.parent.mkdir(parents=True,exist_ok=True)
        body='\n'.join(lines)+'\n'
        if not path.exists() or path.read_text()!=body:
            path.write_text(body,encoding='utf8')
    def compact(obj):
        return json.dumps(obj,ensure_ascii=False)
    home=['# MySQL 8.0.22 事务、保存点与表锁','',
          '9 个主题，49 个分支。2 个有行集判据，7 个只绑定错误，4 个观察、33 个待核、1 个候选、2 个受限。新增预期未跑库。','',
          '[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/M1R1/assessment.md)','']
    if session:
        home[:5] = ['# MySQL 8.0.22 会话、诊断、预处理与执行计划','',
                   '10 个主题，65 个分支。2 个有行集判据、49 个观察、8 个待核、4 个候选、2 个受限。新增预期未跑库。','',
                   home[4].replace('M1R1','M2R1')]
    for item in entries:
        sid=item['id']
        item['status']='document_checked'
        group='tx'
        if session:
            group={'15.5':'prepare','15.7':'admin','15.8':'tools'}[sid[:4]]
            note,setup,*cases=session_cases.CASES[sid]
            seed=setup+' '+session_cases.RULE
        else:
            topic=sid.removeprefix('15.3-')
            note,*cases=CASES[topic]
            seed=SEED+' '+RULE
            if topic in ('LOCK-TABLES','UNLOCK-TABLES','ROLLBACK-TO-SAVEPOINT','SET-TRANSACTION'):
                seed+=' '+LOCK
        card=catalog[sid]
        assert len(cases)==len(card['branches'])
        assert set(item['nodes'])==set(card['manual_nodes']),sid
        path=item['path']
        home.append(f"- [{item['name']}]({path})　{note}")
        item['gaps']=[note,'新对照未运行，诊断、元数据和会话作用域须按分支另核。' if session else '新对照未运行，会话状态、行值与锁边界须独立确认。']
        refs=' · '.join(f"[{item['sections'][n]} {n}](https://dev.mysql.com/doc/refman/8.0/en/{n}.html)" for n in item['nodes'])
        parts=[f"# {item['name']} · MySQL 8.0.22",'',
               f"[本批](../README.md) · [语法与选项](../../../{group}/{sid}.md) · [分支](../branches.jsonl) · [来源](../../../../../breadth-8022/data/catalog.jsonl)",'',
               f"稳定 ID `{sid}`　风险 {item['risk']}　文档复核，新增用例未运行。",'',
               '```text',card['form'],'```','',note,'',refs,'','## 独立初态','',seed,'',
               '历史按文件、连接和步骤号定位。下列对照均未执行，不能把不同历史步骤串成脚本。受限分支不适用上述初态。','']
        for i,case in enumerate(cases,1):
            key=f'{sid}#B{i}'
            row=branches[key]
            hist=histories[key]
            assert row['citation']==hist['citation']
            bound=[s for s in hist['steps'] if s['bound']]
            refs_in_source=[(s['run'],s['seq']) for s in row['criteria_steps']]
            assert [(s['run'],s['seq']) for s in bound]==refs_in_source

            row['history']=hist['steps']
            row['scope']='无绑定判据，历史只供定位。' if not bound else '仅绑定原步骤。'+' '.join(
                f"{s['run']}#{s['seq']} {compact(s['criterion'])}" for s in bound)
            assert (case is None)==(row['citation']=='restricted')
            parts.extend([f"### B{i} · {row['citation']}",''])
            if case is None:
                assert not bound
                row.update(initial_state=None,next_check=None,gap='受限，仅保留引用，不设计操作。')
                parts.extend([key+'　'+row['gap'],''])
                continue
            row.update(initial_state=seed,next_check=case,gap='独立对照未执行。'+note)
            parts.extend(['**独立对照**　'+case,'','**历史范围**　'+row['scope'],''])
            refs={}
            for step in hist['steps']:
                run=step['run']
                label=f"{step['conn']}#{step['seq']}"
                refs.setdefault(run,[]).append(label)
                if step['bound']:
                    parts.append(f"- {Path(run).name} {label} · `{step['sql']}` → `{compact(step['criterion'])}`")
            for run,labels in refs.items():
                ref=os.path.relpath(root/'sprint8022'/run,(target/path).parent)
                parts.append(f"- [{Path(run).name}]({ref})　"+'、'.join(labels))
            parts.append('')
        save(path,parts)
    save('README.md',home)
    save('branches.jsonl',map(compact,rows))
    save('index.jsonl',map(compact,entries))
    return target.relative_to(root).as_posix()
