"""Build R1 delivery lists from output/catalog.jsonl and output/branches.jsonl.

Run after tools/build.py.  Execution status (verified/observed/candidate) and
citation level (behavior/observed/restricted/candidate) are reported separately.
"""
from pathlib import Path
import csv, json, collections

B = Path(__file__).resolve().parents[1]
O = B / 'output'
cards = [json.loads(l) for l in (O / 'catalog.jsonl').read_text().splitlines()]
details = {d['id']: d for d in (json.loads(l) for l in (O / 'branches.jsonl').read_text().splitlines())}
excluded = [json.loads(l) for l in (O / 'excluded.jsonl').read_text().splitlines()]
info = json.loads((O / 'stats.json').read_text())


def tsv(name, header, rows):
    with (O / name).open('w', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)


done, verified, observed_entries, unverified, exclusions, pending_entries = [], [], [], [], [], []
divergences, defects, nexts, notes, review_rows = [], [], [], [], []
by_status = collections.defaultdict(list)
by_citation = collections.defaultdict(list)
runcache = {}


def state_of(cit):
    if cit.get('behavior', 0):
        return '含可引用行为'
    if cit.get('pending', 0):
        return '待核'
    if cit.get('observed', 0) + cit.get('restricted', 0):
        return '仅执行观察'
    return '仅文档候选'


for c in cards:
    d = details.get(c['id'])
    if not d:
        done.append([c['id'], c['name'], c['category'], '无', 0, 0, 0, 0, '未开始', ''])
        continue
    br = d['branches'] or []
    st = collections.Counter(b.get('status', 'candidate') for b in br)
    cit = collections.Counter(b.get('citation', 'observed') for b in br)
    v = (d.get('verification') or {}).get('status', 'candidate')
    done.append([c['id'], c['name'], c['category'], d['work_file'], len(br), st['verified'], st['observed'],
                 st['candidate'], v, cit['behavior'], cit['observed'], cit['restricted'], cit['candidate'], cit['pending'],
                 state_of(cit), ';'.join(d.get('omissions') or [])[:300]])
    ev = [f"{e['run']}#{','.join(str(s) for s in e['seq'])}" for b in br if b.get('status') in ('verified', 'observed')
          for e in (b.get('evidence') or [])]
    ecols = [c['id'], c['name'], c['category'], v, st['verified'], st['observed'], st['candidate'],
             cit['behavior'], cit['observed'], cit['restricted'], cit['candidate'], cit['pending'],
             ';'.join(sorted(set(ev)))[:400], (d.get('verification') or {}).get('notes', '')[:300]]
    if st['verified']:
        verified.append(ecols)
    elif st['observed']:
        observed_entries.append(ecols)
    else:
        reasons = sorted({u for b in br for u in (b.get('unknown') or [])})
        unverified.append([c['id'], c['name'], c['category'], len(br), ';'.join(reasons)[:400],
                          ';'.join(d.get('omissions') or [])[:300]])
    if cit['pending']:
        pending_entries.append([c['id'], c['name'], c['category'], cit['pending'], cit['behavior'],
                                cit['observed'], cit['restricted'], cit['candidate'], v,
                                ';'.join(d.get('omissions') or [])[:300]])
    for e in d.get('exclusions') or []:
        exclusions.append([c['id'], c['name'], e.get('feature', ''), e.get('introduced', ''), e.get('source', ''),
                           e.get('note', '')[:200]])
    if d.get('next'):
        nexts.append([c['id'], c['name'], c['category'], ' | '.join(str(x) for x in d['next'])[:800]])
    if d.get('notes_for_integrator') and str(d['notes_for_integrator']).strip() not in ('-', '', '无'):
        notes.append([c['id'], c['name'], str(d['notes_for_integrator'])[:800]])
    vnotes = (d.get('verification') or {}).get('notes', '')
    unknowns = [u for b in br for u in (b.get('unknown') or [])]
    if vnotes or unknowns:
        divergences.append([c['id'], c['name'], c['category'], vnotes[:500],
                            ' | '.join(unknowns)[:900]])
    for i, b in enumerate(br, 1):
        bst = b.get('status', 'candidate')
        bcit = b.get('citation', 'observed')
        bevid = ';'.join(f"{e['run']}#{','.join(str(s) for s in e.get('seq', []))}"
                         for e in (b.get('evidence') or []))
        bproves = ' | '.join(str(e.get('proves', '')) for e in (b.get('evidence') or []) if e.get('proves'))
        brow = [c['id'], c['name'], c['category'], b.get('branch_id', f"{c['id']}#B{i}"), i,
                b.get('form', '')[:200], b.get('action', '')[:300], bst, bcit, bevid[:400], bproves[:600],
                ' | '.join(str(u) for u in (b.get('unknown') or []))[:600]]
        by_status[bst].append(brow)
        by_citation[bcit].append(brow)
        review = b.get('review') or {}
        for m in review.get('mismatches') or []:
            rc = m.get('recheck') or {}
            review_rows.append([c['id'], c['name'], c['category'], b.get('branch_id', f"{c['id']}#B{i}"),
                                b.get('form', '')[:200], m.get('run', ''), m.get('seq', ''), m.get('role', ''),
                                str(m.get('expected', ''))[:200], str(m.get('actual', ''))[:300],
                                m.get('disposition', ''), str(m.get('basis', ''))[:600],
                                (str(rc.get('run', '')) + '#' + ','.join(str(x) for x in rc.get('seq', []))) if rc else ''])
        for e in b.get('evidence') or []:
            if e.get('run') not in runcache:
                f = B / e['run']
                runcache[e['run']] = json.loads(f.read_text()) if f.is_file() else {}
            run = runcache[e['run']]
            if run.get('server_died'):
                tail = ''
                for stp in run.get('steps', []):
                    if stp.get('server_died'):
                        for line in (stp.get('server_log_tail') or '').splitlines():
                            if 'got signal' in line or 'Assertion' in line:
                                tail = line.strip()
                                break
                defects.append([c['id'], c['name'], b.get('action', '')[:300], e['run'],
                                ','.join(str(x) for x in e.get('seq', [])), tail[:200]])

