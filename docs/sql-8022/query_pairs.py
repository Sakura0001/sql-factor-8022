"""Reviewer's reading edition of W02C. Keep source handoffs immutable."""
import json
import re

# Stable topic ID -> manual node(s), condition and observation.
NOTES = {
    'SELECT': ('select', '让 t.v 含重复值和两个 NULL。', '对比总行数和 NULL 出现次数，不比较未排序的行序。'),
    'SELECT-INTO': ('select-into', '同一会话，t 只有一行。每组先清空 @a 和 @b。', 'A 两列对应两个变量，B 多一列作为负例。单独用零行或多行测试行数限制，避免把两类差异混在一起。'),
    'JOIN': ('join', 't1、t2 都有 id，t2 另有 v。两边均使用内连接。', '对照 ON 与 USING 对同名列的解析。两式都只投影两列，若要比较自动合并的列数，可将两式投影都改为 *。'),
    'SELECT-WHERE': ('select comparison-operators', 't.v 同时有 NULL、零和非零值。', '比较等号与 IS NULL 的筛选结果。把两个谓词再投影到 SELECT 列表，区分 UNKNOWN 和 FALSE。'),
    'SELECT-GROUP-BY': ('select group-by-handling', 't.v 有正数、负数、NULL 及重复值。', '对比分组前过滤与对分组键使用 HAVING。再将过滤对象换成聚合结果，检查使用位置。'),
    'SELECT-WINDOW': ('window-functions-frames window-functions-usage', 't.v 为非空整数，数据取 1、2、2、5。两式使用相同排序键。', '只切换 ROWS 和 RANGE。比较相同排序值的帧大小以及数值间隔大于 1 的位置。并列行之间不预设物理顺序。'),
    'SELECT-ORDER-BY-LIMIT': ('select limit-optimization', 't.id 唯一非空，至少 16 行。', '比较两种偏移参数写法的有序 id 列表。若改成非唯一排序键，加入 id 打破并列。'),
    'SELECT-LOCKING-READ': ('select innodb-locking-reads', '隔离测试库的 InnoDB 表 t 以 id 为主键。会话 1 在事务中锁住 id=1，会话 2 每轮新开事务，仅执行下列一条。', '比较返回行与错误。两会话均设有限超时，结束后分别 ROLLBACK，再重置初态。这里讨论行锁，不能假定所有等待都会跳过。'),
    'DUAL': ('select', '不依赖物理表。', '比较显式 DUAL 与省略 FROM 的值和列标签。'),
    'SET-OPERATIONS': ('set-operations union', 't1、t2 各含一行 id=1，再各加入一个不同的值。', '只切换 ALL，比较重复行数量。8.0.22 不纳入 8.0.31 才增加的 INTERSECT 与 EXCEPT。'),
    'UNION': ('union set-operations', '两表的 id 类型相同，表内和表间均有重复。', '对比重复行是否保留。两式都没有整体 ORDER BY，按多重集合比较。'),
    'TABLE': ('table', '两式读取同一个表快照。', '比较列标签、列序和行集。需要表达式投影或 WHERE 时另写 SELECT。'),
    'VALUES': ('values', '不需要建表。', '比较独立值表与派生表的列名。另可加入 ORDER BY column_0 和 LIMIT 1，分别检查排序与限行。'),
    'PARENTHESIZED-QUERY-EXPRESSIONS': ('parenthesized-query-expressions union', '两表各至少三行，id 唯一且两表不相交。', 'A 对分支限行，B 对合并结果限行。8.0.22 不应给内外同时排序或限行设定固定输出，部分多层形式会被拒绝。后续 8.0.31 的嵌套规则不可回套。'),
    'WITH': ('with', '当前范围内没有名为 c1、c2 的基表或外层对象。', '对照后定义的 CTE 引用前项与前向引用。排除同名对象影响名称解析。'),
    'WITH-RECURSIVE': ('with', '无业务表，递归有明确终止条件。', 'B 在递归成员中加入 GROUP BY，作为限制候选。两式外层查询完全相同，不把外层分组当作递归成员分组。'),
    'SUBQUERIES': ('subqueries scalar-subqueries', '按 g 构造零条、一条、多条匹配，每组单独比较。', 'A 用聚合收敛到一行，B 直接读取匹配值。区分空集、单行 NULL 与多行标量错误。'),
    'SCALAR-SUBQUERY': ('scalar-subqueries subquery-errors', '让 t.g 依次匹配 s 的零行、单行和多行。', '分别记录标量值、是否为 NULL 及多行错误。多行组独立执行，以免遮住前两组。'),
    'ROW-SUBQUERY': ('row-subqueries comparisons-using-subqueries', 's.id 唯一。按相等、不等、带 NULL 和无匹配分别构造数据。', '这里只比较行等值与逐列等值 AND。将谓词放入投影可区分 FALSE 与 UNKNOWN。不能把行的大小比较也拆成逐列 AND。'),
    'IN-SUBQUERY': ('any-in-some-subqueries all-subqueries', '固定 t.id 非空。s.g 分别为空集、只含 NULL、含匹配值、含非匹配值与 NULL。', '比较 NOT IN 与 NOT EXISTS 的保留行。另测左值为 NULL，单独记录空集和 NULL 的差异。'),
    'QUANTIFIED-SUBQUERY': ('any-in-some-subqueries all-subqueries', '固定 t.v=2。分别让 s.v 取空集、单值 2、集合 1 与 3、集合 1 与 NULL。', '两式统一用大于号，只改变 ANY 或 ALL。投影比较结果可区分 TRUE、FALSE 与 UNKNOWN。'),
    'EXISTS-SUBQUERY': ('exists-and-not-exists-subqueries any-in-some-subqueries', 't.id 非空，s.g 含重复值和 NULL。', '比较正向 WHERE 的保留行。再将谓词放到 SELECT 列表看真值，不能仅凭过滤结果相同断言三值逻辑等价。'),
    'CORRELATED-SUBQUERY': ('correlated-subqueries derived-tables', 't.g 有匹配和无匹配两类，s.g 可重复。', '比较无匹配时相关 COUNT 与左连接预聚合列的差异。不要按逻辑相关性推断执行次数。'),
    'DERIVED-TABLE': ('derived-tables', 't 具有 id 和 v。', '记录继承列名与显式别名的差异。再单独减少一个别名作为列数负例。'),
    'LATERAL-DERIVED-TABLE': ('lateral-derived-tables derived-tables', 't、s 均有 g，s 有 v。每个 g 至多匹配一行。', '只切换 LATERAL，检查同一 FROM 中右侧派生表引用左表列的作用域。普通派生表组为负例。')
}

