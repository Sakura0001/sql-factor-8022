"""Offline read-only entry point for LLMs (MySQL 8.0.22).

Default: exact SQL name, alias or ID.  Deep evidence is kept separate from the
old baseline samples:

  python3 -B lookup.py BINARY
  python3 -B lookup.py BINARY --branches --proof
  python3 -B lookup.py "ALTER TABLE PARTITION" --branches --proof --step-limit 5
  python3 -B lookup.py --branch 15.1-ALTER-TABLE-PARTITION#B1 --proof
  python3 -B lookup.py --run probe-20261216T034325Z-0ae4a7 --seq 9
  python3 -B lookup.py --run work/evidence/A/binary.json --seq 12 --step-limit 5
"""
import json, argparse, re, csv
from pathlib import Path

base = Path(__file__).resolve().parent


def rows(name):
    return [json.loads(s) for s in (base / 'output' / (name + '.jsonl')).read_text().splitlines()]


def _norm(s):
    return ' '.join((s or '').strip().rstrip(';').split())


def _parse_seq(spec):
    if not spec:
        return None
    out = set()
    for part in str(spec).split(','):
        part = part.strip()
        if not part:
            continue
        if '-' in part:
            a, b = part.split('-', 1)
            out.update(range(int(a), int(b) + 1))
        else:
            out.add(int(part))
    return out


_RUN_CACHE = {}
_EVIDENCE_CACHE = {}
_ROLE_CACHE = None
_CHARSET_CACHE = None
_FACTOR_CACHE = None
_RUN_REF_CACHE = {}
_FACTOR_REF_INDEX = None


def _role_map():
    """Optional target/setup/control roles from the R1 binding review."""
    global _ROLE_CACHE
    if _ROLE_CACHE is None:
        _ROLE_CACHE = {}
        f = base / 'output/r1/branch-step-roles.tsv'
        if f.is_file():
            lines = f.read_text(encoding='utf-8').splitlines()
            header = lines[0].split('\t') if lines else []
            for line in lines[1:]:
                cols = line.split('\t')
                if len(cols) >= 4 and header[:4] == ['branch_id', 'run', 'seq', 'role']:
                    _ROLE_CACHE[(cols[0], cols[1], int(cols[2]))] = cols[3]
    return _ROLE_CACHE


def _load_json(path):
    path = str(path)
    if path not in _EVIDENCE_CACHE:
        f = base / path
        _EVIDENCE_CACHE[path] = json.loads(f.read_text()) if f.is_file() else None
    return _EVIDENCE_CACHE[path]


def _resolve_run(name):
    """Return a path relative to sprint8022, accepting a path or a run_id."""
    if not name:
        return None
    p = base / name
    if p.is_file():
        return str(p.relative_to(base))
    if name in _RUN_CACHE:
        return _RUN_CACHE[name]
    for f in sorted((base / 'work' / 'evidence').rglob('*.json')):
        try:
            d = json.loads(f.read_text())
        except Exception:
            continue
        if d.get('run_id') == name:
            _RUN_CACHE[name] = str(f.relative_to(base))
            return _RUN_CACHE[name]
    return None


def _branch_map():
    return {d['id']: d for d in rows('branches')}


def _charset_inventory():
    global _CHARSET_CACHE
    if _CHARSET_CACHE is None:
        f = base / 'output/r5/charset-collation-inventory.json'
        _CHARSET_CACHE = json.loads(f.read_text()) if f.is_file() else {'charsets': [], 'collations': []}
    return _CHARSET_CACHE


def _factor_rows():
    global _FACTOR_CACHE
    if _FACTOR_CACHE is None:
        f = base / 'output/r4/binary-varbinary-factors.tsv'
        _FACTOR_CACHE = list(csv.DictReader(f.open(), delimiter='\t')) if f.is_file() else []
    return _FACTOR_CACHE


def _run_ref_index(rel):
    """All branch references for a run, grouped by step seq."""
    if rel in _RUN_REF_CACHE:
        return _RUN_REF_CACHE[rel]
    idx = {}
    for d in rows('branches'):
        for b in d.get('branches') or []:
            for e in b.get('evidence') or []:
                if e.get('run') != rel:
                    continue
                ref = {'branch_id': b.get('branch_id'), 'entry_id': d['id'],
                       'status': b.get('status'), 'citation': b.get('citation'),
                       'form': b.get('form')}
                for sq in e.get('seq') or []:
                    idx.setdefault(sq, {})[ref['branch_id']] = ref
    for sq in list(idx):
        idx[sq] = [idx[sq][k] for k in sorted(idx[sq])]
    _RUN_REF_CACHE[rel] = idx
    return idx


