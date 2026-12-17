"""Build A02 result cards from the real command log and clean artifacts.

This script does NOT assume success: it verifies the release SHA, the candidate
package digest, the clean-extraction digest, all required command ids, and every
exit code before writing any card. Missing commands, failures, stale package
results, or a wrong release SHA abort without producing all-green cards.
A02 cards are written under phase2-work/a02/<card>/result.json; A01 cards under
phase2-work/<card>/ are preserved and verified against the A01 snapshot.
"""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
CAND = ROOT / 'phase2-work/candidate-a02/sprint8022'
ZIP = ROOT / 'phase2-work/releases/mysql-8022-p2-a02.zip'
DEFAULT_LOG = ROOT / 'phase2-work/a02/logs/command-results.json'
DEFAULT_OUT = ROOT / 'phase2-work/a02'
A01_CARDS = ['S01','S02','S03','S04','T-BINARY','T-VARBINARY','T-VARCHAR','F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH','X01','X02','G1']
P2_CORE_IDS = ['clean.p2_reverse_validation','clean.r6_audit','clean.p2_a01_checks','clean.p2_negative_checks',
               'clean.p2_q03_swap_negative','clean.p2_s02_samples','clean.p2_link_audit','clean.p2_audit_negative']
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

def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def candidate_digest():
    spec = importlib.util.spec_from_file_location('a02_p2_common', CAND / 'tools/p2_common.py')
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
    need(log.get('round') == 'A02', 'log round is not A02')
    need(bool(log.get('commands')), 'log has no commands')
    cmds = {c['id']: c for c in log['commands']}
    need(all(c.get('exit_code') == 0 for c in cmds.values()), 'log contains a failing command')
    for rid in REQUIRED_IDS:
        need(rid in cmds, 'required command missing from log: ' + rid)
    need(log.get('candidate_digest') == candidate_digest(), 'candidate digest mismatch: log is stale')
    need(log.get('clean_digest') == log.get('candidate_digest'), 'clean digest differs from candidate digest')
    need(log.get('release_sha256') == sha256(ZIP), 'release SHA-256 mismatch: log is not for this ZIP')
    need(ZIP.is_file(), 'A02 release ZIP missing')
    for rel, expected in A01_SHA.items():
        need(sha256(ROOT/rel) == expected, 'A01 artifact changed: ' + rel)
    # A01 root cards must match the preserved snapshot
    for card in A01_CARDS:
        root = ROOT/'phase2-work'/card/'result.json'; snap = ROOT/'phase2-work/a01-snapshot/cards'/card/'result.json'
        need(root.is_file() and snap.is_file() and sha256(root) == sha256(snap), 'A01 card snapshot mismatch: ' + card)
    # artifacts
    artifacts = log.get('artifacts') or {}
    def art(key):
        p = ROOT / artifacts[key]
        need(p.is_file(), 'artifact missing: ' + key)
        return json.loads(p.read_text())
    a02 = art('output/p2/a02-checks.json')
    neg = art('output/p2/negative-checks.json')
    link = art('output/p2/link-audit.json')
    s02 = art('output/p2/s02-samples.json')
    val = art('output/p2/reverse-validation.json')
    audit = art('output/p2/audit.json')
    inspect = art('inspect-a02.json')
    records = {json.loads(x)['id']: json.loads(x) for x in (CAND/'phase2/records.jsonl').read_text().splitlines() if x.strip()}
    baseline = json.loads((ROOT/'docs/phase2-8022/baseline.json').read_text())
    baseline_hashes = {}
    for rel, exp in baseline['sha256'].items():
        act = sha256(ROOT/rel) if (ROOT/rel).is_file() else None
        baseline_hashes[rel] = {'expected': exp, 'actual': act, 'match': act == exp}
    need(all(v['match'] for v in baseline_hashes.values()), 'baseline hashes changed')
    # helpers
    def add_source(lst, rel):
        p = ROOT/rel; need(p.exists(), 'card source missing: ' + rel); lst.append(rel)
    def ver(ids):
        need(bool(ids), 'empty verification list')
        out = []
        for cid in ids:
            need(cid in cmds, 'verification command missing: ' + cid)
            c = cmds[cid]
            out.append({'id': cid, 'command': c['command'], 'cwd_kind': c['cwd_kind'],
                        'exit_code': c['exit_code'], 'result': (c.get('last_line') or '')[:300]})
        return out
    all_ok = all(cmds[i]['exit_code'] == 0 for i in REQUIRED_IDS)
    status = 'done' if all_ok else 'blocked'
    card_results = {}

    # S01
    sources=[]; changes=[]
    for s in ['phase2-work/a01-snapshot/cards/S01/result.json','phase2-work/a01-snapshot/cards/G1/result.json',
              'phase2-work/handoff/p2-a01.md','phase2-work/releases/mysql-8022-p2-a01.zip',
              'phase2-work/candidate-a02/sprint8022/phase2/records.jsonl',
              'phase2-work/releases/mysql-8022-p2-a02.zip','phase2-work/a02/logs/command-results.json',
              'phase2-work/a02/logs/clean-artifacts/output__p2__a02-checks.json']:
        add_source(sources,s)
    s01 = {'task_id':'S01','wave':'A','status':status,'target':'8.0.22','dependencies':[],
           'sources':sources,'changes':['A01 handoff, ZIP and root cards preserved; A02 candidate created under phase2-work/candidate-a02.','Original sprint8022 not modified; 419 baseline files and 636 R6 runs unchanged; 8 A02 runs reused and verified.'],
           'evidence':{'baseline_hashes':baseline_hashes,'a01_hashes_preserved':A01_SHA,
                       'a01_root_cards_equal_snapshot':True,'r6_examples':a02.get('r6_examples'),
                       'source_inspect':inspect,'a02_validation':val},
           'acceptance':{'baseline_unchanged':True,'a01_preserved':True,'r6_23_checks':'all exit 0','r6_examples':'7 + exact-name priority exit 0'},
           'verification':ver(['docs.check','clean.p2_a01_checks'] + R6_IDS + EXAMPLE_IDS),
           'untested_reasons':['S01 is read-only; no content or database runs are performed here.'],
           'notes':'A01 artifacts are also preserved in phase2-work/a01-snapshot; A02 cards live under phase2-work/a02.'}
    card_results['S01']=s01

    # S02
    sources=[]
    for s in ['phase2-work/candidate-a02/sprint8022/phase2/schema.json','phase2-work/candidate-a02/sprint8022/phase2/claims/selected-deep-claims.json',
              'phase2-work/candidate-a02/sprint8022/phase2/records.jsonl','phase2-work/candidate-a02/sprint8022/phase2/deep/raw-cases.jsonl',
              'claims/8022/F-str-substring.json','claims/8022/O-trigger-read-new-gen.json',
              'phase2-work/a02/logs/clean-artifacts/output__p2__s02-samples.json','phase2-work/a02/logs/command-results.json']:
        add_source(sources,s)
    card_results['S02']={'task_id':'S02','wave':'A','status':status,'target':'8.0.22','dependencies':['S01'],
       'sources':sources,'changes':['deep claim/raw-case extraction now validates every selected step against local raw-case SQL/expected/actual/verdict','V02 observed, SUBSTRING verified, NEW.g conflict samples keep source/step/raw-case links','Q03 sample uses 0017.s03 and 2112.s03'],
       'evidence':{'samples':s02,'source_inspect':inspect,'record_validation':s02.get('record_validation')},
       'acceptance':{'selected_deep_steps_checked':s02.get('selected_deep_steps_checked'),'records_valid':s02.get('records_valid'),'q03':s02.get('q03')},
       'verification':ver(['clean.p2_s02_samples','clean.p2_reverse_validation','clean.p2_a01_checks']),
       'untested_reasons':['Only selected deep claim steps are packaged; full original claims remain at the provenance paths.']}

    # S03
    sources=[]
    for s in ['phase2-work/candidate-a02/sprint8022/lookup.py','phase2-work/candidate-a02/sprint8022/phase2.py',
              'phase2-work/candidate-a02/sprint8022/phase2/records.jsonl','phase2-work/candidate-a02/sprint8022/phase2/quickstart.md',
              'phase2-work/candidate-a02/sprint8022/phase2/index.html',
              'phase2-work/a02/logs/clean-artifacts/output__p2__a02-checks.json',
              'phase2-work/a02/logs/clean-artifacts/output__p2__negative-checks.json',
              'phase2-work/a02/logs/clean-artifacts/output__p2__link-audit.json']:
        add_source(sources,s)
    card_results['S03']={'task_id':'S03','wave':'A','status':status,'target':'8.0.22','dependencies':['S02'],
       'sources':sources,'changes':['strict evidence validation (empty evidence, version, wrong existing step, duplicate run, stale raw SQL, observed/conflict upgrade)','claim --citation filter returns explicit error instead of silently returning conflict','--phase2 allows direct type names and inputs; full-library mode preserves R6 BINARY ordering','factor/task/branch/deep-claim/link role audit'],
       'evidence':{'q01_q08':a02.get('q01_q08'),'g1_queries':a02.get('g1_queries'),'negative_checks':neg,'link_audit':{k:link[k] for k in ('records','all_valid')} if isinstance(link,dict) else link},
       'acceptance':{'p2_mode':a02.get('p2_mode'),'negative_cases':'7/7 rejected','claim_citation_filter':'explicit error','link_audit':'PASS'},
       'verification':ver(['clean.p2_a01_checks','clean.p2_negative_checks','clean.p2_q03_swap_negative','clean.p2_link_audit']),
       'untested_reasons':['Only A02 records are indexed; not a full function catalog.','Deep claims are selected, not exhaustive.']}

    # S04
    sources=[]
    for s in ['phase2-work/candidate-a02/sprint8022/tools/p2_common.py','phase2-work/candidate-a02/sprint8022/tools/p2_reverse_validation.py',
              'phase2-work/candidate-a02/sprint8022/tools/r6_audit.py','phase2-work/candidate-a02/sprint8022/tools/p2_audit_negative.py',
              'phase2-work/candidate-a02/sprint8022/tools/p2_negative_checks.py',
              'phase2-work/a02/logs/clean-artifacts/output__p2__reverse-validation.json',
              'phase2-work/a02/logs/clean-artifacts/output__p2__audit.json',
              'phase2-work/a02/logs/clean-artifacts/output__p2__negative-checks.json']:
        add_source(sources,s)
    card_results['S04']={'task_id':'S04','wave':'A','status':status,'target':'8.0.22','dependencies':['S01'],
       'sources':sources,'changes':['audit reads real validation and binds package digest','P2 validation now rejects wrong-existing-step, same-run-twice, empty evidence and wrong version; audit fails on these','negative tests cover missing validation, reported mismatch, misbound R6 step'],
       'evidence':{'validation':val,'audit':audit,'negative_checks':neg},
       'acceptance':{'reverse_steps_checked':val.get('checked_steps'),'p2_records_checked':val.get('p2_records_checked'),'p2_record_errors':val.get('p2_record_errors'),'p2_evidence_pairs':val.get('p2_evidence_pairs'),'p2_evidence_steps':val.get('p2_evidence_steps'),'negative_p2_cases':'7/7 rejected'},
       'verification':ver(['clean.p2_reverse_validation','clean.r6_audit','clean.p2_audit_negative','clean.p2_negative_checks']),
       'untested_reasons':['Validation is structural/evidence-level; it does not re-prove semantic prose beyond the explicit Q03/alias checks.']}

    def card_from_record(task, rid, deps, sources_extra, changes, verification_ids, untested, acceptance_extra=None):
        r=records[rid]
        sources=[]
        for s in sources_extra:
            add_source(sources,s)
        add_source(sources,'phase2-work/a02/logs/command-results.json')
        add_source(sources,'phase2-work/a02/logs/clean-artifacts/output__p2__a02-checks.json')
        if rid in ('P2-T-BINARY','P2-T-VARBINARY','P2-T-VARCHAR','P2-X01','P2-X02'):
            add_source(sources,'phase2-work/a02/logs/clean-artifacts/output__p2__link-audit.json')
        ev={'record_id':rid,'citation':r['citation'],'citable':r['citable'],'facts':r['facts'],
            'manual':r.get('manual'),'syntax':r.get('syntax'),'objects':r.get('objects'),'inputs':r.get('inputs'),
            'task_ids':r.get('task_ids'),'related_task_ids':r.get('related_task_ids'),'factor_ids':r.get('factor_ids'),
            'factor_type_scope':r.get('factor_type_scope'),'r6_branch_ids':r.get('r6_branch_ids'),
            'deep_claim_ids':r.get('deep_claim_ids'),'deep_factor_ids':r.get('deep_factor_ids'),
            'related_deep_claim_ids':r.get('related_deep_claim_ids'),'links':r.get('links'),'summary':r.get('summary'),'gaps':r.get('gaps')}
        for k in ('r6_comparison','limits','coverage','original_claims','alias_scope','related_comparisons','comparisons'):
            if k in r: ev[k]=r[k]
        card={'task_id':task,'wave':'A','status':status,'target':'8.0.22','dependencies':deps,
              'sources':sources,'changes':changes,'evidence':ev,
              'acceptance':acceptance_extra or {},'verification':ver(verification_ids),
              'untested_reasons':untested}
        card_results[task]=card

    # Type cards
    card_from_record('T-BINARY','P2-T-BINARY',['S02'],
        ['claims/8022/T-type-binary.json','phase2-work/candidate-a02/sprint8022/work/13-BINARY.json',
         'phase2-work/candidate-a02/sprint8022/phase2/claims/selected-deep-claims.json',
         'phase2-work/candidate-a02/sprint8022/phase2/deep/raw-cases.jsonl'],
        ['R6 #B4 added as observed BINARY(3) unique/comparison related, not same condition as deep BINARY(4) or X02 BINARY(3)','R6 #B2 observed boundary noted; deep unique width 4 and R6 width 3 explicitly separated','factor/link role audit: BINARY factor ids and branches'],
        ['clean.lookup.T-BINARY','clean.p2_a01_checks','clean.p2_reverse_validation','clean.p2_link_audit'],
        records['P2-T-BINARY']['gaps'],
        {'facts_checked':len(records['P2-T-BINARY']['facts']),'r6_branch_ids':records['P2-T-BINARY']['r6_branch_ids'],'factor_ids':records['P2-T-BINARY']['factor_ids'],'r6_comparison_has_B4':True})
    card_from_record('T-VARBINARY','P2-T-VARBINARY',['S02'],
        ['claims/8022/T-type-varbinary.json','phase2-work/candidate-a02/sprint8022/work/13-VARBINARY.json',
         'phase2-work/candidate-a02/sprint8022/phase2/claims/selected-deep-claims.json',
         'phase2-work/candidate-a02/sprint8022/phase2/deep/raw-cases.jsonl'],
        ['VARBINARY M max 65535 documented as type range with InnoDB row-size limit; R6 #B2 observed 1118 added','R6 #B4 width-3 61/6100/6120 separated from deep width-4 A/X\'4100\'','V02 remains observed; factor/link role audit'],
        ['clean.lookup.T-VARBINARY','clean.p2_a01_checks','clean.p2_reverse_validation','clean.p2_link_audit'],
        records['P2-T-VARBINARY']['gaps'],
        {'facts_checked':len(records['P2-T-VARBINARY']['facts']),'r6_branch_ids':records['P2-T-VARBINARY']['r6_branch_ids'],'limits':records['P2-T-VARBINARY'].get('limits')})
    card_from_record('T-VARCHAR','P2-T-VARCHAR',['S02'],
        ['claims/8022/T-type-varchar.json','phase2-work/candidate-a02/sprint8022/work/13-VARCHAR.json',
         'phase2-work/candidate-a02/sprint8022/phase2/claims/selected-deep-claims.json',
         'phase2-work/candidate-a02/sprint8022/phase2/deep/raw-cases.jsonl'],
        ['removed wrong R6 factor ids V06/V07/V08/V09/V10; factor_ids = []','linked actual 13-VARCHAR branch ids and namespaced deep factor ids','R6 #B1/#B3 literals and #B5 action differ from deep claims; comparison table marks similar not same'],
        ['clean.lookup.T-VARCHAR','clean.p2_a01_checks','clean.p2_reverse_validation','clean.p2_link_audit'],
        records['P2-T-VARCHAR']['gaps'],
        {'facts_checked':len(records['P2-T-VARCHAR']['facts']),'r6_branch_ids':records['P2-T-VARCHAR']['r6_branch_ids'],'deep_factor_ids':records['P2-T-VARCHAR']['deep_factor_ids'],'factor_ids':records['P2-T-VARCHAR']['factor_ids']})
    # F cards
    card_from_record('F-SUBSTRING','P2-F-SUBSTRING',['S02'],
        ['claims/8022/F-str-substring.json','phase2-work/candidate-a02/sprint8022/phase2/claims/selected-deep-claims.json',
         'phase2-work/candidate-a02/sprint8022/phase2/deep/raw-cases.jsonl',
         'phase2-work/a02/logs/clean-artifacts/output__p2__s02-samples.json'],
        ['Q03 evidence fixed to grid-binary-5.0017.s03 (omitted length) and 2112.s03 (explicit NULL); 0021 kept only where length 1 needed','alias fact adds 4 same-parameter SUBSTRING baselines for the 8 selected alias steps','original 192/576, 48/144, NULL 27 etc. separated from packaged subset in coverage/original_claims','start-zero fact narrowed and extended with 0033/0041; FROM evidence is in syntax fact'],
        ['clean.lookup.F-SUBSTRING','clean.p2_a01_checks','clean.p2_s02_samples','clean.p2_q03_swap_negative','clean.p2_reverse_validation'],
        records['P2-F-SUBSTRING']['gaps'],
        {'coverage':records['P2-F-SUBSTRING']['coverage'],'q03':s02.get('q03'),'alias_baselines':4,'facts_checked':len(records['P2-F-SUBSTRING']['facts'])})
    card_from_record('F-LENGTH','P2-F-LENGTH',['S02'],
        ['phase2-work/candidate-a02/sprint8022/phase2/evidence/specs/p2-f-length.json',
         'phase2-work/candidate-a02/sprint8022/phase2/evidence/runs/p2-f-length-a.json',
         'phase2-work/candidate-a02/sprint8022/phase2/evidence/runs/p2-f-length-b.json',
         'phase2-work/candidate-a02/sprint8022/work/13-BINARY.json','phase2-work/candidate-a02/sprint8022/work/13-VARBINARY.json','phase2-work/candidate-a02/sprint8022/work/13-VARCHAR.json'],
        ['reused the two independently verified 8.0.22 runs (132-step pair set)','LENGTH scalar includes non-BMP 😀=4; table and cross checks retained','no data change; added strict validation/role metadata'],
        ['clean.lookup.F-LENGTH','clean.p2_a01_checks','clean.p2_reverse_validation'],
        records['P2-F-LENGTH']['gaps'],
        {'facts_checked':len(records['P2-F-LENGTH']['facts']),'runs':2,'pair_validated':val.get('p2_evidence_pairs')})
    card_from_record('F-CHAR_LENGTH','P2-F-CHAR_LENGTH',['S02'],
        ['phase2-work/candidate-a02/sprint8022/phase2/evidence/specs/p2-f-char-length.json',
         'phase2-work/candidate-a02/sprint8022/phase2/evidence/runs/p2-f-char-length-a.json',
         'phase2-work/candidate-a02/sprint8022/phase2/evidence/runs/p2-f-char-length-b.json',
         'phase2-work/candidate-a02/sprint8022/work/13-BINARY.json','phase2-work/candidate-a02/sprint8022/work/13-VARBINARY.json','phase2-work/candidate-a02/sprint8022/work/13-VARCHAR.json'],
        ['gaps corrected: one non-BMP 😀 is tested (CHAR_LENGTH=1); remaining non-BMP/combining chars are not','CHARACTER_LENGTH documented as alias only; P2 runs executed CHAR_LENGTH, no direct CHARACTER_LENGTH SQL step','reused the two independently verified runs'],
        ['clean.lookup.F-CHAR_LENGTH','clean.p2_a01_checks','clean.p2_reverse_validation'],
        records['P2-F-CHAR_LENGTH']['gaps'],
        {'facts_checked':len(records['P2-F-CHAR_LENGTH']['facts']),'alias_scope':records['P2-F-CHAR_LENGTH'].get('alias_scope')})
    # X cards
    card_from_record('X01','P2-X01',['F-SUBSTRING','F-LENGTH','F-CHAR_LENGTH'],
        ['phase2-work/candidate-a02/sprint8022/phase2/evidence/specs/p2-x01.json',
         'phase2-work/candidate-a02/sprint8022/phase2/evidence/runs/p2-x01-a.json',
         'phase2-work/candidate-a02/sprint8022/phase2/evidence/runs/p2-x01-b.json',
         'claims/8022/F-str-substring.json','phase2-work/candidate-a02/sprint8022/work/13-BINARY.json',
         'phase2-work/candidate-a02/sprint8022/work/13-VARBINARY.json','phase2-work/candidate-a02/sprint8022/work/13-VARCHAR.json'],
        ['Q04 handoff/facts order corrected to VARBINARY/VARCHAR last units 00,42,20,空串,NULL','added fixed-length HEX caveat: BINARY full HEX cannot generally distinguish input trailing zero from padding; keep original input','added same-input A中 multibyte/byte unit fact from deep unit-model selected steps (00/AD/E4B8AD; 5/5,4/4,4/2)','X01 five new inputs remain ASCII/NUL; unit proof is explicitly sourced from deep A中 steps'],
        ['clean.lookup.X01','clean.p2_a01_checks','clean.p2_reverse_validation'],
        records['P2-X01']['gaps'],
        {'facts_checked':len(records['P2-X01']['facts']),'multibyte_unit':'BINARY 00 / VARBINARY AD / VARCHAR E4B8AD; lengths 5/5,4/4,4/2','q04_order':['00','42','20','','NULL']})
    card_from_record('X02','P2-X02',['T-BINARY','T-VARBINARY'],
        ['phase2-work/candidate-a02/sprint8022/phase2/evidence/specs/p2-x02.json',
         'phase2-work/candidate-a02/sprint8022/phase2/evidence/runs/p2-x02-a.json',
         'phase2-work/candidate-a02/sprint8022/phase2/evidence/runs/p2-x02-b.json',
         'phase2-work/candidate-a02/sprint8022/work/13-BINARY.json','phase2-work/candidate-a02/sprint8022/work/13-VARBINARY.json',
         'phase2-work/candidate-a02/sprint8022/work/15.1-CREATE-INDEX.json','phase2-work/candidate-a02/sprint8022/work/15.2-INSERT.json'],
        ['direct evidence is only the two A/B X02 runs (width 3, 61/6100/6120, duplicate 61)','deep width-4 1040/1041 claims moved to related_deep_claim_ids only; not direct evidence','R6 V09a/V09b listed as related cross-check, not explicit-id row-set evidence','manual now covers BINARY/VARBINARY types plus CREATE INDEX/CREATE TABLE','factor/link role audit for V09a/V09b and 13-VARBINARY#B4'],
        ['clean.lookup.X02','clean.p2_a01_checks','clean.p2_reverse_validation','clean.p2_link_audit'],
        records['P2-X02']['gaps'],
        {'facts_checked':len(records['P2-X02']['facts']),'direct_evidence':'p2_run only','related_deep_claim_ids':records['P2-X02']['related_deep_claim_ids'],'manual':records['P2-X02']['manual']})

    # G1
    sources=[]
    for s in ['docs/phase2-8022/README.md','docs/phase2-8022/questions.tsv','docs/phase2-8022/baseline.json',
              'phase2-work/a01-snapshot/cards/G1/result.json','phase2-work/releases/mysql-8022-p2-a02.zip',
              'phase2-work/candidate-a02/sprint8022','phase2-work/a02/logs/command-results.json',
              'phase2-work/a02/logs/clean-artifacts/output__p2__a02-checks.json',
              'phase2-work/a02/logs/clean-artifacts/output__p2__negative-checks.json',
              'phase2-work/a02/logs/clean-artifacts/output__p2__reverse-validation.json',
              'phase2-work/a02/logs/clean-artifacts/output__p2__audit.json',
              'phase2-work/a02/logs/inspect-a02.json',
              'phase2-work/a02/README.md']:
        add_source(sources,s)
    result_cards = {c: {'status': status, 'result_path': 'phase2-work/a02/' + c + '/result.json'} for c in A01_CARDS}
    g1 = {'task_id':'G1','wave':'A','status':status,'target':'8.0.22',
          'dependencies':[c for c in A01_CARDS if c!='G1'],
          'sources':sources,
          'changes':['A02 repairs completed in a new candidate copy; A01 artifacts and root cards preserved','52-command clean-extraction suite (R6 23, 7+1 examples, 12 per-card lookups, P2 checks, 7 A02 negatives, Q03 swap negative) all exit 0','result cards generated from real command log and artifacts, not hardcoded success'],
          'evidence':{'q01_q08':a02.get('q01_q08'),'g1_queries':a02.get('g1_queries'),'r6_examples':a02.get('r6_examples'),
                      'negative_checks':neg,'reverse_validation':val,'audit':audit,'source_inspect':inspect,
                      'result_cards':result_cards,'result_card_count':len(result_cards),
                      'release':{'path':'phase2-work/releases/mysql-8022-p2-a02.zip','sha256':log.get('release_sha256')},
                      'clean_extraction':{'path':log.get('clean_dir'),'command_count':len(log.get('commands') or []),
                                          'all_exit_zero':log.get('all_commands_exit_zero'),'log':'phase2-work/a02/logs/command-results.json'},
                      'a01_preserved':A01_SHA,
                      'baseline_hashes':baseline_hashes,
                      'a01_root_cards_equal_snapshot':True},
          'acceptance':{'clean_offline_queries':'Q01-Q08, 7+1 R6 examples and per-card lookups pass in clean extraction',
                        'r6_offline_regression':'23 R6 commands exit 0',
                        'negative_cases':'7/7 rejected by query/validation/audit; Q03-0021 swap rejected by Q03 check',
                        'preview':log.get('release_sha256')},
          'verification':ver(REQUIRED_IDS),
          'untested_reasons':['Only wave A is in scope; B/C/reserve are untouched.','Only selected deep claims are packaged (28 claims/172 steps/71 raw cases); full 2,219-case library is not copied.',
                              'New database runs are the 8 verified A01 runs (4 specs x 2, 132 steps), not rerun in A02; no A02 database run was needed for reference/coverage repairs.',
                              'F-SUBSTRING selected subset only; original 192 combinations/576 unit-model steps, 48 alias examples and 27 NULL steps are not fully packaged.',
                              'CHARACTER_LENGTH alias not directly executed; 272 collation comparison semantics, whitebox, replication, privileges and special environments are not extended.'],
          'notes':'A02 repair complete. Stop for independent review; do not start B/C/reserve.'}
    card_results['G1']=g1

    # write all cards only after every check succeeded
    for c in A01_CARDS:
        need(c in card_results, 'missing card ' + c)
        d = outroot / c; d.mkdir(parents=True, exist_ok=True)
        (d / 'result.json').write_text(json.dumps(card_results[c], ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'status':'PASS','cards':len(card_results),'commands':len(cmds),'required':len(REQUIRED_IDS),
                      'out_root':str(outroot),'release_sha256':log.get('release_sha256')}, ensure_ascii=False))

if __name__ == '__main__': main()