def collect(root):
    base=root/'breadth-work/w02c'
    if not (base/'index.jsonl').is_file():
        return {}
    sec={i['node']:i['section'] for i in map(json.loads,(root/'breadth-8022/data/sections.jsonl').read_text().splitlines())}
    result={}
    for item in map(json.loads,(base/'index.jsonl').read_text().splitlines()):
        if item['kind']=='crosscut':
            continue
        sid=item['id']
        key=sid.split('-',1)[1]
        nodes,condition,check=NOTES[key]
        assert item['version']=='8.0.22' and item['path']==f'dml/{sid}.md'
        body=(base/item['path']).read_text(encoding='utf8')
        pairs=re.findall(r'^```sql\n-- A\n(.*?)\n\n-- B\n(.*?)\n```',body,re.M|re.S)
        a,b=pairs[int(key in ('SELECT-INTO','SELECT-LOCKING-READ','SELECT-ORDER-BY-LIMIT','CORRELATED-SUBQUERY'))]
        if key=='QUANTIFIED-SUBQUERY':
            a='SELECT v, v > ANY (SELECT v FROM s) AS cmp FROM t;'
            b=a.replace('> ANY','> ALL')
        if key=='WITH-RECURSIVE':
            a='WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r WHERE n<3) SELECT n FROM r;'
            b=a.replace('n<3)', 'n<3 GROUP BY n)')
        if key=='SELECT-WINDOW':
            a='SELECT v, COUNT(*) OVER (ORDER BY v ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS n FROM t;'
            b=a.replace(' ROWS ', ' RANGE ')
        if key=='SELECT-INTO':
            a='SELECT id, v FROM t INTO @a, @b;'
            b='SELECT id, v, 1 FROM t INTO @a, @b;'
        if key=='SCALAR-SUBQUERY':
            a='SELECT (SELECT v FROM s WHERE g=t.g) AS x FROM t;'
            b=a.replace('SELECT v FROM s','SELECT MAX(v) FROM s')
        assert a!=b and '```' not in a+b
        result[sid]={'condition':condition,'a':a,'b':b,'observe':check,
                     'references':{n:sec[n] for n in nodes.split()},'status':'document_only'}
    assert set(result)=={'15.2-'+k for k in NOTES}
    return result

def render(pair):
    if not pair:
        return []
    refs=' · '.join(f'[{number} {node}](https://dev.mysql.com/doc/refman/8.0/en/{node}.html)' for node,number in pair['references'].items())
    return ['## 专题对照','', '根据 W02C 整理。文档候选，含受限写法，未执行 SQL。','',
            '**前提**　'+pair['condition'],'','```sql','-- A',pair['a'],'','-- B',pair['b'],'```','',
            '**观察点**　'+pair['observe'],'','手册定位　'+refs,'']
