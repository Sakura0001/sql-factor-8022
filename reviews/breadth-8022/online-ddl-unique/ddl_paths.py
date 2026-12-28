"""Screen online-DDL candidates only on the repository's disposable MySQL build."""
from pathlib import Path
import argparse
import csv
import json
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'breadth-8022/tools'))
from simple_results import BINARY
from lab.mysql8022.instance import isolated_instance, resolve_basedir, sha256_file

BASE = """CREATE TABLE t (
id INT NOT NULL, a INT NOT NULL, b INT NOT NULL, v INT NULL,
s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
PRIMARY KEY(id), UNIQUE KEY ua(a), KEY ib(b)
) ENGINE=InnoDB ROW_FORMAT=DYNAMIC"""
SEED = "INSERT INTO t(id,a,b,v,s) VALUES(1,10,100,11,'alpha'),(2,20,200,22,'bravo')"
RANGE = ' PARTITION BY RANGE(p) (PARTITION p0 VALUES LESS THAN (10), PARTITION p1 VALUES LESS THAN (20), PARTITION pm VALUES LESS THAN MAXVALUE)'
# A separate routing column permits repeated (b,p) with distinct primary keys.
PSEED = "INSERT INTO t(p,id,a,b,v,s) VALUES(1,1,10,100,11,'alpha'),(2,2,20,200,22,'bravo')"
PART = BASE.replace('PRIMARY KEY(id)','p INT NOT NULL, PRIMARY KEY(id,p)').replace('ua(a)','ua(a,p)')
OLD_COMPOSITE = BASE.replace('ua(a)','ua(a,id)')
SETUPS = {
    'base': [BASE, SEED],
    'nopk': [BASE.replace('PRIMARY KEY(id), ',''), SEED],
    'str': [BASE.replace('KEY ib(b)','KEY ib(b), UNIQUE KEY us(s)'), SEED],
    'nullable': [BASE.replace('KEY ib(b)','KEY ib(b), UNIQUE KEY uv(v)'), SEED],
    'gen': [BASE, SEED,'ALTER TABLE t ADD g INT AS (b+1) VIRTUAL'],
    'check': [BASE, SEED,'ALTER TABLE t ADD CONSTRAINT ck CHECK(b>0) NOT ENFORCED'],
    'fk': ['CREATE TABLE par(a INT PRIMARY KEY) ENGINE=InnoDB','INSERT INTO par VALUES (10),(20),(30),(40),(90)',BASE,SEED],
    'spatial': [BASE, SEED,"ALTER TABLE t ADD pt POINT SRID 0", "UPDATE t SET pt=POINT(id,a)", "ALTER TABLE t MODIFY pt POINT NOT NULL SRID 0"],
    'range': [PART+RANGE,PSEED],
    'hash': [PART+' PARTITION BY HASH(p) PARTITIONS 4',PSEED],
    'plain': [OLD_COMPOSITE,SEED],
    'routing': [PART,PSEED],
    'exchange': [PART+RANGE,PSEED,PART.replace('TABLE t (','TABLE swap_t ('),
                 "INSERT INTO swap_t(p,id,a,b,v,s) VALUES(3,3,30,300,33,'charlie')"]
}
SETUPS['dropfk']=SETUPS['fk']+['ALTER TABLE t ADD CONSTRAINT fk FOREIGN KEY(a) REFERENCES par(a)']
SETUPS['range_add']=[PART+RANGE.replace(', PARTITION pm VALUES LESS THAN MAXVALUE',''),PSEED]
SETUPS['list']=[PART+' PARTITION BY LIST(p) (PARTITION p0 VALUES IN (1,3,5),PARTITION p1 VALUES IN (2,4,6))',PSEED]
SETUPS['key']=[PART+' PARTITION BY KEY(p) PARTITIONS 4',PSEED]
SETUPS['sub']=[PART+RANGE.replace('RANGE(p)','RANGE(p) SUBPARTITION BY HASH(p) SUBPARTITIONS 2'),PSEED]
SETUPS['auto']=[BASE.replace('id INT NOT NULL','id INT NOT NULL AUTO_INCREMENT'), SEED]
SETUPS['invisible']=[BASE,SEED,'ALTER TABLE t ALTER INDEX ua INVISIBLE']
SETUPS['pad']=[BASE.replace('VARCHAR(32)','VARCHAR(60)'),SEED]

