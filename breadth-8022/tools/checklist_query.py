"""Result-level checks mapped to the original 135-point SQL checklist."""
if __package__:
    from .simple_cases import case, step
else:
    from simple_cases import case, step


def checkpoint(ids, name, *args):
    item = case('reg-checklist-'+name, *args)
    item['checklist_ids'] = ids
    return item


def selection():
    ordered = 'SELECT id,v FROM sc_pick ORDER BY v ASC,id DESC'
    rows = [[1,None],[3,10],[2,10],[4,15],[5,20],[6,30]]
    steps = [
        step("CREATE TABLE sc_pick(id INT PRIMARY KEY,v INT,s VARCHAR(8) CHARACTER SET utf8mb4 "
             "COLLATE utf8mb4_bin,d DATE) ENGINE=InnoDB"),
        step("""INSERT INTO sc_pick VALUES
(1,NULL,NULL,NULL),(2,10,'abc','2024-02-27'),(3,10,'A','2024-02-28'),
(4,15,'a','2024-02-29'),(5,20,'ab','2024-03-01'),(6,30,'b','2024-03-02')"""),
        step("SELECT id,v FROM sc_pick ORDER BY id", sorted(rows)),
        step(ordered,rows),
        step(ordered+' LIMIT 3 OFFSET 2', rows[2:5]),
        step(ordered+' LIMIT 6,2',[]),
    ]
    for predicate, ids in [("v=10",[2,3]),("s LIKE 'a%'",[2,4,5]),
                           ("d BETWEEN '2024-02-28' AND '2024-02-29'",[3,4]),
                           ("v IN (10,20)",[2,3,5]),("v NOT IN (10,20)",[4,6]),
                           ("v NOT IN (10,NULL)",[])]:
        steps.append(step(f'SELECT id FROM sc_pick WHERE {predicate} ORDER BY id', [[i] for i in ids]))
    return checkpoint([21,68,79,80,87,88,93,94,95], 'selection','筛选、双键排序与偏移分页',
                      ['15.2-SELECT','15.2-SELECT-WHERE','15.2-SELECT-ORDER-BY-LIMIT',
                       'op.operator_between.BETWEEN ... AND ...','op.operator_in.IN()','op.operator_not-in.NOT IN()'],
                      'select comparison-operators string-comparison-functions',
                      '用主键打破同分并列，比较完整顺序、跨同值组的一页和越界空页。核对大小写、闰日闭区间、'
                      '常量列表以及 NULL 对否定谓词的影响。',
                      steps,['DROP TABLE sc_pick'])


def joins():
    matches = [[1,11],[1,12],[2,11],[2,12]]
    steps = [
        step("CREATE TABLE sc_jl(id INT PRIMARY KEY,k INT) ENGINE=InnoDB"),
        step("CREATE TABLE sc_jr(id INT PRIMARY KEY,k INT) ENGINE=InnoDB"),
        step("INSERT INTO sc_jl VALUES (1,7),(2,7),(3,8),(4,NULL)"),
        step("INSERT INTO sc_jr VALUES (11,7),(12,7),(13,9),(14,NULL)"),
    ]
    for kind, expected in [('LEFT',matches+[[3,None],[4,None]]),
                           ('RIGHT',[[None,13],[None,14]]+matches), ('INNER',matches)]:
        steps.append(step(f'SELECT l.id,r.id FROM sc_jl l {kind} JOIN sc_jr r ON l.k=r.k ORDER BY l.id,r.id',expected))
    steps += [step('SELECT k FROM sc_jl UNION SELECT k FROM sc_jr ORDER BY k',[[None],[7],[8],[9]]),
              step('SELECT k FROM sc_jl UNION ALL SELECT k FROM sc_jr ORDER BY k',[[None],[None]]+[[7]]*4+[[8],[9]])]
    return checkpoint([69,70,71,73], 'joins','左右外连接、内连接与并集重数',
                      ['15.2-JOIN','15.2-UNION'],'join union',
                      '重复键产生四对匹配。左右各有一行未匹配和一个 NULL 键。核对两侧补行、内连接以及并集去重和重数。',
                      steps,['DROP TABLE sc_jr','DROP TABLE sc_jl'])


