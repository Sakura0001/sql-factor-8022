"""Compare next ZIP to B01R2 before executing the new tests. Read-only, from project root."""
import zipfile,hashlib,sys,stat
from pathlib import Path,PurePosixPath
r=Path(__file__).resolve().parent
def manifest(path):
 with zipfile.ZipFile(path) as z:
  names={}
  total=sum(i.file_size for i in z.infolist())
  if total>300_000_000: raise ValueError(total)
  for i in z.infolist():
   p=PurePosixPath(i.filename)
   if not p.parts or p.parts[0]!='sprint8022' or '..' in p.parts or stat.S_ISLNK(i.external_attr>>16) or str(p) in names: raise ValueError(p)
   if not i.is_dir():names[str(p)]=hashlib.sha256(z.read(i)).hexdigest()
 return names
digest,src=(r/'digests.txt').read_text().splitlines()[1].split('  ',1)
if hashlib.sha256(Path(src).read_bytes()).hexdigest()!=digest:raise ValueError('prior ZIP changed')
a=manifest(src)
b=manifest(sys.argv[1])
print('files',len(a),len(b))
for k in sorted(a.keys()|b.keys()):
 if a.get(k)!=b.get(k):print('added' if k not in a else 'deleted' if k not in b else 'changed',k)
