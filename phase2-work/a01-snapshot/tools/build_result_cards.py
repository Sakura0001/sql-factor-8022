import json, hashlib
from pathlib import Path
ROOT=Path.cwd(); CAND=ROOT/'phase2-work/candidate/sprint8022'; P2=ROOT/'phase2-work'
records={json.loads(x)['id']:json.loads(x) for x in (CAND/'phase2/records.jsonl').read_text().splitlines() if x.strip()}
sel=json.loads((CAND/'phase2/claims/selected-deep-claims.json').read_text())
claims={c['claim_id']:c for c in sel['claims']}
val=json.loads((CAND/'output/p2/reverse-validation.json').read_text())
g1=json.loads((CAND/'output/p2/g1-checks.json').read_text())

def write(card,obj):
    d=P2/card; d.mkdir(exist_ok=True)
    (d/'result.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')

def base(task,deps,sources,changes,evidence,verification,untested,acceptance=None,notes=''):
    return {'task_id':task,'wave':'A','status':'done','target':'8.0.22','dependencies':deps,
            'sources':sources,'changes':changes,'evidence':evidence,'acceptance':acceptance or {},
            'verification':verification,'untested_reasons':untested,'notes':notes}

# S01
baseline=json.loads((ROOT/'docs/phase2-8022/baseline.json').read_text())
hashes={}
for rel,sha in baseline['sha256'].items():
    p=ROOT/rel; h=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
    hashes[rel]={'expected':sha,'actual':h,'match':h==sha}
examples=json.loads(Path('/tmp/p2_s01_examples.json').read_text())
baseline_cmds=['python3 -B docs/phase2-8022/check.py','python3 -B tools/check.py','python3 -B tools/lint_work.py','python3 -B tools/r6_run_reverse.py','python3 -B tools/r6_cli_checks.py','python3 -B tools/r6_doc_check.py','python3 -B tools/r4_proof_flags.py','python3 -B tools/r4_binary_factor_check.py','python3 -B tools/r3_evidence_coverage.py','python3 -B tools/r1_cli_checks.py','python3 -B tools/r1_question_checks.py','python3 -B tools/r1_negative.py','python3 -B tools/r2_filter_checks.py','python3 -B tools/r2_classify_negative.py','python3 -B tools/r2_scenario_checks.py','python3 -B tools/r3_scenario_checks.py','python3 -B tools/r4_scenario_checks.py','python3 -B tools/r4_scenario_negative.py','python3 -B tools/r4_replay_negative.py','python3 -B tools/r5_charset_check.py','python3 -B tools/r5_factor_check.py']
write('S01',base('S01',[],[
    {'path':'mysql-8022-sprint8022-r6.zip','role':'read-only baseline'},
    {'path':'docs/phase2-8022/baseline.json','role':'hashes and R6 counts'},
    {'path':'reviews/deepseek-loop/R6-77f2be41b546/quickstart.md','role':'R6 seven examples'},
    {'path':'phase2-work/baseline-r6/sprint8022','role':'unpacked baseline copy'},
    {'path':'phase2-work/candidate/sprint8022','role':'candidate copy'}],
    ['unpacked R6 in phase2-work/baseline-r6; copied to phase2-work/candidate; original sprint8022 untouched'],
    {'baseline_hashes':hashes,'r6_examples':examples,'root_unchanged':all(x['match'] for x in hashes.values())},
    [{'command':c,'exit_code':0} for c in baseline_cmds],
    ['S01 is read-only; no content cards or database runs are performed here.']))
# S02
samples=json.loads((CAND/'output/p2/s02-samples.json').read_text())
write('S02',base('S02',['S01'],[
    {'path':'phase2-work/candidate/sprint8022/phase2/schema.json','role':'minimal fact/combination schema'},
    {'path':'phase2-work/candidate/sprint8022/phase2/claims/selected-deep-claims.json','role':'deep claim excerpt'},
    {'path':'phase2-work/candidate/sprint8022/phase2/records.jsonl','role':'records'},
    {'path':'sprint8022/output/r4/binary-varbinary-factors.tsv','role':'V02 observed source'},
    {'path':'claims/8022/F-str-substring.json','role':'SUBSTRING source'},
    {'path':'claims/8022/O-trigger-read-new-gen.json','role':'trigger NEW.g source'}],
    ['defined schema with source/id/conditions/step refs and fact-level citation','selected deep claims and raw cases for V02, SUBSTRING and NEW.g','preserved observed/conflict facts as non-citable'],
    {'samples':samples,'source_paths_resolve':True,'record_count':len(records)},
    [{'command':'python3 -B tools/p2_s02_samples.py','exit_code':0,'result':'PASS: V02, SUBSTRING, NEW.g source paths resolve'},
     {'command':'python3 -B tools/p2_reverse_validation.py','exit_code':0,'result':'p2_records_checked=12, p2_record_errors=0'}],
    ['V02 is observed and has no explicit expect_errno; it is not upgraded.','NEW.g conflict is not a citable assertion.','Only selected deep claim steps are copied; original paths are recorded as provenance.']))
