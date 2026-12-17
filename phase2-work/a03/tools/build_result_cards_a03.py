"""Build A03 result cards from real A03 clean-suite logs and artifacts.

Checks release SHA, candidate/clean digest, required command ids/exit codes, A01/A02
preservation, and all card source paths before writing any card.
"""
import argparse, hashlib, importlib.util, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
CAND = ROOT / 'phase2-work/candidate-a03/sprint8022'
ZIP = ROOT / 'phase2-work/releases/mysql-8022-p2-a03.zip'
DEFAULT_LOG = ROOT / 'phase2-work/a03/logs/command-results.json'
DEFAULT_OUT = ROOT / 'phase2-work/a03'
CARDS = ['S01','S02','S03','S04','T-VARCHAR','T-BINARY','T-VARBINARY','F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH','X01','X02','G1']
P2_CORE_IDS = ['clean.p2_reverse_validation','clean.r6_audit','clean.p2_a01_checks','clean.p2_binding_checks',
               'clean.p2_negative_checks','clean.p2_q03_swap_negative','clean.p2_s02_samples',
               'clean.p2_link_audit','clean.p2_audit_negative']
R6_IDS = ['clean.check','clean.lint_work','clean.r6_run_reverse','clean.r6_cli_checks','clean.r6_doc_check','clean.r6_audit',
          'clean.r4_proof_flags','clean.r4_binary_factor_check','clean.r3_evidence_coverage','clean.r1_cli_checks',
          'clean.r1_question_checks','clean.r1_negative','clean.r2_filter_checks','clean.r2_classify_negative',
          'clean.r2_scenario_checks','clean.r3_scenario_checks','clean.r4_scenario_checks','clean.r4_scenario_negative',
          'clean.r4_replay_negative','clean.r5_charset_check','clean.r5_factor_check','clean.r5_doc_check','clean.r5_negative']
EXAMPLE_IDS = ['clean.example.%d' % i for i in range(1,8)] + ['clean.example.exact']
LOOKUP_IDS = ['clean.lookup.' + x for x in ['T-BINARY','T-VARBINARY','T-VARCHAR','F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH','X01','X02','P2-V02','NEW.b','NEW.g','P2-CONFLICT-BINARY-GENCOL']]
ALL_CLEAN_IDS = sorted(set(P2_CORE_IDS + R6_IDS + EXAMPLE_IDS + LOOKUP_IDS))
REQUIRED_IDS = ['docs.check','source.inspect'] + ALL_CLEAN_IDS
A01_SHA = {'phase2-work/handoff/p2-a01.md':'6168980fba2e6dacbe488780314f9de0033f6717ef65f487437dbd56cdc76ea0',
           'phase2-work/releases/mysql-8022-p2-a01.zip':'62a4f9c0e61b3578129213317d6e08458fee82cadd89b36a9ae6d67555fa8f18'}

