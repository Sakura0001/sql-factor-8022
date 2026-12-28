"""Record the discrepancy separately. Never grade observed output as expected SQL behavior."""
from pathlib import Path
import sys,json,argparse
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'breadth-8022/tools'))
from simple_cases import step,case
from simple_results import confirmed



def designs():
    for mode in ('on','off'):
        for form,source in [('single','VALUES ROW(1)'),('distinct','VALUES ROW(1),ROW(2)'),
                            ('duplicate','VALUES ROW(2),ROW(2)'),('nullable','VALUES ROW(2),ROW(NULL)')]:
            inner = f'SELECT * FROM ({source}) AS d'
            steps=[step(f"SET SESSION optimizer_switch='semijoin={mode}'"),
                   step('CREATE TABLE sc_probe(id INT PRIMARY KEY) ENGINE=InnoDB'),
                   step('INSERT INTO sc_probe VALUES (1),(2),(3),(4)')]
            for expr in (source,inner):
                for op in ('IN','NOT IN'):
                    steps.append(step(f'SELECT id FROM sc_probe WHERE id {op} ({expr}) ORDER BY id'))
                    steps.append(step(f'SELECT id,id {op} ({expr}) AS truth FROM sc_probe ORDER BY id'))
            yield case('probe-'+mode+'-'+form,form,['15.2-IN-SUBQUERY'],'subqueries','仅作差异观察',steps,['DROP TABLE sc_probe'])


def ordering():
    source = 'VALUES ROW(2,30), ROW(1,20), ROW(3,10)'
    data = [[2,30],[1,20],[3,10]]
    for col in (0,1):
        for order in ('ASC','DESC'):
            for limit in ('',' LIMIT 2 OFFSET 1'):
                tail = f' ORDER BY column_{col} {order}'+limit
                expected=sorted(data,key=lambda r:r[col],reverse=order=='DESC')
                if limit:
                    expected=expected[1:3]
                yield tail,[step(source+tail),step('SELECT * FROM ('+source+') AS v'+tail,expected)]


def order_case():
    return case('probe-order','排序与分页',['15.2-VALUES'],'values','仅对派生表设置行判据',
                [s for _,pair in ordering() for s in pair])


def inspect(folder):
    results=[json.loads((folder/f'observed-{suffix}.json').read_text()) for suffix in 'ab']
    assert results[0]['instance_id']!=results[1]['instance_id']
    rows=['开关与输入\t谓词\t查询\t直接形式\t派生表\t判别']
    for c in designs():
        key=c['case_id']
        a,b=[r['cases'][key] for r in results]
        for r,rec in zip(results,(a,b)):
            assert confirmed(c,r),key
            assert [s['sql'] for s in rec['steps']]==[s['sql'] for s in c['steps']]
        x,y=[[s['rows'] for s in rec['steps'][3:]] for rec in (a,b)]
        assert x==y
        right={'single':[1],'distinct':[1,2],'duplicate':[2,2],'nullable':[2,None]}[c['title']]
        for j in range(4):
            expected=[]
            for i in range(1,5):
                v=1 if i in right else None if None in right else 0
                if j>=2 and v is not None:v=1-v
                if j%2:expected.append([i,v])
                elif v:expected.append([i])
            assert x[j+4]==expected, (key,j,x[j+4])
            rows.append('\t'.join([key,'IN' if j<2 else 'NOT IN','投影' if j%2 else '过滤',
                                   json.dumps(x[j]),json.dumps(x[j+4]),'一致' if x[j]==expected else '差异']))
    c=order_case()
    records=[r['cases'][c['case_id']]['steps'] for r in results]
    assert all(confirmed(c,r) for r in results)
    for i,(tail,_) in enumerate(ordering()):
        direct,outer=[s['rows'] for s in records[0][2*i:2*i+2]]
        assert [direct,outer]==[s['rows'] for s in records[1][2*i:2*i+2]]
        rows.append('\t'.join(['probe-order','VALUES',tail.strip(),json.dumps(direct),
                                json.dumps(outer),'一致' if direct==outer else '差异']))
    return '\n'.join(rows)+'\n'


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,help='run in two private isolated instances and save to a new directory')
    args=p.parse_args()
    folder=args.run or HERE
    if args.run:
        from run_simple import run
        folder.mkdir(exist_ok=False)
        for suffix in 'ab':
            (folder/f'observed-{suffix}.json').write_text(json.dumps(run([*designs(),order_case()],60),indent=2)+'\n')
        (folder/'values.tsv').write_text(inspect(folder))
    assert inspect(folder)==(folder/'values.tsv').read_text()
    print('Stable across both runs. Mismatches:',inspect(folder).count('差异'))