# K targets a new uniqueness rule. R tracks existing key owners. M tests the
# metadata handoff. P tracks partition routing. C is a blocking/algorithm control.
PATHS = []
def add(tag, name, clause, setup='base', style='alter'):
    forced='ALGORITHM=INPLACE, LOCK=NONE'
    if style=='alter':
        sql='ALTER TABLE t '+clause
        online=sql+', '+forced
    elif style=='independent':
        sql=clause
        online=sql+' ALGORITHM=INPLACE LOCK=NONE'
    elif style=='part':
        sql='ALTER TABLE t '+clause
        online='ALTER TABLE t '+forced+', '+clause
    elif style=='scheme':
        sql='ALTER TABLE t '+clause
        online='ALTER TABLE t '+forced+' '+clause
    elif style=='control':
        sql=clause
        online=None
    else:
        raise ValueError(style)
    key=tag+str(1+sum(x['tag']==tag for x in PATHS)).zfill(2)
    lockonly=online.replace('ALGORITHM=INPLACE, LOCK=NONE','LOCK=NONE').replace('ALGORITHM=INPLACE LOCK=NONE','LOCK=NONE') if online else None
    PATHS.append(dict(id=key,tag=tag,name=name,setup=setup,sql=sql,online=online,lockonly=lockonly))

