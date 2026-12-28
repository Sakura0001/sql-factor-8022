"""Deterministic, standalone candidate checks derived from the 15 R6 branches."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def step(sql, rows=None, errno=0):
    item = dict(sql=sql, expect_errno=errno)
    if rows is not None:
        item['expect_rows'] = rows
    return item


def design():
    catalog = {b["branch_id"]: b for r in map(json.loads, (ROOT/'breadth-8022/data/catalog.jsonl').read_text().splitlines())
               for b in r.get('branches', [])}
    cases = []

    def add(kind, number, title, focus, *tests):
        window = kind == 'window'
        table = 'rb_n' if window else 'rb_t'
        topic = 'WINDOW' if window else 'GROUP-BY'
        bid = f'15.2-SELECT-{topic}#B{number}'
        branch = catalog[bid]
        assert branch['citation'] in ('observed', 'behavior')
        history = []
        for ref in branch['evidence']:
            path = 'sprint8022/' + ref['run']
            run = json.loads((ROOT/path).read_text())
            by_id = {s['seq']: s for s in run['steps']}
            for seq in ref['seq']:
                s = by_id[seq]
                history.append(dict(path=path, seq=seq, sql=s['sql'], errno=s['errno'],
                                    row_count=None if s['rows'] is None else len(s['rows'])))
        assert all(t['expect_errno'] == 0 or any(h['errno'] == t['expect_errno'] for h in history) for t in tests)
        if window:
            columns = "id INT PRIMARY KEY, grp VARCHAR(4), val INT"
            data = "(1,'a',10),(2,'a',10),(3,'a',20),(4,'b',5),(5,'b',NULL),(6,'b',7)"
        else:
            columns = "id INT PRIMARY KEY, v INT, s VARCHAR(10)"
            data = "(1,10,'a'),(2,NULL,'b'),(3,0,''),(4,20,'a'),(5,10,'b'),(6,20,'b')"
        steps = [
            step("SET SESSION sql_mode='ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES'"),
            step(f"CREATE TABLE {table} ({columns}) ENGINE=InnoDB"),
            step(f"INSERT INTO {table} VALUES {data}"),
            *tests,
        ]
        cases.append(dict(case_id=f'rb-{kind}-{number}', title=title, branch_id=bid, target='8.0.22',
                          original_citation=branch['citation'], status='document_candidate', executed=False, focus=focus, history=history,
                          conditions='逐例独占空测试库和新会话，自动提交。只清理本例成功创建的表，随后关闭会话。',
                          steps=steps, cleanup=[f'DROP TABLE {table}']))

    grouped = [[None,1],[0,1],[10,2],[20,2]]
    add('group',1,'分组与空值','真实 NULL 构成一组。用 COUNT(v) 和 COUNT(*) 区分空值与行数。',
        step("SELECT v,COUNT(*),COUNT(v),CAST(SUM(v) AS SIGNED) FROM rb_t GROUP BY v ORDER BY v",
             [[None,1,0,None],[0,1,1,0],[10,2,2,20],[20,2,2,40]]),
        step("SELECT s,v,COUNT(*) FROM rb_t GROUP BY s,v ORDER BY s,v",
             [['',0,1],['a',10,1],['a',20,1],['b',None,1],['b',10,1],['b',20,1]]))
    add('group',2,'ROLLUP 与真实 NULL','增加 GROUPING 位，显式区分真实空键和汇总空键。',
        step("SELECT v,GROUPING(v) AS g,COUNT(*) FROM rb_t GROUP BY v WITH ROLLUP ORDER BY g,v",
             [[None,0,1],[0,0,1],[10,0,2],[20,0,2],[None,1,6]]))
    add('group',3,'ROLLUP 过滤和去重','仅真实 NULL 行参与分组，保留两条可区分的汇总与明细，投影去重后仅一条。',
        step("SELECT v,COUNT(*),GROUPING(v) AS g FROM rb_t WHERE v IS NULL GROUP BY v WITH ROLLUP ORDER BY g,v DESC",
             [[None,1,0],[None,1,1]]),
        step("SELECT DISTINCT v,COUNT(*) AS c FROM rb_t WHERE v IS NULL GROUP BY v WITH ROLLUP ORDER BY v,c",[[None,1]]))
    add('group',4,'GROUP BY 排序语法','组内排序后缀分别验证错误码。用独立 ORDER BY 验证正例。',
        step("SELECT v,COUNT(*) FROM rb_t GROUP BY v ASC",errno=1064),
        step("SELECT v,COUNT(*) FROM rb_t GROUP BY v DESC",errno=1064),
        step("SELECT v,COUNT(*) FROM rb_t GROUP BY v ORDER BY v DESC",grouped[::-1]))
    add('group',5,'HAVING 与聚合别名','验证聚合别名、空结果、未投影字段解析。',
        step("SELECT v,COUNT(*) AS c FROM rb_t GROUP BY v HAVING c>1 ORDER BY v",[[10,2],[20,2]]),
        step("SELECT v,COUNT(*) AS c FROM rb_t GROUP BY v HAVING c>2 ORDER BY v",[]),
        step("SELECT v,COUNT(*) FROM rb_t GROUP BY v HAVING id>1",errno=1054))
    add('group',6,'分组模式与函数依赖','先验证拒绝非分组列，再按主键分组。关闭严格分组后仅检查所选 id 属于对应组。',
        step("SELECT id,v,COUNT(*) FROM rb_t GROUP BY v",errno=1055),
        step("SELECT id,v,COUNT(*) FROM rb_t GROUP BY id ORDER BY id",[[1,10,1],[2,None,1],[3,0,1],[4,20,1],[5,10,1],[6,20,1]]),
        step("SET SESSION sql_mode='STRICT_TRANS_TABLES'"),
        step("SELECT q.v,q.c,(q.v <=> r.v) AS member_ok FROM (SELECT id,v,COUNT(*) AS c FROM rb_t GROUP BY v) q JOIN rb_t r ON q.id=r.id ORDER BY q.v",
             [[v,c,1] for v,c in grouped]))
    add('group',7,'按列位置及别名分组','比较相同输入下的位置引用和别名引用，另查 GROUPING SETS 与 CUBE 的语法拒绝。',
        step("SELECT v,COUNT(*) FROM rb_t GROUP BY 1 ORDER BY 1",grouped),
        step("SELECT v AS vv,COUNT(*) FROM rb_t GROUP BY vv ORDER BY vv",grouped),
        step("SELECT v,COUNT(*) FROM rb_t GROUP BY GROUPING SETS ((v))",errno=1064),
        step("SELECT v,COUNT(*) FROM rb_t GROUP BY CUBE(v)",errno=1064))

    def vals(values):
        return [[i,v] for i,v in enumerate(values,1)]

    def sums(frame, values):
        return step(f"SELECT id,CAST(SUM(val) OVER ({frame}) AS SIGNED) FROM rb_n ORDER BY id",vals(values))

    add('window',1,'窗口总和与同值排名','按组求和。行号用主键解开平局，RANK 与 DENSE_RANK 保留同值组。',
        sums('PARTITION BY grp',[40,40,40,12,12,12]),
        step("SELECT id,ROW_NUMBER() OVER (ORDER BY val,id),RANK() OVER (ORDER BY val),DENSE_RANK() OVER (ORDER BY val) FROM rb_n ORDER BY id",
             [[1,4,4,4],[2,5,4,4],[3,6,6,5],[4,2,2,2],[5,1,1,1],[6,3,3,3]]))
    add('window',2,'命名窗口及继承','分组累加忽略 NULL，另查重复指定分区与循环引用。',
        step("SELECT id,CAST(SUM(val) OVER (w ORDER BY id) AS SIGNED) FROM rb_n WINDOW w AS (PARTITION BY grp) ORDER BY id",vals([10,20,40,5,5,12])),
        step("SELECT id,SUM(val) OVER (w PARTITION BY grp) FROM rb_n WINDOW w AS (PARTITION BY grp)",errno=3581),
        step("SELECT id,SUM(val) OVER w1 FROM rb_n WINDOW w1 AS (w2), w2 AS (w3), w3 AS (w1)",errno=3580))
    add('window',3,'ROWS、RANGE 与默认帧','按主键滑动与按值滑动对照。同值 10 在默认帧内共享累计和 32，空值帧返回 NULL。',
        sums('ORDER BY id ROWS BETWEEN 1 PRECEDING AND CURRENT ROW',[10,20,30,25,5,7]),
        sums('ORDER BY val RANGE BETWEEN 1 PRECEDING AND CURRENT ROW',[20,20,20,5,None,7]),
        sums('ORDER BY val',[32,32,52,5,None,12]),
        sums('ORDER BY id ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING',[52]*6))
    add('window',4,'不支持的帧和嵌套窗口','先验第二个值的正例，区分参数位置合法但未支持的语法与嵌套窗口错误。',
        step("SELECT id,NTH_VALUE(val,2) FROM FIRST OVER (ORDER BY id) FROM rb_n ORDER BY id",vals([None,10,10,10,10,10])),
        step("SELECT id,NTH_VALUE(val,2) FROM LAST OVER (ORDER BY id) FROM rb_n",errno=1235),
        step("SELECT id,SUM(val) OVER (ORDER BY id GROUPS BETWEEN 1 PRECEDING AND CURRENT ROW) FROM rb_n",errno=1235),
        step("SELECT id,SUM(ROW_NUMBER() OVER (ORDER BY id)) OVER (ORDER BY id) FROM rb_n",errno=3593))
    add('window',5,'窗口函数位置','分组聚合后计算总行数，按窗口行号确定顺序。WHERE、GROUP BY 和 HAVING 各自验证。',
        step("SELECT grp,COUNT(*),CAST(SUM(COUNT(*)) OVER () AS SIGNED) FROM rb_n GROUP BY grp ORDER BY grp",[['a',3,6],['b',3,6]]),
        step("SELECT id FROM rb_n ORDER BY ROW_NUMBER() OVER (ORDER BY val,id)",[[5],[4],[6],[1],[2],[3]]),
        step("SELECT id FROM rb_n WHERE ROW_NUMBER() OVER (ORDER BY id)=1",errno=3593),
        step("SELECT grp FROM rb_n GROUP BY ROW_NUMBER() OVER (ORDER BY grp)",errno=3593),
        step("SELECT grp,COUNT(*) FROM rb_n GROUP BY grp HAVING ROW_NUMBER() OVER (ORDER BY grp)=1",errno=3593))
    add('window',6,'相邻行与分桶','首尾用 -1 标记越界，保留真实 NULL，按唯一主键分为两桶。',
        step("SELECT id,LAG(val,1,-1) OVER (ORDER BY id),LEAD(val,1,-1) OVER (ORDER BY id),NTILE(2) OVER (ORDER BY id) FROM rb_n ORDER BY id",
             [[1,-1,10,1],[2,10,20,1],[3,10,5,1],[4,20,None,2],[5,5,7,2],[6,None,-1,2]]))
    add('window',7,'窗口名称与边界错误','分别测试未定义名称、重复定义、反向帧和零分桶。之后验证有效窗口。',
        step("SELECT id,SUM(val) OVER nonexistent FROM rb_n",errno=3579),
        step("SELECT id,SUM(val) OVER w FROM rb_n WINDOW w AS (ORDER BY id),w AS (ORDER BY val)",errno=3591),
        step("SELECT id,SUM(val) OVER (ORDER BY id ROWS BETWEEN 2 FOLLOWING AND 1 PRECEDING) FROM rb_n",errno=3586),
        step("SELECT id,NTILE(0) OVER (ORDER BY id) FROM rb_n ORDER BY id",errno=1210),
        sums('ORDER BY id',[10,20,40,45,45,52]))
    add('window',8,'DISTINCT 和窗口求值顺序','分别在窗口前后去重，比较重复值 10 对总和 42 和 52 的影响。',
        step("SELECT DISTINCT val,CAST(SUM(val) OVER () AS SIGNED) FROM rb_n ORDER BY val",[[v,52] for v in (None,5,7,10,20)]),
        step("SELECT val,CAST(SUM(val) OVER () AS SIGNED) FROM (SELECT DISTINCT val FROM rb_n) q ORDER BY val",[[v,42] for v in (None,5,7,10,20)]))
    return cases


if __name__ == '__main__':
    print('\n'.join(json.dumps(c,ensure_ascii=False) for c in design()))
