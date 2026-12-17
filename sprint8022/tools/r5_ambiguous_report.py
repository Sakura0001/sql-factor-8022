"""R5 report: 25 same-SQL/multiple-return-code branches and remaining rule-source branches."""
import csv,json
from pathlib import Path
B=Path(__file__).resolve().parents[1]
notes={
 '13-SMALLINT#B6':'已区分默认 1690 与 NO_UNSIGNED_SUBTRACTION 下返回 -1；保留',
 '13-INT#B6':'已补严格 1264/数据保持 [-1,5] 与非严格成功裁剪为 [0,5] 的判据',
 '13-BIGINT#B7':'已区分严格 ALTER 1264 与非严格成功裁剪',
 '13-DECIMAL#B7':'已区分严格 1366 与非严格 0.00；另含建表/科学计数法事实',
 '13-DOUBLE#B7':'已区分严格 1265 与非严格 0.0/饱和',
 '13-DATETIME#B3':'已区分严格 1292、仅 STRICT_TRANS_TABLES 与 sql_mode 空',
 '13-BLOB#B6':'已区分严格 1406 与非严格 n mod 256',
 '13-BLOB#B7':'已补严格/非严格与非法字节的具体结果、列类型变化',
 '13-TEXT#B6':'已区分严格 1406 与非严格截断',
 '13-ENUM#B2':'已区分严格 1265 与非严格写入 0/zz',
 '13-ENUM#B3':'已区分严格 0/4 与非严格 4 空串',
 '13-SET#B1':'已区分严格/非严格、未知成员与重复',
 '13-SET#B4':'已区分严格删除失败 1265 与非严格降为 a',
 '15.1-ALTER-TABLE#B1':'已补首次添加成功/重复 1060 的条件与读回',
 '15.1-ALTER-TABLE#B19':'已补 sql_require_primary_key 模式差异与 3750',
 '15.1-ALTER-TABLE-PARTITION#B5':'已补越界 1737、结构 1736、缺分区 1735、缺表 1146 与交换读回',
 '15.1-CREATE-TABLE-LIKE#B8':'已补 0/1050/1064/1146 的条件与元数据读回',
 '15.1-DROP-INDEX#B7':'已区分删除前 1062 与删除后成功；ALGORITHM 变化',
 '15.1-DROP-PROCEDURE#B5':'已区分首次成功、不存在 1305、IF EXISTS 0+Note',
 '15.1-DROP-FUNCTION-STORED#B5':'已区分首次成功、不存在 1305、IF EXISTS 0+Note',
 '15.1-DROP-TRIGGER#B7':'已区分删除前后触发器效果与 1360',
 '15.2-HANDLER#B5':'已区分别名 h 成功与表名 t 1109',
 '15.2-LOAD-DATA#B6':'已区分 local_infile ON/OFF 3948 与重复键 1062',
 '15.2-LOAD-XML#B7':'已区分 file/load local 3948 与 IGNORE 1 LINES',
 '15.2-WITH-RECURSIVE#B3':'已补严格 1406、非严格截断、CAST CHAR(20) 三路径',
}
def refs(xs): return ','.join(f"{x['run']}#{x['seq']}" for x in (xs or []))
def main():
    focus=json.loads((B/'output/r5/inputs/focus.json').read_text())
    by={}
    for line in (B/'output/branches.jsonl').read_text().splitlines():
        d=json.loads(line)
        for b in d['branches']: by[b['branch_id']]=b
    rows=[]
    for x in focus['ambiguous']:
        b=by[x['branch']]; cr=b.get('claim_review') or {}
        cur=json.dumps(cr.get('target_facts') or [],ensure_ascii=False)
        old=json.dumps(x['facts'],ensure_ascii=False)
        rows.append({'branch_id':x['branch'],'statement':x['statement'],'errno_codes':','.join(map(str,x['errno'])),
                     'old_facts':old,'current_facts':cur,'changed':'yes' if old!=cur else 'no',
                     'criteria_refs':refs(cr.get('criteria_steps')),'assessment':notes.get(x['branch'],''),
                     'source':cr.get('source',''),'citation':b.get('citation','')})
    with (B/'output/r5/ambiguous-review.tsv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
    md=['# R5 同 SQL 多返回码分支复核','',f'共 {len(rows)} 项；changed={sum(1 for r in rows if r["changed"]=="yes")}。','',
        '| branch | errno | changed | assessment |','|---|---|---|---|']
    for r in rows: md.append(f"| `{r['branch_id']}` | {r['errno_codes']} | {r['changed']} | {r['assessment']} |")
    (B/'output/r5/ambiguous-review.md').write_text('\n'.join(md)+'\n')
    auto=[]
    for line in (B/'output/branches.jsonl').read_text().splitlines():
        d=json.loads(line)
        for b in d['branches']:
            cr=b.get('claim_review') or {}
            if cr.get('source')=='rule' and b.get('citation')=='behavior':
                auto.append({'branch_id':b['branch_id'],'entry_id':d['id'],'citation':b.get('citation'),
                             'form':b.get('form',''),'target_facts':' | '.join(cr.get('target_facts') or []),
                             'criteria_refs':refs(cr.get('criteria_steps')),
                             'scope_note':'仅证明所列 SQL 在记录条件下的执行结果，不外推为通用语法结论'})
    with (B/'output/r5/rule-auto-branches.tsv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(auto[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(auto)
    print(json.dumps({'ambiguous':len(rows),'changed':sum(1 for r in rows if r['changed']=='yes'),
                      'rule_auto':len(auto)},ensure_ascii=False))
if __name__=='__main__': main()
