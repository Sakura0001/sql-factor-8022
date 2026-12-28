"""Offline, redacted routine review. Inputs are data only."""
import hashlib
import json
import os
from pathlib import Path
from routine_cases import CASES, RULE, CROSS

NOTES={k:v[0] for k,v in CASES.items()}

def render(root, folder, files):
    batch='E01'
    digest='69fcef421c6b2ac450d6a711ffb597618c7ea930ef0e6502edf561e9742bcf61'
    keys=set(CASES)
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
    assert len(rows)==49 and histories.keys()==branches.keys()
    def save(rel, lines):
        path = target / rel
        assert str(Path(folder)/rel) in files and path.resolve().is_relative_to(target)
        path.parent.mkdir(parents=True,exist_ok=True)
        body='\n'.join(lines)+'\n'
        if not path.exists() or path.read_text()!=body:
            path.write_text(body,encoding='utf8')
    def compact(obj):
        return json.dumps(obj,ensure_ascii=False)
    home=['# MySQL 8.0.22 存储例程与 CALL','',
          '7 主题，49 分支。17 个分支有行集判据，7 个只绑错误，2 个只绑成功。另有 20 个观察、3 个候选。新增对照未执行。','',
          '[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/E01R1/assessment.md)','']
    for item in entries:
        sid=item['id']
        item['status']='document_checked'
        group='ddl' if sid.startswith('15.1-') else 'dml'
        note,setup,*cases=CASES[sid]
        seed=setup+' '+RULE
        card=catalog[sid]
        assert len(cases)==len(card['branches'])
        assert set(item['nodes'])==set(card['manual_nodes']),sid
        path=item['path']
        home.append(f"- [{item['name']}]({path})　{note}")
        item['gaps']=[note,'独立对照未执行。历史判据中的定义者信息已省略。']
        refs=' · '.join(f"[{item['sections'][n]} {n}](https://dev.mysql.com/doc/refman/8.0/en/{n}.html)" for n in item['nodes'])
        parts=[f"# {item['name']} · MySQL 8.0.22",'',
               f"[本批与跨主题对照](../README.md) · [语法与选项](../../../{group}/{sid}.md) · [分支](../branches.jsonl) · [来源](../../../../../breadth-8022/data/catalog.jsonl)",'',
               f"稳定 ID `{sid}`　风险 {item['risk']}　文档复核，新增用例未运行。",'',
               '```text',card['form'],'```','',note,'',refs,'','## 独立初态','',seed,'',
               '历史按文件、连接和步骤号定位。下列对照均未执行，不能把不同历史步骤串成脚本。仅列前提的分支不做操作。历史定义者字段已脱敏，原值以引用文件为准。','']
        for i,case in enumerate(cases,1):
            key=f'{sid}#B{i}'
            row=branches[key]
            hist=histories[key]
            assert row['citation']==hist['citation']
            bound=[s for s in hist['steps'] if s['bound']]
            refs_in_source=[(s['run'],s['seq']) for s in row['criteria_steps']]
            assert [(s['run'],s['seq']) for s in bound]==refs_in_source

            for step in bound:
                for values in step['criterion'].get('rows',[]):
                    for col,v in enumerate(values):
                        if isinstance(v,str) and '@' in v:
                            assert key=='15.1-CREATE-PROCEDURE#B1' and step['seq'] in (4,5)
                            values[col]='〔含定义者信息，原字段省略〕'
            row['history']=hist['steps']
            row['scope']='无绑定判据，历史只供定位。' if not bound else '仅绑定以下原步骤。'+' '.join(
                f"{s['run']}#{s['seq']} {compact(s['criterion'])}" for s in bound)
            parts.extend([f"### B{i} · {row['citation']}",''])
            if key in ('15.1-DROP-PROCEDURE#B3','15.1-DROP-FUNCTION-STORED#B3'):
                row.update(initial_state=None,next_check=None,gap=case)
                parts.extend([case,''])
            else:
                row.update(initial_state=seed,next_check=case,gap='独立对照未执行。'+note)
                parts.extend(['**独立对照**　'+case,'','**历史范围**　'+row['scope'],''])
            refs={}
            for step in hist['steps']:
                run=step['run']
                label=f"{step['conn']}#{step['seq']}"
                refs.setdefault(run,[]).append(label)
            for run,labels in refs.items():
                ref=os.path.relpath(root/'sprint8022'/run,(target/path).parent)
                parts.append(f"- [{Path(run).name}]({ref})　"+'、'.join(labels))
            parts.append('')
        save(path,parts)
    save('README.md',home+['']+CROSS)
    save('branches.jsonl',map(compact,rows))
    save('index.jsonl',map(compact,entries))
    return target.relative_to(root).as_posix()
