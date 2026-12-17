import json, collections
from pathlib import Path
ROOT=Path.cwd()
CAND=ROOT/'phase2-work/candidate-a02/sprint8022'
P2=CAND/'phase2'
(P2/'claims').mkdir(parents=True,exist_ok=True)
(P2/'deep').mkdir(parents=True,exist_ok=True)

# claim_id -> selected step_ids. None means all evidence steps.
SEL={
 'T-BINARY': {
  'clm.T-type-binary.declaration-forms':None,
  'clm.T-type-binary.deep-input-empty':None,
  'clm.T-type-binary.deep-input-embedded-zero-real':None,
  'clm.T-type-binary.deep-input-space':None,
  'clm.T-type-binary.deep-input-trailing-zero-three':None,
  'clm.T-type-binary.deep-gen-metadata-column-type-extra':None,
  'clm.T-type-binary.deep-unique-padding-collision':None,
  'clm.T-type-binary.deep-trg-gencol-read-new-stored-conflict':None,
 },
 'T-VARBINARY': {
  'clm.T-type-varbinary.declaration-forms':None,
  'clm.T-type-varbinary.deep-compare-unpadded-values':None,
  'clm.T-type-varbinary.deep-input-trailing-zero-three':None,
  'clm.T-type-varbinary.deep-len-m0-empty-and-overlong':None,
  'clm.T-type-varbinary.deep-unique-distinct-length-accepted':None,
  'clm.T-type-varbinary.deep-gen-metadata-column-type-extra':None,
 },
 'T-VARCHAR': {
  'clm.T-type-varchar.declaration-forms':None,
  'clm.T-type-varchar.trailing-space-and-overflow':None,
  'clm.T-type-varchar.length-functions':None,
  'clm.T-type-varchar.no-pad-comparison':None,
  'clm.T-type-varchar.context-index-unique':None,
  'clm.T-type-varchar.context-generated-columns':None,
 },
 'F-SUBSTRING': {
  'clm.F-str-substring.unit-model':[
    'cas.F-str-substring.grid-binary-5.0001.s03',
    'cas.F-str-substring.grid-binary-5.0017.s03',
    'cas.F-str-substring.grid-binary-5.0021.s03','cas.F-str-substring.grid-binary-5.0021.s04','cas.F-str-substring.grid-binary-5.0021.s05',
    'cas.F-str-substring.grid-binary-5.0033.s03',
    'cas.F-str-substring.grid-binary-5.0025.s03','cas.F-str-substring.grid-binary-5.0037.s03','cas.F-str-substring.grid-binary-5.0041.s03',
    'cas.F-str-substring.grid-varbinary-5.0081.s03','cas.F-str-substring.grid-varbinary-5.0081.s04',
    'cas.F-str-substring.grid-varbinary-5.0085.s03','cas.F-str-substring.grid-varbinary-5.0085.s04','cas.F-str-substring.grid-varbinary-5.0085.s05',
    'cas.F-str-substring.grid-varchar-5-utf8mb4.0137.s03','cas.F-str-substring.grid-varchar-5-utf8mb4.0137.s04','cas.F-str-substring.grid-varchar-5-utf8mb4.0137.s05',
    'cas.F-str-substring.grid-varchar-5-utf8mb4.0145.s03','cas.F-str-substring.grid-varchar-5-utf8mb4.0145.s04',
    'cas.F-str-substring.grid-varchar-5-utf8mb4.0149.s03','cas.F-str-substring.grid-varchar-5-utf8mb4.0149.s05',
  ],
  'clm.F-str-substring.syntax-equivalence':[
    'cas.F-str-substring.grid-binary-5.0001.s03','cas.F-str-substring.grid-binary-5.0001.s04',
    'cas.F-str-substring.grid-binary-5.0021.s03','cas.F-str-substring.grid-binary-5.0021.s04',
    'cas.F-str-substring.grid-binary-5.0025.s03','cas.F-str-substring.grid-binary-5.0025.s04',
    'cas.F-str-substring.grid-varchar-5-utf8mb4.0137.s03','cas.F-str-substring.grid-varchar-5-utf8mb4.0137.s04',
  ],
  'clm.F-str-substring.alias-equivalence':[
    'cas.F-str-substring.alias-substr-varbinary-5.0201.s03','cas.F-str-substring.alias-substr-varbinary-5.0202.s03',
    'cas.F-str-substring.alias-substr-varchar-5-utf8mb4.0209.s03','cas.F-str-substring.alias-substr-varchar-5-utf8mb4.0210.s03',
    'cas.F-str-substring.alias-mid-varbinary-5.0225.s03','cas.F-str-substring.alias-mid-varbinary-5.0226.s03',
    'cas.F-str-substring.alias-mid-varchar-5-utf8mb4.0233.s03','cas.F-str-substring.alias-mid-varchar-5-utf8mb4.0234.s03',
  ],
  'clm.F-str-substring.null-length-returns-null':[
    'cas.F-str-substring.ext-null-length-binary-5.2112.s03','cas.F-str-substring.ext-null-length-binary-5.2112.s04',
    'cas.F-str-substring.ext-null-length-varchar-5-utf8mb4.2146.s03','cas.F-str-substring.ext-null-length-varchar-5-utf8mb4.2146.s04',
  ],
  'clm.F-str-substring.trailing-zero-byte-selected':[
    'cas.F-str-substring.ext-trailing-zero-binary-5.2106.s03','cas.F-str-substring.ext-trailing-zero-binary-5.2106.s04',
    'cas.F-str-substring.ext-trailing-zero-varbinary-5.2123.s03','cas.F-str-substring.ext-trailing-zero-varbinary-5.2123.s04',
    'cas.F-str-substring.ext-trailing-zero-varchar-5-utf8mb4.2140.s03','cas.F-str-substring.ext-trailing-zero-varchar-5-utf8mb4.2140.s04',
  ],
  'clm.F-str-substring.padding-affects-tail':[
    'cas.F-str-substring.grid-binary-5.0021.s03','cas.F-str-substring.grid-binary-5.0021.s04',
    'cas.F-str-substring.grid-varbinary-5.0085.s03','cas.F-str-substring.grid-varbinary-5.0085.s04',
  ],
 },
 'O-trigger': {
  'clm.O-trigger-read-new-gen.control-new-b':None,
  'clm.O-trigger-read-new-gen.new-g-allowed':None,
 },
}
claim_files={'T-BINARY':'claims/8022/T-type-binary.json','T-VARBINARY':'claims/8022/T-type-varbinary.json','T-VARCHAR':'claims/8022/T-type-varchar.json','F-SUBSTRING':'claims/8022/F-str-substring.json','O-trigger':'claims/8022/O-trigger-read-new-gen.json'}
selected_claims=[]; raw_cases=[]; case_index={}; step_ids=set(); totals=collections.Counter()
for group, mapping in SEL.items():
    src=ROOT/claim_files[group]
    data=json.load(open(src))
    by={c['claim_id']:c for c in data['claims']}
    for cid, want in mapping.items():
        c=by[cid]
        ev=(c.get('evidence') or [])+(c.get('contrary_evidence') or [])
        # keep unique step objects in file order
        seen=set(); selected=[]
        for e in ev:
            sid=e.get('step_id')
            if sid in seen: continue
            if want is not None and sid not in want: continue
            seen.add(sid); selected.append(e)
        if want is not None:
            missing=set(want)-set(seen)
            if missing: raise SystemExit('missing selected steps '+cid+' '+str(missing))
        claim={
          'claim_id':cid,'package':c.get('package'),'source_file':'phase2/claims/selected-deep-claims.json','original_project_path':str(src.relative_to(ROOT)),
          'statement':c.get('statement'),'conditions':c.get('conditions'),
          'status':c.get('status'),'declared_status':c.get('declared_status'),
          'independent_criterion':c.get('independent_criterion'),'criterion_note':c.get('criterion_note'),
          'conflict_basis':c.get('conflict_basis'),'scope':c.get('scope'),
          'source_evidence_count':len(ev),'selected_evidence_count':len(selected),
          'selection_note': 'all evidence steps' if want is None else 'selected a representative subset; original claim preserved at source_file',
          'steps':selected,
        }
        selected_claims.append(claim); totals[group]+=len(selected)
        # extract raw cases
        for e in selected:
            cidcase=e.get('case_id'); run=e.get('run_id'); pkg=c.get('package')
            key=(run,cidcase)
            if key in case_index: continue
            cpath=ROOT/'evidence/mysql-8.0.22'/pkg/run/'cases.jsonl'
            found=None
            if cpath.is_file():
                with cpath.open() as fh:
                    for line in fh:
                        obj=json.loads(line)
                        if obj.get('case_id')==cidcase:
                            found=obj; break
            if found is None:
                raise SystemExit('raw case not found '+str(cpath)+' '+str(cidcase))
            idx=len(raw_cases)
            case_index[key]=idx
            raw_cases.append({'source_file':'phase2/deep/raw-cases.jsonl','original_project_path':str(cpath.relative_to(ROOT)),'run_id':run,'case_id':cidcase,'case':found})
        for e in selected:
            e['raw_case_ref']={'path':'phase2/deep/raw-cases.jsonl','index':case_index[(e.get('run_id'),e.get('case_id'))]}
out={'target':'8.0.22','build':'e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c',
     'provenance_note':'Copied from the project-readonly deep library claims/8022 and evidence/mysql-8.0.22; original paths are recorded per claim/case.',
     'selection_note':'Selected claims and evidence steps used by Phase2 A02; statements/status are copied unchanged. Unused steps/cases are omitted.',
     'claims':selected_claims}
(P2/'claims/selected-deep-claims.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
with (P2/'deep/raw-cases.jsonl').open('w') as fh:
    for x in raw_cases: fh.write(json.dumps(x,ensure_ascii=False)+'\n')
print('claims',len(selected_claims),'steps',sum(totals.values()),'raw cases',len(raw_cases),'per group',dict(totals))
