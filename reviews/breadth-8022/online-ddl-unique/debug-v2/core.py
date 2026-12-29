"""All combinations of key, schedule, isolation and a *specified* write gate.
Only renders plans. Offline SQL/control cases live in the other modules.
"""
from itertools import product
from typing import NamedTuple
import json


class Shape(NamedTuple):
    name: str
    parts: str
    extra: str = ""
    mode: str = "add"


V = ", g INT GENERATED ALWAYS AS (ABS(k)) VIRTUAL"
MV = "(CAST(j AS UNSIGNED ARRAY))"
SHAPES = {
    "U": Shape("单列唯一", "k"),
    "I": Shape("CREATE UNIQUE INDEX", "k", "", "create"),
    "C": Shape("复合降序唯一", "tenant,k DESC"),
    "N": Shape("不可见唯一", "k", "", "invisible"),
    "V": Shape("已有虚拟列 ABS 唯一", "g", V),
    "VC": Shape("租户与虚拟列复合唯一", "tenant,g", V),
    "VJ": Shape("JSON 提取虚拟列唯一", "g", ", g INT AS (CAST(j->>'$[0]' AS UNSIGNED)) VIRTUAL"),
    "VA": Shape("同句新增虚拟列和唯一键", "g", "", "virtual"),
    "S": Shape("已有存储生成列唯一", "g", V.replace("VIRTUAL","STORED")),
    "F": Shape("函数唯一", "(ABS(k))"),
    "M": Shape("多值唯一", MV),
    "MC": Shape("租户在多值键前", "tenant,"+MV),
    "MR": Shape("多值键在租户前", MV+",tenant"),
    "MI": Shape("CREATE UNIQUE INDEX 多值唯一", MV, "", "create"),
    "P": Shape("替换主键", "k", "", "pk"),
    "PA": Shape("无主键表 ADD PRIMARY", "k", "", "nopk"),
    "R": Shape("强制重建同时新增唯一键", "k", "", "rebuild"),
    "T": Shape("同句新增两唯一键", "k", "", "two"),
    "X": Shape("同名普通键换唯一键", "k", ", KEY uk(k)", "replace"),
}
WINDOWS = ("START","BUILD","REPLAY","LATE")
ISOS = {"RC":"READ COMMITTED", "RR":"REPEATABLE READ"}
COLS = "id,a,k,tenant,j,note"


def schema(s):
    pk = "NOT NULL" if s.mode=="nopk" else "PRIMARY KEY"
    return (f"CREATE TABLE t(id INT {pk}, a INT NOT NULL, k INT NOT NULL, tenant INT NOT NULL, "
            f"j JSON NOT NULL, note VARCHAR(16) NOT NULL, UNIQUE KEY ua(a){s.extra}) ENGINE=InnoDB")


def alter(s):
    if s.mode=="create":
        return f"CREATE UNIQUE INDEX uk ON t({s.parts}) ALGORITHM=INPLACE LOCK=NONE"
    change = {"nopk":"ADD PRIMARY KEY(k)", "pk":"DROP PRIMARY KEY, ADD PRIMARY KEY(k)",
              "rebuild":"FORCE, ADD UNIQUE KEY uk(k)", "two":"ADD UNIQUE KEY uk(k), ADD UNIQUE KEY un(note)",
              "replace":"DROP INDEX uk, ADD UNIQUE KEY uk(k)",
              "virtual":"ADD COLUMN "+V[2:]+", ADD UNIQUE KEY uk(g)"}
    return "ALTER TABLE t "+change.get(s.mode,"ADD UNIQUE KEY uk("+s.parts+")"+
        (" INVISIBLE" if s.mode=="invisible" else ""))+", ALGORITHM=INPLACE, LOCK=NONE"


def row(i,k,js=None,note=None,a=None):
    return (i,a if a is not None else i*10,k,7,js if js is not None else [k,i+1000],note or "n"+str(i))


def literal(r):
    i,a,k,t,j,n = r
    return f"({i},{a},{k},{t},'{json.dumps(j)}','{n}')"


def ins(*rr):
    return f"INSERT INTO t({COLS}) VALUES "+",".join(map(literal,rr))


ONE,TWO,GOOD,MARK = row(1,100),row(2,200),row(3,300),row(9,900)
BASE = [ONE,TWO]
BEGIN,END = "START TRANSACTION","COMMIT"


