"""Only read the reviewed local files and their references."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[4]
docs=root/'docs/sql-8022'
base=docs/'core/e19r1'
def records(p,key):
    values=list(map(json.loads,p.read_text().splitlines()))
    result={r[key]:r for r in values}
    assert len(result)==len(values)
    return result
def topic(name):
    return (base/'topics'/(name+'.md')).read_text()
src=records(root/'breadth-work/e19r1/branches.jsonl','branch_id')
dest=records(base/'branches.jsonl','branch_id')
assert len(dest)==13 and dest.keys()==src.keys()
for k,r in dest.items():
    for field in ('citation','criteria_steps'):
        assert r[field]==src[k][field]
items=records(docs/'index.jsonl','id')
topics=records(base/'index.jsonl','id')
assert len(items)==221 and len(topics)==2
assert sum(x.get('core_review',{}).get('batch')=='E19R1' for x in items.values())==2
paths=[docs/'README.md',*base.rglob('*.md')]
for key,item in topics.items():
    meta=items[key]['core_review']
    assert meta['batch']=='E19R1' and root/meta['topic_path']==base/item['path']
    assert meta['gaps']==item['gaps']
    page=docs/items[key]['path']
    paths.append(page)
    for k,v in meta.items():
        if k.endswith('_path'):
            assert (root/v).is_file() and v in page.read_text()
links=0
for p in paths:
    for ref in re.findall(r'\]\(([^)\n]+)\)',p.read_text()):
        if ref.startswith(('https:', 'http:','#')):continue
        target=(p.parent/ref.split('#')[0]).resolve()
        assert root in target.parents and target.exists(),(p,ref)
        links+=1
text='\n'.join(p.read_text() for p in base.rglob('*') if p.is_file())
for k,r in dest.items():
    assert r['citation']==src[k]['citation']
from functools import lru_cache
@lru_cache(None)
def raw(run):
    path=(root/'sprint8022'/run).resolve()
    assert (root/'sprint8022/work/evidence') in path.parents
    return {s['seq']:s for s in json.loads(path.read_text())['steps']}
catalog=records(root/'breadth-8022/data/catalog.jsonl','id')
steps=bound=obs=0
for sid in topics:
    md=(base/topics[sid]['path']).read_text()
    assert '../../../../../breadth-work/e19r1/' not in md
    for old in catalog[sid]['branches']:
        key=old['branch_id']
        b=dest[key]
        section=md.split('### '+key.split('#')[1]+' · ')[1].split('\n### ')[0]
        assert b['citation']==old['citation']
        obs+=b['citation']=='observed'
        expected={(e['run'],n) for e in old['evidence'] for n in e['seq']}
        criteria={(e['run'],e['seq']) for e in (old.get('claim_review') or {}).get('criteria_steps',[])}
        assert len(b['history'])==len(expected)
        assert b['scope'] in section
        assert '../../../admin/'+sid+'.md' in md
        for entry in b['history']:
            run,n=entry['run'],entry['seq']
            expected.remove((run,n))
            x=raw(run)[n]
            assert x['conn']==entry['conn']
            assert entry['bound']==((run,n) in criteria)
            frag=b['scope'].split(run+'#'+str(n)+'`',1)[1].split('work/evidence/')[0]
            assert x['conn'] in frag and ('errno='+str(x['errno'])) in frag,(key,run,n)
            if entry['bound']:
                assert key.endswith('TRIGGERS#B6') and run.endswith('R6/show-triggers.json') and n==32
                assert x['conn']=='c1' and x['errno']==x['expect_errno']==1064 and x['errno_ok'] is True
                bound+=1
            assert '诊断='+json.dumps(None if x['warnings'] is None else [w[:2] for w in x['warnings']],separators=(',',':')) in frag
            if key.endswith(('TRIGGER#B4','TRIGGERS#B7','TRIGGERS#B8')):
                assert '行摘要=' not in frag and not b['next_check']
            steps+=1
        assert not expected
        if b['next_check']:
            lines=[v for v in b['next_check'].split('\x60\x60\x60sql\n')[1].splitlines() if v and not v.startswith(('--','\x60'))]
            assert len(lines)%2==0 and all(v=='SHOW WARNINGS;' for v in lines[1::2])
            assert all(v.endswith(';') and v!='SHOW WARNINGS;' for v in lines[::2])
            assert any('ENGINE FROM information_schema.TABLES' in v for v in lines)
assert (steps,obs,bound,raw.cache_info().currsize)==(132,10,1,8)
assert len({(x['run'],x['seq']) for v in dest.values() for x in v['history']})==130
assert sum(bool(b['next_check']) for b in dest.values())==10
def c(n):return dest['15.7-SHOW-CREATE-TRIGGER#B'+str(n)]['next_check']
def l(n):return dest['15.7-SHOW-TRIGGERS#B'+str(n)]['next_check']
assert '(1,10)' in c(1) and '(1,11)' in c(1)
assert all(x in c(2) for x in ('FOR EACH ROW FOLLOWS trg1','FOR EACH ROW PRECEDES trg1','413','trg4=1、trg1=2、trg3=3'))
assert c(3).index('CREATE TRIGGER e19db.trg_lat')<c(3).index('VALUES (1,5)')<c(3).index('CREATE TRIGGER e19db.trg_sm')<c(3).index('VALUES (2,5)')
assert '(1,6)、(2,8)' in c(3) and 'ORDER BY id;' in c(3)
assert l(1).index('INSERT INTO e19db.u')<l(1).index('UPDATE e19db.u')<l(1).rindex('SELECT @z;')
assert 'trg_ai+trg_au' in l(3) and 'USE ' not in l(5).split('-- c1')[1].split('-- c0')[0]
assert 'ORDER BY \x60Trigger\x60' in l(6)
for v in (c(5),l(4)):
    assert all(t in v for t in ('+00:00','+08:00','-05:00','@saved_tz'))
all_text=text+'\n'+'\n'.join(p.read_text() for p in paths[1:])+'\n'+str([items[s] for s in topics])
assert not re.search(r'@localhost|sys_config|u21\b|u_trg|mysql.sys|DEFINER\s*=|固定系统时区|系统时区偏移',all_text,re.I)
print('PASS E19R1 2 topics 13 branches 132 refs 1 bound 10 designs',links,'links')