def sha256(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def candidate_digest():
    spec = importlib.util.spec_from_file_location('a03_p2_common', CAND / 'tools/p2_common.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.package_digest()
def need(cond, msg):
    if not cond: raise SystemExit('FAIL: ' + msg)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--log', default=str(DEFAULT_LOG)); ap.add_argument('--out-root', default=str(DEFAULT_OUT))
    args = ap.parse_args()
    logp = Path(args.log); outroot = Path(args.out_root)
    need(logp.is_file(), 'command log missing: ' + str(logp))
    log = json.loads(logp.read_text())
    need(log.get('round') == 'A03', 'log round is not A03')
    cmds = {c['id']: c for c in log.get('commands') or []}
    need(bool(cmds), 'log has no commands')
    need(all(c.get('exit_code') == 0 for c in cmds.values()), 'log contains a failing command')
    for rid in REQUIRED_IDS:
        need(rid in cmds, 'required command missing from log: ' + rid)
    need(log.get('candidate_digest') == candidate_digest(), 'candidate digest mismatch: log is stale')
    need(log.get('clean_digest') == log.get('candidate_digest'), 'clean digest differs from candidate digest')
    need(log.get('release_sha256') == sha256(ZIP), 'release SHA-256 mismatch: log is not for this ZIP')
    for rel, expected in A01_SHA.items():
        need(sha256(ROOT/rel) == expected, 'A01 artifact changed: ' + rel)
    for card in CARDS:
        root = ROOT/'phase2-work'/card/'result.json'; snap = ROOT/'phase2-work/a01-snapshot/cards'/card/'result.json'
        need(root.is_file() and snap.is_file() and sha256(root) == sha256(snap), 'A01 card snapshot mismatch: ' + card)
    a02p = ROOT/'phase2-work/a03/logs/a02-preserved.json'
    need(a02p.is_file(), 'A02 preservation manifest missing')
    a02_manifest = json.loads(a02p.read_text())
    for rel, expected in a02_manifest.items():
        need(sha256(ROOT/rel) == expected, 'A02 artifact changed: ' + rel)
    artifacts = log.get('artifacts') or {}
    def art(key):
        p = ROOT / artifacts[key]
        need(p.is_file(), 'artifact missing: ' + key)
        return json.loads(p.read_text())
    a03 = art('output/p2/a03-checks.json')
    binding = art('output/p2/binding-checks.json')
    neg = art('output/p2/negative-checks.json')
    link = art('output/p2/link-audit.json')
    s02 = art('output/p2/s02-samples.json')
    val = art('output/p2/reverse-validation.json')
    audit = art('output/p2/audit.json')
    inspect = art('inspect-a03.json')
    records = {json.loads(x)['id']: json.loads(x) for x in (CAND/'phase2/records.jsonl').read_text().splitlines() if x.strip()}
    baseline = json.loads((ROOT/'docs/phase2-8022/baseline.json').read_text())
    baseline_hashes = {}
    for rel, exp in baseline['sha256'].items():
        act = sha256(ROOT/rel) if (ROOT/rel).is_file() else None
        baseline_hashes[rel] = {'expected': exp, 'actual': act, 'match': act == exp}
    need(all(v['match'] for v in baseline_hashes.values()), 'baseline hashes changed')
    tasks = {json.loads(x)['id']: json.loads(x) for x in (ROOT/'docs/phase2-8022/tasks.jsonl').read_text().splitlines() if json.loads(x)['wave'] == 'A'}
    need(set(tasks) == set(CARDS), 'A03 card set differs from wave-A tasks')
    all_ok = all(cmds[i]['exit_code'] == 0 for i in REQUIRED_IDS)
    status = 'done' if all_ok else 'blocked'
    def add_source(lst, rel):
        p = ROOT/rel; need(p.exists(), 'card source missing: ' + rel); lst.append(rel)
    def ver(ids):
        out = []
        for cid in ids:
            need(cid in cmds, 'verification command missing: ' + cid)
            c = cmds[cid]
            out.append({'id': cid, 'command': c['command'], 'cwd_kind': c['cwd_kind'],
                        'exit_code': c['exit_code'], 'result': (c.get('last_line') or '')[:300]})
        return out
    results = {}
    # S01
    sources=[]
    for s in ['phase2-work/a01-snapshot/cards/G1/result.json','phase2-work/a01-snapshot/README.md','phase2-work/handoff/p2-a01.md',
              'phase2-work/releases/mysql-8022-p2-a01.zip','phase2-work/handoff/p2-a02.md','phase2-work/releases/mysql-8022-p2-a02.zip',
              'phase2-work/a02/logs/command-results.json','phase2-work/a03/logs/a02-preserved.json',
              'phase2-work/candidate-a03/sprint8022/phase2/records.jsonl','phase2-work/releases/mysql-8022-p2-a03.zip',
              'phase2-work/a03/logs/command-results.json','phase2-work/a03/logs/clean-artifacts/output__p2__a03-checks.json']:
        add_source(sources,s)
    results['S01']={'task_id':'S01','wave':'A','status':status,'target':'8.0.22','dependencies':tasks['S01']['depends_on'],
        'sources':sources,'changes':['A01 and A02 handoff/ZIP/cards/logs preserved; A03 candidate created under phase2-work/candidate-a03.','Original sprint8022 unchanged; 419 baseline files, 636 R6 runs and 27,443 steps unchanged; 8 runs/132 steps and 172 deep steps reused.'],
        'evidence':{'baseline_hashes':baseline_hashes,'a01_hashes_preserved':A01_SHA,'a02_preserved':a02_manifest,
                    'a01_root_cards_equal_snapshot':True,'r6_examples':a03.get('r6_examples'),
                    'source_inspect':inspect,'a03_validation':val},
        'acceptance':{'baseline_unchanged':True,'a01_a02_preserved':True,'r6_23_checks':'all exit 0','r6_examples':'7 + exact-name priority exit 0'},
        'verification':ver(['docs.check','clean.p2_a01_checks'] + R6_IDS + EXAMPLE_IDS),
        'untested_reasons':['S01 is read-only; no content or database runs are performed here.']}
    # S02
    sources=[]
    for s in ['phase2-work/candidate-a03/sprint8022/phase2/schema.json','phase2-work/candidate-a03/sprint8022/phase2/fact-bindings.json',
              'phase2-work/candidate-a03/sprint8022/phase2/claims/selected-deep-claims.json','phase2-work/candidate-a03/sprint8022/phase2/records.jsonl',
              'phase2-work/candidate-a03/sprint8022/phase2/deep/raw-cases.jsonl','claims/8022/F-str-substring.json',
              'claims/8022/O-trigger-read-new-gen.json','phase2-work/a03/logs/clean-artifacts/output__p2__s02-samples.json',
              'phase2-work/a03/logs/clean-artifacts/output__p2__binding-checks.json','phase2-work/a03/logs/command-results.json']:
        add_source(sources,s)
    results['S02']={'task_id':'S02','wave':'A','status':status,'target':'8.0.22','dependencies':tasks['S02']['depends_on'],
        'sources':sources,'changes':['deep claim/raw case validation now shared by query, reverse validation and audit','Q03 sample uses 0017.s03 + 2112.s03; six SUBSTRING excerpts are source-only and point to package_facts','V02 observed, SUBSTRING source-only, NEW.g conflict samples retained'],
        'evidence':{'samples':s02,'source_inspect':inspect,'record_validation':s02.get('record_validation'),
                    'partial_claims':binding.get('unmodified_partial')},
        'acceptance':{'selected_deep_steps_checked':s02.get('selected_deep_steps_checked'),'records_valid':s02.get('records_valid'),
                      'partial_claims_source_only':len(binding.get('unmodified_partial') or {}),'q03':s02.get('q03')},
        'verification':ver(['clean.p2_s02_samples','clean.p2_reverse_validation','clean.p2_binding_checks','clean.p2_a01_checks']),
        'untested_reasons':['Only selected deep claim steps are packaged; full original claims remain at provenance paths.']}
    # S03
    sources=[]
    for s in ['phase2-work/candidate-a03/sprint8022/lookup.py','phase2-work/candidate-a03/sprint8022/phase2.py',
              'phase2-work/candidate-a03/sprint8022/phase2/records.jsonl','phase2-work/candidate-a03/sprint8022/phase2/fact-bindings.json',
              'phase2-work/candidate-a03/sprint8022/phase2/quickstart.md','phase2-work/candidate-a03/sprint8022/phase2/index.html',
              'phase2-work/a03/logs/clean-artifacts/output__p2__a03-checks.json','phase2-work/a03/logs/clean-artifacts/output__p2__binding-checks.json',
              'phase2-work/a03/logs/clean-artifacts/output__p2__negative-checks.json','phase2-work/a03/logs/clean-artifacts/output__p2__link-audit.json']:
        add_source(sources,s)
    results['S03']={'task_id':'S03','wave':'A','status':status,'target':'8.0.22','dependencies':tasks['S03']['depends_on'],
        'sources':sources,'changes':['independent fact-binding validation used by query/reverse/audit; parent errors propagate to child facts','partial SUBSTRING claims are source-only with package_facts; fact IDs are directly queryable aliases','claim citation filtering and P2-mode type/input filtering retained','Q01 8-step/4-pair and Q04 BINARY fifth SQL NULL corrected'],
        'evidence':{'q01_q08':a03.get('q01_q08'),'g1_queries':a03.get('g1_queries'),'p2_mode':a03.get('p2_mode'),
                    'negative_checks':neg,'binding_checks':binding,'link_audit':{k:link[k] for k in ('records','all_valid')} if isinstance(link,dict) else link},
        'acceptance':{'negative_old_7':'7/7 rejected','injections_4':{k:v.get('rejected') for k,v in (binding.get('injections') or {}).items()},
                      'partial_claims_source_only':len(binding.get('unmodified_partial') or {}),'full_verified_claims':len(binding.get('unmodified_full_verified') or []),
                      'claim_citation_filter':'explicit error for conflict'},
        'verification':ver(['clean.p2_a01_checks','clean.p2_binding_checks','clean.p2_negative_checks','clean.p2_q03_swap_negative','clean.p2_link_audit']),
        'untested_reasons':['Only A03 records are indexed; not a full function catalog.','Deep claims are selected, not exhaustive.']}
    # S04
    sources=[]
    for s in ['phase2-work/candidate-a03/sprint8022/tools/p2_common.py','phase2-work/candidate-a03/sprint8022/tools/p2_reverse_validation.py',
              'phase2-work/candidate-a03/sprint8022/tools/r6_audit.py','phase2-work/candidate-a03/sprint8022/tools/p2_audit_negative.py',
              'phase2-work/candidate-a03/sprint8022/tools/p2_negative_checks.py','phase2-work/candidate-a03/sprint8022/tools/p2_binding_checks.py',
              'phase2-work/candidate-a03/sprint8022/phase2/fact-bindings.json',
              'phase2-work/a03/logs/clean-artifacts/output__p2__reverse-validation.json','phase2-work/a03/logs/clean-artifacts/output__p2__audit.json',
              'phase2-work/a03/logs/clean-artifacts/output__p2__negative-checks.json','phase2-work/a03/logs/clean-artifacts/output__p2__binding-checks.json']:
        add_source(sources,s)
    results['S04']={'task_id':'S04','wave':'A','status':status,'target':'8.0.22','dependencies':tasks['S04']['depends_on'],
        'sources':sources,'changes':['reverse validation and audit share the independent binding validation and now count claim errors','parent version/build errors propagate to child facts','four A02 review injections plus old seven negatives rejected'],
        'evidence':{'validation':val,'audit':audit,'negative_checks':neg,'binding_checks':binding},
        'acceptance':{'reverse_steps_checked':val.get('checked_steps'),'p2_records_checked':val.get('p2_records_checked'),
                      'p2_record_errors':val.get('p2_record_errors'),'p2_claims_checked':val.get('p2_claims_checked'),
                      'p2_claim_errors':val.get('p2_claim_errors'),'negative_old_7':'7/7 rejected',
                      'injections_4':{k:v.get('rejected') for k,v in (binding.get('injections') or {}).items()}},
        'verification':ver(['clean.p2_reverse_validation','clean.r6_audit','clean.p2_audit_negative','clean.p2_negative_checks','clean.p2_binding_checks']),
        'untested_reasons':['Validation is structural/evidence-level; it does not re-prove prose beyond binding-defined conditions and steps.']}

    def card_from_record(task, rid, sources_extra, changes, verification_ids, acceptance_extra=None):
        r=records[rid]; sources=[]
        for s in sources_extra: add_source(sources,s)
        add_source(sources,'phase2-work/a03/logs/command-results.json')
        add_source(sources,'phase2-work/a03/logs/clean-artifacts/output__p2__a03-checks.json')
        add_source(sources,'phase2-work/a03/logs/clean-artifacts/output__p2__binding-checks.json')
        ev={'record_id':rid,'citation':r['citation'],'citable':r['citable'],'facts':r['facts'],'manual':r.get('manual'),'syntax':r.get('syntax'),
            'objects':r.get('objects'),'inputs':r.get('inputs'),'task_ids':r.get('task_ids'),'related_task_ids':r.get('related_task_ids'),
            'factor_ids':r.get('factor_ids'),'factor_type_scope':r.get('factor_type_scope'),'r6_branch_ids':r.get('r6_branch_ids'),
            'deep_claim_ids':r.get('deep_claim_ids'),'deep_factor_ids':r.get('deep_factor_ids'),'related_deep_claim_ids':r.get('related_deep_claim_ids'),
            'links':r.get('links'),'summary':r.get('summary'),'gaps':r.get('gaps')}
        for k in ('r6_comparison','limits','coverage','original_claims','alias_scope','related_comparisons','comparisons'):
            if k in r: ev[k]=r[k]
        results[task]={'task_id':task,'wave':'A','status':status,'target':'8.0.22','dependencies':tasks[task]['depends_on'],
                       'sources':sources,'changes':changes,'evidence':ev,'acceptance':acceptance_extra or {},
                       'verification':ver(verification_ids),'untested_reasons':r.get('gaps') or []}

    card_from_record('T-BINARY','P2-T-BINARY',['claims/8022/T-type-binary.json','phase2-work/candidate-a03/sprint8022/work/13-BINARY.json',
        'phase2-work/candidate-a03/sprint8022/phase2/claims/selected-deep-claims.json','phase2-work/candidate-a03/sprint8022/phase2/deep/raw-cases.jsonl'],
        ['A03 retains A02 condition/width corrections; binding/role metadata validated'],
        ['clean.lookup.T-BINARY','clean.p2_a01_checks','clean.p2_reverse_validation','clean.p2_link_audit'],
        {'facts_checked':len(records['P2-T-BINARY']['facts']),'r6_branch_ids':records['P2-T-BINARY']['r6_branch_ids']})
    card_from_record('T-VARBINARY','P2-T-VARBINARY',['claims/8022/T-type-varbinary.json','phase2-work/candidate-a03/sprint8022/work/13-VARBINARY.json',
        'phase2-work/candidate-a03/sprint8022/phase2/claims/selected-deep-claims.json','phase2-work/candidate-a03/sprint8022/phase2/deep/raw-cases.jsonl'],
        ['A03 retains A02 width/limit corrections; binding/role metadata validated'],
        ['clean.lookup.T-VARBINARY','clean.p2_a01_checks','clean.p2_reverse_validation','clean.p2_link_audit'],
        {'facts_checked':len(records['P2-T-VARBINARY']['facts']),'limits':records['P2-T-VARBINARY'].get('limits')})
    card_from_record('T-VARCHAR','P2-T-VARCHAR',['claims/8022/T-type-varchar.json','phase2-work/candidate-a03/sprint8022/work/13-VARCHAR.json',
        'phase2-work/candidate-a03/sprint8022/phase2/claims/selected-deep-claims.json','phase2-work/candidate-a03/sprint8022/phase2/deep/raw-cases.jsonl'],
        ['A03 retains A02 branch/deep-factor correction; factor_ids=[] and all links type-checked'],
        ['clean.lookup.T-VARCHAR','clean.p2_a01_checks','clean.p2_reverse_validation','clean.p2_link_audit'],
        {'facts_checked':len(records['P2-T-VARCHAR']['facts']),'r6_branch_ids':records['P2-T-VARCHAR']['r6_branch_ids'],'deep_factor_ids':records['P2-T-VARCHAR']['deep_factor_ids']})
    card_from_record('F-SUBSTRING','P2-F-SUBSTRING',['claims/8022/F-str-substring.json','phase2-work/candidate-a03/sprint8022/phase2/fact-bindings.json',
        'phase2-work/candidate-a03/sprint8022/phase2/claims/selected-deep-claims.json','phase2-work/candidate-a03/sprint8022/phase2/deep/raw-cases.jsonl',
        'phase2-work/a03/logs/clean-artifacts/output__p2__s02-samples.json','phase2-work/a03/logs/clean-artifacts/output__p2__binding-checks.json'],
        ['independent binding pins Q03 0017/2112 and syntax 8 steps = 4 pairs; start-zero and alias baselines validated','six SUBSTRING deep claims are source-only for --claim and point to package_facts; full-library prose kept in source_statement','A02 Q03 fix and A01/A02 data retained'],
        ['clean.lookup.F-SUBSTRING','clean.p2_a01_checks','clean.p2_s02_samples','clean.p2_binding_checks','clean.p2_q03_swap_negative','clean.p2_reverse_validation'],
        {'coverage':records['P2-F-SUBSTRING']['coverage'],'q03':s02.get('q03'),
         'partial_claims':{k:v.get('source_only') for k,v in (binding.get('unmodified_partial') or {}).items()}})
    card_from_record('F-LENGTH','P2-F-LENGTH',['phase2-work/candidate-a03/sprint8022/phase2/evidence/specs/p2-f-length.json',
        'phase2-work/candidate-a03/sprint8022/phase2/evidence/runs/p2-f-length-a.json','phase2-work/candidate-a03/sprint8022/phase2/evidence/runs/p2-f-length-b.json'],
        ['A03 binding validation catches seq-and-label mutation of LENGTH.scalar both runs','content unchanged from A02; positive scalar/table/cross retained'],
        ['clean.lookup.F-LENGTH','clean.p2_a01_checks','clean.p2_binding_checks','clean.p2_reverse_validation'],
        {'facts_checked':len(records['P2-F-LENGTH']['facts']),'runs':2})
    card_from_record('F-CHAR_LENGTH','P2-F-CHAR_LENGTH',['phase2-work/candidate-a03/sprint8022/phase2/evidence/specs/p2-f-char-length.json',
        'phase2-work/candidate-a03/sprint8022/phase2/evidence/runs/p2-f-char-length-a.json','phase2-work/candidate-a03/sprint8022/phase2/evidence/runs/p2-f-char-length-b.json'],
        ['A03 retains A02 non-BMP and CHARACTER_LENGTH alias-scope wording; binding validation applies'],
        ['clean.lookup.F-CHAR_LENGTH','clean.p2_a01_checks','clean.p2_reverse_validation'],
        {'facts_checked':len(records['P2-F-CHAR_LENGTH']['facts']),'alias_scope':records['P2-F-CHAR_LENGTH'].get('alias_scope')})
    card_from_record('X01','P2-X01',['phase2-work/candidate-a03/sprint8022/phase2/evidence/specs/p2-x01.json',
        'phase2-work/candidate-a03/sprint8022/phase2/evidence/runs/p2-x01-a.json','phase2-work/candidate-a03/sprint8022/phase2/evidence/runs/p2-x01-b.json',
        'claims/8022/F-str-substring.json','phase2-work/candidate-a03/sprint8022/phase2/fact-bindings.json'],
        ['Q04 corrected: BINARY first four last units 00, fifth input NULL has SQL NULL last unit; VARBINARY/VARCHAR 00,42,20,空串,NULL','BINARY padding HEX caveat and A中 multibyte/byte unit fact retained'],
        ['clean.lookup.X01','clean.p2_a01_checks','clean.p2_binding_checks','clean.p2_reverse_validation'],
        {'facts_checked':len(records['P2-X01']['facts']),'q04_binary_last_units':(a03.get('q01_q08') or {}).get('Q04',{}).get('binary_last_units'),
         'q04_varbinary_last_units':(a03.get('q01_q08') or {}).get('Q04',{}).get('varbinary_last_units')})
    card_from_record('X02','P2-X02',['phase2-work/candidate-a03/sprint8022/phase2/evidence/specs/p2-x02.json',
        'phase2-work/candidate-a03/sprint8022/phase2/evidence/runs/p2-x02-a.json','phase2-work/candidate-a03/sprint8022/phase2/evidence/runs/p2-x02-b.json',
        'phase2-work/candidate-a03/sprint8022/work/13-BINARY.json','phase2-work/candidate-a03/sprint8022/work/13-VARBINARY.json'],
        ['A03 retains A02 direct-only width-3 evidence and width-4 related comparison; binding validation applies'],
        ['clean.lookup.X02','clean.p2_a01_checks','clean.p2_reverse_validation','clean.p2_link_audit'],
        {'facts_checked':len(records['P2-X02']['facts']),'direct_evidence':'p2_run only','related_deep_claim_ids':records['P2-X02']['related_deep_claim_ids']})
    # G1
    sources=[]
    for s in ['docs/phase2-8022/README.md','docs/phase2-8022/questions.tsv','docs/phase2-8022/baseline.json',
              'phase2-work/a01-snapshot/cards/G1/result.json','phase2-work/a02/G1/result.json',
              'phase2-work/handoff/p2-a01.md','phase2-work/handoff/p2-a02.md',
              'phase2-work/releases/mysql-8022-p2-a01.zip','phase2-work/releases/mysql-8022-p2-a02.zip',
              'phase2-work/releases/mysql-8022-p2-a03.zip','phase2-work/candidate-a03/sprint8022',
              'phase2-work/a03/logs/command-results.json','phase2-work/a03/logs/a02-preserved.json',
              'phase2-work/a03/logs/clean-artifacts/output__p2__a03-checks.json','phase2-work/a03/logs/clean-artifacts/output__p2__binding-checks.json',
              'phase2-work/a03/logs/clean-artifacts/output__p2__negative-checks.json','phase2-work/a03/logs/clean-artifacts/output__p2__reverse-validation.json',
              'phase2-work/a03/logs/clean-artifacts/output__p2__audit.json','phase2-work/a03/logs/inspect-a03.json']:
        add_source(sources,s)
    results['G1']={'task_id':'G1','wave':'A','status':status,'target':'8.0.22','dependencies':tasks['G1']['depends_on'],
        'sources':sources,'changes':['A03 fixes binding validation, claim source-only scope, parent error propagation, Q01/Q04 wording','A01/A02 handoffs, ZIPs, cards and logs preserved','53-command clean suite all exit 0; cards generated from real log and artifacts'],
        'evidence':{'q01_q08':a03.get('q01_q08'),'g1_queries':a03.get('g1_queries'),'p2_mode':a03.get('p2_mode'),
                    'r6_examples':a03.get('r6_examples'),'negative_checks':neg,'binding_checks':binding,
                    'reverse_validation':val,'audit':audit,'source_inspect':inspect,
                    'result_cards':{c:{'status':status,'result_path':'phase2-work/a03/'+c+'/result.json'} for c in CARDS},
                    'result_card_count':len(CARDS),'release':{'path':'phase2-work/releases/mysql-8022-p2-a03.zip','sha256':log.get('release_sha256')},
                    'clean_extraction':{'path':log.get('clean_dir'),'command_count':len(log.get('commands') or []),'all_exit_zero':log.get('all_commands_exit_zero'),'log':'phase2-work/a03/logs/command-results.json'},
                    'a01_preserved':A01_SHA,'a02_preserved':a02_manifest,'baseline_hashes':baseline_hashes},
        'acceptance':{'clean_offline_queries':'Q01-Q08, 7+1 R6 examples, per-card lookups pass','r6_offline_regression':'23 R6 commands exit 0',
                      'old_negative_7':'7/7 rejected','injections_4':'4/4 rejected','partial_claims_source_only':'6 source-only with package_facts',
                      'full_verified_claims':'citable true; conflict claims not behavior-citable','preview':log.get('release_sha256')},
        'verification':ver(REQUIRED_IDS),
        'untested_reasons':['Only wave A is in scope; B/C/reserve untouched.','Selected deep claims only: 28 claims/172 steps/71 raw cases; full 2,219-case library not copied.',
                            'A03 reuses the 8 verified 8.0.22 runs (4 specs x 2, 132 steps); no new SQL measurements were needed or performed.',
                            'F-SUBSTRING original 192 combinations/576 unit-model steps, 48 alias examples and 27 NULL steps are not fully packaged; partial claims are source-only.',
                            'CHARACTER_LENGTH alias not directly executed; 272 collation comparison semantics, whitebox, replication, privileges and special environments are not extended.'],
        'notes':'A03 completed. Stop for independent review; do not start B/C/reserve.'}
    for c in CARDS:
        need(c in results, 'missing card ' + c)
        d = outroot / c; d.mkdir(parents=True, exist_ok=True)
        (d/'result.json').write_text(json.dumps(results[c], ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'status':'PASS','cards':len(results),'commands':len(cmds),'required':len(REQUIRED_IDS),'out_root':str(outroot),'release_sha256':log.get('release_sha256')}, ensure_ascii=False))

if __name__ == '__main__': main()
