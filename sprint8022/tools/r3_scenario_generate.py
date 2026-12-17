"""Generate R3 scenario TSV and Markdown from output/r3/scenarios.json."""
import csv,json
from pathlib import Path
B=Path(__file__).resolve().parents[1]
R=B/'output/r3'
def refs(xs):
    return ','.join(f"{x['run']}#{x['seq']}" for x in (xs or []))
def main():
    src=json.loads((R/'scenarios.json').read_text())
    by={}
    for line in (B/'output/branches.jsonl').read_text().splitlines():
        d=json.loads(line)
        for b in d['branches']: by[b['branch_id']]=b
    rows=[]
    md=['# MySQL 8.0.22 用户视角检索样例（R3）','',
        '本文件与 `output/r3/retrieval-scenarios.tsv` 由同一份结构化来源 `output/r3/scenarios.json` 生成。',
        'SQL 步骤按顺序可在空白、一次性、核准确认的 MySQL 8.0.22 隔离实例中执行；R3 运行与步号见每例。','']
    for sc in src['scenarios']:
        steps=sc.get('steps') or []
        if steps:
            script=[]
            for i,s in enumerate(steps,1):
                script.append(f"-- {i} {s.get('label','')}")
                script.append(s['sql'].rstrip(';')+';')
            candidate_sql='\n'.join(script)
            candidate_sql_tsv='; '.join(x['sql'].rstrip(';') for x in steps)+';'
        else:
            candidate_sql=sc.get('sql_script','')
            candidate_sql_tsv=candidate_sql
        refs_list=[]
        for bid in sc.get('branch_ids') or []:
            b=by.get(bid) or {}
            for x in (b.get('claim_review') or {}).get('criteria_steps') or []:
                r=f"{x['run']}#{x['seq']}"
                if r not in refs_list: refs_list.append(r)
        errors=[f"{s['label']}=>{s['expect_errno']}" for s in steps if s.get('expect_errno') not in (None,0)]
        step_map=json.dumps(sc.get('step_map') or {},ensure_ascii=False,separators=(',',':'))
        row=dict(id=sc['id'],user_question=sc.get('user_question',''),
                 entry_ids=';'.join(sc.get('entry_ids') or []),
                 branch_ids=';'.join(sc.get('branch_ids') or []),
                 variation_directions=sc.get('variation_directions',''),
                 candidate_sql=candidate_sql_tsv,
                 applicable_conditions=sc.get('applicable_conditions',''),
                 verified_result=sc.get('result_summary',''),
                 expected_errors=';'.join(errors) or ('无执行（版本排除）' if sc.get('mode')=='version_exclusion' else '无执行（环境受限）' if sc.get('mode')=='environment_candidate' else '无'),
                 evidence_refs=','.join(refs_list),
                 r3_run=sc.get('run',''),
                 r3_run_id=sc.get('run_id',''),
                 step_map=step_map,
                 gaps=sc.get('gaps',''),
                 cleanup=sc.get('cleanup',''),
                 lookup_command=sc.get('lookup_command',''),
                 mode=sc.get('mode',''))
        rows.append(row)
        md += [f"## {sc['id']} {sc.get('user_question','')}", '',
               f"- 条目：`{row['entry_ids']}`；可引用分支：`{row['branch_ids']}`",
               f"- 变化方向：{row['variation_directions']}",
               f"- 适用条件：{row['applicable_conditions']}",
               f"- 可引用结果：{row['verified_result']}",
               f"- 预期错误码：{row['expected_errors']}",
               f"- 分支判据：{row['evidence_refs']}",
               f"- R3 独立运行：`{row['r3_run']}`；run_id：`{row['r3_run_id']}`；步号映射：`{row['step_map']}`",
               f"- 缺口/限制：{row['gaps']}",
               f"- 清理/隔离策略：{row['cleanup']}",
               f"- 检索命令：`{row['lookup_command']}`", '']
        if sc.get('mode')=='run':
            md += ['```sql', candidate_sql, '```', '']
        else:
            md += ['```sql', candidate_sql, '```', '']
    fields=list(rows[0].keys())
    with (R/'retrieval-scenarios.tsv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields,delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
    (R/'retrieval-scenarios.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    print(json.dumps({'tsv':str((R/'retrieval-scenarios.tsv').relative_to(B)),'md':str((R/'retrieval-scenarios.md').relative_to(B)),'scenarios':len(rows)},ensure_ascii=False))
if __name__=='__main__': main()
