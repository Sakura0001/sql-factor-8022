"""D03bR1 reading edition. The SQL below is documentation only."""
import hashlib
import json
import os
from pathlib import Path

MAP_HASH = 'b26a4a690c3bc77ae722a825690258318c410688201fe3454d8dbdbd07eddb78'
RULE = '独立库按本主题初态逐例重置，表用 InnoDB，装载完成后提交。读响应后同连接立即 SHOW WARNINGS，再核行、元数据与残留。写入显式开事务，回滚后复查原行。结束恢复会话值，清理本例新对象并关闭专用连接。'
LIMITS = '先保存会话 cte_max_recursion_depth、max_execution_time 和 sql_mode。设深度 10、查询上限 1000 毫秒、客户端上限 3 秒。每例结束或失败均恢复原值。历史递归只引用，禁止回放。'
# Each entry contains the scope, seed, then one independent check per original B number.
CASES = {
'SUBQUERIES': (
'按位置先定列数、行数与空集语义。目标表直接自读与已物化派生表分开。量化子查询内 LIMIT 另核。',
'a(id INT PRIMARY KEY,v INT) 插 (1,10),(2,NULL),(3,30)，b(id INT PRIMARY KEY,v INT) 插 (1,10),(2,20)。',
'SELECT id,(SELECT v FROM b WHERE id=1) FROM a ORDER BY id 得 (1,10),(2,10),(3,10)。改为 WHERE EXISTS (SELECT 1 FROM b WHERE b.id=a.id) 只保留 1、2。',
'SELECT id FROM a WHERE (id,v) IN (SELECT id,v FROM b) 得 1。改左侧为单列 id 核 1241。改为 id IN (SELECT id FROM b) 得 1、2。',
'START TRANSACTION 后 UPDATE a SET v=(SELECT MAX(v) FROM b) WHERE id IN (SELECT id FROM b)，SHOW WARNINGS 后 SELECT * FROM a ORDER BY id 得 (1,20),(2,20),(3,30)。再 DELETE FROM a WHERE id IN (SELECT id FROM b WHERE v>15)，SHOW WARNINGS 后同查得 (1,20),(3,30)。ROLLBACK 后同查恢复三行。另组 SET @sx=(SELECT MAX(v) FROM b) 后 SELECT @sx 得 20。',
'SELECT id FROM a WHERE v IN (SELECT v FROM b ORDER BY v LIMIT 1) 核 1235。改 IN 为等号只得 1。另查 SELECT MAX(v) FROM (SELECT v FROM b ORDER BY v LIMIT 1) d 得 10。',
'分别以空库测试 CREATE TABLE q(a INT CHECK(a>(SELECT 0)))、CREATE TABLE q(a INT,b INT AS (a+(SELECT 1)))、CREATE TABLE q(a INT DEFAULT (SELECT 1))，核 3815、3102、1064 及对象不存在。SELECT id FROM a LIMIT (SELECT 1) 核 1064。',
'SELECT (SELECT v FROM b WHERE id=9), EXISTS(SELECT NULL FROM b), EXISTS(SELECT 1 FROM b WHERE id=9) 得 (NULL,1,0)。',
'SELECT id FROM a WHERE id = ANY (SELECT id FROM b) 得 1、2。换成 > ALL 得 3。与行 IN 的 B2 分开，绑定仅覆盖下列原句。'),
'SCALAR-SUBQUERY': (
'标量最多一行一列。区分零行、NULL 与空表聚合。元数据和实际字符长度单独核。',
't(id INT PRIMARY KEY,v INT) 插 (1,10),(2,20),(3,NULL)，e(v INT) 为空。',
'SELECT (SELECT v FROM t WHERE id=1),(SELECT v FROM t WHERE id=9),(SELECT v FROM t WHERE id=3) 得 (10,NULL,NULL)。用 EXISTS 区分后两者，依次为 0、1。',
'SELECT (SELECT v FROM t) 核 1242。只取 id=1 但投影 id,v 核 1241。SELECT (SELECT v FROM t ORDER BY id LIMIT 1) 得 10。',
"建 tc(c VARCHAR(5) CHARACTER SET utf8mb4 NOT NULL)，写一行 'ab'。CREATE TABLE sc AS SELECT (SELECT c FROM tc) AS col。查 SELECT DATA_TYPE,CHARACTER_MAXIMUM_LENGTH,IS_NULLABLE FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='sc' AND column_name='col'，候选为 varchar、5、YES。SELECT CHAR_LENGTH(col) FROM sc 得 2。对照子查询加 WHERE FALSE 得 NULL。单独清理 sc、tc。",
'SELECT id FROM t WHERE v=(SELECT MAX(v) FROM t) 得 2。SELECT id FROM t ORDER BY (SELECT COUNT(*) FROM e),id 得 1、2、3。去掉 id 不要求同值顺序。',
'SELECT id FROM t LIMIT (SELECT 1) 核 1064，对照 LIMIT 1 只核一行。CHECK、生成列、DEFAULT 分别见 SUBQUERIES B5，核各自错误和零残留。',
'SELECT (SELECT COUNT(*) FROM e),(SELECT MAX(v) FROM e),EXISTS(SELECT MAX(v) FROM e),EXISTS(SELECT v FROM e) 得 (0,NULL,1,0)。',
'SELECT (SELECT v FROM t WHERE id<=2) 核 1242。内层加 ORDER BY id DESC LIMIT 1 得 20，改用 MAX(v) 也为 20。不要把无排序 LIMIT 固定为 20。'),
'ROW-SUBQUERY': (
'行比较核长度、字典序与 NULL。行 = ANY 的成功不外推到 > ALL。',
't(id INT PRIMARY KEY,a INT,b INT) 插 (1,1,5),(2,1,6),(3,2,NULL),(4,NULL,9)。',
'SELECT id FROM t WHERE (a,b)=(SELECT a,b FROM t WHERE id=1) 得 1。内层改 id=9 时无行通过，投影比较为 NULL。',
'SELECT id FROM t WHERE (a,b) IN (SELECT a,b FROM t WHERE id<=2) 得 1、2。NOT IN 得 3、4，第四行第二列 9 已排除两个候选。',
'SELECT id FROM t WHERE (a,b) = ANY (SELECT a,b FROM t WHERE id<=2) 得 1、2。仅改 > ALL 核 1241。',
'SELECT id,(a,b)>(1,5) FROM t ORDER BY id 得 F,T,T,U。WHERE 保留 2、3，第三行先由 2>1 决定。SELECT (1,NULL)>(1,5),(1,NULL)=(1,NULL),(1,NULL)<=>(1,NULL) 得 (NULL,NULL,1)。',
'SELECT id FROM t WHERE (a,b)<=>(SELECT a,b FROM t WHERE id=3) 得 3。改为普通等号无行，投影第三行为 NULL。',
'SELECT id FROM t WHERE ROW(a,b)<(SELECT a,b FROM t WHERE id=2) 得 1。改为 <= 得 1、2。空子查询不命中。',
'SELECT id FROM t WHERE (a,b)=(SELECT a FROM t WHERE id=1) 核 1241。换成两列且 id<=2 核 1242。单列 ROW(1) 语法错与 SELECT (1,2) 的 1241 分开。'),
'IN-SUBQUERY': (
'逐行核三值逻辑。直接多行 VALUES 有异常历史，仅作观察，不归纳为规则。',
't(id INT PRIMARY KEY,x INT) 插 (1,10),(2,20),(3,NULL),(4,40)，u(v INT) 插 (10),(NULL),(30)。',
'SELECT id,x IN (SELECT v FROM u),x NOT IN (SELECT v FROM u) FROM t ORDER BY id 得 T,U,U,U 和 F,U,U,U。WHERE IN 只留 1，NOT IN 无行。= ANY 对应 IN，<> ALL 对应 NOT IN。',
'内层改 SELECT v FROM u WHERE v IS NOT NULL 后 IN 只留 1，NOT IN 留 2、4。仅 NULL 时两者全 U，均不留行。空集时 IN 全 F，NOT IN 全 T，后者保留 1、2、3、4。NOT EXISTS (SELECT 1 FROM u WHERE u.v=t.x) 留 2、3、4。',
'SELECT id FROM t WHERE (id,x) IN (SELECT id,x FROM t WHERE id<=2) 得 1、2。右边仅投影 id 核 1241。',
'SELECT id FROM t WHERE id IN (SELECT * FROM (VALUES ROW(1),ROW(2)) AS vv) ORDER BY id 与常量列表 IN (1,2) 都应得 1、2。原直接多行来源 #7 观察到 1、2、3、4，与集合预期不同。#21、22 无行集记录，不推断空集。',
'START TRANSACTION 后 DELETE FROM t WHERE x NOT IN (SELECT v FROM u)，SHOW WARNINGS 后 SELECT id FROM t ORDER BY id 仍为 1、2、3、4。回滚后重置，内层排除 NULL 再删，剩 1、3，回滚复读四行。',
'SELECT id FROM t WHERE x IN (SELECT v FROM u WHERE v=10) 得 1。再插一行 10，保留集合和次数不变。',
'SELECT id FROM t WHERE id IN (SELECT id FROM t WHERE id=1) 得 1。in.json #24 多列 1241，#25 LIMIT 1235，#26 行 IN 成功，#29 ANY 常量列表 1064。'),
'EXISTS-SUBQUERY': (
'EXISTS 看是否产出行。重复内层匹配、聚合、过滤和 LIMIT 分别对照。',
't(id INT PRIMARY KEY,k INT) 插 (1,1),(2,2),(3,NULL)，u(id INT PRIMARY KEY,k INT) 插 (1,1),(3,1),(2,2)，e(id INT) 空。',
'SELECT EXISTS(SELECT NULL FROM u),EXISTS(SELECT 1 FROM e) 得 (1,0)。把 NULL 换成 1 不改变存在性。',
'SELECT id FROM t WHERE EXISTS(SELECT NULL FROM u WHERE u.k=t.k) ORDER BY id 只得 1、2 各一次。NOT EXISTS 返回 3。内连接则 id=1 有两行。',
'SELECT EXISTS(SELECT COUNT(*) FROM e),EXISTS(SELECT COUNT(*) FROM e HAVING COUNT(*)>0),EXISTS(SELECT 1 FROM u LIMIT 0),EXISTS(SELECT 1 FROM u LIMIT 1) 得 (1,0,0,1)。',
'SELECT k,COUNT(*) FROM t GROUP BY k HAVING EXISTS(SELECT 1 FROM u WHERE u.k=t.k) 得 (1,1),(2,1)。NULL 组不保留。',
'START TRANSACTION 后 DELETE FROM t WHERE NOT EXISTS(SELECT 1 FROM u WHERE u.k=t.k)，SHOW WARNINGS 后 SELECT id FROM t ORDER BY id 只得 1、2，回滚复查三行。',
'SELECT id FROM t WHERE EXISTS(SELECT COUNT(*) FROM e) 保留 1、2、3。内层加 GROUP BY id 则无行。',
'SELECT id FROM t WHERE EXISTS(SELECT 1 FROM u WHERE u.k=t.k LIMIT 1) 得 1、2。仅改 LIMIT 0 无行。#32 的 1064 限该原句。'),
'QUANTIFIED-SUBQUERY': (
'只有 = ANY 对应 IN，<> ALL 对应 NOT IN。SOME 与 ANY 同义。区分空集与全 NULL。',
't(id INT PRIMARY KEY,x INT) 插 (1,10),(2,20),(3,NULL)，u(v INT) 用 VALUES (10),(NULL)，e(v INT) 空。',
'SELECT id,x > ANY (SELECT v FROM u),x > SOME (SELECT v FROM u),x > ALL (SELECT v FROM u) FROM t ORDER BY id 前两列比较均为 U,T,U，后者 F,U,U。WHERE 前两种各留 2，后者无行。',
'SELECT 10 = ANY (SELECT v FROM u),10 = ALL (SELECT v FROM u),10 <> ALL (SELECT v FROM u),10 NOT IN (SELECT v FROM u) 得 (1,NULL,0,0)。改为仅 NULL 时四项均为 NULL。',
'SELECT id FROM t WHERE x > ANY (TABLE u) 得 2。改为 > ALL (SELECT MAX(v) FROM u) 也只留 2，与直接 > ALL (TABLE u) 无行区分。',
'SELECT id FROM t WHERE x > ALL (SELECT v FROM e) 得 1、2、3。改 ANY 无行。改内层为 SELECT MAX(v) FROM e 后两者全 U，无行。',
'SELECT id FROM t WHERE NOT (x = ANY (SELECT v FROM u)) 与 x <> ALL (SELECT v FROM u) 均无行。改为 x <> ANY (SELECT v FROM u) 得 2。',
'SELECT 1 <=> ANY (SELECT v FROM u) 核 1064。去掉 <=> 改 = 后为 NULL。#27、28、29、31 分别核 1241、1235、1064、1241。'),
'CORRELATED-SUBQUERY': (
'按查询块解析同名别名。B4 保留 observed，四项绑定只涉及开关，不能证明执行计划改写。',
"t1(id INT PRIMARY KEY,k INT,v VARCHAR(5)) 插 (1,1,'a'),(2,2,'b')，t2(k INT,w VARCHAR(5)) 插 (1,'x'),(1,'y'),(2,'z')。使用 utf8mb4_bin。",
"SELECT x.id FROM t1 x WHERE x.k = ANY (SELECT y.k FROM t2 y WHERE y.k=x.k AND y.w='x') 得 1。去掉 w 条件得 1、2。",
"START TRANSACTION 后 UPDATE t1 SET v='z' WHERE EXISTS (SELECT 1 FROM t2 WHERE t2.k=t1.k AND w='x')，SHOW WARNINGS 后 SELECT * FROM t1 ORDER BY id 得 (1,1,'z'),(2,2,'b')。再 DELETE FROM t1 WHERE EXISTS (SELECT 1 FROM t2 WHERE t2.k=t1.k AND w='y')，SHOW WARNINGS 后同查仅 (2,2,'b')。ROLLBACK 后同查恢复两行。",
'SELECT x.id,(SELECT MAX(x.k) FROM t2 x WHERE x.k=2) FROM t1 x ORDER BY x.id 得 (1,2),(2,2)。改为 SELECT x.id,(SELECT MAX(y.k) FROM t2 y WHERE y.k=x.k) FROM t1 x ORDER BY x.id 得 (1,1),(2,2)。',
"SET @saved_os=@@SESSION.optimizer_switch。分别设置 SESSION optimizer_switch 中 subquery_to_derived 为 on 和 off，检查回读对应项。各查 SELECT x.id,(SELECT MAX(w) FROM t2 WHERE k=x.k) FROM t1 x ORDER BY x.id 得 (1,'y'),(2,'z')。另记 EXPLAIN。SET SESSION optimizer_switch=@saved_os，核两份设置一致。",
"SELECT k,COUNT(*) FROM t1 GROUP BY k HAVING COUNT(*)>(SELECT COUNT(*) FROM t2 WHERE t2.k=t1.k) 无行，改 >= 得 (2,1)。SELECT a.id FROM t1 a WHERE EXISTS (SELECT 1 FROM t2 b WHERE b.k=a.k AND EXISTS (SELECT 1 FROM t1 c WHERE c.k=b.k AND c.v='a')) 得 1。"),
'DERIVED-TABLE': (
'外层查询块与同层前表分开。派生表须有别名。聚合阻止合并，计划另查。',
't(id INT PRIMARY KEY,k INT,v INT) 插 (1,1,10),(2,1,20),(3,2,30)，t1(column1 INT) 插 (1),(2)。',
'SELECT * FROM (SELECT 1,2) AS dt(a,b) 得 (1,2)。去别名核 1248，改一列或三列别名各核 1353。',
'SELECT t.id,d.s FROM t JOIN (SELECT k,SUM(v) AS s FROM t GROUP BY k) d ON d.k=t.k ORDER BY t.id 得 (1,30),(2,30),(3,30)。派生表自身不使用外部列。',
'SELECT * FROM t1,(SELECT t1.column1 AS x) AS dt 核 1109。补 LATERAL 后得 (1,1),(2,2)。SELECT o.id FROM t o WHERE EXISTS (SELECT 1 FROM (SELECT o.id AS x) d WHERE d.x=1) 只得 1，属于外层查询块。',
'START TRANSACTION 后 DELETE FROM t1 USING (SELECT 1) AS dt 核 1109，原因是目标未列在 USING。SHOW WARNINGS 后 SELECT column1 FROM t1 ORDER BY column1 仍为 1、2，回滚复查。',
'SELECT * FROM (SELECT k,COUNT(*) AS c FROM t GROUP BY k) d 得 (1,2),(2,1)。与 SELECT * FROM (SELECT k FROM t) d 的 1、1、2 分别做 EXPLAIN，前者核派生节点，后者是否合并按计划记录。'),
'LATERAL-DERIVED-TABLE': (
'核引用方向、外层保留行、聚合与非聚合的空集差异。EXPLAIN 不证明行集。',
't(id INT PRIMARY KEY,k INT) 插 (1,1),(2,2),(3,3)，u(k INT,w INT) 插 (1,100),(2,200)。另建 salesperson(id INT PRIMARY KEY) 插 (1),(2),(3)。',
'SELECT t.id,d.w FROM t,LATERAL (SELECT w FROM u WHERE u.k=t.k) d 得 (1,100),(2,200)。改成 LEFT JOIN LATERAL 并加 ON TRUE，多出 (3,NULL)。普通 JOIN (SELECT k,w FROM u) d ON d.k=t.k 仅前两行。',
'SELECT t.id,d.mx FROM t JOIN LATERAL (SELECT MAX(w) AS mx FROM u WHERE u.k=t.k) d ON TRUE 得 (1,100),(2,200),(3,NULL)。仅改 RIGHT JOIN 核 1054。交换左右操作数后 RIGHT JOIN 保留三行，LEFT JOIN 核 1054。对照 #13、14、15。',
'SELECT * FROM salesperson, LATERAL (SELECT 1 AS a) 核 1248。补 AS d 后三行各附 1。JSON_TABLE 前显式 LATERAL 的观察另列。',
'SELECT t.id,x.agg FROM t,LATERAL (SELECT SUM(t.k) AS agg FROM u) x ORDER BY t.id 候选为 (1,2),(2,4),(3,6)。聚合引用外部列的原观察 #28、29 不推定任意外层聚合合法。',
'SELECT t.id,d.w FROM t LEFT JOIN LATERAL (SELECT w FROM u WHERE u.k=t.k ORDER BY w DESC LIMIT 1) d ON TRUE，新增 u=(1,150) 后 id=1 仅 150，2 为 200，3 为 NULL。另存 EXPLAIN，不固定成本。'),
'UNION': (
'默认 DISTINCT。列名依首块，类型和宽度综合各块。只在全局排序后断言顺序。8.0.22 排除 INTERSECT、EXCEPT。',
"a(x INT) 插 (1),(1),(2)，b(y VARCHAR(5)) 插 ('1'),('3')。",
'SELECT 1 UNION ALL SELECT 1 UNION SELECT 1 只剩一行 1。SELECT 1 UNION SELECT 1 UNION ALL SELECT 1 有两行 1。',
"SELECT x AS c FROM a UNION SELECT y FROM b ORDER BY c 得一列 c，三行 '1','2','3'。改 ALL 得五行，'1' 出现三次。ORDER BY y 核 1054。原 #17、18 另有六行，#20 长度 1 和 20。",
"(SELECT x FROM a ORDER BY x DESC LIMIT 1) UNION ALL (SELECT y FROM b ORDER BY y DESC LIMIT 1) 得 '2','3' 各一次。SELECT x FROM a UNION ALL SELECT y FROM b ORDER BY 1 LIMIT 2 两行均为 '1'。",
'SELECT 1 UNION SELECT 2 INTO @u 核 1172，错误后不依赖变量值。另组 SELECT 1 INTO @u 后 SELECT @u 得 1。',
'VALUES ROW(1,2) UNION VALUES ROW(3,4) 得两行两列。WITH c AS (SELECT 1 AS a) SELECT * FROM c UNION SELECT 2 得 1、2。TABLE a UNION TABLE a 得 1、2。',
'SELECT 1 UNION SELECT 1,2 核 1222。两边均为一列时消除此错误。后续版本的集合运算不作正例。',
'SELECT x FROM a WHERE x IN (SELECT CAST(y AS SIGNED) FROM b UNION SELECT 2) 返回 1、1、2。外层加 DISTINCT 才只有 1、2。'),
'WITH': (
'CTE 名称只在当前语句内有效。B5 只绑定成功码。INSERT 的 WITH 放在查询前。',
't(id INT PRIMARY KEY,v INT) 插 (1,10),(2,20),(3,30)。无表 a、b、c。',
'WITH c AS (SELECT id,v FROM t WHERE v>=20) SELECT * FROM c ORDER BY id 得 (2,20),(3,30)。改 c(x) 列数不符核 1353。',
'WITH a AS (SELECT 1 AS x), b AS (SELECT x+1 AS y FROM a) SELECT * FROM b 得 2。WITH b AS (SELECT * FROM a), a AS (SELECT 1 AS x) SELECT * FROM b 核 1146。若先定义 a 但 b 查 a.y 则为 1054。',
'WITH c AS (SELECT id FROM t WHERE id<=2) SELECT a.id,b.id FROM c a JOIN c b ON a.id=b.id 得 (1,1),(2,2)。',
'WITH t AS (SELECT 5 AS id) SELECT * FROM t 得一列 5。下一句 SELECT * FROM t 恢复原三行。独立 SELECT * FROM c 核 1146。',
'START TRANSACTION 后 WITH c AS (SELECT 1 AS id) UPDATE t JOIN c ON t.id=c.id SET t.v=11，SHOW WARNINGS 后 SELECT * FROM t ORDER BY id 得 (1,11),(2,20),(3,30)。再 WITH c AS (SELECT 2 AS id) DELETE t FROM t JOIN c ON t.id=c.id，SHOW WARNINGS 后同查得 (1,11),(3,30)。ROLLBACK 后同查恢复三行。#28 只证成功，#29 读回仅观察。',
'WITH c AS (SELECT 2 AS a UNION ALL SELECT 1) SELECT * FROM c ORDER BY a LIMIT 1 只得 1。改 LIMIT 2 得 1、2。'),
'WITH-RECURSIVE': (
'锚点决定列宽。每组设置独立计数终止条件和双重上限，历史 3636 只作引用。',
'无需表。'+LIMITS,
'WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM c WHERE n<5) SELECT n FROM c ORDER BY n 得 1 至 5，外层加 LIMIT 3 得 1、2、3。',
'WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM c WHERE n<5 LIMIT 2) SELECT n FROM c ORDER BY n 候选 1、2，去内部 LIMIT 后得五行。#8 只证历史原句。',
"WITH RECURSIVE c(n,s) AS (SELECT 1,CAST('abc' AS CHAR(20)) UNION ALL SELECT n+1,CONCAT(s,s) FROM c WHERE n<3) SELECT n,s FROM c ORDER BY n，长度 3、6、12。锚点改为 'abc' 后严格模式核 1406，非严格核长度 3、3、3 及诊断。计数 n 独立终止。",
'WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT MAX(n)+1 FROM c WHERE n<3) SELECT n FROM c 核 3575。去掉 MAX 改 n+1 后得 1、2、3。',
'沿用 B1 的 n<5，深度 10 下五行。仅改深度 2，核 3636。#26 无终止条件，仅保留历史引用。',
'WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM c WHERE n<3) SELECT a.n,b.n FROM c a JOIN c b ON a.n=b.n 得 (1,1),(2,2),(3,3)。单独检查 EXPLAIN。',
'静态核对 #32–34，连接右侧递归的 #33 为 3636，仅观察。独立对照仅用左侧递归 WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT c.n+1 FROM c LEFT JOIN (SELECT 1 AS k) d ON d.k=c.n WHERE c.n<3) SELECT n FROM c ORDER BY n 得 1、2、3。右侧历史不回放。',
'WITH RECURSIVE c(n) AS (SELECT 1) SELECT n FROM c 得一行 1。B1 改为 n<(SELECT 4) 得 1 至 4。',
'WITH RECURSIVE a AS (SELECT 1 AS x),b(n) AS (SELECT x FROM a UNION ALL SELECT n+1 FROM b WHERE n<3) SELECT n FROM b ORDER BY n 得 1、2、3。',
'WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT n+1,2 FROM c WHERE n<3) SELECT n FROM c 核 1222。移除第二列后得 1、2、3。'),
}
NOTES = {'15.2-'+name: spec[0] for name,spec in CASES.items()}


