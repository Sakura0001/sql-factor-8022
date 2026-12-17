"""Read the local MySQL Info edition without altering the document."""
import json,gzip,re,hashlib,functools
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
OFF=BASE/'official'
def verify():
 for i in json.loads((BASE/'sources.json').read_text())['sources']:
  if hashlib.sha256((OFF/i['file']).read_bytes()).hexdigest()!=i['sha256']:raise ValueError(i['file']+' hash mismatch')
@functools.lru_cache(None)
def nodes():
 text=gzip.open(OFF/'mysql-8.0.info.gz','rt',encoding='utf-8').read()
 parts={}
 for block in text.split('\x1f'):
  m=re.search(r'Node: ([^,\n]+)',block[:350])
  if m and block.lstrip().startswith("File:"):
   key=m[1].strip()
   if key in parts:raise ValueError(key)
   parts[key]=block
 return parts
def info(key,block):
 p=re.search(r'  Up: ([^,\n]+)',block.split('\n\n')[0])
 h=(block.partition('\n\n')[2].strip() or key).splitlines()[0].strip()
 n=re.match(r'^(\d+(?:\.\d+)*) ',h)
 return dict(node=key,heading=h,section=n[1] if n else '',parent=p[1].strip() if p else '')
