"""R2 citation classifier: bind every behavior claim to target-step criteria.

R2 rules
--------
* A behavior branch needs target evidence (action-equal step, a target role from
  the binding review, or review-supplied target_steps) and at least one
  independently asserted criterion step (expect_errno / expect_rows that
  matched).  Criteria may be a readback step explicitly chosen by a review.
* Old citation labels are not trusted.  A verified branch with no target
  criterion becomes pending (待核) if it used to be behavior, otherwise
  observed.
* claim_review overrides are still validated: if the referenced criteria are
  missing or failed, behavior is revoked.
"""
import json
import csv
from pathlib import Path

B = Path(__file__).resolve().parents[1]
CACHE = {}
ROLES = None
OLD = None


def old_citations():
    global OLD
    if OLD is None:
        OLD = {}
        f = B / 'output/r2/inputs/r1-citation-snapshot.tsv'
        if f.is_file():
            for r in csv.DictReader(f.open(), delimiter='\t'):
                OLD[r['branch_id']] = r.get('r1_citation')
    return OLD


def load_run(path):
    if path not in CACHE:
        f = B / path
        CACHE[path] = json.loads(f.read_text()) if f.is_file() else None
    return CACHE[path]


def roles():
    global ROLES
    if ROLES is None:
        ROLES = {}
        f = B / 'output/r1/branch-step-roles.tsv'
        if f.is_file():
            for r in csv.DictReader(f.open(), delimiter='\t'):
                ROLES[(r['branch_id'], r['run'], int(r['seq']))] = r['role']
    return ROLES


def norm(s):
    return ' '.join((s or '').strip().rstrip(';').split())


def cited(b):
    out = []
    for e in b.get('evidence') or []:
        run = load_run(e.get('run', ''))
        if not run:
            continue
        by_seq = {s.get('seq'): s for s in run.get('steps') or []}
        for seq in e.get('seq') or []:
            s = by_seq.get(seq)
            if s is not None:
                out.append((e['run'], seq, s))
    return out


def keys(refs):
    return [{'run': r, 'seq': q} for r, q, _ in refs]


def key_set(items):
    return {(x.get('run'), x.get('seq')) for x in items or []}


def explicit(s):
    return ((s.get('expect_errno') is not None or s.get('expect_rows') is not None)
            and s.get('errno_ok') is not False and s.get('rows_ok') is not False)


def target_refs(b, refs):
    review = b.get('claim_review') or {}
    if review.get('target_steps'):
        wanted = key_set(review.get('target_steps'))
        found = [(r, q, s) for r, q, s in refs if (r, q) in wanted]
        if found:
            return found
    bid = b.get('branch_id')
    mapped = [(r, q, s) for r, q, s in refs if roles().get((bid, r, q)) == 'target']
    if mapped:
        return mapped
    action = norm(b.get('action'))
    return [(r, q, s) for r, q, s in refs if norm(s.get('sql')) == action]


def criteria_refs(b, refs, targets):
    review = b.get('claim_review') or {}
    if review.get('criteria_steps'):
        wanted = key_set(review.get('criteria_steps'))
        found = [(r, q, s) for r, q, s in refs if (r, q) in wanted]
        if found:
            return found
    return [(r, q, s) for r, q, s in targets if explicit(s)]


def valid_criteria(criteria, refs):
    if not criteria:
        return False, 'no criterion steps'
    have = {(r, q): s for r, q, s in refs}
    for r, q, s in criteria:
        if (r, q) not in have:
            return False, 'criterion step not cited ' + str(r) + '#' + str(q)
        if not explicit(s):
            return False, 'criterion not explicit/matched ' + str(r) + '#' + str(q)
    return True, ''


def anomaly(refs):
    for _, _, s in refs:
        if s.get('server_died') or s.get('errno') in (2006, 2013):
            return True
    return False


def default_target_facts(b):
    form = (b.get('form') or '').strip()
    action = (b.get('action') or '').strip()
    text = form or action
    if action and action not in text:
        text = (text + '；动作：' + action) if text else action
    return [text[:600]] if text else []


