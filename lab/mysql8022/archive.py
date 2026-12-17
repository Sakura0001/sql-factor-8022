"""Run archive: append-only evidence with atomic seal (B17)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class RunArchive:
    def __init__(self, evidence_root, package, run_id, plan, environment, resume=False):
        self.package = package
        self.run_id = run_id
        self.plan = plan
        self.environment = environment
        self.dir = Path(evidence_root) / package / run_id
        self.resume = resume
        self.sealed = False

    def create(self):
        self.cases_path = self.dir / "cases.jsonl"
        if self.resume:
            if any((self.dir / name).exists() for name in ("manifest.json", "summary.json")):
                raise FileExistsError(f"运行已封存，拒绝续写：{self.dir}")
            previous = json.loads((self.dir / "environment.json").read_text(encoding="utf-8"))
            frozen = json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))
            if (frozen != self.plan or previous["build"]["mysqld_sha256"] != self.environment["build"]["mysqld_sha256"]
                    or any(previous[k] != self.environment[k] for k in ("target", "server", "plan", "bounds"))):
                raise ValueError("续跑与原运行的计划、选择范围、构建或环境不一致")
            if not self.cases_path.is_file():
                raise FileNotFoundError(self.cases_path)
            return self
        self.dir.mkdir(parents=True, exist_ok=False)
        self.cases_path.touch(exist_ok=False)
        (self.dir / "plan.json").write_text(
            json.dumps(self.plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (self.dir / "environment.json").write_text(
            json.dumps(self.environment, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return self

    def existing_case_ids(self):
        ids = set()
        if self.cases_path.exists():
            for line in self.cases_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    ids.add(json.loads(line)["case_id"])
        return ids

    def append_case(self, record):
        if self.sealed or (self.dir / "summary.json").exists() or (self.dir / "manifest.json").exists():
            raise FileExistsError("运行已封存，拒绝追加")
        with self.cases_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def seal(self, summary):
        if self.sealed:
            return
        if (self.dir / "summary.json").exists() or (self.dir / "manifest.json").exists():
            raise FileExistsError("拒绝覆盖已封存运行")
        (self.dir / "INCOMPLETE.json").unlink(missing_ok=True)
        tmp = self.dir / "summary.json.tmp"
        tmp.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.dir / "summary.json")
        manifest = {"run_id": self.run_id, "package": self.package, "files": []}
        for name in sorted(p.name for p in self.dir.iterdir() if p.is_file() and p.name != "manifest.json"):
            path = self.dir / name
            manifest["files"].append({"path": name, "bytes": path.stat().st_size, "sha256": sha256_file(path)})
        lines = "\n".join(f"{f['sha256']}  {f['bytes']:>10}  {f['path']}" for f in manifest["files"])
        manifest["manifest_sha256"] = hashlib.sha256(lines.encode()).hexdigest()
        mtmp = self.dir / "manifest.json.tmp"
        mtmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        mtmp.replace(self.dir / "manifest.json")
        self.sealed = True
