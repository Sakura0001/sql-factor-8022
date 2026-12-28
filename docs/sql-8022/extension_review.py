"""Offline, reviewed statements. Inputs are data only."""
import hashlib
import json
import os
from pathlib import Path
import dml_extra_cases
import import_cases
import event_cases
import srs_cases
import tablespace_cases
import logfile_cases
import server_cases
import loadable_cases
import instance_cases
import backup_cases
import xa_entry_cases
import xa_prepare_cases
import xa_finish_cases
import charset_cases
import metadata_cases
import status_cases
import definition_cases
import trigger_metadata_cases
import event_metadata_cases
import routine_metadata_cases
import routine_status_cases
import database_cache_cases
import variable_status_cases
import engine_cases
from routine_cases import CASES, RULE, CROSS

NOTES={k:v[0] for k,v in CASES.items()}
NOTES.update(dml_extra_cases.NOTES)
NOTES.update(import_cases.NOTES)
NOTES.update(event_cases.NOTES)
NOTES.update(srs_cases.NOTES)
NOTES.update(tablespace_cases.NOTES)
NOTES.update(logfile_cases.NOTES)
NOTES.update(server_cases.NOTES)
NOTES.update(loadable_cases.NOTES)
NOTES.update(instance_cases.NOTES)
NOTES.update(backup_cases.NOTES)
NOTES.update(xa_entry_cases.NOTES)
NOTES.update(xa_prepare_cases.NOTES)
NOTES.update(xa_finish_cases.NOTES)
NOTES.update(charset_cases.NOTES)
NOTES.update(metadata_cases.NOTES)
NOTES.update(status_cases.NOTES)
NOTES.update(definition_cases.NOTES)
NOTES.update(trigger_metadata_cases.NOTES)
NOTES.update(event_metadata_cases.NOTES)
NOTES.update(routine_metadata_cases.NOTES)
NOTES.update(routine_status_cases.NOTES)
NOTES.update(database_cache_cases.NOTES)
NOTES.update(variable_status_cases.NOTES)
NOTES.update(engine_cases.NOTES)