def default_citation(b, refs, targets, criteria):
    ok, why = valid_criteria(criteria, refs)
    if b.get('status') == 'candidate':
        return 'candidate', ''
    if anomaly(refs):
        return 'restricted', 'connection or server anomaly'
    if b.get('status') == 'observed':
        return 'observed', ''
    if targets and ok:
        return 'behavior', ''
    return None, why


def main():
    summary = {}
    changed = 0
    for f in sorted((B / 'work').glob('*.json')):
        d = json.loads(f.read_text())
        dirty = False
        for i, b in enumerate(d.get('branches') or [], 1):
            bid = f"{d['id']}#B{i}"
            if b.get('branch_id') != bid:
                b['branch_id'] = bid
                dirty = True
            refs = cited(b)
            targets = target_refs(b, refs)
            criteria = criteria_refs(b, refs, targets)
            review = b.get('claim_review')
            old = b.get('citation')
            if b.get('status') == 'candidate':
                level = 'candidate'
                reason = 'no execution evidence'
            elif anomaly(refs) and not (isinstance(review, dict) and review.get('verdict') in ('observed', 'pending')):
                level = 'restricted'
                reason = 'connection or server anomaly'
            elif isinstance(review, dict) and review.get('verdict'):
                verdict = review.get('verdict')
                if verdict == 'behavior':
                    if b.get('status') != 'verified':
                        level, reason = 'observed', 'behavior requires verified status'
                        review['verdict'] = 'observed'
                        review['invalidated'] = reason
                        dirty = True
                    elif review.get('reviewed') == 'auto-r2' and old_citations().get(bid) not in (None, 'behavior'):
                        level, reason = 'observed', 'R2 auto behavior cannot upgrade an R1 observed/restricted branch'
                        review['verdict'] = 'observed'
                        review['invalidated'] = reason
                        dirty = True
                    else:
                        ok, why = valid_criteria(criteria, refs)
                        if targets and ok:
                            level, reason = 'behavior', ''
                        else:
                            level, reason = 'observed', 'review behavior revoked: ' + (why or 'no target')
                            review['verdict'] = 'observed'
                            review['invalidated'] = reason
                            dirty = True
                elif verdict in ('observed', 'pending', 'restricted'):
                    level, reason = verdict, 'review verdict'
                else:
                    level, reason = 'observed', 'unknown review verdict'
            else:
                level, reason = default_citation(b, refs, targets, criteria)
                if level is None:
                    if old in ('behavior', 'pending'):
                        level, reason = 'pending', 'target has no independent criterion; pending review'
                    else:
                        level, reason = 'observed', reason or 'no target criterion'
                if level == 'behavior' and old_citations().get(bid) not in (None, 'behavior'):
                    level, reason = 'observed', 'R2 auto behavior cannot upgrade an R1 observed/restricted branch'
                if level in ('behavior', 'pending') and not isinstance(review, dict):
                    b['claim_review'] = {
                        'verdict': level,
                        'target_facts': default_target_facts(b),
                        'target_steps': keys(targets),
                        'criteria_steps': keys(criteria),
                        'basis': ('target step has explicit expect_errno/expect_rows and matched'
                                  if level == 'behavior' else
                                  'no independent criterion on target steps; pending review'),
                        'reviewed': 'auto-r2',
                        'source': 'rule',
                    }
                    dirty = True
            if b.get('citation') != level:
                b['citation'] = level
                dirty = True
            current = b.get('claim_review')
            if isinstance(current, dict) and current.get('verdict') in ('behavior', 'pending') and not current.get('target_facts'):
                current['target_facts'] = default_target_facts(b)
                dirty = True
            summary[level] = summary.get(level, 0) + 1
            if reason:
                summary['reason_' + reason.split(':')[0]] = summary.get('reason_' + reason.split(':')[0], 0) + 1
        if dirty:
            with f.open('w', encoding='utf-8') as fh:
                json.dump(d, fh, ensure_ascii=False, indent=1)
                fh.write('\n')
            changed += 1
    print(json.dumps({'changed_files': changed, 'citation': summary}, ensure_ascii=False))


if __name__ == '__main__':
    main()
