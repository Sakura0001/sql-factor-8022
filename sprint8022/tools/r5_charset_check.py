"""R5 validation: full charset/collation inventory, bidirectional search, R5 write evidence."""
import json,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B))
import lookup
inv_path='output/r5/charset-collation-inventory.json'
R5='work/evidence/R5/charset/charset-all.json'
BOUND='work/evidence/R5/charset/charset-boundaries.json'
def need(x,why):
    if not x: raise SystemExit('FAIL: '+why)
def load(p):
    d=json.loads((B/p).read_text()); return d,{s['seq']:s for s in d['steps']}
def main():
    inv=json.loads((B/inv_path).read_text())
    review=json.loads((B/'output/r5/inputs/inventory.json').read_text())
    h,hs=load('work/evidence/R4/charset-collation.json')
    r5,rs=load(R5); bd,bs=load(BOUND)
    need(len(inv['charsets'])==41 and len(inv['collations'])==272,'inventory counts')
    need(inv['cross_check']['charset_symmetric_difference']==0 and inv['cross_check']['collation_symmetric_difference']==0,'cross check')
    need({(x['name'],x['default_collation'],x['maxlen']) for x in inv['charsets']}=={tuple(x) for x in review['character_sets']},'charset set')
    need({(x['name'],x['charset'],x['id'],x['pad_attribute']) for x in inv['collations']}=={tuple(x) for x in review['collations']},'collation set')
    need(sum(1 for x in inv['collations'] if x['is_default'])==41,'default collations')
    # full bidirectional search, every name
    for c in inv['charsets']:
        q=lookup.query(c['name'],search=True)
        item=next((i for i in q['items'] if i.get('kind')=='charset' and i.get('name')==c['name']),None)
        need(item,f'charset search {c["name"]}')
        need(set(item['charset']['collations'])=={x['name'] for x in inv['collations'] if x['charset']==c['name']},f'charset collations {c["name"]}')
    for c in inv['collations']:
        q=lookup.query(c['name'],search=True)
        item=next((i for i in q['items'] if i.get('kind')=='collation' and i.get('name')==c['name']),None)
        need(item,f'collation search {c["name"]}')
        need(item['collation']['charset']==c['charset'],f'collation parent {c["name"]}')
    need(lookup.query('zzz_no_such_charset',search=True)['count']==0,'unknown charset')
    need(lookup.query('zzz_no_such_collation',search=True)['count']==0,'unknown collation')
    # R5 per-charset evidence and statuses
    fails=[]
    for c in inv['charsets']:
        st=c['r5_steps']
        con=rs[st['connection']]; cre=rs[st['create']]; ins=rs[st['insert']]; rd=rs[st['read']]; me=rs[st['meta']]
        need(con.get('errno')==c['connection_errno'],f'connection errno {c["name"]}')
        need((con.get('errno')==0)==c['connection_usable'],f'connection status {c["name"]}')
        need(cre.get('errno')==0 and c['column_usable'],f'create {c["name"]}')
        need(ins.get('errno')==0 and c['insert_ok'],f'insert {c["name"]}')
        need(rd.get('rows')==[[c['ascii_hex'],c['char_length'],c['octet_length'],c['read_collation']]],f'readback {c["name"]}')
        need(me.get('rows')==[[c['metadata_column_type'],c['metadata_charset'],c['metadata_collation']]],f'metadata {c["name"]}')
        need(c['ascii_hex'] in ('41','0041','4100','00000041') and c['char_length']==1,f'ascii {c["name"]}')
        need(all(s.get('errno_ok') is not False and s.get('rows_ok') is not False for s in (con,cre,ins,rd,me)),f'flags {c["name"]}')
        if not c['connection_usable']: fails.append((c['name'],c['connection_errno']))
    need(sorted(fails)==[(x,1231) for x in sorted(['ucs2','utf16','utf16le','utf32'])],f'connection failures {fails}')
    # boundary checks
    rows={s['label']:s for s in bd['steps']}
    need(rows['u4.read']['rows']==[['F09F9880',1,4,'utf8mb4_0900_ai_ci']],'utf8mb4 boundary')
    need(rows['u3.read']['rows']==[['E4B8AD',1,3,'utf8_general_ci']],'utf8 boundary')
    need(rows['u3.ins.emoji']['errno']==1366,'utf8 emoji reject')
    need(rows['gbk.read']['rows']==[['D6D0',1,2,'gbk_chinese_ci']],'gbk boundary')
    need(rows['gbk.ins.emoji']['errno']==1366,'gbk emoji reject')
    need(rows['gb18030.read']['rows']==[['😀','9439FC36',1,4,'gb18030_chinese_ci'],['中','D6D0',1,2,'gb18030_chinese_ci']],'gb18030 boundary')
    need(rows['latin1.read']['rows']==[['é','E9',1,1,'latin1_swedish_ci'],['€','80',1,1,'latin1_swedish_ci']],'latin1 boundary')
    need(rows['bin.meta']['rows']==[['varbinary(20)',None,None]],'binary metadata')
    need(rows['bin.read']['rows']==[['41',1,1,'binary'],['C3A9',2,2,'binary']],'binary readback')
    msg={'status':'PASS','charsets':41,'collations':272,'search_hits':'41/41 charsets, 272/272 collations',
         'connection_fail':fails,'column_ok':41,'insert_ok':41,'boundary':'utf8mb4/utf8/gbk/gb18030/latin1/binary',
         'r5_run':r5['run_id'],'boundary_run':bd['run_id']}
    (B/'output/r5/charset-check.txt').write_text(json.dumps(msg,ensure_ascii=False)+'\n')
    print(json.dumps(msg,ensure_ascii=False))
if __name__=='__main__': main()