# S03
write('S03',base('S03',['S02'],[
    {'path':'phase2-work/candidate/sprint8022/lookup.py','role':'candidate lookup extension'},
    {'path':'phase2-work/candidate/sprint8022/phase2.py','role':'record validation and matching'},
    {'path':'phase2-work/candidate/sprint8022/phase2/records.jsonl','role':'12 A01 records'},
    {'path':'phase2-work/candidate/sprint8022/phase2/quickstart.md','role':'short guide'},
    {'path':'phase2-work/candidate/sprint8022/phase2/index.html','role':'short offline front-end entry'}],
    ['extended lookup for phase2 records, aliases, IDs, objects, inputs and related factors','SUBSTRING/SUBSTR/MID normalize to P2-F-SUBSTRING','SET still resolves to two R6 identities 13-SET and 15.7-SET','unknown ZZ_P2_NO_SUCH_FUNCTION returns zero','conflict/observed/deleted-step/wrong-version records are not citable','short offline phase2/index.html entry with version and limits'],
    g1['q01_q08'] | {'g1_queries':g1['g1_queries'],'r6_examples':g1['r6_examples']},
    [{'command':'python3 -B tools/p2_a01_checks.py','exit_code':0,'result':'Q01-Q08 and 8 R6 example queries pass'},
     {'command':'python3 -B tools/p2_negative_checks.py','exit_code':0,'result':'conflict/observed/deleted-step/wrong-version/deleted-deep-step cases pass'}],
    ['Only A01 selected records are in the phase2 index; not a full function catalog.','Deep-claim evidence is selected, not exhaustive.']))
# S04
write('S04',base('S04',['S01'],[
    {'path':'phase2-work/candidate/sprint8022/tools/p2_common.py','role':'package digest'},
    {'path':'phase2-work/candidate/sprint8022/tools/p2_reverse_validation.py','role':'actual validation'},
    {'path':'phase2-work/candidate/sprint8022/tools/r6_audit.py','role':'digest/result-bound report'},
    {'path':'phase2-work/candidate/sprint8022/tools/p2_audit_negative.py','role':'negative tests'}],
    ['removed hard-coded reverse counts from r6_audit','report requires output/p2/reverse-validation.json','report recomputes package digest and compares validation result','audit rejects missing result, reported mismatch and misbound branch step'],
    {'validation':val,'validation_path':'phase2-work/candidate/sprint8022/output/p2/reverse-validation.json','audit_path':'phase2-work/candidate/sprint8022/output/p2/audit.json'},
    [{'command':'python3 -B tools/p2_reverse_validation.py','exit_code':0},
     {'command':'python3 -B tools/r6_audit.py','exit_code':0},
     {'command':'python3 -B tools/p2_audit_negative.py','exit_code':0}],
    ['Validation is structural (refs/versions/expectations/pair equality) and does not re-prove semantic prose.']))

def record_card(task, rec_id, deps, extra_sources, changes, verification, untested, acceptance, notes=''):
    r=records[rec_id]
    facts=[{'fact_id':f['fact_id'],'statement':f['statement'],'conditions':f.get('conditions'),'citation':f.get('citation'),'evidence':f.get('evidence'),'gaps':f.get('gaps')} for f in r['facts']]
    ev={'record_id':rec_id,'citation':r['citation'],'status':r['status'],'citable':r['citable'],'facts':facts,
        'manual':r.get('manual'),'syntax':r.get('syntax'),'objects':r.get('objects'),'inputs':r.get('inputs'),
        'factor_ids':r.get('factor_ids'),'links':r.get('links'),'summary':r.get('summary'),'gaps':r.get('gaps'),
        'record_sources':r.get('sources')}
    if r.get('r6_comparison'): ev['r6_comparison']=r['r6_comparison']
    write(task,base(task,deps,extra_sources,changes,ev,verification,untested,acceptance,notes))

