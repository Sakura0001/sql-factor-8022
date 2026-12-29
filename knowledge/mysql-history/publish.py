"""Rejudge pinned results, link every source, then render the offline library."""
import argparse
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cases import designs
from compare import HERE, ROOT, notes, read, table

sys.path.insert(0,str(ROOT/'breadth-8022/tools'))
from simple_results import BINARY, TARGET, confirmed, digest, problems


def require(ok, label):
    if not ok:
        raise ValueError(label)


def validate(cases, folder):
    runs=[json.load(gzip.open(folder/(k+'.json.gz'))) for k in 'ab']
    require(len({r['instance_id'] for r in runs})==2,'two different instances required')
    for r in runs:
        require(r['clean_shutdown'] and r['version']==TARGET and r['binary']==BINARY, 'build or shutdown')
        require(set(r['cases'])==set(cases), 'case inventory mismatch')
    for key,c in cases.items():
        outcomes=[]
        for run in runs:
            rec=run['cases'][key]
            require(rec['digest']==digest(c) and rec['clean'],key+' definition or cleanup')
            require(len(rec['cleanup'])==len(c['cleanup']) and all(
                not problems(dict(sql=q,expect_errno=0),actual) for q,actual in zip(c['cleanup'],rec['cleanup'])),key+' cleanup SQL')
            require(set(rec['connections'])=={'A'}|{s['conn'] for s in c['steps']} and
                    len(set(rec['connections'].values()))==len(rec['connections']),key+' connections')
            failures=[]
            require(0<len(rec['steps'])<=len(c['steps']),key+' length')
            for i,(expect,actual) in enumerate(zip(c['steps'],rec['steps']),1):
                reasons=problems(expect,actual)
                require(reasons==actual['errors'] and 'statement' not in reasons and 'diagnostics' not in reasons,key+' statement')
                if reasons:
                    failures.append((i,reasons,{k:expect['expect_'+k] for k in reasons},
                                     {k:actual.get(k) for k in reasons},actual.get('message','')))
            if failures:
                require(not rec['complete'] and len(failures)==1 and failures[0][0]==len(rec['steps']),key+' first error')
            else:
                require(confirmed(c,run),key+' verdict')
            outcomes.append(failures)
        require(outcomes[0]==outcomes[1],key+' divergent results')
        c['state']='双轮差异' if outcomes[0] else '双轮符合'
        c['steps_run']=len(runs[0]['cases'][key]['steps'])
        c['failure']=outcomes[0][0] if outcomes[0] else None
    return runs


def fmt(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':'))


def link_sources():
    issues=read('issues.tsv')
    canonical=notes()
    src=read('sources.tsv')
    require(len(issues)==len(canonical)==len(src)==1922,'issue count')
    require(sum('-F' in r['item'] for r in issues)==1605,'fix count')
    require(len({r['item'] for r in issues})==len(issues),'duplicate source')
    refs=defaultdict(dict)
    for row,loc in zip(issues,src):
        require(all(row[k]==v for k,v in loc.items()), 'source identity')
        require(tuple(row[k] for k in ('category','trigger','oracle'))==canonical[row['item']],row['item'])
        require(row['status'] and row['action'] and '@0' not in row['steps'],row['item']+' match')
        for n in row['ids'].split(','):
            if n:
                refs[n][row['item'].split('-')[0]]=row['source']
    for row in read('queue.tsv'):
        for n in row['bug_ids'].split(','):
            refs[n][row['version']]=row['source']
    for row in read('reports.tsv'):
        n=row['bug_id']
        refs[n][row['status']]='https://bugs.mysql.com/bug.php?id='+n
    return issues,refs