BHEAD = 'id name category branch_id branch form action status citation evidence proves unknown'
tsv('delivery-tasks.tsv', 'id name category work_file branches verified observed candidate verification_status citation_behavior citation_observed citation_restricted citation_candidate citation_pending state omissions', done)
tsv('delivery-verified.tsv', 'id name category verification_status verified observed candidate citation_behavior citation_observed citation_restricted citation_candidate citation_pending evidence notes', verified)
tsv('delivery-observed.tsv', 'id name category verification_status verified observed candidate citation_behavior citation_observed citation_restricted citation_candidate citation_pending evidence notes', observed_entries)
tsv('delivery-pending.tsv', 'id name category pending behavior observed restricted candidate verification_status omissions', pending_entries)
tsv('delivery-unverified.tsv', 'id name category branches reasons omissions', unverified)
tsv('delivery-exclusions.tsv', 'id name feature introduced source note', exclusions)
tsv('delivery-divergences.tsv', 'id name category verification_notes unknown', divergences)
tsv('delivery-next.tsv', 'id name category next_round_suggestions', nexts)
tsv('delivery-integrator-notes.tsv', 'id name notes_for_integrator', notes)
tsv('delivery-defects.tsv', 'id name action run seq server_log', defects)
for name, key in [('delivery-branch-verified.tsv', 'verified'), ('delivery-branch-observed.tsv', 'observed'),
                  ('delivery-branch-candidate.tsv', 'candidate')]:
    tsv(name, BHEAD, by_status[key])