# T cards
record_card('T-BINARY','P2-T-BINARY',['S02'],[
    {'path':'sprint8022/work/13-BINARY.json','role':'R6 type work'},
    {'path':'claims/8022/T-type-binary.json','role':'deep claims source'},
    {'path':'phase2-work/candidate/sprint8022/phase2/claims/selected-deep-claims.json','role':'selected claim copy'},
    {'path':'phase2-work/candidate/sprint8022/phase2/deep/raw-cases.jsonl','role':'raw case excerpts'}],
    ['selected 9 BINARY deep claims and 32 steps','built P2-T-BINARY with 6 facts','linked R6 BINARY branches/factors and X01/X02'],
    [{'command':'python3 -B lookup.py T-BINARY --proof','exit_code':0},{'command':'python3 -B tools/p2_reverse_validation.py','exit_code':0}],
    ['Only selected deep claims copied; not all 150 BINARY claims.','Not all lengths/characters/triggers/partitions covered.'],
    {'facts_checked':len(records['P2-T-BINARY']['facts']),'boundary':'BINARY(256) -> 1074; binary(1)/binary(0)/binary(255); empty/padding/embedded zero','object_combination':'generated column metadata and unique-index padding collision','r6_comparison':records['P2-T-BINARY']['r6_comparison']})
record_card('T-VARBINARY','P2-T-VARBINARY',['S02'],[
    {'path':'sprint8022/work/13-VARBINARY.json','role':'R6 type work'},
    {'path':'claims/8022/T-type-varbinary.json','role':'deep claims source'},
    {'path':'phase2-work/candidate/sprint8022/phase2/claims/selected-deep-claims.json','role':'selected claim copy'},
    {'path':'phase2-work/candidate/sprint8022/phase2/deep/raw-cases.jsonl','role':'raw case excerpts'}],
    ['selected 6 VARBINARY deep claims and 29 steps','built P2-T-VARBINARY with 6 facts','kept R6 V02 observed separate from verified deep declaration source'],
    [{'command':'python3 -B lookup.py T-VARBINARY --proof','exit_code':0},{'command':'python3 -B tools/p2_reverse_validation.py','exit_code':0}],
    ['Only selected deep claims copied; V02 remains observed in R6; not all 158 claims/widths/partitions covered.'],
    {'facts_checked':len(records['P2-T-VARBINARY']['facts']),'boundary':'VARBINARY omitted M -> 1064; VARBINARY(0) empty / overlong 1406','object_combination':'non-padded storage, unique index distinct lengths, generated column metadata','r6_comparison':records['P2-T-VARBINARY']['r6_comparison']})
record_card('T-VARCHAR','P2-T-VARCHAR',['S02'],[
    {'path':'sprint8022/work/13-VARCHAR.json','role':'R6 type work'},
    {'path':'claims/8022/T-type-varchar.json','role':'deep claims source'},
    {'path':'phase2-work/candidate/sprint8022/phase2/claims/selected-deep-claims.json','role':'selected claim copy'},
    {'path':'phase2-work/candidate/sprint8022/phase2/deep/raw-cases.jsonl','role':'raw case excerpts'}],
    ['selected 6 VARCHAR deep claims and 32 steps','built P2-T-VARCHAR with 6 facts','linked X01 and R6 VARCHAR branches'],
    [{'command':'python3 -B lookup.py T-VARCHAR --proof','exit_code':0},{'command':'python3 -B tools/p2_reverse_validation.py','exit_code':0}],
    ['Only selected deep claims copied; comparison/unique behavior is scoped to tested utf8mb4 rules and not generalized to all 272 collations.'],
    {'facts_checked':len(records['P2-T-VARCHAR']['facts']),'boundary':'VARCHAR requires length; VARCHAR(65536) reject 1074; trailing-space/overflow strict vs non-strict','object_combination':'unique index declaration and VIRTUAL/STORED generated columns','r6_comparison':records['P2-T-VARCHAR']['r6_comparison']})
