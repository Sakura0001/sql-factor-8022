"""Extract help topics from the project's own disposable 8.0.22 server. No TCP."""
from pathlib import Path
import sys,json,time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from lab.mysql8022.instance import isolated_instance,resolve_basedir,sha256_file
def main(out):
 sha=sha256_file(resolve_basedir()/'bin/mysqld')
 if sha!='e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c':raise ValueError('unexpected mysqld')
 with isolated_instance(extra_args=('--secure-file-priv=NULL',)) as instance,instance.connect(read_timeout=10,write_timeout=10) as db, db.cursor() as c:
  c.execute('SELECT VERSION()')
  version=c.fetchone()[0]
  if version!='8.0.22':raise ValueError(version)
  c.execute('SELECT t.help_topic_id,t.name,c.name,t.description,t.example,t.url FROM mysql.help_topic t JOIN mysql.help_category c USING (help_category_id) ORDER BY t.help_topic_id')
  rows=[dict(zip(['id','name','category','description','example','url'],row)) for row in c]
  print(version,len(rows))
 out.write_text(json.dumps(dict(version=version,sha=sha,rows=rows),ensure_ascii=False))
if __name__=='__main__':main(Path(sys.argv[1]))
