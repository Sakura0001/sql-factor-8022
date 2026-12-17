"""Build R5 machine-readable charset/collation inventory from historical + R5 evidence."""
import csv,json,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
HIST='work/evidence/R4/charset-collation.json'
R5='work/evidence/R5/charset/charset-all.json'
BOUND='work/evidence/R5/charset/charset-boundaries.json'

def load_steps(path):
    d=json.loads((B/path).read_text()); return d,{s['seq']:s for s in d['steps']}

def main():
    hist,hsteps=load_steps(HIST)
    r5,r5steps=load_steps(R5)
    bnd,bsteps=load_steps(BOUND)
    review=json.loads((B/'output/r5/inputs/inventory.json').read_text())
    h_charsets={row[0]:{'name':row[0],'description':row[1],'default_collation':row[2],'maxlen':row[3]}
                for row in hsteps[4]['rows']}
    h_collations=[]
    for row in hsteps[20]['rows']:
        h_collations.append({'name':row[0],'charset':row[1],'id':row[2],'is_default':row[3]=='Yes',
                             'is_compiled':row[4]=='Yes','sortlen':row[5],'pad_attribute':row[6],
                             'source':HIST,'source_seq':20})
    review_charsets={tuple(x) for x in review['character_sets']}
    review_collations={tuple(x) for x in review['collations']}
    hist_charsets={(x['name'],x['default_collation'],x['maxlen']) for x in h_charsets.values()}
    hist_collations={(x['name'],x['charset'],x['id'],x['pad_attribute']) for x in h_collations}
    char_sym=hist_charsets^review_charsets
    coll_sym=hist_collations^review_collations
    if char_sym or coll_sym:
        raise SystemExit(f'inventory mismatch charsets={len(char_sym)} collations={len(coll_sym)}')
    # R5 per-charset steps
    by={}
    for s in r5['steps']:
        label=s.get('label') or ''
        if ':' not in label: continue
        cs,kind=label.split(':',1)
        if cs in ('setup','enum'): continue
        by.setdefault(cs,{})[kind]=s
    charsets=[]
    for name in sorted(h_charsets):
        x=dict(h_charsets[name])
        steps=by.get(name,{})
        if any(k not in steps for k in ('connection','reset','create','insert','read','meta')):
            raise SystemExit('missing R5 steps for '+name)
        read=steps['read'].get('rows') or []
        meta=steps['meta'].get('rows') or []
        colls=[c['name'] for c in h_collations if c['charset']==name]
        x.update({
            'collations':colls,'collation_count':len(colls),
            'enumerable':True,
            'column_usable':steps['create'].get('errno')==0,
            'connection_usable':steps['connection'].get('errno')==0,
            'connection_errno':steps['connection'].get('errno'),
            'insert_ok':steps['insert'].get('errno')==0,
            'ascii_hex':read[0][0] if read else None,
            'char_length':read[0][1] if read else None,
            'octet_length':read[0][2] if read else None,
            'read_collation':read[0][3] if read else None,
            'metadata_column_type':meta[0][0] if meta else None,
            'metadata_charset':meta[0][1] if meta else None,
            'metadata_collation':meta[0][2] if meta else None,
            'source':HIST,'source_seq':4,
            'r5_run':R5,'r5_run_id':r5.get('run_id'),
            'r5_steps':{k:steps[k]['seq'] for k in ('connection','reset','create','insert','read','meta')},
        })
        charsets.append(x)
    boundary_steps=[]
    for s in bnd['steps']:
        boundary_steps.append({'seq':s['seq'],'label':s.get('label'),'sql':s.get('sql'),
                               'errno':s.get('errno'),'rows':s.get('rows'),
                               'expect_errno':s.get('expect_errno'),'expect_rows':s.get('expect_rows')})
    payload={
        'version':'8.0.22','build':hist.get('server',{}).get('mysqld_sha256'),
        'source_path':HIST,'source_charset_seq':4,'source_collation_seq':20,
        'cross_check':{'inventory_path':'output/r5/inputs/inventory.json',
                       'charsets':len(h_charsets),'collations':len(h_collations),
                       'charset_symmetric_difference':len(char_sym),
                       'collation_symmetric_difference':len(coll_sym),
                       'default_collations':sum(1 for c in h_collations if c['is_default'])},
        'r5_runs':{'charsets':{'path':R5,'run_id':r5.get('run_id')},
                   'boundaries':{'path':BOUND,'run_id':bnd.get('run_id')}},
        'charsets':charsets,'collations':h_collations,
        'boundary_tests':{'path':BOUND,'run_id':bnd.get('run_id'),'steps':boundary_steps},
    }
    out=B/'output/r5/charset-collation-inventory.json'
    out.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n')
    # TSVs
    cfields=['charset','description','default_collation','maxlen','collation_count','enumerable',
             'column_usable','connection_usable','connection_errno','insert_ok','ascii_hex','char_length',
             'octet_length','read_collation','metadata_column_type','metadata_charset','metadata_collation',
             'source','source_seq','r5_run','r5_run_id','r5_steps']
    with (B/'output/r5/charsets.tsv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=cfields,delimiter='\t',lineterminator='\n');w.writeheader()
        for x in charsets:
            y=dict(x); y['charset']=y.pop('name')
            w.writerow({k:(json.dumps(y[k],ensure_ascii=False,separators=(',',':')) if isinstance(y[k],dict) else y[k]) for k in cfields})
    cfields2=['name','charset','id','is_default','is_compiled','sortlen','pad_attribute','source','source_seq']
    with (B/'output/r5/collations.tsv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=cfields2,delimiter='\t',lineterminator='\n');w.writeheader()
        for x in h_collations: w.writerow({k:x[k] for k in cfields2})
    bfields=['seq','label','sql','errno','expect_errno','rows','expect_rows']
    with (B/'output/r5/charset-boundaries.tsv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=bfields,delimiter='\t',lineterminator='\n');w.writeheader()
        for x in boundary_steps:
            w.writerow({k:(json.dumps(x[k],ensure_ascii=False,separators=(',',':')) if isinstance(x[k],(list,dict)) else x[k]) for k in bfields})
    (B/'output/r5/inventory-crosscheck.txt').write_text(
        f"SHOW CHARACTER SET {HIST} 4 {len(h_charsets)} {len(review_charsets)} symmetric_difference {len(char_sym)}\n"
        f"SHOW COLLATION {HIST} 20 {len(h_collations)} {len(review_collations)} symmetric_difference {len(coll_sym)}\n"
        f"default collations: {sum(1 for c in h_collations if c['is_default'])}\n")
    print(json.dumps({'charsets':len(charsets),'collations':len(h_collations),
                      'connection_fail':[x['name'] for x in charsets if not x['connection_usable']],
                      'column_all_ok':all(x['column_usable'] for x in charsets),
                      'insert_all_ok':all(x['insert_ok'] for x in charsets),
                      'crosscheck':payload['cross_check']},ensure_ascii=False))
if __name__=='__main__': main()
