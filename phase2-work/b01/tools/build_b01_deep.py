import json, collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
A03=ROOT/'phase2-work/candidate-a03/sprint8022'
CAND=ROOT/'phase2-work/candidate-b01/sprint8022'
P=CAND/'phase2'
CLAIM_FILES={
 'T-INT':'T-type-int','T-DECIMAL':'T-type-decimal','T-DATE':'T-type-date','T-DATETIME':'T-type-datetime',
 'T-TIMESTAMP':'T-type-timestamp','T-CHAR':'T-type-char','T-BLOB':'T-type-blob','T-TEXT':'T-type-text','T-JSON':'T-type-json',
 'T-BINARY':'T-type-binary','T-VARBINARY':'T-type-varbinary'}
T_CLAIMS={
 'T-INT':['declaration-forms','signed-out-of-range-strict','invalid-text','context-generated-columns'],
 'T-DECIMAL':['declaration-forms','range-and-scale','out-of-range-strict','scale-padding','context-generated-columns'],
 'T-DATE':['declaration-forms','range','invalid-date-strict','context-generated-columns'],
 'T-DATETIME':['declaration-forms','range','above-max-strict','fraction-and-date-only','context-generated-columns'],
 'T-TIMESTAMP':['declaration-forms','range','above-max-strict','timezone-conversion','context-generated-columns'],
 'T-CHAR':['declaration-forms','trailing-space-and-overflow','comparison','pad-to-full-length','charset-binary-normalization','context-generated-columns'],
 'T-BLOB':['declaration-forms','content-and-lengths','size-limit','context-index-prefix','context-generated-columns'],
 'T-TEXT':['declaration-forms','content-and-lengths','size-limit','context-index-prefix','charset-binary-normalization','context-generated-columns'],
 'T-JSON':['declaration-forms','type-detection','invalid-json','storage-and-extract','context-restrictions','context-generated-columns'],
}
EXTRA_CLAIMS={
 'T-BINARY':['deep-len-m0-empty-and-overlong','deep-len-boundary-255','deep-len-boundary-256-rejected','deep-len-m4-overlong-strict','deep-len-m4-overlong-loose','deep-order-by-byte-order','deep-order-by-null-position','deep-idx-plain'],
 'T-VARBINARY':['deep-len-omitted-rejected','deep-len-m4-overlong-strict','deep-len-m4-overlong-loose','deep-len-boundary-65535-single-column','deep-idx-prefix-subpart'],
}
def read(p): return json.loads(Path(p).read_text())
def lines(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def main():
    sel=read(A03/'phase2/claims/selected-deep-claims.json')
    selected={c['claim_id']:c for c in sel['claims']}
    raw_cases=lines(A03/'phase2/deep/raw-cases.jsonl')
    case_index={(x['run_id'],x['case_id']):i for i,x in enumerate(raw_cases)}
    new_ids=[]
    def add_claim(pkg, short):
        cid=f'clm.{pkg}.{short}'
        if cid in selected: return
        src=ROOT/'claims/8022'/f'{pkg}.json'; data=read(src)
        c=next(x for x in data['claims'] if x['claim_id']==cid)
        ev=(c.get('evidence') or [])+(c.get('contrary_evidence') or [])
        steps=[]
        for e in ev:
            steps.append(dict(e))
        for e in steps:
            key=(e.get('run_id'),e.get('case_id'))
            if key not in case_index:
                cpath=ROOT/'evidence/mysql-8.0.22'/c['package']/e['run_id']/'cases.jsonl'
                found=None
                with cpath.open() as fh:
                    for line in fh:
                        obj=json.loads(line)
                        if obj.get('case_id')==e.get('case_id'):
                            found=obj; break
                if found is None: raise SystemExit('raw case not found '+str(cpath)+' '+str(e.get('case_id')))
                idx=len(raw_cases); case_index[key]=idx
                raw_cases.append({'source_file':'phase2/deep/raw-cases.jsonl','original_project_path':str(cpath.relative_to(ROOT)),'run_id':e['run_id'],'case_id':e['case_id'],'case':found})
            e['raw_case_ref']={'path':'phase2/deep/raw-cases.jsonl','index':case_index[key]}
        selected[cid]={
         'claim_id':cid,'package':c.get('package'),'source_file':'phase2/claims/selected-deep-claims.json','original_project_path':str(src.relative_to(ROOT)),
         'statement':c.get('statement'),'conditions':c.get('conditions'),'status':c.get('status'),'declared_status':c.get('declared_status'),
         'independent_criterion':c.get('independent_criterion'),'criterion_note':c.get('criterion_note'),'conflict_basis':c.get('conflict_basis'),
         'scope':c.get('scope'),'source_evidence_count':len(ev),'selected_evidence_count':len(steps),
         'selection_note':'all evidence steps for this selected B01 claim','steps':steps}
        new_ids.append(cid)
    for t,shorts in T_CLAIMS.items():
        for short in shorts: add_claim(CLAIM_FILES[t],short)
    for t,shorts in EXTRA_CLAIMS.items():
        for short in shorts: add_claim(CLAIM_FILES[t],short)
    # preserve A03 claim order then append new in insertion order
    ordered=[c for c in sel['claims']] + [selected[cid] for cid in new_ids]
    out={'target':'8.0.22','build':sel['build'],'provenance_note':sel.get('provenance_note'),
         'selection_note':'A03 selected claims plus B01 claims for 9 types and BINARY/VARBINARY E-review matches; statements/status copied unchanged. DATE/DATETIME lower-bound conflict claims are cited as unpackaged notes, not promoted.',
         'claims':ordered}
    (P/'claims/selected-deep-claims.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    with (P/'deep/raw-cases.jsonl').open('w') as fh:
        for x in raw_cases: fh.write(json.dumps(x,ensure_ascii=False)+'\n')
    print('claims',len(ordered),'new',len(new_ids),'raw cases',len(raw_cases),'new raw',len(raw_cases)-len(lines(A03/'phase2/deep/raw-cases.jsonl')))
if __name__=='__main__': main()