def render(root, folder, files):
    base = root / folder
    target = root / 'docs/sql-8022/core/d03br1'
    data = (root/'reviews/breadth-8022/core-loop/D03b/step-map.jsonl').read_bytes()
    if hashlib.sha256(data).hexdigest() != MAP_HASH:
        raise ValueError('D03b 步骤表已变化，请复核')
    histories = {r['branch_id']:r for r in map(json.loads, data.splitlines())}
    def read(path):
        return list(map(json.loads, path.read_text().splitlines()))
    entries = read(base/'index.jsonl')
    rows = read(base/'branches.jsonl')
    branches = {r['branch_id']:r for r in rows}
    catalog = {r['id']:r for r in read(root/'breadth-8022/data/catalog.jsonl') if r['id'] in NOTES}
    assert set(catalog)==set(NOTES)=={e['id'] for e in entries}
    assert len(rows)==79 and histories.keys()==branches.keys()
    def save(rel, lines):
        path = target / rel
        assert str(Path(folder)/rel) in files and path.resolve().is_relative_to(target)
        path.parent.mkdir(parents=True,exist_ok=True)
        body='\n'.join(lines)+'\n'
        if not path.exists() or path.read_text()!=body:
            path.write_text(body,encoding='utf8')
    def compact(obj):
        return json.dumps(obj,ensure_ascii=False)
    home=['# MySQL 8.0.22 子查询、派生表、UNION 与 CTE','',
          '12 个主题，79 个分支。34 个有行集判据，9 个有错误且无行集，1 个只绑定成功码，35 个为观察。新增预期未跑库。','',
          '[主题](index.jsonl) · [分支及历史](branches.jsonl) · [审查记录](../../../../reviews/breadth-8022/core-loop/D03bR1/assessment.md)','']
    for item in entries:
        sid=item['id']
        item['status']='document_checked'
        topic=sid.removeprefix('15.2-')
        note,seed,*cases=CASES[topic]
        card=catalog[sid]
        assert len(cases)==len(card['branches'])
        assert set(item['nodes'])==set(card['manual_nodes']),sid
        path=item['path']
        home.append(f"- [{item['name']}]({path})　{note}")
        item['gaps']=[note,'新对照未运行，诊断、元数据与计划须独立确认。']
        refs=' · '.join(f"[{item['sections'][n]} {n}](https://dev.mysql.com/doc/refman/8.0/en/{n}.html)" for n in item['nodes'])
        parts=[f"# {item['name']} · MySQL 8.0.22",'',
               f"[本批](../README.md) · [语法与选项](../../../dml/{sid}.md) · [分支](../branches.jsonl) · [来源](../../../../../breadth-8022/data/catalog.jsonl)",'',
               f"稳定 ID `{sid}`　风险 {item['risk']}　文档复核，新增用例未运行。",'',
               '```text',card['form'],'```','',note,'',refs,'','## 独立初态','',seed,'',RULE,'',
               'T、F、U 分别表示真、假、未知。WHERE 只保留真。无全局排序按多重集比较。只按各 run 在对应步骤前的初态读历史，禁止把下方记录串成脚本。rows 为 null 表示无行集记录，[] 才是空行集。','']
        for i,case in enumerate(cases,1):
            key=f'{sid}#B{i}'
            row=branches[key]
            hist=histories[key]
            assert row['citation']==hist['citation']
            bound=[s for s in hist['steps'] if s['bound']]
            refs_in_source=[(s['run'],s['seq']) for s in row['criteria_steps']]
            assert [(s['run'],s['seq']) for s in bound]==list(dict.fromkeys(refs_in_source))
            if len(refs_in_source)!=len(bound):
                assert key=='15.2-CORRELATED-SUBQUERY#B2' and refs_in_source[3]==refs_in_source[4]

            row.update(history=hist['steps'],initial_state=seed,next_check=case+' '+(LIMITS+' ' if topic=='WITH-RECURSIVE' else '')+RULE,gap='独立对照未执行。'+note)
            row['scope']='仅观察，无绑定判据。' if not bound else '只限以下原步骤。'+' '.join(
                f"{s['run']}#{s['seq']} {compact(s['criterion'])}" for s in bound)
            if row['citation']=='observed' and bound:
                row['scope']='仅开关判据，维持 observed。'+row['scope']
            parts.extend([f"### B{i} · {row['citation']}",'','**独立对照**　'+case,'','**历史范围**　'+row['scope'],''])
            if len(refs_in_source)!=len(bound):
                parts.extend(['原 criteria_steps 中 correlated.json 第 12 步重复引用，保留原数组，只算一个绑定步骤。',''])
            for step in sorted(hist['steps'],key=lambda s:not s['bound']):
                r=step['run']
                ref=os.path.relpath(root/'sprint8022'/r,(target/path).parent)
                label=f"{Path(r).name} 第 {step['seq']} 步"
                if step['bound']:
                    result='绑定 '+compact(step['criterion'])
                else:
                    result='观察 '+compact({k:step[k] for k in ['errno','rows']})
                sql='历史限制项，仅查原文' if step['errno']==3636 else step['sql']
                parts.append(f"- [{label}]({ref}) · {step['conn']} · `` {sql} `` → `` {result} ``")
            parts.append('')
        save(path,parts)
    save('README.md',home)
    save('branches.jsonl',map(compact,rows))
    save('index.jsonl',map(compact,entries))
    return target.relative_to(root).as_posix()
