"""Refresh final diagnostic links without modifying the original review."""
from collections import Counter
import csv
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / 'reviews/diagnostics-review-8022'


def main():
    con = sqlite3.connect(f"file:{ROOT}/build/kb-8022.sqlite?mode=ro", uri=True)
    with (DIR/'review.tsv').open(encoding='utf8') as source:
        original = list(csv.DictReader(source,delimiter='\t'))
    with (ROOT/'reviews/audit-8022-20261213/diagnostics.tsv').open(encoding='utf8') as source:
        audit = list(csv.DictReader(source,delimiter='\t'))
    if Counter(x['case_id'] for x in original)!=Counter(x['case_id'] for x in audit):
        raise ValueError("诊断复核表与原始清单不一致")
    results = []
    for item in original:
        cid = item['case_id']
        run, state = con.execute('SELECT run_id,terminal_state FROM v_results WHERE case_id=?',(cid,)).fetchone()
        steps = con.execute('SELECT step_id,sql,errno,verdict,diagnostics_json FROM v_steps '
                            "WHERE case_id=? AND phase NOT IN ('reset','cleanup','session') ORDER BY seq",(cid,)).fetchall()
        checks = [dict(step=s,sql=q,errno=n,verdict=v,diagnostics=json.loads(d)) for s,q,n,v,d in steps]
        if not checks:
            raise ValueError(cid)
        note = "按最新运行核验，旧说明仅对应历史运行。"
        if '.context-foreign-key.' in cid:
            if checks[0]['errno']!=0 or checks[1]['errno'] not in (1170,1252,3152) or checks[1]['verdict']!='match':
                raise ValueError(f"{cid} 子表声明判据变动，请重新复核")
            note = "父表声明成功，子表外键声明在 s02 被拒。仅适用该父表索引与子列定义，未隔离唯一原因。"
        results.append([item['package'],cid,item['最新run_id'],item['最新终态'],run,state,
                        ','.join(str(s['errno']) for s in checks if s['errno']),note,json.dumps(checks,ensure_ascii=False)])
    with (DIR/'final-status.tsv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(['package','case_id','historical_run','historical_state','run_id','terminal_state','errors','scope','steps_json'])
        w.writerows(results)
    print(dict(Counter(r[5] for r in results)))


if __name__=='__main__':
    main()