add('K','新增单列唯一键','ADD UNIQUE KEY ub(b)')
add('K','独立建唯一索引','CREATE UNIQUE INDEX ub ON t(b)',style='independent')
add('K','复合唯一键','ADD UNIQUE KEY ubv(b,v)')
add('K','降序复合唯一键','ADD UNIQUE KEY ubv(b DESC,v ASC)')
add('K','单列可空唯一键','ADD UNIQUE KEY uv(v)')
add('K','前缀唯一键','ADD UNIQUE KEY us(s(3))')
add('K','不可见唯一索引','ADD UNIQUE KEY ub(b) INVISIBLE')
add('K','函数唯一索引','ADD UNIQUE KEY uf ((ABS(v)))')
add('K','已有虚拟列建唯一键','ADD UNIQUE KEY ug(g)','gen')
add('K','同句加虚拟列和唯一键','ADD g INT AS (b+1) VIRTUAL, ADD UNIQUE KEY ug(g)')
add('K','同句加存储列和唯一键','ADD g INT AS (b+1) STORED, ADD UNIQUE KEY ug(g)')
add('K','同时建立两个唯一键','ADD UNIQUE KEY ub(b), ADD UNIQUE KEY uv(v)')
add('K','普通索引替换为唯一索引','DROP INDEX ib, ADD UNIQUE KEY ib(b)')
add('K','同名重建旧唯一索引','DROP INDEX ua, ADD UNIQUE KEY ua(a)')
add('K','同名唯一键改列','DROP INDEX ua, ADD UNIQUE KEY ua(b)')
add('K','从复合唯一键收紧到单列','DROP INDEX ua, ADD UNIQUE KEY ua(a)','plain')
add('K','无显式主键表增加主键','ADD PRIMARY KEY(b)','nopk')
add('K','按另一列替换主键','DROP PRIMARY KEY, ADD PRIMARY KEY(b)')
add('K','替换为复合主键','DROP PRIMARY KEY, ADD PRIMARY KEY(b,id)')
add('K','替换主键并保留旧键唯一性','DROP PRIMARY KEY, ADD PRIMARY KEY(b), ADD UNIQUE KEY uid(id)')
add('K','增加普通列和唯一键','ADD z INT DEFAULT 0, ADD UNIQUE KEY ub(b)')
add('K','改唯一列排序规则','MODIFY s VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL','str')
add('K','整表字符集转换','CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci','str')
add('K','唯一整数键改为低精度浮点','MODIFY a FLOAT NOT NULL')
add('K','唯一字符列收窄','MODIFY s VARCHAR(8) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL','str')
add('R','强制重建','FORCE')
add('R','相同引擎重建','ENGINE=InnoDB')
add('R','切换行格式','ROW_FORMAT=COMPACT')
add('R','首部加列','ADD z INT NOT NULL DEFAULT 7 FIRST')
add('R','中部加列','ADD z INT NOT NULL DEFAULT 7 AFTER a')
add('R','末尾加列','ADD z INT NOT NULL DEFAULT 7')
add('R','删除非键列','DROP COLUMN v')
add('R','移动唯一键列','MODIFY a INT NOT NULL AFTER b')
add('R','移动普通列','MODIFY v INT NULL FIRST')
add('R','可空唯一键加非空约束','MODIFY v INT NOT NULL','nullable')
add('R','非空唯一键改可空','MODIFY a INT NULL')
add('R','修改主键宽度','MODIFY id BIGINT NOT NULL')
add('R','改唯一列名和位置','CHANGE a a_new INT NOT NULL AFTER b')
add('R','新建普通二级索引','ADD KEY iv(v)')
add('R','新建复合覆盖索引','ADD KEY ivs(v,s)')
add('R','新增普通函数索引','CREATE INDEX ie ON t ((ABS(v)))',style='independent')
add('R','新增虚拟列及普通索引','ADD g INT AS (b+1) VIRTUAL, ADD KEY ig(g)')
add('R','新建存储生成列','ADD g INT AS (b+1) STORED')
add('R','增加自增列和索引','ADD seq BIGINT NOT NULL AUTO_INCREMENT, ADD UNIQUE KEY useq(seq)')
add('R','唯一列 VARCHAR 扩容同一长度字节范围','MODIFY s VARCHAR(48) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL','str')
add('R','VARCHAR 扩容跨长度字节范围','MODIFY s VARCHAR(80) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL','pad')
add('R','删除主键保留二级唯一键','DROP PRIMARY KEY')
add('R','增加外键并校验存量','ADD CONSTRAINT fk FOREIGN KEY (a) REFERENCES par(a)','fk')
add('R','新增 CHECK','ADD CONSTRAINT ck CHECK(b>0)')
add('R','启用已有 CHECK','ALTER CHECK ck ENFORCED','check')
add('R','首个全文索引','ADD FULLTEXT KEY ft(s)')
add('R','空间索引','ADD SPATIAL KEY ip(pt)','spatial')
add('R','强制重建并加普通索引','FORCE, ADD KEY iv(v)')
add('R','同句删、加、移动列','DROP COLUMN v, ADD z INT DEFAULT 9 AFTER a, MODIFY b INT NOT NULL FIRST')
add('M','索引改名','RENAME INDEX ua TO ua_new')
add('M','已有唯一键改不可见','ALTER INDEX ua INVISIBLE')
add('M','不可见唯一键改可见','ALTER INDEX ua VISIBLE','invisible')
add('M','删唯一键','DROP INDEX ua')
add('M','独立语法删唯一键','DROP INDEX ua ON t',style='independent')
add('M','删除普通索引','DROP INDEX ib')
add('M','唯一列改名','RENAME COLUMN a TO a_new')
add('M','设置默认值','ALTER COLUMN b SET DEFAULT 100')
add('M','调整自增起点','AUTO_INCREMENT=999','auto')
add('M','删除外键保留唯一键','DROP FOREIGN KEY fk','dropfk')
add('M','修改表注释',"COMMENT='ddl-test'")
add('M','修改表默认排序规则','DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_bin')
add('M','表改名','RENAME TABLE t TO t_new',style='control')
add('M','建唯一索引并改表名','ADD UNIQUE KEY ub(b), RENAME TO t_new')
add('P','RANGE 新增分区','ADD PARTITION (PARTITION p2 VALUES LESS THAN (30))','range_add','part')
add('P','RANGE 拆分含行分区','REORGANIZE PARTITION p0 INTO (PARTITION pa VALUES LESS THAN (2),PARTITION pb VALUES LESS THAN (10))','range','part')
add('P','RANGE 合并分区','REORGANIZE PARTITION p0,p1 INTO (PARTITION pa VALUES LESS THAN (20))','range','part')
add('P','LIST 拆分分区','REORGANIZE PARTITION p0 INTO (PARTITION pa VALUES IN (1,3),PARTITION pb VALUES IN (5))','list','part')
add('P','HASH 增加分区','ADD PARTITION PARTITIONS 2','hash','part')
add('P','HASH 缩减分区','COALESCE PARTITION 1','hash','part')
add('P','KEY 缩减分区','COALESCE PARTITION 1','key','part')
add('P','复合分区重组','REORGANIZE PARTITION p0 INTO (PARTITION pa VALUES LESS THAN (2),PARTITION pb VALUES LESS THAN (10))','sub','part')
add('P','重建单个分区','REBUILD PARTITION p0','range','part')
add('P','普通表转分区表','PARTITION BY HASH(p) PARTITIONS 4','routing','scheme')
add('P','移除分区','REMOVE PARTITIONING','range','scheme')
add('P','交换并校验','EXCHANGE PARTITION p0 WITH TABLE swap_t WITH VALIDATION','exchange','part')
add('P','交换不校验','EXCHANGE PARTITION p0 WITH TABLE swap_t WITHOUT VALIDATION','exchange','part')
add('P','分区表新增合法复合唯一键','ADD UNIQUE KEY ub(b,p)','range')
add('P','分区表新增缺分区列的唯一键','ADD UNIQUE KEY ub(b)','range')
add('C','显式即时加列','ALTER TABLE t ADD z INT, ALGORITHM=INSTANT',style='control')
add('C','显式复制加唯一键','ALTER TABLE t ADD UNIQUE KEY ub(b), ALGORITHM=COPY, LOCK=SHARED',style='control')
add('C','显式复制拒绝并发写','ALTER TABLE t ADD UNIQUE KEY ub(b), ALGORITHM=COPY, LOCK=NONE',style='control')
add('C','排他锁对照','ALTER TABLE t ADD UNIQUE KEY ub(b), ALGORITHM=INPLACE, LOCK=EXCLUSIVE',style='control')
add('C','按查询建带唯一键的目标表','CREATE TABLE dst (UNIQUE KEY ub(b)) AS SELECT id,a,b FROM t',style='control')
add('C','按查询建表时目标键本身重复','CREATE TABLE dst (UNIQUE KEY ub(b)) AS SELECT id,a,1 AS b FROM t',style='control')