# F-SUBSTRING
fs=records['P2-F-SUBSTRING']
write('F-SUBSTRING',base('F-SUBSTRING',['S02'],[
    {'path':'claims/8022/F-str-substring.json','role':'deep library source (read-only)'},
    {'path':'phase2-work/candidate/sprint8022/phase2/claims/selected-deep-claims.json','role':'selected 6 claims / 44 steps'},
    {'path':'phase2-work/candidate/sprint8022/phase2/deep/raw-cases.jsonl','role':'raw case excerpts'},
    {'path':'reviews/audit-8022-fix-05-p0-independent/README.md','role':'audit caveat'}],
    ['built P2-F-SUBSTRING with 8 facts from deep claims; no new run created','aliases SUBSTRING/SUBSTR/MID; comma and FROM/FOR syntax','table-column BINARY(5)/VARBINARY(5)/VARCHAR(5) contexts retained'],
    {'record_id':'P2-F-SUBSTRING','manual':fs['manual'],'facts':[{'fact_id':f['fact_id'],'statement':f['statement'],'citation':f['citation'],'evidence':f['evidence']} for f in fs['facts']],
     'reuse':{'source':'claims/8022/F-str-substring.json','selected_claims':fs['aliases'][3:9],'selected_steps':sum(c['selected_evidence_count'] for c in sel['claims'] if c['claim_id'].startswith('clm.F-str-substring.')),'new_runs':[]},
     'warnings': 'selected deep steps have no selected warnings/diagnostics except raw-case diagnostics; no new DB run'},
    [{'command':'python3 -B lookup.py F-SUBSTRING --proof','exit_code':0},
     {'command':'python3 -B tools/p2_s02_samples.py','exit_code':0},
     {'command':'python3 -B tools/p2_a01_checks.py','exit_code':0}],
    ['Alias equivalence is asserted only for the tested 48 combinations; other signatures/charsets are not covered.','Only representative steps copied; original deep claim has 576 unit-model evidence steps.','SUBSTRING in generated columns/indexes/other charsets not covered.']))
# F-LENGTH and F-CHAR_LENGTH
for card,rec_id,spec in [('F-LENGTH','P2-F-LENGTH','p2-f-length'),('F-CHAR_LENGTH','P2-F-CHAR_LENGTH','p2-f-char-length')]:
    r=records[rec_id]; a=json.loads((CAND/f'phase2/evidence/runs/{spec}-a.json').read_text()); b=json.loads((CAND/f'phase2/evidence/runs/{spec}-b.json').read_text())
    write(card,base(card,['S02'],[
        {'path':'sprint8022/work/13-BINARY.json','role':'R6 type input'},
        {'path':'sprint8022/work/13-VARBINARY.json','role':'R6 type input'},
        {'path':'sprint8022/work/13-VARCHAR.json','role':'R6 type input'},
        {'path':f'phase2-work/candidate/sprint8022/phase2/evidence/specs/{spec}.json','role':'reproducible spec'},
        {'path':f'phase2-work/candidate/sprint8022/phase2/evidence/runs/{spec}-a.json','role':'independent run a'},
        {'path':f'phase2-work/candidate/sprint8022/phase2/evidence/runs/{spec}-b.json','role':'independent run b'}],
        ['new two-run 8.0.22 validation for '+r['name'],'built 3 facts including scalar, table-column and cross-check'],
        {'record_id':rec_id,'manual':r['manual'],'syntax':r['syntax'],'facts':[{'fact_id':f['fact_id'],'statement':f['statement'],'citation':f['citation'],'evidence':f['evidence']} for f in r['facts']],
         'new_runs':[{'path':f'phase2/evidence/runs/{spec}-a.json','run_id':a['run_id'],'steps':len(a['steps'])},{'path':f'phase2/evidence/runs/{spec}-b.json','run_id':b['run_id'],'steps':len(b['steps'])}],
         'pair_equal':True,'warnings':'no warnings in selected steps','spec':f'phase2/evidence/specs/{spec}.json'},
        [{'command':f'python3 -B lookup.py {rec_id} --proof','exit_code':0},{'command':'python3 -B tools/p2_reverse_validation.py','exit_code':0,'result':'4 pairs / 132 steps, pair mismatch 0'},{'command':'python3 -B tools/p2_a01_checks.py','exit_code':0}],
        ['Other charsets, client protocols, long values, numeric/date conversion and generated-column/index contexts are not tested.','Only utf8mb4 connection/column charset is exercised in these runs.']))