tsv('delivery-branch-unverified.tsv', BHEAD, by_status['candidate'])
for name, key in [('delivery-citation-behavior.tsv', 'behavior'), ('delivery-citation-observed.tsv', 'observed'),
                  ('delivery-citation-pending.tsv', 'pending'),
                  ('delivery-citation-restricted.tsv', 'restricted'), ('delivery-citation-candidate.tsv', 'candidate')]:
    tsv(name, BHEAD, by_citation[key])
tsv('delivery-mismatch-review.tsv', 'id name category branch_id form run seq role expected actual disposition basis recheck', review_rows)

cits = info.get('work_citation', {})
counts = info.get('work_status', {})
verified_cits = info.get('work_citable_entries', 0)
md = ['# MySQL 8.0.22 SQL 测试因子知识库 · 首周深化版 R1 交付清单', '',
      f"- 条目总数：{len(cards)}；已深化条目：{len(details)}；未开始：{len(cards) - len(details)}",
      f"- 分支状态：verified {counts.get('verified', 0)}、observed {counts.get('observed', 0)}、candidate {counts.get('candidate', 0)}",
      f"- 可引用分级：behavior {cits.get('behavior', 0)}、observed {cits.get('observed', 0)}、"
      f"pending {cits.get('pending', 0)}、restricted {cits.get('restricted', 0)}、candidate {cits.get('candidate', 0)}",
      f"- 条目级：有可引用行为 {verified_cits}；有基础样例 {info.get('sample_topics', 0)}；"
      f"有深化证据 {info.get('work_evidence_entries', 0)}；无基础样例但有深化证据 {info.get('work_sample_gap', 0)}",
      f"- 版本排除项：{len(exclusions)}（条目内）+ {len(excluded)}（排除表）；已复核预期不符记录 {len(review_rows)} 条", '',
      '> verified 只表示对应 SQL 在记录的 MySQL 8.0.22 条件下真实执行。只有 citation=behavior 的分支有显式行/错误码判据，'
      '可作为行为结论引用；pending 是待核、不得当作行为结论；observed/restricted 仅作执行观察。sample_steps 是旧 93 条基础样例，深化证据在 evidence 与 branches.jsonl。', '',
      '## 任务完成清单', '', '见 output/delivery-tasks.tsv', '',
      '## 已验证清单', '', '条目级见 output/delivery-verified.tsv；观察条目见 output/delivery-observed.tsv；'
      '分支级 verified/observed/candidate 见 delivery-branch-*.tsv', '',
      '## 可引用行为清单', '', '见 output/delivery-citation-behavior.tsv（条目与分支另见 delivery-tasks.tsv）', '',
      '## 待核清单', '', '见 output/delivery-citation-pending.tsv 与 output/delivery-pending.tsv', '',
      '## 未验证 / 仅观察清单', '', '候选条目见 output/delivery-unverified.tsv；'
      '仅观察/受限分支见 delivery-citation-observed.tsv 与 delivery-citation-restricted.tsv', '',
      '## 版本排除清单', '', '见 output/delivery-exclusions.tsv 与 output/excluded.jsonl', '',
      '## 预期不符复核', '', '见 output/delivery-mismatch-review.tsv；全库 141 条见 output/r1/disagreement-triage.tsv', '',
      '## 手册与实测分歧 / 待复核', '', '见 output/delivery-divergences.tsv', '',
      '## 下一轮补充建议', '', '见 output/delivery-next.tsv；集成备注见 output/delivery-integrator-notes.tsv', '',
      '## 稳定性缺陷线索（隔离实例内复现，仅归档）', '', '见 output/delivery-defects.tsv', '']
(O / 'delivery.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
print(json.dumps({'tasks': len(done), 'verified_entries': len(verified), 'observed_entries': len(observed_entries),
                  'unverified_entries': len(unverified), 'exclusions': len(exclusions),
                  'review_rows': len(review_rows), 'branch_verified': len(by_status['verified']),
                  'branch_observed': len(by_status['observed']), 'branch_candidate': len(by_status['candidate']),
                  'pending_entries': len(pending_entries),
                  'citation': {k: len(v) for k, v in by_citation.items()}}, ensure_ascii=False))
