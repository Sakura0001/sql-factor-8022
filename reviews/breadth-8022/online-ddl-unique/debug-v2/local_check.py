"""Optional validation on the repository's disposable, network-disabled reference build."""
import argparse
import contextlib
import json
from pathlib import Path
import subprocess
import sys
import time

import debug
import suite

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
RELEASE = 'e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c'
DEBUG = '61278dba9a889b6b1bc5fca3e00ea3fc87c73006118f285876c301fd17106e5e'


@contextlib.contextmanager
def fresh(is_debug):
    from lab.mysql8022.instance import Instance, resolve_basedir, sha256_file
    root = resolve_basedir()
    exe = root / 'bin/mysqld-debug'
    if sha256_file(root/'bin/mysqld') != RELEASE or (is_debug and sha256_file(exe) != DEBUG):
        raise RuntimeError('本机基线指纹不符')
    inst = Instance(root)
    try:
        inst.initialize()
        if not is_debug:
            inst.start()
        else:
            inst.proc = subprocess.Popen([str(exe), *inst._base_args(), '--debug-sync-timeout=20'],
                                         cwd=inst.root, stdout=subprocess.DEVNULL)
            for _ in range(300):
                if inst.proc.poll() is not None:
                    raise RuntimeError(inst._log_tail())
                if inst.socket.is_socket():
                    try:
                        with inst.connect(connect_timeout=2) as db, db.cursor() as c:
                            c.execute('SELECT VERSION(), @@skip_networking, @@socket')
                            v, off, sock = c.fetchone()
                            assert v.startswith('8.0.22-debug') and off and sock == str(inst.socket)
                        break
                    except OSError:
                        pass
                time.sleep(.2)
            else:
                raise RuntimeError('debug startup timeout')
        yield inst
    finally:
        inst.cleanup()


def check(ids, output, serial=False):
    plans = {p.id:p for p in suite.plans()}
    chosen = [plans[k] for k in ids]
    if not 1 <= len(chosen) <= 1000:
        raise ValueError('每轮 1–1000 例')
    output.mkdir(parents=True)
    with fresh(not serial) as inst, (output/'summary.jsonl').open('x') as stream:
        deadline = time.monotonic()+420
        for p in chosen:
            if time.monotonic() > deadline:
                raise TimeoutError('达到本轮上限')
            with (output/(p.id+'.jsonl')).open('x') as f:
                def log(entry):
                    print(json.dumps(entry,ensure_ascii=False,default=str),file=f,flush=True)
                result=debug.run(p,lambda seconds:inst.connect(read_timeout=seconds,write_timeout=4),
                                 log,serial=serial)
            print(json.dumps(result,ensure_ascii=False),file=stream,flush=True)
            print(p.id,result['status'],result['ddl_errno'],result['paths'],result['errors'][:2],flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output',type=Path)
    ap.add_argument('ids',nargs='+')
    ap.add_argument('--serial',action='store_true')
    a=ap.parse_args()
    check(a.ids,a.output,a.serial)