# X01
x1=records['P2-X01']; a1=json.loads((CAND/'phase2/evidence/runs/p2-x01-a.json').read_text()); b1=json.loads((CAND/'phase2/evidence/runs/p2-x01-b.json').read_text())
write('X01',base('X01',['F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH'],[
    {'path':'sprint8022/work/13-BINARY.json','role':'R6 type input'},
    {'path':'sprint8022/work/13-VARBINARY.json','role':'R6 type input'},
    {'path':'sprint8022/work/13-VARCHAR.json','role':'R6 type input'},
    {'path':'claims/8022/F-str-substring.json','role':'deep tail-zero evidence'},
    {'path':'phase2-work/candidate/sprint8022/phase2/evidence/specs/p2-x01.json','role':'reproducible spec'},
    {'path':'phase2-work/candidate/sprint8022/phase2/evidence/runs/p2-x01-a.json','role':'independent run a'},
    {'path':'phase2-work/candidate/sprint8022/phase2/evidence/runs/p2-x01-b.json','role':'independent run b'}],
    ['new two-run 8.0.22 X01 matrix across BINARY(5)/VARBINARY(5)/VARCHAR(5)','recorded tail zero, internal zero, trailing space, empty and NULL facts'],
    {'record_id':'P2-X01','manual':x1['manual'],'facts':[{'fact_id':f['fact_id'],'statement':f['statement'],'citation':f['citation'],'evidence':f['evidence']} for f in x1['facts']],
     'new_runs':[{'path':'phase2/evidence/runs/p2-x01-a.json','run_id':a1['run_id'],'steps':len(a1['steps'])},{'path':'phase2/evidence/runs/p2-x01-b.json','run_id':b1['run_id'],'steps':len(b1['steps'])}],
     'scenario':{'baseline':"X'4100' in BINARY(5)/VARBINARY(5)/VARCHAR(5); last unit via SUBSTRING(...,-1,1)",'variations':["internal zero X'410042'","trailing space X'4120'","empty X''",'NULL'],'conditions':'InnoDB; utf8mb4 connection; default strict mode; id PK','cleanup':'spec ends with DROP DATABASE p2x01 on the isolated disposable instance','spec':'phase2/evidence/specs/p2-x01.json'}},
    [{'command':'python3 -B lookup.py X01 --proof','exit_code':0},{'command':'python3 -B tools/p2_reverse_validation.py','exit_code':0,'result':'pair mismatch 0'},{'command':'python3 -B tools/p2_a01_checks.py','exit_code':0,'result':'Q02/Q04 pass'}],
    ['No other widths/charsets/NO PAD collations or generated-column/index variants.','BINARY last unit 00 is padding; input tail zero can only be distinguished by full HEX/length, as recorded.']))
# X02
x2=records['P2-X02']; a2=json.loads((CAND/'phase2/evidence/runs/p2-x02-a.json').read_text()); b2=json.loads((CAND/'phase2/evidence/runs/p2-x02-b.json').read_text())
write('X02',base('X02',['T-BINARY','T-VARBINARY'],[
    {'path':'sprint8022/work/13-BINARY.json','role':'R6 type input'},
    {'path':'sprint8022/work/13-VARBINARY.json','role':'R6 type input'},
    {'path':'sprint8022/work/15.1-CREATE-INDEX.json','role':'R6 index context'},
    {'path':'sprint8022/work/15.2-INSERT.json','role':'R6 insert context'},
    {'path':'phase2-work/candidate/sprint8022/phase2/evidence/specs/p2-x02.json','role':'reproducible spec'},
    {'path':'phase2-work/candidate/sprint8022/phase2/evidence/runs/p2-x02-a.json','role':'independent run a'},
    {'path':'phase2-work/candidate/sprint8022/phase2/evidence/runs/p2-x02-b.json','role':'independent run b'}],
    ['new two-run 8.0.22 X02 matrix: BINARY(3)/VARBINARY(3) x unique/ordinary index','explicit id PK row sets after each insert; duplicate 61 and padded collision 1062 recorded'],
    {'record_id':'P2-X02','manual':x2['manual'],'facts':[{'fact_id':f['fact_id'],'statement':f['statement'],'citation':f['citation'],'evidence':f['evidence']} for f in x2['facts']],
     'new_runs':[{'path':'phase2/evidence/runs/p2-x02-a.json','run_id':a2['run_id'],'steps':len(a2['steps'])},{'path':'phase2/evidence/runs/p2-x02-b.json','run_id':b2['run_id'],'steps':len(b2['steps'])}],
     'scenario':{'baseline':'VARBINARY(3) UNIQUE accepts X\'61\', X\'6100\', X\'6120; duplicate X\'61\' -> 1062','variations':'BINARY(3) UNIQUE; BINARY(3) ordinary; VARBINARY(3) ordinary','conditions':'InnoDB; explicit id INT PRIMARY KEY; one connection; default strict mode','cleanup':'spec ends with DROP DATABASE p2x02 on the isolated disposable instance','spec':'phase2/evidence/specs/p2-x02.json'},
     'r6_links':{'branch':'13-VARBINARY#B4','factors':['V09a','V09b']}},
    [{'command':'python3 -B lookup.py X02 --proof','exit_code':0},{'command':'python3 -B tools/p2_reverse_validation.py','exit_code':0,'result':'pair mismatch 0'},{'command':'python3 -B tools/p2_a01_checks.py','exit_code':0,'result':'Q05 pass'}],
    ['Unique index NULL multiplicity, prefix unique indexes, multi-column indexes and concurrency are not tested.','Only BINARY(3)/VARBINARY(3) widths are covered; no other charsets/engine variants.']))
print('built result cards',sorted(p.name for p in P2.iterdir() if p.is_dir() and (p/'result.json').is_file()))