def render(root, folder, files):
    batch={'e01r1':'E01','e02r1':'E02','e03r1':'E03','e04r1':'E04','e05r1':'E05','e06r1':'E06','e07r1':'E07','e08r1':'E08','e09r1':'E09','e10':'E10','e11r1':'E11','e12r1':'E12','e13r1':'E13','e14r1':'E14','e15r1':'E15','e16r1':'E16','e17r1':'E17','e18r1':'E18','e19r1':'E19','e20r1':'E20','e21r1':'E21','e22r1':'E22','e23r1':'E23','e24r1':'E24','e25r2':'E25'}[Path(folder).name]
    extra={'E02':dml_extra_cases,'E03':import_cases,'E04':event_cases,'E05':srs_cases,'E06':tablespace_cases,'E07':logfile_cases,'E08':server_cases,'E09':loadable_cases,'E10':instance_cases,'E11':backup_cases,'E12':xa_entry_cases,'E13':xa_prepare_cases,'E14':xa_finish_cases,'E15':charset_cases,'E16':metadata_cases,'E17':status_cases,'E18':definition_cases,'E19':trigger_metadata_cases,'E20':event_metadata_cases,'E21':routine_metadata_cases,'E22':routine_status_cases,'E23':database_cache_cases,'E24':variable_status_cases,'E25':engine_cases}.get(batch)
    dml=extra is not None
    digest=extra.DIGEST if dml else '69fcef421c6b2ac450d6a711ffb597618c7ea930ef0e6502edf561e9742bcf61'
    keys=set(extra.NOTES if dml else CASES)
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
    assert len(rows)=={'E01':49,'E02':29,'E03':15,'E04':21,'E05':11,'E06':16,'E07':12,'E08':12,'E09':8,'E10':5,'E11':10,'E12':10,'E13':11,'E14':10,'E15':15,'E16':12,'E17':5,'E18':8,'E19':13,'E20':8,'E21':7,'E22':9,'E23':9,'E24':13,'E25':7}[batch] and histories.keys()==branches.keys()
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
    if dml:
        home=list(extra.HOME)
    for item in entries:
        sid=item['id']
        item['status']='document_checked'
        group={'15.1':'ddl','15.2':'dml','15.3':'tx','15.7':'admin'}[sid.split('-',1)[0]]
        card=catalog[sid]
        if batch in ('E03','E08'):
            note,setup,*cases=extra.cases(sid,branches,len(card['branches']),base)
        else:
            note,setup,*cases=extra.cases(sid,branches,len(card['branches'])) if dml else CASES[sid]
        seed=setup+' '+(extra.RULE if dml else RULE)
        assert len(cases)==len(card['branches'])
        assert set(item['nodes'])==set(card['manual_nodes']),sid
        path=item['path']
        home.append(f"- [{item['name']}]({path})　{note}")
        item['gaps']=[note,'新对照未执行，警告和后续读回须另核。' if dml else '独立对照未执行。历史判据中的定义者信息已省略。']
        refs=' · '.join(f"[{item['sections'][n]} {n}](https://dev.mysql.com/doc/refman/8.0/en/{n}.html)" for n in item['nodes'])
        parts=[f"# {item['name']} · MySQL 8.0.22",'',
               f"[本批与跨主题对照](../README.md) · [语法与选项](../../../{group}/{sid}.md) · [分支](../branches.jsonl) · [来源](../../../../../breadth-8022/data/catalog.jsonl)",'',
               f"稳定 ID `{sid}`　风险 {item['risk']}　文档复核，新增用例未运行。",'',
               '```text',card['form'],'```','',note,'',refs,'','## 独立初态','',seed,'',
               '历史按文件、连接和步骤号定位。下列对照均未执行，不能把不同历史步骤串成脚本。仅列前提的分支不做操作。'+('' if dml else '历史定义者字段已脱敏，原值以引用文件为准。'),'']
        if batch in ('E08','E09','E17','E24','E25'):
            parts=[extra.revise(sid,line) for line in parts]
        for i,case in enumerate(cases,1):
            key=f'{sid}#B{i}'
            row=branches[key]
            if batch=='E25':
                reviewed_gap=row['gap']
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
            scope=row['scope']
            row['scope']='无绑定判据，历史只供定位。' if not bound else '仅绑定以下原步骤。'+' '.join(
                f"{s['run']}#{s['seq']} {compact(s['criterion'])}" for s in bound)
            if batch=='E15' or (batch in ('E06','E07','E08','E09','E10','E11','E12','E13','E14') and hist['steps']):
                row['scope']=scope
            if batch in ('E16','E17','E18','E19','E20','E21','E22','E23','E24','E25'):
                row['scope']=extra.history(root,sid,i,hist)
            if batch=='E09':
                row['scope']=extra.revise(sid,row['scope'])
            if dml:
                row['scope']+=extra.HISTORY.get(key,'')
            parts.extend([f"### B{i} · {row['citation']}",''])
            if batch in ('E03','E04','E06','E07','E09','E10','E11','E13','E14','E15','E16','E17','E18','E19','E20','E21','E22','E23','E24','E25') and case is None:
                row.update(initial_state=None,next_check=None,gap=extra.GAPS[key])
                parts.extend([row['gap'],'',row['scope'],''])
            elif dml and case is None:
                assert key=='15.2-HANDLER#B10'
                row.update(initial_state=None,next_check=None,gap='历史未绑定后续句柄状态，仅保留引用。')
                parts.extend([row['gap'],'',row['scope'],''])
            elif key in ('15.1-DROP-PROCEDURE#B3','15.1-DROP-FUNCTION-STORED#B3'):
                row.update(initial_state=None,next_check=None,gap=case)
                parts.extend([case,''])
            else:
                row.update(initial_state=seed,next_check=case,gap='独立对照未执行。'+note)
                if batch=='E25':
                    row['gap']=reviewed_gap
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
    save('README.md',home+['']+(extra.CROSS if dml else CROSS))
    save('branches.jsonl',map(compact,rows))
    save('index.jsonl',map(compact,entries))
    if batch=='E15':
        charset_cases.inventory(root,target)
    return target.relative_to(root).as_posix()