def _factor_ref_index():
    global _FACTOR_REF_INDEX
    if _FACTOR_REF_INDEX is None:
        idx = {}
        for row in _factor_rows():
            fid = row.get('factor_id')
            fact = row.get('fact_citation')
            for role, text in (('criterion', row.get('criteria_refs')),
                               ('observation', row.get('observation_refs'))):
                for run, seq in _parse_refs(text):
                    idx.setdefault((run, seq), []).append(
                        {'factor_id': fid, 'fact_citation': fact, 'role': role})
        for key in list(idx):
            uniq = {(x['factor_id'], x['role']): x for x in idx[key]}
            idx[key] = [uniq[k] for k in sorted(uniq)]
        _FACTOR_REF_INDEX = idx
    return _FACTOR_REF_INDEX


def _parse_refs(text):
    out = []
    for part in (text or '').replace(';', ',').split(','):
        part = part.strip()
        if not part or part in ('无', '-'):
            continue
        if '#' not in part:
            continue
        run, seqs = part.rsplit('#', 1)
        for seq in seqs.split(','):
            if seq.strip():
                out.append((run, int(seq)))
    return out


def _raw_steps(refs):
    out = []
    for run, seq in refs:
        data = _load_json(run)
        if not data:
            continue
        step = next((s for s in data.get('steps', []) if s.get('seq') == seq), None)
        if step is None:
            continue
        out.append({
            'run': run, 'run_id': data.get('run_id'), 'seq': seq,
            'sql': step.get('sql'), 'errno': step.get('errno'),
            'expect_errno': step.get('expect_errno'), 'rows': step.get('rows'),
            'expect_rows': step.get('expect_rows'),
            'errno_ok': step.get('errno_ok'), 'rows_ok': step.get('rows_ok'),
            'warnings': step.get('warnings'),
        })
    return out


def _factor_result(factor_id, proof=False, citation=None):
    rows_f = _factor_rows()
    all_count = len(rows_f)
    counts = {}
    for r in rows_f:
        counts[r.get('fact_citation')] = counts.get(r.get('fact_citation'), 0) + 1
    if citation:
        rows_f = [r for r in rows_f if r.get('fact_citation') == citation]
    if str(factor_id).lower() == 'all':
        return {'mysql': '8.0.22', 'factor_count': len(rows_f),
                'fact_citation_counts': counts,
                'filter': {'citation': citation},
                'factors': [_factor_result(r['factor_id'], proof=proof) for r in rows_f]}
    row = next((r for r in rows_f if r.get('factor_id', '').lower() == str(factor_id).lower()), None)
    if not row:
        known = next((r for r in _factor_rows()
                      if r.get('factor_id', '').lower() == str(factor_id).lower()), None)
        if known and citation:
            return {'mysql': '8.0.22', 'factor_id': factor_id, 'factor_count': 0,
                    'factors': [], 'filter': {'citation': citation},
                    'error': 'factor does not match citation filter',
                    'known_fact_citation': known.get('fact_citation')}
        return {'mysql': '8.0.22', 'error': 'factor not found', 'factor': factor_id,
                'factor_count': 0, 'factors': [],
                'rule': '未命中保留未知；不会生成不存在的事实。'}
    crit = _parse_refs(row.get('criteria_refs'))
    obs = _parse_refs(row.get('observation_refs'))
    out = {
        'mysql': '8.0.22',
        'factor_count': 1,
        'rule': '事实级口径；branch_citation 与 fact_citation 分开。criteria_refs 才是本事实的显式判据；'
                'observation_refs 只是观察，不能自动升级。',
        'factor_id': row.get('factor_id'), 'type': row.get('type'), 'factor': row.get('factor'),
        'fact': row.get('fact'), 'conditions': row.get('conditions'), 'candidate_sql': row.get('candidate_sql'),
        'observed_result': row.get('observed_result'), 'measured': row.get('measured'),
        'branch_ids': row.get('branch_ids'), 'branch_citation': row.get('branch_citation'),
        'fact_citation': row.get('fact_citation'),
        'criteria_refs': [f'{r}#{q}' for r, q in crit],
        'observation_refs': [f'{r}#{q}' for r, q in obs],
        'criteria_steps': _raw_steps(crit),
        'source': 'output/r4/binary-varbinary-factors.tsv',
        'filter': {'citation': citation},
    }
    if proof:
        out['observation_steps'] = _raw_steps(obs)
    return out


