"""Run a JSON spec of SQL steps on a disposable, network-disabled MySQL 8.0.22 instance.

Usage:
    python3 -B tools/probe.py spec.json [--out work/evidence/<tag>/<run>.json] [--quiet]

Spec (all keys optional except steps):
{
  "label": "what this run proves",
  "connect": {"local_infile": false, "autocommit": true},
  "connections": {"c2": {"autocommit": false, "session": ["SET SESSION innodb_lock_wait_timeout=2"]}},
  "session": ["CREATE DATABASE d", "USE d"],
  "files": {"t.csv": "1,2\\n3,4\\n"},          # written under @FILEDIR@
  "steps": [
    {"label": "min", "sql": "CREATE TABLE t(a INT)", "conn": "c1"},
    {"label": "bad", "sql": "CREATE TABLE t(a INT)", "expect_errno": 1050},
    {"label": "rows", "sql": "SELECT 1", "expect_rows": [[1]]}
  ]
}

SQL may contain @FILEDIR@ which is replaced with the run's private file directory.
Every step records errno, message, rows, columns, affected rows, SHOW WARNINGS and duration.
Nothing here proves semantics; the recorded output is the evidence, the interpretation is yours.
Only the instance's own temporary directory is touched; no existing server or data is used.

Additions (all older fields are unchanged):
  client_note    set when the connection was found dead before the step and has been reopened
                 (the last USE of that connection is replayed), or when it could not be reopened;
                 also used for the raw-bytes retry after a client decode error
  extra_results  later result sets of a multi-result-set statement (CALL, multi-statement), each
                 with rows / columns / affected
  row_count      ROW_COUNT() of the statement, taken right after it (-1 after a statement that
                 returns a result set or after an error; a CALL reports the value of its last
                 result set). It is read with GET DIAGNOSTICS into the user variable
                 @__probe_row_count, because a plain SELECT ROW_COUNT() is a statement of its own
                 and clears the diagnostics area, which would empty the warnings field; the
                 variable is read back only after SHOW WARNINGS has run.
  row_count_source  'GET DIAGNOSTICS' | 'ROW_COUNT()' | 'skipped: ...' | 'unavailable' |
                 'not measured (raw retry)'
  warning_count  condition count the server reported for the statement (OK/EOF packet)
  nextset_error  set when a later result set of a multi-result-set statement (CALL) carried an
                 error; the step keeps errno=0 and the error is also visible in warnings
A step is never skipped and a dead server never aborts the run: if the server is gone the step is
recorded with errno=-1 and a client_note, so a statement that kills the server still leaves evidence.

Crash forensics:
  server_died     true when mysqld is gone after a step (process handle AND a new connection both
                  say so; a handle that reports an exit while the server still answers is recorded
                  as proc_handle_suspect instead of a crash)
  server_log_tail tail of the server error log, attached to the step that killed it
  SERVER_DIED     an extra record appended after that step; the remaining steps are not run
  killed_by_previous_step / server_died_after
                  set when the server answered one step and was gone by the next one (SHUTDOWN)
  ABORT           appended when the run itself raises (the steps collected so far are still returned)
--out is written even when the run aborts (instance start failure, cleanup error, Ctrl+C): the file
then carries an 'aborted' field and the steps collected so far.
"""
import argparse, fcntl, json, os, re, sys, time, uuid, datetime
from contextlib import closing
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE.parent))
from lab.mysql8022.instance import Instance  # noqa: E402
import pymysql  # noqa: E402

MAX_STEPS = 300
ROW_COUNT_VAR = '@__probe_row_count'
# Last run's evidence, kept outside run() so main() can still write --out when run() raises
# (instance start failure, cleanup error, Ctrl+C). Steps are appended to this same list.
PARTIAL = {'run_id': None, 'label': None, 'steps': [], 'server_died': False, 'server': None}
DEADLINE = 300.0
SLOTS = 3


def acquire_slot(wait=900.0):
    end = time.monotonic() + wait
    while time.monotonic() < end:
        for i in range(SLOTS):
            fd = os.open(f'/tmp/mysql8022-slot-{i}.lock', os.O_CREAT | os.O_RDWR, 0o644)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return fd
            except OSError:
                os.close(fd)
        time.sleep(2)
    raise SystemExit('no free MySQL instance slot')


def norm(x):
    if isinstance(x, bytes):
        return {'hex': x.hex()}
    if isinstance(x, (tuple, list)):
        return [norm(y) for y in x]
    if x is None or type(x) in (int, float, str):
        return x
    return str(x)