def subqueries():
    steps = [
        step("CREATE TABLE sc_sq_l(id INT PRIMARY KEY,v INT) ENGINE=InnoDB"),
        step("CREATE TABLE sc_sq_r(v INT) ENGINE=InnoDB"),
        step("INSERT INTO sc_sq_l VALUES (1,1),(2,2),(3,3),(4,NULL)"),
        step("INSERT INTO sc_sq_r VALUES (2),(2),(NULL)"),
    ]
    for predicate, ids in [
            ("l.v=(SELECT MAX(v) FROM sc_sq_r)",[2]),
            ("EXISTS (SELECT NULL FROM sc_sq_r WHERE v IS NULL)",[1,2,3,4]),
            ("EXISTS (SELECT 1 FROM sc_sq_r r WHERE r.v=l.v)",[2]),
            ("NOT EXISTS (SELECT 1 FROM sc_sq_r r WHERE r.v=l.v)",[1,3,4]),
            ("l.v > ALL (SELECT v FROM sc_sq_r WHERE v IS NOT NULL)",[3]),
            ("l.v <> ALL (SELECT v FROM sc_sq_r WHERE v IS NOT NULL)",[1,3]),
            ("l.v <> ALL (SELECT v FROM sc_sq_r)",[]),
            ("l.v > ALL (SELECT v FROM sc_sq_r WHERE v<0)",[1,2,3,4])]:
        steps.append(step(f'SELECT l.id FROM sc_sq_l l WHERE {predicate} ORDER BY l.id',[[i] for i in ids]))
    return checkpoint([22,26,75,76,92], 'subqueries','相关存在性与 ALL 过滤',
                      ['15.2-SUBQUERIES','15.2-CORRELATED-SUBQUERY','15.2-EXISTS-SUBQUERY','15.2-QUANTIFIED-SUBQUERY'],
                      'subqueries correlated-subqueries exists-and-not-exists-subqueries all-subqueries',
                      '比较标量嵌套、只返回 NULL 的非空结果、按外行匹配和反匹配。核对 ALL 在右侧含重复值、NULL 和空集时的保留行。',
                      steps,['DROP TABLE sc_sq_r','DROP TABLE sc_sq_l'])


def grouping():
    aggregate = 'SELECT g,b,SUM(v) AS total FROM sc_grp GROUP BY g,b'
    grouped = [[1,1,12],[1,2,3],[2,1,8],[3,2,9]]
    steps = [
        step("CREATE TABLE sc_grp(id INT PRIMARY KEY,g INT,b INT,v INT) ENGINE=InnoDB"),
        step("CREATE TABLE sc_ref(g INT) ENGINE=InnoDB"),
        step("INSERT INTO sc_grp VALUES (1,1,1,5),(2,1,1,7),(3,1,2,3),(4,2,1,8),(5,3,2,9)"),
        step("INSERT INTO sc_ref VALUES (1),(1),(2)"),
        step(aggregate+' ORDER BY g,b',grouped),
        step(f"SELECT g,b,total FROM ({aggregate}) AS d ORDER BY g,b",grouped),
        step(f"WITH totals AS ({aggregate}) SELECT g,b,total FROM totals ORDER BY g,b",grouped),
        step("SELECT COUNT(*),SUM(v) FROM sc_grp GROUP BY (SELECT 1)",[[5,32]]),
        step("SELECT g,b,COUNT(*) FROM sc_grp GROUP BY g,b HAVING COUNT(*)>1 ORDER BY g,b",[[1,1,2]]),
        step("SELECT a.g,COUNT(*) FROM sc_grp a GROUP BY a.g "
             "HAVING COUNT(*) > (SELECT COUNT(*) FROM sc_ref r WHERE r.g=a.g) ORDER BY a.g",[[1,3],[3,1]]),
    ]
    return checkpoint([23,24,82,83,85,86], 'grouping','派生表、CTE 与相关 HAVING',
                      ['15.2-SELECT-GROUP-BY','15.2-DERIVED-TABLE','15.2-WITH','15.2-SCALAR-SUBQUERY',
                       '15.2-CORRELATED-SUBQUERY'],
                      'derived-tables with scalar-subqueries correlated-subqueries select',
                      '多列分组的四个小计分别用直接查询、派生表和 CTE 验证。标量常量子查询形成一组。'
                      '对照聚合阈值与相关子查询阈值，相关计数含相等及零匹配。',
                      steps,['DROP TABLE sc_ref','DROP TABLE sc_grp'])


def cases():
    return [selection(),joins(),subqueries(),grouping()]
