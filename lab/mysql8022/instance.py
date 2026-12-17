"""Isolated, disposable MySQL 8.0.22 instance started from an explicitly pinned distribution.

Rules (B06):
- the binary is chosen explicitly; there is no fallback to PATH
- the instance owns a private temporary directory, a private socket and a private datadir
- networking and MySQL X are disabled; only a Unix socket is exposed
- normal exit, exception and Ctrl+C all clean up only this instance
- the build fingerprint is recorded so a run can be tied to one distribution
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import platform
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

DIST_NAME = "mysql-8.0.22-macos10.15-x86_64"
KNOWN_TARBALL_SHA256 = "1d15ad054b436e5cf87e27aa7a3f704ec52425068356a0bf729ecb67eae57817"


class InstanceError(RuntimeError):
    pass


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def candidate_basedirs():
    out = []
    env = os.environ.get("MYSQL8022_BASEDIR")
    if env:
        out.append(Path(env))
    out.append(Path.home() / "mysql8022" / "dist" / DIST_NAME)
    out.append(Path("/tmp/mysql8022-probe") / DIST_NAME)
    return out


def resolve_basedir(explicit=None) -> Path:
    cands = [Path(explicit)] if explicit else candidate_basedirs()
    for cand in cands:
        if cand and (cand / "bin" / "mysqld").is_file():
            return cand.resolve()
    raise InstanceError(
        "找不到 8.0.22 发行版目录；请设置 MYSQL8022_BASEDIR 或把发行版放到 "
        f"~/mysql8022/dist/{DIST_NAME}（候选：{[str(c) for c in cands]}）"
    )


def fingerprint(basedir: Path) -> dict:
    mysqld = basedir / "bin" / "mysqld"
    out = subprocess.run([str(mysqld), "--version"], capture_output=True, text=True, timeout=60)
    version_output = (out.stdout or out.stderr).strip()
    info_bin = basedir / "docs" / "INFO_BIN"
    tarball = Path("/tmp/mysql8022-probe/macos.tar.gz")
    return {
        "basedir": str(basedir),
        "distribution": DIST_NAME,
        "mysqld_path": str(mysqld),
        "mysqld_sha256": sha256_file(mysqld),
        "mysqld_version_output": version_output,
        "info_bin_sha256": sha256_file(info_bin) if info_bin.is_file() else None,
        "tarball_sha256": sha256_file(tarball) if tarball.is_file() else None,
        "tarball_sha256_expected": KNOWN_TARBALL_SHA256,
        "host_platform": platform.platform(),
        "host_machine": platform.machine(),
        "binary_machine": "x86_64",
        "translation_note": "x86_64 二进制在 arm64 宿主上经 Rosetta 2 执行（arch -arm64 运行会报 Bad CPU type）",
    }


class Instance:
    """One private server. Never reuse an existing socket or datadir."""

    def __init__(self, basedir=None, root=None, extra_args=()):
        self.basedir = resolve_basedir(basedir)
        self._owns_root = root is None
        self.root = Path(root) if root else Path(tempfile.mkdtemp(dir="/tmp", prefix="mysql8022-"))
        self.datadir = self.root / "data"
        self.socket = self.root / "mysql.sock"
        self.pidfile = self.root / "mysqld.pid"
        self.errlog = self.root / "mysqld.err"
        self.extra_args = list(extra_args)
        self.proc = None
        self.started_utc = None
        self.fingerprint = fingerprint(self.basedir)

    # -- lifecycle -------------------------------------------------------
    def _base_args(self):
        args = [
            "--no-defaults",
            f"--basedir={self.basedir}",
            f"--datadir={self.datadir}",
            f"--socket={self.socket}",
            f"--pid-file={self.pidfile}",
            f"--tmpdir={self.root}",
            f"--log-error={self.errlog}",
            "--skip-networking",
            "--mysqlx=0",
            "--skip-log-bin",
            "--secure-file-priv=",
            "--innodb-buffer-pool-size=64M",
            "--default-time-zone=+00:00",
        ]
        return args + self.extra_args

    def initialize(self, timeout=180):
        if self.socket.exists():
            raise InstanceError(f"socket 已存在，拒绝复用：{self.socket}")
        if self.datadir.exists() and any(self.datadir.iterdir()):
            raise InstanceError(f"数据目录非空，拒绝复用：{self.datadir}")
        self.datadir.mkdir(parents=True, exist_ok=True)
        cmd = [str(self.basedir / "bin" / "mysqld")] + self._base_args() + ["--initialize-insecure"]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if proc.returncode != 0:
            raise InstanceError("初始化失败：\n" + (proc.stderr or "")[-2000:] + self._log_tail())

    def start(self, timeout=90):
        if self.proc is not None:
            raise InstanceError("实例已启动")
        cmd = [str(self.basedir / "bin" / "mysqld")] + self._base_args()
        self.proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     cwd=str(self.root))
        self.started_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        deadline = time.monotonic() + timeout
        admin = str(self.basedir / "bin" / "mysqladmin")
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise InstanceError("mysqld 提前退出：\n" + self._log_tail())
            if self.socket.exists():
                probe = subprocess.run([admin, "--no-defaults", f"--socket={self.socket}", "-uroot", "ping"],
                                       capture_output=True, text=True, timeout=20)
                if probe.returncode == 0:
                    return self
            time.sleep(0.3)
        raise InstanceError("启动超时：\n" + self._log_tail())

    def connect(self, **kwargs):
        import pymysql
        params = dict(unix_socket=str(self.socket), user="root", password="", charset="utf8mb4",
                      autocommit=True, connect_timeout=10, read_timeout=30, write_timeout=30,
                      use_unicode=True, binary_prefix=False)
        params.update(kwargs)
        return pymysql.connect(**params)

    def stop(self, timeout=60):
        if self.proc is None:
            return
        admin = str(self.basedir / "bin" / "mysqladmin")
        try:
            subprocess.run([admin, "--no-defaults", f"--socket={self.socket}", "-uroot", "shutdown"],
                           capture_output=True, text=True, timeout=timeout)
        except Exception:
            pass
        try:
            self.proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.proc.send_signal(signal.SIGTERM)
            try:
                self.proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=10)
        finally:
            self.proc = None

    def cleanup(self):
        try:
            self.stop()
        finally:
            if self._owns_root and self.root.exists():
                shutil.rmtree(self.root, ignore_errors=True)

    def _log_tail(self, lines=40):
        if not self.errlog.exists():
            return "(无错误日志)"
        return "\n".join(self.errlog.read_text(errors="replace").splitlines()[-lines:])


@contextlib.contextmanager
def isolated_instance(basedir=None, extra_args=(), keep=False):
    inst = Instance(basedir=basedir, extra_args=extra_args)
    try:
        inst.initialize()
        inst.start()
        yield inst
    finally:
        if keep:
            inst.stop()
            print(f"[instance] 保留目录：{inst.root}", flush=True)
        else:
            inst.cleanup()