def probe(cur, item, mode, schema):
    import pymysql
    cur.execute('CREATE DATABASE '+schema+' CHARACTER SET utf8mb4')
    try:
        cur.execute('USE '+schema)
        for stmt in SETUPS[item['setup']]:
            cur.execute(stmt)
        def table_id():
            cur.execute("SELECT TABLE_ID FROM information_schema.INNODB_TABLES "
                        "WHERE NAME IN (CONCAT(DATABASE(),'/t'),CONCAT(DATABASE(),'/t_new'))")
            ids=cur.fetchall()
            return ids[0][0] if len(ids)==1 else None
        before=table_id()
        code=0
        message=''
        try:
            cur.execute(item[mode])
        except pymysql.MySQLError as e:
            code,message=e.args[:2]
            if code in (2006,2013):
                raise
            if code==1064:
                print(item['id'],mode,code,message[:100],flush=True)
        cur.execute('SHOW WARNINGS')
        diag=[list(row) for row in cur.fetchall()]
        after=table_id()
        return dict(errno=code,message=message,diagnostics=diag,
                    id_change=None if code or before is None or after is None else before!=after)
    finally:
        cur.execute('DROP DATABASE '+schema)


def run():
    assert sha256_file(resolve_basedir()/'bin/mysqld')==BINARY
    with isolated_instance(extra_args=['--secure-file-priv=NULL']) as inst:
        with inst.connect(read_timeout=10,write_timeout=10) as db, db.cursor() as cur:
            cur.execute('SELECT VERSION(),@@skip_networking,@@sql_mode,@@server_uuid')
            version,private,sql_mode,uuid=cur.fetchone()
            assert version=='8.0.22' and private==1 and inst.fingerprint['mysqld_sha256']==BINARY
            cur.execute('SET SESSION lock_wait_timeout=3, innodb_lock_wait_timeout=2')
            deadline=time.monotonic()+180
            rows=[]
            for item in PATHS:
                if time.monotonic()>deadline:
                    raise TimeoutError('180 seconds')
                rec=dict(item,init=SETUPS[item['setup']])
                for mode in ('sql','online','lockonly'):
                    if item[mode]:
                        rec[mode+'_result']=probe(cur,item,mode,'ddl_path_'+item['id'].lower())
                rows.append(rec)
        proc=inst.proc
    assert proc.returncode==0 and not inst.root.exists()
    return dict(version=version,build=BINARY,sql_mode=sql_mode,uuid=uuid,cleaned=True,rows=rows)


