"""One private, disposable MySQL instance. Never use an existing socket or datadir."""
from contextlib import contextmanager
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

import pymysql


@contextmanager
def isolated_mysql():
    if not shutil.which("mysqld"):
        raise RuntimeError("PATH 中需要 MySQL 8.0 的 mysqld")
    binary = Path(shutil.which("mysqld")).resolve()
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="factor-") as tmp:
        root = Path(tmp)
        sock = str(root / "db.sock")
        base = [str(binary), "--no-defaults", f"--basedir={binary.parent.parent}",
                f"--datadir={root}/data", f"--socket={sock}", f"--pid-file={root}/db.pid",
                f"--tmpdir={tmp}", "--skip-networking", "--mysqlx=OFF", "--skip-log-bin",
                "--secure-file-priv=NULL", "--innodb-buffer-pool-size=64M"]
        with (root / "server.log").open("wb") as log:
            try:
                subprocess.run(base + ["--initialize-insecure"], cwd=tmp, stdout=log,
                               stderr=log, check=True, timeout=60)
            except subprocess.CalledProcessError as error:
                raise RuntimeError((root / "server.log").read_text()[-2000:]) from error
            proc = subprocess.Popen(base, cwd=tmp, stdout=log, stderr=log)
            conn = None
            try:
                for _ in range(200):
                    if proc.poll() is not None:
                        break
                    try:
                        conn = pymysql.connect(unix_socket=sock, user="root", charset="utf8mb4",
                                               autocommit=True, connect_timeout=2,
                                               read_timeout=10, write_timeout=10)
                    except pymysql.err.OperationalError:
                        time.sleep(0.1)
                    else:
                        break
                if conn is None:
                    raise RuntimeError((root / "server.log").read_text()[-2000:])
                with conn.cursor() as cur:
                    cur.execute("CREATE DATABASE factor_lab CHARACTER SET utf8mb4")
                    cur.execute("USE factor_lab")
                    yield cur
            finally:
                if conn is not None and conn.open:
                    conn.close()
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=20)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=10)
