"""Run only built-in regression cases on a disposable, pinned, socket-only server."""
import argparse
import datetime
import decimal
import json
import sys
import time
from contextlib import ExitStack
from pathlib import Path

import pymysql
import simple_cases
import regression_cases
from simple_results import digest, problems, BINARY, TARGET

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lab.mysql8022.instance import isolated_instance, resolve_basedir, sha256_file


def value(v):
    if isinstance(v, decimal.Decimal):
        return int(v) if v == v.to_integral_value() else str(v)
    if isinstance(v, bytes):
        return v.decode('utf8')
    return v


def execute(cur, step):
    start = time.monotonic()
    result = dict(sql=step['sql'], conn=step.get('conn','A'), errno=0, rows=None, warning_codes=[])
    try:
        result['affected'] = cur.execute(step['sql'])
        if cur.description:
            result['rows'] = [[value(v) for v in row] for row in cur.fetchall()]
            result['columns'] = [d[0] for d in cur.description]
            result['types'] = [d[1] for d in cur.description]
    except pymysql.MySQLError as exc:
        result.update(errno=exc.args[0], message=str(exc.args[1]))
    result['elapsed_ms'] = round((time.monotonic()-start)*1000,3)
    # SHOW WARNINGS runs on the same connection before the next application SQL.
    if result['errno'] or cur.warning_count:
        try:
            cur.execute('SHOW WARNINGS')
            result['diagnostics'] = [list(row) for row in cur.fetchall()]
            result['warning_codes'] = [r[1] for r in result['diagnostics'] if r[0]=='Warning']
        except pymysql.MySQLError as exc:
            result['diagnostic_error'] = str(exc)
    result['errors'] = problems(step, result)
    return result


def run_case(inst, control, case, schema, deadline):
    record = dict(digest=digest(case), steps=[], cleanup=[], clean=False, complete=False)
    control.execute(f'CREATE DATABASE {schema} CHARACTER SET utf8mb4')
    try:
        with ExitStack() as stack:
            cursors = {}
            for label in sorted({'A'} | {s.get('conn','A') for s in case['steps']}):
                db = stack.enter_context(inst.connect(database=schema,read_timeout=10,write_timeout=10))
                cur = stack.enter_context(db.cursor())
                cur.execute('SET SESSION max_execution_time=5000, innodb_lock_wait_timeout=2, lock_wait_timeout=3')
                cursors[label] = cur
                record.setdefault('connections',{})[label] = db.thread_id()
            try:
                for step in case['steps']:
                    if time.monotonic() > deadline:
                        raise TimeoutError('Suite time limit reached')
                    response = execute(cursors[step.get('conn','A')],step)
                    record['steps'].append(response)
                    if response['errors']:
                        break
                else:
                    record['complete'] = True
            finally:
                for cur in cursors.values():
                    cur.execute('ROLLBACK')
                for sql in case['cleanup']:
                    # The newly created schema is private to this case.
                    record['cleanup'].append(execute(cursors['A'],dict(sql=sql,expect_errno=0)))
                cursors['A'].execute('SHOW FULL TABLES')
                tables = cursors['A'].fetchall()
                cursors['A'].execute('SELECT ROUTINE_NAME FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE()')
                routines = cursors['A'].fetchall()
                record['clean'] = not tables and not routines and all(not r['errors'] for r in record['cleanup'])
    finally:
        control.execute(f'DROP DATABASE {schema}')
    return record


def run(designs, seconds):
    if sha256_file(resolve_basedir()/'bin/mysqld') != BINARY:
        raise RuntimeError('Unexpected MySQL build')
    results = dict(cases={}, started=datetime.datetime.now(datetime.timezone.utc).isoformat())
    with isolated_instance(extra_args=['--secure-file-priv=NULL']) as inst:
        results['binary'] = inst.fingerprint['mysqld_sha256']
        with inst.connect() as db, db.cursor() as control:
            control.execute('SELECT VERSION(), @@server_uuid, @@sql_mode, @@skip_networking, @@transaction_isolation')
            version, uuid, mode, private, isolation = control.fetchone()
            if version != TARGET or private != 1 or results['binary'] != BINARY:
                raise RuntimeError('Unexpected server configuration')
            results.update(version=version, instance_id=uuid, sql_mode=mode, isolation=isolation)
            deadline = time.monotonic()+seconds
            for i, case in enumerate(designs):
                cid = case['case_id']
                schema = ('sc_case_home' if cid == 'reg-database' else
                          'sc_mt_home' if cid.startswith('reg-mt-') else f'simple_case_{i}')
                rec = run_case(inst,control,case,schema,deadline)
                results['cases'][cid] = rec
                ok = rec['complete'] and rec['clean']
                print('PASS' if ok else 'FAIL',cid,len(rec['steps']),flush=True)
                if not ok:
                    print([s for s in rec['steps']+rec['cleanup'] if s['errors']],flush=True)
        proc = inst.proc
    results['clean_shutdown'] = proc.returncode == 0 and not inst.root.exists()
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True,type=Path,help='new output directory, existing runs will never be overwritten')
    parser.add_argument('--seconds',type=int,default=180,help='per suite after startup, 1 to 600')
    args = parser.parse_args()
    if not 1 <= args.seconds <= 600:
        parser.error('invalid time limit')
    designs = simple_cases.designs() + regression_cases.cases()
    if not 0 < len(designs) <= 320 or len({c['case_id'] for c in designs})!=len(designs) or sum(len(c['steps']) for c in designs)>5000:
        parser.error('check number of cases, IDs and steps')
    args.out.mkdir(parents=True,exist_ok=False)
    for suffix in ('a','b'):
        results = run(designs,args.seconds)
        (args.out/f'simple-{suffix}.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        if not results['clean_shutdown'] or not all(r['complete'] and r['clean'] for r in results['cases'].values()):
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
