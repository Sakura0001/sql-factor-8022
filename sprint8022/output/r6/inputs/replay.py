"""Only the two reviewed R5 suites pinned below, each with a separate DB and session."""
import sys,json,time,hashlib
from contextlib import closing
from pathlib import Path
from pymysql import MySQLError
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[2]))
from lab.mysql8022.instance import isolated_instance
from lab.mysql8022.integrity import QUALIFIED
pins={'charset/charset-all':'b3188433b39e16f995398fad3a33e75749ab6f11a3b9e3ab7695d16dbf812107','charset/charset-boundaries':'c17339d6f19fbf2eee40b25ce4957adf4af8e0d6bb896ed14d88d75ed68236a2'}
suites={}
for name,h in pins.items():
 data=Path('work/evidence/R5',name+'.json').read_bytes()
 if hashlib.sha256(data).hexdigest()!=h: raise ValueError(name)
 suites[name]=json.loads(data)['steps']
out=[];errors=[]
with isolated_instance(extra_args=['--secure-file-priv=NULL']) as inst:
 sha=inst.fingerprint['mysqld_sha256']
 if sha not in QUALIFIED: raise ValueError('wrong build')
 start=time.monotonic()
 for name,steps in suites.items():
  with closing(inst.connect(read_timeout=6,write_timeout=6)) as conn,conn.cursor() as c:
   c.execute('SELECT VERSION(),@@skip_networking,@@socket,@@sql_mode')
   v,n,s,m=c.fetchone()
   if (v,n,s)!=('8.0.22',1,str(inst.socket)):raise ValueError('server')
   for x in steps:
    if time.monotonic()-start>75:raise TimeoutError()
    row=dict(suite=name,seq=x['seq'],sql=x['sql'],rows=None)
    try:
     c.execute(x['sql'])
     if c.description: row['rows']=json.loads(json.dumps(c.fetchall(),default=str))
     while c.nextset():pass
     row['errno']=0
    except MySQLError as e:row.update(errno=e.args[0],message=e.args[1])
    row['match']=row['errno']==x['errno'] and row['rows']==x.get('rows')
    if not row['match']:errors.append([row,x.get('rows'),x.get('errno')])
    out.append(row)
   if name=='charset/charset-all':
    c.execute('SELECT CHARACTER_SET_NAME,DEFAULT_COLLATE_NAME,MAXLEN FROM information_schema.CHARACTER_SETS ORDER BY CHARACTER_SET_NAME')
    sets=c.fetchall()
    c.execute('SELECT COLLATION_NAME,CHARACTER_SET_NAME,ID,PAD_ATTRIBUTE FROM information_schema.COLLATIONS ORDER BY ID')
    collations=c.fetchall()
meta=dict(version=v,build=sha,skip_networking=n,mode=m,started=inst.started_utc)
(D/'inventory.json').write_text(json.dumps(dict(**meta,character_sets=sets,collations=collations),indent=2))
(D/'replay.json').write_text(json.dumps(dict(**meta,steps=out,errors=errors),ensure_ascii=False,indent=2))
print(len(out),'steps,',len(errors),'differences,',len(sets),'sets,',len(collations),'collations',str(errors)[:500])

assert len(out)==277 and not errors
