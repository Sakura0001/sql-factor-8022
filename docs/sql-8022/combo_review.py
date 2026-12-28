"""Review historical evidence, emitting only references and result classifications."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
import review_environment, review_compound, review_maintenance

ROOT = Path(__file__).resolve().parents[2]
FOLDER = 'docs/sql-8022/core/combinations'
EXCLUDED = {'15.7-'+name for name in (
    'ALTER-USER CREATE-ROLE CREATE-USER DROP-ROLE DROP-USER GRANT RENAME-USER REVOKE '
    'SET-DEFAULT-ROLE SET-PASSWORD SET-ROLE SHOW-CREATE-USER SHOW-GRANTS SHOW-PRIVILEGES').split()}


@lru_cache(None)
def history(path):
    source = ROOT/'sprint8022'/path
    assert source.resolve().is_relative_to(ROOT/'sprint8022/work/evidence')
    data = json.loads(source.read_text(encoding='utf8'))
    assert data['server']['version']=='8.0.22'
    return {s['seq']:s for s in data['steps']}


def save(path,lines):
    path.parent.mkdir(parents=True,exist_ok=True)
    payload = '\n'.join(lines)+'\n'
    if not path.exists() or path.read_text(encoding='utf8')!=payload:
        path.write_text(payload,encoding='utf8')


def encode(row):
    return json.dumps(row,ensure_ascii=False)


def render(catalog, prior, supplements):
    notes = {}
    for module in [review_compound,review_maintenance,review_environment]:
        assert not notes.keys() & module.NOTES.keys()
        notes.update(module.NOTES)
    entries={r['id']:r for r in catalog if r['kind']=='statement'}
    assert entries.keys()-prior.keys()-EXCLUDED == notes.keys()
    indexes,checked,branches,summary = [],{},[],{}
    home=['# 复合语句、管理、复制与工具','',
          '本批逐支核对历史步骤、原始等级和组合判据。A/B 实测只覆盖所链接用例的具体条件。没有运行复制、插件变更或实例管理动作。用户及权限管理不在本轮范围。','',
          '[语句总表](../../README.md) · [分支索引](branches.jsonl) · [审查方法](assessment.md)','',
          '| 主题 | 原分支 | 关联实测组 |','|---|---:|---:|']
    allrefs=set()
    for sid,(condition,plan,details) in notes.items():
        entry=entries[sid]
        assert len(entry['branches'])==len(details) and len(details)==len(set(details)),sid
        linked=supplements.get(sid,[])
        local=f'topics/{sid}.md'
        lines=['# '+entry['name'],'',f'[{sid}](../README.md) · MySQL 8.0.22','',
               '## 条件与组合检查','',condition,'',plan,'','## 相关独立用例','']
        for c in linked:
            status='两轮实测通过' if c['executed'] else '候选'
            lines.append(f"- [{c['title']}](../../../simple-cases/{c['case_id']}.md) · {status}")
        if not linked:
            lines.append('仅审查历史证据与测试设计，未新增实机结论。')
        lines+=['','## 原分支复核','','步骤按原始运行和 seq 查找。表内返回码统计包含初始化和回读，不能据此推导每项行为已验证。','']
        for i,(b,detail) in enumerate(zip(entry['branches'],details),1):
            key=b['branch_id']
            assert key==f'{sid}#B{i}' and detail.strip()
            criteria=(b.get('claim_review') or {}).get('criteria_steps',[])
            refs={(e['run'],n) for e in b['evidence'] for n in e['seq']}
            responses=[history(path)[n] for path,n in sorted(refs)]
            allrefs.update(refs)
            for ref in criteria:
                assert (ref['run'],ref['seq']) in refs
                s=history(ref['run'])[ref['seq']]
                if b['citation']=='behavior':
                    fields=[f for f in ('rows','errno') if s.get('expect_'+f) is not None]
                    assert fields and all(s[f+'_ok'] for f in fields),key
            if b['citation']=='behavior':
                assert criteria and not b['claim_review'].get('invalidated')
            counts=Counter(str(r.get('errno','无返回码')) for r in responses)
            paths={path:sorted(n for p,n in refs if p==path) for path in sorted({p for p,n in refs})}
            branches.append(dict(branch_id=key,citation=b['citation'],criteria_steps=criteria,history=paths,
                                 responses=counts,scope=condition,gap=detail,next_check=plan))
            lines += [f"### B{i} · {b['citation']}",'',detail,'',
                      f"原判据 {len(criteria)} 项，历史引用去重 {len(refs)} 步。"+('返回码分布 '+encode(counts) if counts else '无历史步骤。'),'']
            for path,seq in paths.items():
                lines.append(f"- `{path}` · "+', '.join(map(str,seq)))
            lines.append('')
        save(ROOT/FOLDER/local,lines)
        checked[sid]=dict(batch='combinations',status='document_checked',conditions=condition,
                          topic_path=FOLDER+'/'+local,branches_path=FOLDER+'/branches.jsonl',
                          review_path=FOLDER+'/assessment.md',gaps=details)
        indexes.append(dict(id=sid,name=entry['name'],version='8.0.22',path=local,status='document_checked',
                            conditions=condition,combination=plan,gaps=details))
        summary[sid]=dict(conditions=condition,combination=plan,notes=details,path=FOLDER+'/'+local)
        home.append(f"| [{entry['name']}]({local}) | {len(details)} | {sum(c['executed'] for c in linked)} |")
    assert len(branches)==325
    save(ROOT/FOLDER/'README.md',home)
    save(ROOT/FOLDER/'branches.jsonl',list(map(encode,branches)))
    save(ROOT/FOLDER/'index.jsonl',list(map(encode,indexes)))
    save(ROOT/FOLDER/'assessment.md',['# 审查说明','',
          f"本批 {len(checked)} 主题、{len(branches)} 分支，按运行路径和序号去重共 {len(allrefs)} 步。"
          "复合语句 20 主题、维护与工具 17 主题、复制及依赖环境的操作 32 主题。",'',
          '逐支对照原 ID、证据分类、判据和历史响应。每个主题列条件、组合设计及分支缺口。阅读状态仅指文档审查，未变更 R6 绑定。维护命令的结果行和语句返回码分别判断。','',
          '各等级的原分支数量为 '+encode(Counter(b['citation'] for b in branches))+'。关联实测按主题展示，跨主题用例应按 case_id 去重。','',
          '[本批目录](README.md) · [实测用例](../../simple-cases/README.md)'])
    save(ROOT/'breadth-8022/tools/fixtures/combo-review.json',[encode(summary)])
    return checked