def _charset_hits(q, search, category=None):
    """Return synthetic charset/collation items for name queries."""
    if category not in (None, '字符集', '排序规则'):
        return []
    inv = _charset_inventory()
    chars = inv.get('charsets') or []
    colls = inv.get('collations') or []
    if not q:
        if category == '字符集':
            return [{
                'id': 'charset:' + c['name'], 'name': c['name'], 'category': '字符集',
                'aliases': [c['name']], 'sample_seq': [], 'alias_seq': {},
                'kind': 'charset', 'charset': c, 'sources': [c.get('source')],
                'run_ids': [c.get('r5_run_id')],
            } for c in chars]
        if category == '排序规则':
            out = []
            for c in colls:
                parent = next((x for x in chars if x.get('name') == c.get('charset')), {})
                out.append({
                    'id': 'collation:' + c['name'], 'name': c['name'], 'category': '排序规则',
                    'aliases': [], 'sample_seq': [], 'alias_seq': {},
                    'kind': 'collation', 'collation': c,
                    'charset_info': {k: parent.get(k) for k in ('name', 'description', 'default_collation', 'maxlen')},
                    'sources': [c.get('source')],
                })
            return out
        return []
    qn = q.upper()
    matched_colls = []
    for c in colls:
        name = (c.get('name') or '').upper()
        ident = ('collation:' + c.get('name', '')).upper()
        if qn == name or qn == ident or (search and qn in name):
            matched_colls.append(c)
    matched_chars = []
    for c in chars:
        name = (c.get('name') or '').upper()
        ident = ('charset:' + c.get('name', '')).upper()
        if qn == name or qn == ident or (search and qn in name):
            matched_chars.append(c)
    out = []
    if category in (None, '字符集'):
        for c in matched_chars:
            out.append({
                'id': 'charset:' + c['name'], 'name': c['name'], 'category': '字符集',
                'aliases': [c['name']], 'sample_seq': [], 'alias_seq': {},
                'kind': 'charset', 'charset': c, 'sources': [c.get('source')],
                'run_ids': [c.get('r5_run_id')],
            })
    if category in (None, '排序规则'):
        for c in matched_colls:
            parent = next((x for x in chars if x.get('name') == c.get('charset')), {})
            out.append({
                'id': 'collation:' + c['name'], 'name': c['name'], 'category': '排序规则',
                'aliases': [], 'sample_seq': [], 'alias_seq': {},
                'kind': 'collation', 'collation': c,
                'charset_info': {k: parent.get(k) for k in ('name', 'description', 'default_collation', 'maxlen')},
                'sources': [c.get('source')],
            })
    return out


def _find_branch(branch_id):
    if not branch_id:
        return None
    if '#' not in branch_id:
        return None
    entry, num = branch_id.split('#', 1)
    num = num.upper().lstrip('B')
    try:
        n = int(num)
    except ValueError:
        return None
    d = _branch_map().get(entry)
    if not d:
        return None
    for b in d.get('branches') or []:
        if b.get('branch_id') == branch_id or b.get('branch_id') == f'{entry}#B{n}':
            return {'entry_id': entry, 'entry': d, 'branch': b}
    return None


def _branch_ok(b, branch=None, status=None, citation=None):
    if branch and b.get('branch_id') != branch:
        return False
    if status and b.get('status') != status:
        return False
    if citation and b.get('citation') != citation:
        return False
    return True


