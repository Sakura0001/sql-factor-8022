"""Produce an audited copy of reuse metadata. Never edit the submission."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent
F=R.parents[2]
D=F/'phase2-work/b01r3'
def read(p):return json.loads(p.read_text())
m=read(D/'reuse-manifest.json')
base=m['reused_b01r2']
h='phase2-work/handoff/p2-b01r2.md'
a=hashlib.sha256((F/h).read_bytes()).hexdigest()
assert a==read(R/'dispatch.json')['source_sha256']==read(D/'logs/preserved.json')['files'][h]==(R.parent/'B01R2/digests.txt').read_text().split()[0]
assert base['release_sha256']==read(R/'dispatch.json')['zip_sha256']==hashlib.sha256((F/'phase2-work/releases/mysql-8022-p2-b01r2.zip').read_bytes()).hexdigest()
assert base['candidate_digest']==read(R.parent/'B01R2/cards.json')['digest']
assert base['handoff_sha256']!=a
base['handoff_sha256']=a
print(json.dumps(m,ensure_ascii=False,indent=2))