READONLY = ('SELECT', 'SHOW', 'DESCRIBE', 'DESC', 'EXPLAIN', 'WITH', 'TABLE', 'VALUES', 'HANDLER',
            'ANALYZE', 'CHECKSUM', 'CHECK')


def run(spec):
    PARTIAL['label'] = spec.get('label', '')
    PARTIAL['steps'] = []
    PARTIAL['server_died'] = False
    PARTIAL['run_id'] = ('probe-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
                         + '-' + uuid.uuid4().hex[:6])
    fd = acquire_slot()
    try:
        inst = Instance()
        filedir = inst.root / 'files'
        filedir.mkdir(exist_ok=True)
        for name, content in (spec.get('files') or {}).items():
            (filedir / name).write_text(content)
        # secure_file_priv defaults to NULL (file statements refused); set "secure_file_priv": "filedir"
        # in the spec to allow server side LOAD DATA INFILE / SELECT INTO OUTFILE inside this instance.
        sfp = spec.get('secure_file_priv', 'NULL')
        inst.extra_args = ['--secure-file-priv=' + (str(filedir) if sfp == 'filedir' else str(sfp))]
        try:
            inst.initialize()
            inst.start()
        except Exception:
            inst.cleanup()
            raise
        try:
            env = {}
            conns = {}
            conn_opts = {}
            last_use = {}

            def new_conn(name, raw=False):
                opts = conn_opts[name]
                params = dict(autocommit=opts.get('autocommit', True),
                              local_infile=bool(opts.get('local_infile', False)))
                if raw:
                    params['use_unicode'] = False
                c = inst.connect(**params)
                if last_use.get(name):
                    with closing(c.cursor()) as cur:
                        cur.execute(last_use[name])
                return c

            def open_conn(name, opts):
                conn_opts[name] = dict(opts)
                c = new_conn(name)
                conns[name] = c
                with closing(c.cursor()) as cur:
                    cur.execute('SELECT VERSION(), @@sql_mode, @@time_zone, @@character_set_server, '
                                '@@innodb_version, @@lower_case_table_names')
                    env[name] = norm(cur.fetchone())
                return c

            dead = {}

            def reopen(name):
                try:
                    conns[name].close()
                except Exception:
                    pass
                try:
                    conns[name] = new_conn(name)
                    dead.pop(name, None)
                    return True
                except Exception as e:
                    conns[name] = None
                    dead[name] = type(e).__name__ + ': ' + str(e)[:160]
                    return False

            def drain(cur, extra):
                """Collect every later result set; remember an error carried by one of them."""
                while True:
                    try:
                        if not cur.nextset():
                            return None
                    except Exception as e:
                        args = getattr(e, 'args', ())
                        return {'errno': args[0] if args and isinstance(args[0], int) else -1,
                                'message': str(args[1] if len(args) > 1 else e)[:200]}
                    extra.append({'rows': norm(cur.fetchall()) if cur.description else None,
                                  'columns': [c[0] for c in cur.description or []],
                                  'affected': cur.rowcount})

            def take_row_count(name):
                """Store ROW_COUNT() of the statement just run in @__probe_row_count.

                GET DIAGNOSTICS reads the diagnostics area without clearing it, so the conditions
                of the same statement stay available for the SHOW WARNINGS that follows.
                """
                c = conns.get(name)
                if c is None:
                    return False
                try:
                    with closing(c.cursor()) as cur:
                        cur.execute('GET DIAGNOSTICS ' + ROW_COUNT_VAR + ' = ROW_COUNT')
                    return True
                except Exception:
                    return False

            def read_row_count(name):
                """Read @__probe_row_count back. Runs after SHOW WARNINGS on purpose."""
                c = conns.get(name)
                if c is None:
                    return None
                try:
                    with closing(c.cursor()) as cur:
                        cur.execute('SELECT ' + ROW_COUNT_VAR)
                        return norm(cur.fetchone()[0])
                except Exception:
                    return None

            def execute(name, sql):
                extra = []
                row_count, source = None, None
                with closing(conns[name].cursor()) as cur:
                    cur.execute(sql)
                    affected = cur.rowcount
                    rows = norm(cur.fetchall()) if cur.description else None
                    cols = [c[0] for c in cur.description or []]
                    nextset_error = drain(cur, extra)
                    cond = getattr(cur, 'warning_count', 0) or 0
                    if not bookkeeping:
                        source = 'skipped: bookkeeping disabled'
                    else:
                        try:
                            cur.execute('GET DIAGNOSTICS ' + ROW_COUNT_VAR + ' = ROW_COUNT')
                            source = 'GET DIAGNOSTICS'
                        except Exception:
                            source = None
                if source is None:
                    if cond:
                        # Fallback only: a plain SELECT ROW_COUNT() would clear the conditions.
                        source = 'skipped: statement raised conditions (see warnings); use affected'
                    else:
                        try:
                            with closing(conns[name].cursor()) as cur:
                                cur.execute('SELECT ROW_COUNT()')
                                row_count = norm(cur.fetchone()[0])
                            source = 'ROW_COUNT()'
                        except Exception:
                            source = 'unavailable'
                return affected, rows, cols, extra, nextset_error, row_count, source, cond

            def alive(name):
                c = conns.get(name)
                if c is None:
                    return False
                try:
                    c.ping(reconnect=False)
                    return True
                except Exception:
                    return False

            def warnings(name):
                if conns.get(name) is None:
                    return None
                try:
                    with closing(conns[name].cursor()) as cur:
                        cur.execute('SHOW WARNINGS')
                        return norm(cur.fetchall())
                except Exception:
                    reopen(name)
                    return None

            base_opts = spec.get('connect') or {}
            # bookkeeping=False runs no extra statement after a step (no GET DIAGNOSTICS, no
            # SHOW WARNINGS), so SHOW PROFILE/SHOW PROFILES/ROW_COUNT() observations stay clean.
            bookkeeping = spec.get('bookkeeping', True)
            open_conn('c1', base_opts)
            for name, opts in (spec.get('connections') or {}).items():
                open_conn(name, {**base_opts, **opts})
            recs = []
            PARTIAL['steps'] = recs
            start = time.monotonic()

            def exec(conn, label, sql, expect_errno=None, expect_rows=None):
                seq = len(recs) + 1
                rec = {'seq': seq, 'conn': conn, 'label': label, 'sql': sql,
                       'expect_errno': expect_errno, 'expect_rows': expect_rows}
                t0 = time.monotonic()
                if re.match(r'^\s*USE\s', sql, re.I):
                    last_use[conn] = sql.strip().rstrip(';')
                if not alive(conn):
                    if reopen(conn):
                        rec['client_note'] = 'connection was dead and has been reopened; '
                    else:
                        rec['client_note'] = ('connection was dead and could not be reopened ('
                                              + dead.get(conn, 'unknown') + '); ')
                if conns.get(conn) is None:
                    rec.update(errno=-1, message='connection unavailable: ' + dead.get(conn, 'unknown'),
                               rows=None, columns=None, warnings=None, row_count=None,
                               row_count_source='unavailable')
                    rec['duration_ms'] = round((time.monotonic() - t0) * 1000, 2)
                    if expect_errno is not None:
                        rec['errno_ok'] = False
                    if expect_rows is not None:
                        rec['rows_ok'] = False
                    recs.append(rec)
                    return rec
                try:
                    affected, rows, cols, extra, nextset_error, row_count, rc_source, cond = execute(conn, sql)
                    rec.update(errno=0, message=None, affected=affected, rows=rows, columns=cols,
                               row_count_source=rc_source, warning_count=cond)
                    if extra:
                        rec['extra_results'] = extra
                    if nextset_error:
                        rec['nextset_error'] = nextset_error
                    rec['warnings'] = warnings(conn) if bookkeeping else None
                    rec['row_count'] = (read_row_count(conn) if rc_source == 'GET DIAGNOSTICS' else row_count) if bookkeeping else None
                except UnicodeDecodeError as e:
                    note = 'client decode error: ' + str(e)[:160]
                    rec['client_note'] = (rec.get('client_note') or '') + note
                    reopen(conn)
                    if sql.strip().split()[0].upper() in READONLY:
                        raw = new_conn(conn, raw=True)
                        try:
                            affected, rows, cols, _e, _ne = execute_raw(raw, sql)
                            rec.update(errno=0, message=None, affected=affected, rows=rows, columns=cols,
                                       row_count=None, row_count_source='not measured (raw retry)')
                            if _e:
                                rec['extra_results'] = _e
                            if _ne:
                                rec['nextset_error'] = _ne
                            rec['client_note'] = (rec.get('client_note') or '') + ' ; retried on a raw bytes connection'
                        except Exception as e2:
                            rec.update(errno=-1, rows=None, columns=None,
                                       message=note + ' ; raw retry failed: ' + type(e2).__name__ + ' ' + str(e2)[:160])
                        finally:
                            try:
                                raw.close()
                            except Exception:
                                pass
                    else:
                        rec.update(errno=-1, rows=None, columns=None,
                                   message=note + ' ; connection reopened, use HEX()/TO_BASE64() in the SQL')
                except pymysql.MySQLError as e:
                    msg = str(e.args[1]) if len(e.args) > 1 else str(e)
                    rec.update(errno=e.args[0] if e.args else -1, message=msg, rows=None, columns=None)
                    rc_ok = take_row_count(conn) if bookkeeping else False
                    rec['warnings'] = warnings(conn) if bookkeeping else None
                    rec['row_count'] = read_row_count(conn) if rc_ok else None
                    rec['row_count_source'] = 'GET DIAGNOSTICS' if rc_ok else 'unavailable'
                except Exception as e:  # timeout, protocol error
                    rec.update(errno=-1, message=type(e).__name__ + ': ' + str(e)[:200], rows=None, columns=None)
                    rc_ok = take_row_count(conn) if bookkeeping else False
                    rec['warnings'] = warnings(conn) if bookkeeping else None
                    rec['row_count'] = read_row_count(conn) if rc_ok else None
                    rec['row_count_source'] = 'GET DIAGNOSTICS' if rc_ok else 'unavailable'
                rec['duration_ms'] = round((time.monotonic() - t0) * 1000, 2)
                if expect_errno is not None:
                    rec['errno_ok'] = rec['errno'] == expect_errno
                if expect_rows is not None:
                    rec['rows_ok'] = rec['rows'] == expect_rows
                recs.append(rec)
                return rec

            def execute_raw(raw, sql):
                extra = []
                with closing(raw.cursor()) as cur:
                    cur.execute(sql)
                    affected = cur.rowcount
                    rows = norm(cur.fetchall()) if cur.description else None
                    cols = [c[0] for c in cur.description or []]
                    nextset_error = drain(cur, extra)
                return affected, rows, cols, extra, nextset_error

            def sub(sql):
                return sql.replace('@FILEDIR@', str(filedir))

            for sql in spec.get('session') or []:
                exec('c1', 'session', sub(sql))
            for name, opts in (spec.get('connections') or {}).items():
                for sql in opts.get('session') or []:
                    exec(name, 'session', sub(sql))
            server_died = False

            proc_suspect = False

            def answers():
                """True when a brand new connection to this instance still works."""
                try:
                    c = inst.connect(autocommit=True)
                except Exception:
                    return False
                try:
                    with closing(c.cursor()) as cur:
                        cur.execute('SELECT 1')
                        cur.fetchall()
                    return True
                except Exception:
                    return False
                finally:
                    try:
                        c.close()
                    except Exception:
                        pass

            def server_gone(wait=0.0):
                """True when mysqld is really gone; optionally waits for it to finish exiting.

                The process handle alone is not trusted: when it reports an exit, a new connection is
                tried, because a stale/already reaped handle can report an exit while the server keeps
                serving (seen on this host). Only a failed connection counts as a dead server.
                """
                nonlocal server_died, proc_suspect
                end = time.monotonic() + wait
                while True:
                    if inst.proc is None or inst.proc.poll() is not None:
                        if not answers():
                            server_died = True
                            PARTIAL['server_died'] = True
                            return True
                        proc_suspect = True
                    if time.monotonic() >= end:
                        return False
                    time.sleep(0.2)

            def check_alive():
                return not server_gone()

            try:
                for st in spec.get('steps') or []:
                    if time.monotonic() - start > DEADLINE:
                        recs.append({'seq': len(recs) + 1, 'label': 'DEADLINE', 'sql': None})
                        break
                    if len(recs) >= MAX_STEPS:
                        recs.append({'seq': len(recs) + 1, 'label': 'MAX_STEPS', 'sql': None})
                        break
                    if not check_alive():
                        break
                    r = exec(st.get('conn', 'c1'), st.get('label', ''), sub(st['sql']),
                             st.get('expect_errno'), st.get('expect_rows'))
                    died = not check_alive()  # check_alive() is True while the server is alive
                    if not died:
                        # SHUTDOWN and friends answer before mysqld has exited, and a crash shows up as
                        # 2013/2006/connection-unavailable on this step: give the process a moment.
                        err = r.get('errno')
                        if err in (-1, 2006, 2013) or (r.get('client_note') or '').startswith('connection was dead'):
                            died = server_gone(3.0)
                    if died:
                        r['server_died'] = True
                        r['server_log_tail'] = inst._log_tail(60)
                        if len(recs) >= 2 and r.get('errno') != 0 and recs[-2].get('errno') == 0:
                            # the server answered the previous step and died right after it
                            r['killed_by_previous_step'] = recs[-2]['seq']
                            recs[-2]['server_died_after'] = True
                        recs.append({'seq': len(recs) + 1, 'label': 'SERVER_DIED',
                                     'sql': None, 'detail': 'mysqld exited during or right after step '
                                     + str(r['seq']) + '; remaining steps were not run'})
                        break
            except Exception as e:  # never lose the evidence collected so far
                recs.append({'seq': len(recs) + 1, 'label': 'ABORT', 'sql': None,
                             'detail': type(e).__name__ + ': ' + str(e)[:300]})
            for c in conns.values():
                try:
                    if c is not None:
                        c.close()
                except Exception:
                    pass
            data = {'label': spec.get('label', ''),
                    'run_id': PARTIAL['run_id'],
                    'tool': 'tools/probe.py',
                    'server': {'version': env.get('c1', [None])[0], 'environment': env,
                               'mysqld_sha256': inst.fingerprint['mysqld_sha256'],
                               'distribution': inst.fingerprint['distribution'],
                               'network': 'disabled (--skip-networking, private unix socket)'},
                    'files_dir': str(filedir), 'server_died': server_died,
                    'proc_handle_suspect': proc_suspect, 'steps': recs}
            PARTIAL['server'] = data['server']
            return data
        finally:
            inst.cleanup()
    finally:
        os.close(fd)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('spec')
    p.add_argument('--out')
    p.add_argument('--quiet', action='store_true')
    a = p.parse_args()
    spec = json.loads(Path(a.spec).read_text(encoding='utf-8'))
    failed = None
    try:
        data = run(spec)
    except BaseException as e:  # start failure, cleanup error, Ctrl+C: keep what was collected
        failed = e
        data = {'label': spec.get('label', ''),
                'run_id': PARTIAL.get('run_id'),
                'tool': 'tools/probe.py',
                'server': PARTIAL.get('server'),
                'server_died': PARTIAL.get('server_died', False),
                'aborted': type(e).__name__ + ': ' + str(e)[:500],
                'steps': list(PARTIAL.get('steps') or [])}
    if a.out:
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    if failed is not None:
        print('RUN ABORTED', type(failed).__name__, str(failed)[:300])
        print('steps kept:', len(data['steps']), '->', a.out or '(no --out given)')
        return 130 if isinstance(failed, KeyboardInterrupt) else 2
    if not a.quiet:
        print('run_id', data['run_id'], 'version', data['server']['version'], 'steps', len(data['steps']),
              'server_died', data.get('server_died'))
        for r in data['steps']:
            if r.get('sql') is None:
                print(r['seq'], r['label'])
                continue
            head = (r['label'] + ' | ') if r['label'] else ''
            msg = (r.get('message') or '')[:150].replace('\n', ' ')
            rows = r.get('rows')
            rs = '' if rows is None else ' rows=' + json.dumps(rows[:6], ensure_ascii=False)[:400]
            w = r.get('warnings') or []
            ws = '' if not w else ' warn=' + json.dumps(w[:3], ensure_ascii=False)[:200]
            cn = '' if not r.get('client_note') else ' note=' + r['client_note'][:120]
            ne = '' if not r.get('nextset_error') else ' nextset_error=' + json.dumps(
                r['nextset_error'], ensure_ascii=False)[:160]
            rc = '' if r.get('row_count') is None else ' rc=' + str(r.get('row_count'))
            ex = '' if not r.get('extra_results') else ' extra=' + str(len(r['extra_results']))
            flag = '' if r.get('errno_ok', True) and r.get('rows_ok', True) else '  <-- EXPECTATION MISMATCH'
            print(f"{r['seq']} [{r['conn']}] {head}errno={r['errno']} {msg}{rs}{ws}{cn}{rc}{ex}{flag}")
    if a.out:
        print('saved', a.out)
    bad = [r for r in data['steps'] if r.get('sql') and not (r.get('errno_ok', True) and r.get('rows_ok', True))]
    if bad:
        print('MISMATCHES:', len(bad))


if __name__ == '__main__':
    main()