def _run_result(name, seqs, step_limit, step_offset, status=None, citation=None, branch=None):
    rel = _resolve_run(name)
    if not rel:
        return {'mysql': '8.0.22', 'error': 'run not found', 'query_run': name,
                'rule': '未命中保留未知；不会生成不存在的证据。'}
    data = _load_json(rel)
    all_steps = data.get('steps') or []
    ref_index = _run_ref_index(rel)
    filtered = bool(branch or status or citation)
    if filtered:
        allowed = set()
        for sq, refs in ref_index.items():
            if any(_branch_ok(r, branch, status, citation) for r in refs):
                allowed.add(sq)
        all_steps = [s for s in all_steps if s.get('seq') in allowed]
    if seqs is not None:
        all_steps = [s for s in all_steps if s.get('seq') in seqs]
    total = len(all_steps)
    page = all_steps[step_offset:step_offset + step_limit]
    page_seqs = [s.get('seq') for s in page]
    page_refs = {}
    page_refs_by_seq = {}
    for sq in page_seqs:
        refs = ref_index.get(sq, [])
        if filtered:
            refs = [r for r in refs if _branch_ok(r, branch, status, citation)]
        page_refs_by_seq[str(sq)] = [r['branch_id'] for r in refs]
        for r in refs:
            page_refs[r['branch_id']] = r
    referenced_by = [page_refs[k] for k in sorted(page_refs)]
    factor_idx = _factor_ref_index()
    factor_refs = []
    factor_refs_by_seq = {}
    for sq in page_seqs:
        fr = []
        for x in factor_idx.get((rel, sq), []):
            fr.append({'factor_id': x['factor_id'], 'fact_citation': x['fact_citation'],
                       'role': x['role'], 'seq': sq})
        fr.sort(key=lambda x: (x['factor_id'], x['role']))
        factor_refs_by_seq[str(sq)] = [{'factor_id': x['factor_id'],
                                        'fact_citation': x['fact_citation'],
                                        'role': x['role']} for x in fr]
        factor_refs.extend(fr)
    return {
        'mysql': '8.0.22',
        'rule': '证据来自隔离 MySQL 8.0.22 实例；step 是原始记录，expect_* 是原判据，errno_ok/rows_ok 是原判据是否匹配。'
                'referenced_by 是返回页各步关联分支的并集；referenced_by_by_seq 是按步集合。'
                'factor_refs 是事实级独立引用（criteria/observation），不混入分支引用。',
        'path': rel,
        'run': {k: v for k, v in data.items() if k != 'steps'},
        'total_steps': total,
        'offset': step_offset,
        'limit': step_limit,
        'next': step_offset + step_limit if total > step_offset + step_limit else None,
        'steps': page,
        'referenced_by': referenced_by,
        'referenced_by_by_seq': page_refs_by_seq,
        'factor_refs': factor_refs,
        'factor_refs_by_seq': factor_refs_by_seq,
        'filter': {'status': status, 'citation': citation, 'branch': branch,
                   'active': filtered},
    }


def _evidence_lines(items, branch_filter=None, status=None, citation=None, seqs=None,
                    step_limit=20, step_offset=0, include_review=True):
    """Build a paginated flat list of cited evidence steps for the matched items."""
    by_id = _branch_map()
    lines = []
    branch_summaries = []
    for it in items:
        d = by_id.get(it['id'])
        if not d:
            continue
        for b in d.get('branches') or []:
            if branch_filter and b.get('branch_id') != branch_filter:
                continue
            if status and b.get('status') != status:
                continue
            if citation and b.get('citation') != citation:
                continue
            claim = b.get('claim_review') or {}
            criteria_set = {(x.get('run'), x.get('seq')) for x in claim.get('criteria_steps') or []}
            target_set = {(x.get('run'), x.get('seq')) for x in claim.get('target_steps') or []}
            branch_summaries.append({
                'branch_id': b.get('branch_id'), 'entry_id': d['id'],
                'status': b.get('status'), 'citation': b.get('citation'),
                'claim_review': ({
                    'verdict': claim.get('verdict'),
                    'target_facts': claim.get('target_facts') or [],
                    'target_steps': claim.get('target_steps') or [],
                    'criteria_steps': claim.get('criteria_steps') or [],
                    'basis': claim.get('basis'),
                    'reviewed': claim.get('reviewed'),
                    'source': claim.get('source'),
                } if claim else None),
            })
            seen = set()
            for e in b.get('evidence') or []:
                runpath = e.get('run')
                data = _load_json(runpath) if runpath else None
                if not data:
                    continue
                steps = {s.get('seq'): s for s in data.get('steps') or []}
                for sq in e.get('seq') or []:
                    if seqs is not None and sq not in seqs:
                        continue
                    if (runpath, sq) in seen:
                        continue
                    seen.add((runpath, sq))
                    step = steps.get(sq)
                    if step is None:
                        continue
                    review = None
                    if include_review and isinstance(b.get('review'), dict):
                        review = {'citation': b['review'].get('citation'),
                                  'mismatches': [m for m in b['review'].get('mismatches') or []
                                                 if m.get('run') == runpath and m.get('seq') == sq],
                                  'updated': b['review'].get('updated')}
                    role = _role_map().get((b.get('branch_id'), runpath, sq))
                    if not role:
                        role = 'target' if _norm(step.get('sql')) == _norm(b.get('action')) else 'cited'
                    for m in (review or {}).get('mismatches', []):
                        role = m.get('role', role)
                    explicit_ok = ((step.get('expect_errno') is not None
                                    or step.get('expect_rows') is not None)
                                   and step.get('errno_ok') is not False
                                   and step.get('rows_ok') is not False)
                    is_criterion = (b.get('citation') == 'behavior'
                                    and (runpath, sq) in criteria_set and explicit_ok)
                    is_target = ((runpath, sq) in target_set) if target_set else (role == 'target')
                    lines.append({
                        'entry_id': d['id'], 'entry_name': d.get('name'),
                        'branch_id': b.get('branch_id'), 'branch_form': b.get('form'),
                        'subject': b.get('subject'), 'action': b.get('action'),
                        'status': b.get('status'), 'citation': b.get('citation'),
                        'run': runpath, 'run_id': data.get('run_id'), 'seq': sq,
                        'role': role, 'proves': e.get('proves'), 'review': review,
                        'is_criterion': is_criterion, 'is_target': is_target,
                        'step': step,
                    })
    total = len(lines)
    return {'total_steps': total, 'offset': step_offset, 'limit': step_limit,
            'next': step_offset + step_limit if total > step_offset + step_limit else None,
            'steps': lines[step_offset:step_offset + step_limit],
            'branches': branch_summaries}