def export(runs):
    assert len({r['uuid'] for r in runs})==2
    assert all(r['cleaned'] and r['build']==BINARY and r['version']=='8.0.22' for r in runs)
    assert runs[0]['rows']==runs[1]['rows']
    assert len(runs[0]['rows'])==len(PATHS)==len({i['id'] for i in PATHS})
    lines=[['编号','操作','初态','默认或指定路径','INPLACE+LOCK=NONE','默认表ID变化','筛选表ID变化','基线SQL','并发筛选SQL','初态SQL（每条路径独立建表）','基线错误','筛选错误','仅LOCK=NONE','仅LOCK表ID变化','仅LOCK筛选SQL','仅LOCK错误']]
    def label(d):
        return '未另测' if not d else d['errno'] or '成功'
    def changed(d):
        return {None:'—',True:'变化',False:'不变'}[d.get('id_change')]
    for spec,r in zip(PATHS,runs[0]['rows']):
        assert all(r[k]==v for k,v in spec.items()) and r['init']==SETUPS[r['setup']]
        x,y=r['sql_result'],r.get('online_result',{})
        z=r.get('lockonly_result',{})
        lines.append([r['id'],r['name'],r['setup'],label(x),label(y),changed(x),changed(y),
                      r['sql'],r['online'] or '','; '.join(r['init']).replace('\n',' '),x['message'],y.get('message',''),label(z),changed(z),r['lockonly'] or '',z.get('message','')])
    return lines


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,help='Run twice into a new directory. Default is offline verification.')
    args=parser.parse_args()
    folder=args.run or HERE/'screen'
    if args.run:
        folder.mkdir(exist_ok=False)
        for suffix in 'ab':
            (folder/(suffix+'.json')).write_text(json.dumps(run(),ensure_ascii=False,indent=1)+'\n')
    lines=export([json.loads((folder/(i+'.json')).read_text()) for i in 'ab'])
    if args.run:
        with (folder/'paths.tsv').open('w',newline='') as f:
            csv.writer(f,delimiter='\t',lineterminator='\n').writerows(lines)
    with (folder/'paths.tsv').open(newline='') as f:
        assert list(csv.reader(f,delimiter='\t'))==[list(map(str,row)) for row in lines]
    print(len(lines)-1, 'variants verified in two runs')