def patterns(key):
    # Raw values intentionally differ for virtual/functional forms. MVI intersects
    # the first owner's set in exactly one element, not an identical document.
    def collision(i=3):
        k = -100 if key in ("V","VC","S","VA","F") else (i*100 if key.startswith("M") or key=="VJ" else 100)
        j = [i+1000,100] if key.startswith("M") else [100,i+1000]
        return row(i,k,j)
    d=collision()
    q=ins(d)
    fix="UPDATE t SET k=300,j='[300,1003]' WHERE id=3"
    remove="DELETE FROM t WHERE id=3"
    def emit(code,name,ops,final,outcome="transient"):
        return code,name,ops,sorted(final+[MARK]),outcome
    yield emit("00","无冲突写",[ins(GOOD)],BASE+[GOOD],"clean")
    yield emit("01","持续重复到发布",[q],BASE+[d],"persistent")
    yield emit("02","同事务插冲突后删除",[BEGIN,q,remove,END],BASE)
    yield emit("03","同事务插冲突后改键",[BEGIN,q,fix,END],BASE+[GOOD])
    yield emit("04","整笔回滚",[BEGIN,q,"ROLLBACK"],BASE)
    yield emit("05","保存点撤销并重用主键",[BEGIN,ins(row(4,400)),"SAVEPOINT p",q,
        "ROLLBACK TO SAVEPOINT p",ins(GOOD),END],BASE+[GOOD,row(4,400)])
    yield emit("06","两次提交后改键",[q,fix],BASE+[GOOD])
    yield emit("07","先提交重复再删旧主",[q,"DELETE FROM t WHERE id=1"],[TWO,d])
    yield emit("08","跨事务删除新行",[q,remove],BASE)
    yield emit("09","两条新行互撞再删后者",[ins(row(3,300),row(4,300)),"DELETE FROM t WHERE id=4"],BASE+[GOOD])
    yield emit("10","多行中间重复再更正",[ins(row(4,400),d,row(5,500)),fix],BASE+[GOOD,row(4,400),row(5,500)])
    yield emit("11","INSERT IGNORE 旧键跳过加新键暂冲突",
        [ins(row(7,700,a=10),d).replace("INSERT ","INSERT IGNORE "),fix],BASE+[GOOD])
    yield emit("12","已有行 UPDATE 产生冲突再还原",
        [f"UPDATE t SET k={d[2]},j='{json.dumps(d[4])}' WHERE id=2",
         "UPDATE t SET k=200,j='[200,1002]' WHERE id=2"],BASE)
    yield emit("13","旧键触发 ODKU 间接产生新键重复",
        [ins(row(3,d[2],d[4],a=20))+" ON DUPLICATE KEY UPDATE k=VALUES(k),j=VALUES(j)",
         "UPDATE t SET k=200,j='[200,1002]' WHERE id=2"],BASE)
    yield emit("14","REPLACE 替换旧键所有者后改键",
        [ins(row(3,d[2],d[4],a=20)).replace("INSERT","REPLACE"),fix],[ONE,row(3,300,a=20)])
    yield emit("15","旧唯一键单独拒绝",[(1062,ins(row(3,300,a=10)))],BASE,"old")
    yield emit("16","撞旧键与新键后继续事务",[BEGIN,ins(row(4,400)),(1062,ins(row(3,d[2],d[4],a=10))),
        ins(GOOD),END],BASE+[GOOD,row(4,400)],"old")
    yield emit("17","冲突行改主键再消除",[q,"UPDATE t SET id=8 WHERE id=3","DELETE FROM t WHERE id=8"],BASE)
    yield emit("18","冲突三次出现只消除两次",[q,remove,q,remove,q],BASE+[d],"persistent")
    yield emit("19","双写者先插后提交顺序反转",
        ["W1|START TRANSACTION","W1|"+ins(GOOD),"W2|START TRANSACTION","W2|"+ins(row(4,300)),
         "W2|COMMIT","W1|ROLLBACK"],BASE+[row(4,300)])
    yield emit("20","同一键两次换主再归原主",
        [q,"DELETE FROM t WHERE id=1",ins(collision(4)),remove,ins(ONE),"DELETE FROM t WHERE id=4"],BASE)
    yield emit("21","无冲突先释放再复用",["DELETE FROM t WHERE id=1",q],[TWO,d],"clean")
    yield emit("22","同一键双写者先提交后回滚",
        ["W1|START TRANSACTION","W1|"+ins(GOOD),"W2|START TRANSACTION","W2|"+ins(row(4,300)),
         "W1|COMMIT","W2|ROLLBACK"],BASE+[GOOD])
    yield emit("23","先修正再回滚修正",[q,BEGIN,fix,"ROLLBACK"],BASE+[d],"persistent")
    yield emit("24","INSERT SELECT 读取旧值后更新",
        [f"INSERT INTO t({COLS}) SELECT 3,30,{d[2]},tenant,'{json.dumps(d[4])}','n3' FROM t WHERE id=1",fix],BASE+[GOOD])
    yield emit("25","多行首行冲突整句撤销",
        [BEGIN,(1062,ins(row(7,700,a=10),d,row(4,400))),END],BASE,"old")
    yield emit("26","多行末行旧键冲突回滚前面已产生的新键重复",
        [BEGIN,(1062,ins(row(4,400),d,row(7,700,a=10))),END],BASE)
    yield emit("27","REPLACE 仅撞尚未生效的新键",
        [q.replace("INSERT","REPLACE"),fix],BASE+[GOOD])
    yield emit("28","ODKU 仅撞在建键走插入分支",
        [q+" ON DUPLICATE KEY UPDATE note='wrongbranch'",fix],BASE+[GOOD])