def query(q='', category=None, search=False, proof=False, limit=12, offset=0, branches=False,
          branch=None, run=None, seq=None, status=None, citation=None,
          step_limit=20, step_offset=0, factor=None):
    if factor:
        unsupported = []
        if q: unsupported.append('query')
        if category: unsupported.append('category')
        if search: unsupported.append('search')
        if branches: unsupported.append('branches')
        if branch: unsupported.append('branch')
        if run: unsupported.append('run')
        if seq: unsupported.append('seq')
        if status: unsupported.append('status')
        if limit != 12: unsupported.append('limit')
        if offset: unsupported.append('offset')
        if step_limit != 20: unsupported.append('step_limit')
        if step_offset: unsupported.append('step_offset')
        if unsupported:
            return {'mysql': '8.0.22', 'factor': factor,
                    'error': 'unsupported option(s) with --factor: '+', '.join(unsupported),
                    'unsupported': unsupported,
                    'rule': '--factor 只支持 --citation、--proof；其他不适用选项显式报告，不静默忽略。'}
        return _factor_result(factor, proof=proof, citation=citation)
    if run:
        return _run_result(run, _parse_seq(seq), step_limit, step_offset,
                           status=status, citation=citation, branch=branch)
    if branch is None and q and '#B' in q.upper():
        entry = q.split('#', 1)[0]
        cand = _find_branch(q)
        if cand:
            branch, q = cand['branch']['branch_id'], entry
    found_branch = _find_branch(branch) if branch else None
    if branch:
        if not found_branch:
            return {'mysql': '8.0.22', 'rule': '分支不存在；未生成证据。',
                    'count': 0, 'items': [], 'branch_error': 'branch id not found: ' + str(branch),
                    'evidence': {'total_steps': 0, 'steps': [], 'offset': step_offset,
                                 'limit': step_limit, 'next': None},
                    'sample_steps': [], 'filter': {'status': status, 'citation': citation,
                                                   'branch': branch, 'active': True}}
        q = found_branch['entry_id']
    q = ' '.join(q.upper().split())
    filters_active = bool(branch or status or citation)
    by_id = _branch_map()
    hits = []
    exact_hits = []
    other_hits = []
    matched_branches = {}
    for r in rows('catalog'):
        if category and r['category'].upper() != category.upper():
            continue
        match = [x.upper() for x in [r['id'], r['name']] + r['aliases']]
        if q and q not in match and not (search and q in json.dumps(
                {k: v for k, v in r.items() if k not in ('sources', 'run_ids')},
                ensure_ascii=False).upper()):
            continue
        if filters_active:
            d = by_id.get(r['id'])
            if not d:
                continue
            matched = [b for b in (d.get('branches') or [])
                       if _branch_ok(b, branch, status, citation)]
            if not matched:
                continue
            matched_branches[r['id']] = matched
        hits.append(r)
        if q and q in match:
            exact_hits.append(r)
        else:
            other_hits.append(r)
    synthetic = []
    if not filters_active and category in (None, '字符集', '排序规则'):
        synthetic = _charset_hits(q, search, category)
    if synthetic:
        hits = exact_hits + synthetic + other_hits
    excluded = [] if filters_active else [r for r in rows('excluded') if q and q == r['name']]
    result = {'mysql': '8.0.22',
              'rule': '候选值与变化方向未逐项验证。基础样例 sample_steps 与深化证据 evidence 分开；'
                      'evidence 只支持对应 SQL 在记录条件下的结果；未命中不代表不支持。'
                      '字符集/排序规则按名查询来自实际 8.0.22 构建库存与 R5 逐字符集实测。',
              'count': len(hits), 'offset': offset,
              'next': offset + limit if len(hits) > offset + limit else None,
              'excluded': excluded, 'items': hits[offset:offset + limit]}
    if filters_active:
        result['filter'] = {'status': status, 'citation': citation, 'branch': branch,
                            'active': True}
        if not hits:
            result['note'] = ('no entry/branch matches the requested filter; '
                              'use the unfiltered query to see the full context')
    if branches:
        detail = {d['id']: d for d in rows('branches')}
        for it in result['items']:
            if it['id'] in detail:
                d = detail[it['id']]
                if filters_active:
                    all_branches = d.get('branches') or []
                    it['detail'] = {**d,
                                    'branches': matched_branches.get(it['id'], []),
                                    'total_branches': len(all_branches),
                                    'matched_branches': len(matched_branches.get(it['id'], []))}
                else:
                    it['detail'] = d
    if branch:
        found = found_branch
        if found and _branch_ok(found['branch'], branch, status, citation):
            result['branch'] = {
                'branch_id': found['branch']['branch_id'],
                'entry_id': found['entry_id'], 'entry_name': found['entry'].get('name'),
                'category': found['entry'].get('category'),
                'work_file': found['entry'].get('work_file'),
                'branch': found['branch'],
            }
        elif found:
            result['branch_error'] = 'branch does not match filters: ' + str(branch)
    if proof or branch:
        result['sample_note'] = 'sample_steps 是旧的 93 个基础样例（samples/ 两次运行），不是全部深化实测。'
        stats = json.loads((base / 'output/stats.json').read_text())
        data = json.loads((base / 'samples'/stats['run_ids'][-1]/'steps.json').read_text())
        seqs = set(i for r in result['items'] + excluded
                   for i in r['sample_seq'] + sum(r.get('alias_seq', {}).values(), []))
        result['environment'] = {k: v for k, v in data.items() if k != 'steps'}
        result['sample_steps'] = [s for s in data['steps'] if s['seq'] in seqs]
        result['evidence'] = _evidence_lines(result['items'], branch_filter=branch, status=status,
                                             citation=citation, seqs=_parse_seq(seq),
                                             step_limit=step_limit, step_offset=step_offset)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('q', nargs='?', default='')
    p.add_argument('--category')
    p.add_argument('--search', action='store_true')
    p.add_argument('--proof', action='store_true', help='include old sample_steps and deep evidence steps')
    p.add_argument('--branches', action='store_true', help='attach the full branch detail from output/branches.jsonl')
    p.add_argument('--branch', help='stable branch id, e.g. 15.1-ALTER-TABLE-PARTITION#B1')
    p.add_argument('--run', help='evidence run path or run_id')
    p.add_argument('--seq', help='seq filter: 12 or 8,9,12-14')
    p.add_argument('--status', choices=['verified', 'observed', 'candidate'], help='filter branches/steps by status')
    p.add_argument('--citation', choices=['behavior', 'observed', 'pending', 'restricted', 'candidate'],
                   help='filter branches/steps by citation level')
    p.add_argument('--limit', type=int, default=12, help='catalog item page size 1..100')
    p.add_argument('--offset', type=int, default=0)
    p.add_argument('--step-limit', type=int, default=20, help='evidence/run step page size 1..500')
    p.add_argument('--step-offset', type=int, default=0)
    p.add_argument('--factor', help='BINARY/VARBINARY fact-level factor id, e.g. B01, or all')
    opts = vars(p.parse_args())
    if not (1 <= opts['limit'] <= 100 and opts['offset'] >= 0):
        p.error('limit 1..100, offset >=0')
    if not (1 <= opts['step_limit'] <= 500 and opts['step_offset'] >= 0):
        p.error('step-limit 1..500, step-offset >=0')
    print(json.dumps(query(**opts), ensure_ascii=False))


if __name__ == '__main__':
    main()
