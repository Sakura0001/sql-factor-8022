"""R5 consistency checks for model guide, README, B4 facts, omissions, DDL gaps and links."""
import csv,json,re,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup
def need(x,why):
    if not x: raise SystemExit('FAIL: '+why)
def main():
    # B4 and omissions
    q=lookup.query('13-VARBINARY',branches=True,proof=False)
    b4=next(b for b in q['items'][0]['detail']['branches'] if b['branch_id']=='13-VARBINARY#B4')
    facts=' '.join((b4.get('claim_review') or {}).get('target_facts') or [])
    need('HEX 61' in facts and '6100' in facts and '6120' in facts and '长度 1' in facts and '长度 2' in facts and '尾空格' in facts and '1062' in facts,'B4 target facts')
    need('接受 a、a' not in facts,'B4 old lost-space phrase')
    wb=next(b for b in json.load(open(B/'work/13-VARBINARY.json'))['branches'] if b['branch_id']=='13-VARBINARY#B4')
    wf=' '.join((wb.get('claim_review') or {}).get('target_facts') or [])
    need('HEX 61' in wf and '6100' in wf and '6120' in wf and '尾空格' in wf and '1062' in wf and '接受 a、a' not in wf,'work B4 facts')
    om_b=' '.join(lookup.query('13-BINARY',branches=True)['items'][0]['detail'].get('omissions') or [])
    om_v=' '.join(lookup.query('13-VARBINARY',branches=True)['items'][0]['detail'].get('omissions') or [])
    need('未测：前缀索引' not in om_b and '未测：生成列' not in om_b,'BINARY omissions broad')
    need('未测：生成列' not in om_v,'VARBINARY omissions broad')
    need('唯一前缀索引' in om_b and '分区键' in om_b,'BINARY residual gaps')
    need('唯一前缀索引' in om_v and '分区键' in om_v,'VARBINARY residual gaps')
    # guide errors and real command regression
    for name in ('r4/model-usage-guide.md','r5/model-usage-guide.md'):
        g=(B/'output'/name).read_text()
        need('13/15.1-ALTER-TABLE#B1' not in g,f'guide wrong id {name}')
        need('15.1-ALTER-TABLE#B1' in g,f'guide correct id {name}')
        need('"INSERT ON DUPLICATE KEY UPDATE"' in g,f'guide ODKU query {name}')
        need('work/evidence/R2/dml-rest/r2-insert-odku.json#5' in g and 'work/evidence/R2/dml-rest/r2-insert-odku.json#6' in g,f'guide ODKU steps {name}')
        need('--factor' in g and 'charset-collation-inventory.json' in g,f'guide R5 entries {name}')
    need(lookup.query('15.1-ALTER-TABLE#B1')['count']==1,'guide ID lookup')
    q=lookup.query('INSERT ON DUPLICATE KEY UPDATE',proof=True,branches=True,citation='behavior',step_limit=500)
    stepkeys={(s['run'],s['seq']) for s in q['evidence']['steps']}
    need(('work/evidence/R2/dml-rest/r2-insert-odku.json',5) in stepkeys and ('work/evidence/R2/dml-rest/r2-insert-odku.json',6) in stepkeys,'guide ODKU evidence')
    critkeys={(s['run'],s['seq']) for s in q['evidence']['steps'] if s.get('is_criterion')}
    need(('work/evidence/R2/dml-rest/r2-insert-odku.json',5) in critkeys,'ODKU criterion 5')
    # README
    rd=(B/'README.md').read_text()
    need('其他 132 条' in rd and '其他 131 条' not in rd and '其余 131 项' not in rd,'README other count')
    need(('mysql-8022-sprint8022-r5.zip' in rd or 'mysql-8022-sprint8022-r6.zip' in rd) and 'delivery-r5.md' in rd and ('output/r5/model-usage-guide.md' in rd or 'output/r6/model-usage-guide.md' in rd),'README R5 links')
    # current conclusions must not retain old B4 phrase
    old=['唯一索引接受 a、a','a、a\\0、a 三行','a、a\\0、a 可共存']
    files=['output/branches.jsonl','output/catalog.jsonl','output/index.html','output/r4/binary-varbinary-factors.tsv','output/r4/binary-varbinary-factors.md','output/r3/retrieval-scenarios.md','output/r4/model-usage-guide.md','output/r5/model-usage-guide.md','output/r2/claim-review.tsv','output/r2/highfreq-review.tsv','output/delivery-citation-behavior.tsv']
    for f in files:
        p=B/f
        if p.is_file():
            s=p.read_text()
            for n in old: need(n not in s,f'old B4 phrase in {f}')
    # DDL gaps exact 11 and no erroneous CREATE LOGFILE GROUP
    gaps=list(csv.DictReader((B/'output/r5/ddl-gaps.tsv').open(),delimiter='\t'))
    expected=['15.1-ALTER-INSTANCE','15.1-ALTER-LOGFILE-GROUP','15.1-ALTER-SERVER','15.1-ALTER-TABLESPACE','15.1-CREATE-SERVER','15.1-CREATE-TABLESPACE','15.1-DROP-FUNCTION-LOADABLE','15.1-DROP-LOGFILE-GROUP','15.1-DROP-SERVER','15.1-DROP-SPATIAL-REFERENCE-SYSTEM','15.1-DROP-TABLESPACE']
    need([r['id'] for r in gaps]==expected,'DDL gap ids')
    need(all('无 behavior' in r['behavior_status'] for r in gaps),'DDL gap behavior status')
    need('15.1-CREATE-LOGFILE-GROUP' not in {r['id'] for r in gaps},'CREATE LOGFILE GROUP wrongly listed')
    cov=list(csv.DictReader((B/'output/r5/coverage-gaps.tsv').open(),delimiter='\t'))
    need(sum(1 for r in cov if r['category']=='DDL')==11,'coverage DDL gaps')
    amb=list(csv.DictReader((B/'output/r5/ambiguous-review.tsv').open(),delimiter='\t'))
    need(len(amb)==25 and sum(1 for r in amb if r['changed']=='yes')==7,'ambiguous report')
    auto=list(csv.DictReader((B/'output/r5/rule-auto-branches.tsv').open(),delimiter='\t'))
    need(len(auto)==323,'rule auto report')
    # Delivery links: relative links in delivery-r5 must resolve from output/
    dpath=B/'output/delivery-r5.md'
    if dpath.is_file():
        text=dpath.read_text()
        for m in re.finditer(r'\[[^\]]+\]\(([^)]+)\)',text):
            target=m.group(1).split('#')[0]
            if not target or target.startswith(('http:','https:','/')): continue
            p=(B/'output'/target).resolve()
            need(p.exists(),f'broken delivery-r5 link {target}')
    print(json.dumps({'status':'PASS','B4':'fixed','omissions':'narrowed','guide':'ID/ODKU/R5 entries verified',
                      'README':'132 and R5 links','DDL_gaps':11,'ambiguous':25,'rule_auto':323},ensure_ascii=False))
if __name__=='__main__': main()