def ops(seq):
    for e in seq+[ins(MARK)]:
        code,stmt=e if isinstance(e,tuple) else (0,e)
        conn,sql=stmt.split("|",1) if "|" in stmt else ("W1",stmt)
        yield conn,sql,code


def index_check(key):
    s=SHAPES[key]
    idx="PRIMARY" if s.mode in ("pk","nopk") else "uk"
    test="100 MEMBER OF(j)" if key.startswith("M") else (
        "ABS(k)=100" if key=="F" else ("g=100" if "g" in s.parts else "k=100"))
    query=f"SELECT {COLS} FROM t {{}} WHERE tenant=7 AND {test} ORDER BY id"
    sql = ["SHOW CREATE TABLE t","SHOW INDEX FROM t",f"SELECT {COLS} FROM t ORDER BY id"]
    if key=="N":sql.append("SET SESSION optimizer_switch='use_invisible_indexes=on'")
    for h in [f"IGNORE INDEX({idx})",f"FORCE INDEX({idx})"]:
        q=query.format(h)
        sql.extend(["EXPLAIN "+q,q])
    if key=="N":sql.append("SET SESSION optimizer_switch=DEFAULT")
    return "; ".join(sql)


def probe():
    return ins(row(8,100,[100,8000]))


def matrix():
    for key,s in SHAPES.items():
        for code,name,seq,final,outcome in patterns(key):
            for w,iso in product(WINDOWS,ISOS):
                yield key,code,w,iso,name,list(ops(seq)),final,outcome


def cid(key,code,w,iso):
    return f"G-{key}-{code}-{w}-{iso}"


RULES = {
    "persistent":"若重复一直提交可见，禁止带重复发布、静默丢行或无限等待。按约定核失败、拦截或限时纠正。",
    "transient":"中间重复已消除。若承诺按最终态判断且无其他错误，DDL 须成功。记录是否真正进入判重分支。",
    "clean":"终态合法且无暂态重复，DDL 应成功。",
    "old":"旧键应拒绝冲突语句，事务其余有效写保留，DDL 应成功。"
}


def cases():
    for key,code,w,iso,name,actions,final,outcome in matrix():
        s=SHAPES[key]
        lane="B" if key.startswith(("M","V")) or key in ("F","S") else "A"
        pri="P0" if w=="REPLAY" and iso=="RR" and code in {"00","01","03","04","06","07","15","26"} else "P1"
        steps=[f"W1/W2 在开始前 SET SESSION TRANSACTION ISOLATION LEVEL {ISOS[iso]}"]
        steps.extend(c+" "+sql+(" [期望 1062]" if err else "") for c,sql,err in actions)
        steps.append("O 核 W1/W2 都已结束事务及标记行后放行 D")
        yield dict(id=cid(key,code,w,iso),lane=lane,priority=pri,family="G-"+key,
            title=" × ".join([s.name,name,w,iso]),setup=schema(s)+"; "+ins(*BASE),
            ddl=alter(s),window=w,steps="；".join(steps),
            expect=RULES[outcome]+" 预期写入分支逐行终态 ("+COLS+")="+json.dumps(final,separators=(',',':'))+
            "。提前拦截/阻塞单列，不能沿用此行集。仅发布成功后事务内试 "+probe()+" 应 1062 再 ROLLBACK。",
            check_sql=index_check(key), source="REQ-01/02/03/04 · "+outcome+" · "+("MySQL #104626 功能请求" if outcome=="transient" else "机制推导"))