def output(folder):
    definitions=list(designs())
    cases={d['case_id']:d for d in definitions}
    require(len(cases)==len(definitions)==len({fmt(d['steps']) for d in definitions}), 'duplicate case')
    issues,refs=link_sources()
    runs=validate(cases,folder)
    cards=read('factors.tsv')
    audit={r['id']:r for r in read('audit.tsv')}
    topics={r['id'].split('-',1)[1]:r['id'] for r in map(json.loads,(ROOT/'docs/sql-8022/index.jsonl').read_text().splitlines())}
    require(set(audit)=={c['id'] for c in cards},'audit IDs')
    groups=defaultdict(list)
    for d in cases.values():
        for ref in d['factors']:
            require(ref in audit,ref)
            groups[ref].append(d)
    manual=(HERE/'manual.md').read_text()
    guide=['# 历史问题与组合因子','',
           '[离线检索](index.html) · [问题逐单表](issues.tsv) · [本地差异](differences.md) · [并发及版本计划](manual.md)','',
           '编号为设计线索。每张卡的触发条件、验证点和变体含自主推导。目标版本仍为 MySQL 8.0.22。一个用例可关联多张卡，关联数含对照组，不可相加。旧库命中仅指 SQL 特征共现。','']
    for r in cards:
        key=r['id']
        r['topic']=topics[r['topic']]
        r.pop('signature')
        related=groups[key]
        links=[]
        for n in r['sources'].split(','):
            require(refs[n], 'missing source '+n)
            links.extend(f'[#{n} · {ver}]({url})' for ver,url in refs[n].items())
        base=audit[key]
        require(len(related)==int(base['related']),key+' stale audit')
        require(int(base['signature_hits'])>0 if related else '## '+key+' ' in manual,key+' missing signature or manual plan')
        diff=sum(bool(d['failure']) for d in related)
        r.update(old_groups=base['main'],old_example=base['example'],transfer=base['transfer'],
                 count=str(len(related)),signature_hits=base['signature_hits'],diff=str(diff),
                 example=next((d['case_id'] for d in related if d['failure']),base['example_new']),links=' '.join(links))
        plan=(f"本地关联 {len(related)} 例，其中 {diff} 例存在差异。查询示例为 `python3 lookup.py history --case {r['example']}`。"
              if related else '分阶段或跨版本，见[手工计划](manual.md)，未执行。')
        guide += [f"## {key} {r['name']}",'',r['links']+' · '+r['topic'],'',
                  '- '+r['trigger']+'。','- '+r['oracle']+'。','- 扩展覆盖'+r['expand']+'。',
                  f"- 原库特征命中 {base['main']} 组"+('，如 '+base['example'] if base['example'] else '')+
                  f"。传输包命中 {base['transfer']}。",'- '+plan,'']
    table('cards.tsv',cards)
    (HERE/'cards.md').write_text('\n'.join(guide))
    by_id={c['id']:c for c in cards}
    results=[]
    diff_text=['# 两个独立实例一致出现的差异','',
               '每条在两个固定构建的本地实例上独立执行。以下记录两轮相同的第一个偏差。每例使用新建空库，SQL 块仅供阅读，按会话与语句边界复跑请用 [replay.py](replay.py)。遇到首个差异就停止本例，执行回滚与清理。一个差异不等于一个独立缺陷。','',
               '重点检查主键重数、空值传播、计划是否选中目标键，以及重准备后是否沿用旧结果。DELETE 分支核对事务内行数及回滚后行数，实际计划以各自 EXPLAIN 为准。','']
    for key,d in cases.items():
        names=' '.join(d['factors'])
        source_ids=','.join(dict.fromkeys(n for k in d['factors'] for n in by_id[k]['sources'].split(',')))
        row=dict(case_id=key,cards=names,ids=source_ids,state=d['state'],steps_run=d['steps_run'],
                 expected='',actual='',message='',sql='',steps_planned=len(d['steps']))
        if d['failure']:
            i,reasons,expected,observed,message=d['failure']
            step=d['steps'][i-1]
            row.update(expected=fmt(expected),actual=fmt(observed),message=message,sql=step['sql'])
            diff_text += [f'## {key}','',f"{names} · 第 {i} 步 · 关联编号 {source_ids}",'',
                          f"预期 `{fmt(expected)}`，两轮均得到 `{fmt(observed)}`。{message}",'','```sql']
            for plan,resp in zip(d['steps'],runs[0]['cases'][key]['steps']):
                diff_text.append('-- '+plan['conn']+'\n'+plan['sql']+';')
                if resp['rows'] is not None:
                    diff_text.append('-- A 轮返回 '+fmt(resp['rows']))
                elif resp['errno']:
                    diff_text.append('-- errno '+str(resp['errno']))
            diff_text += ['```','']
        results.append(row)
    table('results.tsv',results)
    (HERE/'cases.jsonl').write_text(''.join(fmt(d)+'\n' for d in definitions))
    (HERE/'differences.md').write_text('\n'.join(diff_text))
    summary=[]
    for version in range(22,42):
        selected=[r for r in issues if r['item'].startswith('8.0.'+str(version)+'-')]
        cnt=Counter(r['category'] for r in selected)
        summary.append(dict(version='8.0.'+str(version),fixed=sum('-F' in r['item'] for r in selected),
                            extra=sum('-E' in r['item'] for r in selected),SQL=cnt['SQL'],transactions=cnt['事务'],
                            storage=cnt['存储'],linked=sum(bool(r['cards']) for r in selected),url=selected[0]['source']))
    table('versions.tsv',summary)
    data=dict(issues=issues,cards=cards,cases=definitions,reports=read('reports.tsv'),results=read('results.tsv'))
    template=(HERE/'template.html').read_text()
    (HERE/'index.html').write_text(template.replace('__DATA__',fmt(data).replace('<',r'\u003c')))
    print('issues',len(issues),'cards',len(cards),'cases',len(cases),Counter(d['state'] for d in definitions),
          'steps',sum(d['steps_run'] for d in definitions),'linked issues',sum(r['linked'] for r in summary))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',type=Path,help='verify two new runs, without publishing')
    args=parser.parse_args()
    if args.check:
        db={d['case_id']:d for d in designs()}
        validate(db,args.check)
        print(Counter(d['state'] for d in db.values()))
    else:
        output(HERE/'proof')
