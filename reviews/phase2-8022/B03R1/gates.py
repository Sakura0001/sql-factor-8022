"""Offline gate replay. Writes only to a fresh extraction and this review directory."""
from pathlib import Path
import json,hashlib,sys,tempfile,subprocess,zipfile

if not __debug__:
    raise RuntimeError('Verification requires Python without -O')

HERE=Path(__file__).resolve().parent
P2=HERE.parents[2]/'phase2-work'
ZIP=P2/'releases/mysql-8022-p2-b03r1.zip'
SHA='a8614508939a35c15033317b1ffc793e5d0cc144f00689f04fd0ebf5c1abd86f'
GATE=P2/'b03r1/tools/g2_checks.py'


def invoke(base,*args):
    p=subprocess.run([sys.executable,'-B',*args],cwd=base,timeout=600,capture_output=True,text=True)
    return p.returncode,p.stdout,p.stderr


def replay(base):
    record = {}
    def trial(name,*args):
        rc,out,err=invoke(base,*args)
        record[name]={'exit':rc,'tail':(out+err)[-1200:]}
        print(name,rc,flush=True)
        (HERE/'gates.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    trial('baseline',GATE)
    file=base/'phase2/evidence/runs/p2-b03r1-group1-a.json'
    raw=file.read_bytes()
    data=json.loads(raw)
    assert data['steps'][6]['rows'][0][2]=='abcdef'
    data['steps'][6]['rows'][0][2]='abc'
    file.write_text(json.dumps(data))
    trial('X03-one-side',GATE)
    file.write_bytes(raw)
    file=base/'phase2/records.jsonl'
    raw=file.read_bytes()
    records=list(map(json.loads,raw.splitlines()))
    target=next(r for r in records if r['id']=='P2-X05')
    assert target['gaps']
    target['gaps']=[]
    file.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records))
    trial('X05-removed-gaps',GATE)
    file.write_bytes(raw)
    for name in ('p2_b03r1_checks','p2_reverse_validation','r6_audit','p2_b03r1_negative'):
        trial(name,'tools/'+name+'.py')
    trial('G2-negative',P2/'b03r1/tools/p2_b03r1_g2_negative.py')
    for name, result in record.items():
        expected = 1 if name=='X03-one-side' else 0
        if result['exit'] != expected:
            raise RuntimeError((name,expected,result))
    assert 'Q01' in record['X03-one-side']['tail']


if __name__=='__main__':
    assert hashlib.sha256(ZIP.read_bytes()).hexdigest()==SHA
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(ZIP) as z:z.extractall(td)
        replay(Path(td)/'sprint8022')
