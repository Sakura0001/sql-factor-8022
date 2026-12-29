"""Compare source notes with pre-existing SQL. A text hit is not a claim of reproduction."""
import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PACK = ROOT.parent/'db-test-transfer/ddl-unique/pack'


def read(path):
    with (HERE/path).open(encoding='utf8') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def table(path, rows):
    with (HERE/path).open('w', encoding='utf8', newline='') as out:
        w = csv.DictWriter(out, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def sql_groups(root, pack):
    def decode(file):
        return json.loads(file.read_text(encoding='utf8'))
    def steps(d):
        return [x['sql'] for x in d.get('steps',[]) if isinstance(x,dict) and x.get('sql')]

    for line in (root/'docs/sql-8022/simple-cases/index.jsonl').read_text().splitlines():
        x = json.loads(line)
        yield 'simple/'+x['case_id'], steps(x)
    for k,x in decode(root/'reviews/breadth-8022/combination-8022/observed-a.json')['cases'].items():
        yield 'values/'+k, steps(x)
    for row in read(root/'reviews/breadth-8022/online-ddl-unique/screen/paths.tsv'):
        yield 'screen/'+row['编号'], row['初态SQL（每条路径独立建表）'].split(';') + [
            row['基线SQL'],row['并发筛选SQL'],row['仅LOCK筛选SQL']]
    deep = root/'evidence/mysql-8.0.22'
    seen = set()
    for file in sorted(deep.rglob('cases.jsonl')):
        with file.open() as f:
            for line in f:
                x = json.loads(line)
                sig = x['case_id'], tuple(steps(x))
                if sig in seen:
                    continue
                seen.add(sig)
                yield 'deep/'+x['case_id']+'@'+file.parent.name, sig[1]
    r6 = root/'sprint8022/work/evidence'
    for f in sorted(r6.rglob('*.json')):
        sql = steps(decode(f))
        if sql:
            yield 'probe/'+f.relative_to(r6).as_posix(), sql
    if not pack:
        return
    paths = {}
    for row in read(pack/'paths.tsv'):
        key = row['任务']
        paths[key] = row['独立初态'].split(';')+[row['DDL']]
        yield 'pack/'+key, paths[key]
    for row in read(pack/'inject.tsv'):
        yield 'pack/'+row['任务'],paths[row['优先路径']]+[row['DDL前补充'],row['B注入'],row['终态检查']]
    for row in read(pack/'cross.tsv'):
        yield 'pack/'+row['任务'],paths[row['路径']]+[cmd for _,cmd in (json.loads(row['顺序步骤']) if row['顺序步骤'].startswith('[') else [])]
    for file in sorted(pack.glob('[ABCD].md')):
        for block in re.split(r'(?m)^## ',file.read_text())[1:]:
            key = block.split()[0]
            sql = [s for chunk in re.findall(r'(?s)\x60{3}sql\n(.*?)\x60{3}',block) for s in chunk.split(';')]
            sql += re.findall(r'(?<!\x60)\x60\x60([^\x60]+)\x60\x60(?!\x60)',block)
            yield 'pack/'+key,sql


def normalized(text):
    return re.sub(r'\s+', ' ', text.replace(chr(96),'')).strip().upper()


# Synonyms only connect a note to a feature. They do not prove an execution path.
ALIASES = {
    'HASH JOIN':'哈希连接|散列连接|哈希反连接|散列外连接', 'SKIP_SCAN':'SKIP SCAN|跳跃扫描',
    'INDEX_MERGE':'索引合并', 'AGGREGATE':'聚合|按组处理', 'BKA':'批量键访问',
    'REGEXP':'正则', 'EXPRESSION_INDEX':'函数索引|表达式索引', 'FLOAT':'浮点',
    'UNSIGNED':'无符号','INTERVAL':'日期区间','WINDOW':'窗口表达式|窗口共享',
    'CHARSET':'字符集', 'BINLOG':'二进制日志', 'TABLESPACE':'表空间', 'TEMPORARY':'内部临时表|临时表',
    'XA':'分布式事务', 'MDL':'元数据锁', 'INSERT':'插入语句|并发插入|期间插入',
    'ALTER TABLE':'改表|表重建|重建期间', 'PROCEDURE':'存储过程|存储程序|存储例程',
    'FORCE INDEX':'FORCE INDEX|二级索引扫描提示','INDEX_CONDITION_PUSHDOWN':'索引条件下推',
    'OPTIMIZER_TRACE':'优化器跟踪','TIME_ZONE':'时区','READ ONLY':'只读',
    'RANGE_OPTIMIZER_MAX_MEM_SIZE':'范围优化器受会话内存上限','FUNCTION':'存储函数',
    'IN':'行构造器 IN|多组 IN','DATE':'日期列','DESC':'倒序|降序|反向索引扫描',
    'UNIQUE':'唯一索引|唯一键|唯一约束|唯一前缀|唯一二级',
    'MVI':'多值索引|多值唯一|多值虚拟|多值键|多值列|多值 JSON|多值二级|多值函数|多值 INDEX',
    'GENERATED':'生成列|生成字段|虚拟列|即时生成列', 'FULLTEXT':'全文|FTS', 'SPATIAL':'空间索引',
    'PARTITION':'分区表|分区键|分区表达式|分区裁剪|分区交换|子分区', 'INSTANT':'即时加列|瞬时|即时列|即时 DDL',
    'INPLACE':'原地重建|原地改表|原地 DDL|在线重建',
    'FOREIGN KEY':'外键', 'PRIMARY KEY':'主键',
    'AUTO_INCREMENT':'自增', 'TRIGGER':'触发器',
    'SAVEPOINT':'保存点', 'ROLLBACK':'回滚', 'VIEW':'视图', 'PREPARE':'预编译|预处理|准备语句',
    'WITH':'CTE|公用表表达式|公共表表达式', 'WITH RECURSIVE':'递归 CTE|递归查询|递归公共',
    'OVER':'窗口函数|窗口聚合|窗口帧|分组窗口', 'GROUP BY':'分组查询|分组列', 'JOIN':'连接查询|多表连接|联接',
    'LEFT JOIN':'左连接|左外连接', 'LATERAL':'横向派生', 'UNION':'联合查询', 'ORDER BY':'排序子句|排序列',
    'COLLATE':'排序规则', 'NULL':'空值|可空', 'SUBQUERY':'子查询|子选择',
    'DERIVED':'派生表',  'DISTINCT':'去重查询', 'HISTOGRAM':'直方图',
    'ODKU':'冲突更新|重复键更新', 'FOR UPDATE':'排他锁读', 'FOR SHARE':'共享锁读',
    'COMMIT':'提交事务', 'UPDATE':'更新语句',  'DELETE':'删除语句',
    'EXCHANGE PARTITION':'分区交换|交换分区', 'CREATE TABLE':'建表', 'DROP INDEX':'删除索引|删索引',
    'ADD COLUMN':'加列|新增列', 'DROP COLUMN':'删列|删除列', 'INVISIBLE':'不可见', 'JSON_TABLE':'表函数 JSON_TABLE',
}
SPECIAL = {
    'EXPRESSION_INDEX':r'(?:KEY|INDEX)\s+\w+.*?\(\s*\(\s*\w+\(',
    'AGGREGATE':r'\b(?:AVG|SUM|COUNT|MAX|MIN|GROUP_CONCAT)\s*\(',
    'MDL':r'METADATA_LOCKS|LOCK_WAIT_TIMEOUT', 'SKIP_SCAN':r'SKIP_SCAN',
    'HASH JOIN':r'HASH_JOIN|BLOCK_NESTED_LOOP|HASH JOIN', 'BINLOG':r'\bBINLOG|BINARY LOGS|SQL_LOG_BIN',
    'MVI':r'AS (?:UNSIGNED|SIGNED|CHAR(?:\(\d+\))?|DECIMAL(?:\([^)]+\))?|DATE|TIME|DATETIME)(?: CHARACTER SET \w+)? ARRAY\b',
    'SUBQUERY':r'\(\s*SELECT\b', 'DERIVED':r'(?:JOIN|FROM)\s*\(\s*SELECT\b',
    'GENERATED':r'\bGENERATED\b|\bAS\s*\(.+?\)\s*(?:VIRTUAL|STORED)\b',
    'ODKU':r'ON DUPLICATE KEY UPDATE', 'OVER':r'\bOVER\s*(?:\(|\w+)', 'PARTITION':r'\b(?:SUB)?PARTITION(?:S)?\b',
    'ROLLBACK':r'\bROLLBACK\b', 'COMMIT':r'\bCOMMIT\b', 'WITH':r'\bWITH (?:RECURSIVE )?\w+.*? AS\s*\(',
    'JOIN':r'\bJOIN\b', 'LEFT JOIN':r'\bLEFT (?:OUTER )?JOIN\b',
}
# Only SQL syntax, not engine internals or server versions, participates in token lookup.
BASE = """
JOIN UNIQUE WITH PREPARE BETWEEN CASE WHERE VALUES INT FLOAT DOUBLE MEMORY MYISAM HASH REPEAT OR UTF32 UTF8MB3 UTF8MB4 BKA MRR FILESORT BINLOG MDL SET MODIFY IN STRAIGHT_JOIN MVI JSON CAST CHECK SRID BIT DECIMAL TIMESTAMP DATETIME DATE TIME YEAR INTEGER TINYINT UNSIGNED
VARCHAR BLOB TEXT ENUM BINARY VARBINARY CHAR BIGINT MEDIUMINT MULTIPOINT GEOMETRY POINT
SPATIAL VIRTUAL STORED FULLTEXT INSTANT COPY INPLACE REDUNDANT DYNAMIC COMPRESSED
SELECT INSERT UPDATE DELETE REPLACE HANDLER CALL TRUNCATE ANALYZE RENAME EXPLAIN DESCRIBE
OPTIMIZE FLUSH VIEW TRIGGER PROCEDURE PREPARE EXECUTE LIMIT OFFSET UNION INTERSECT EXCEPT
DISTINCT HAVING ROLLUP GROUPING ASC DESC LATERAL OVER WINDOW PARTITION RECURSIVE EXISTS
ANY SOME ALL LIKE REGEXP ESCAPE NULL COUNT SUM MAX MIN AVG ROW_NUMBER RANK DENSE_RANK
IGNORE DEFAULT INVISIBLE TABLESPACE TEMPORARY XA COMMIT ROLLBACK SAVEPOINT CHARSET COLLATE
NOWAIT CASCADE INTERVAL DIV SERIALIZABLE ENUM ODKU SQL_MODE MATCH HISTOGRAM SUBQUERY DERIVED
""".split()
PHRASES = ('ALTER TABLE|CREATE TABLE|CREATE INDEX|ADD INDEX|ADD UNIQUE|ADD COLUMN|DROP COLUMN|DROP INDEX|DROP TABLE|DROP VIEW|'
           'CREATE EVENT|ALTER EVENT|MODIFY COLUMN|EXCHANGE PARTITION|PRIMARY KEY|FOREIGN KEY|ORDER BY|GROUP BY|MEMBER OF|FOR UPDATE|FOR SHARE|'
           'FORMAT=JSON|FORMAT=TREE|SKIP LOCKED|NOT IN|IS NULL|IS NOT NULL|UNION ALL|ON DELETE|READ COMMITTED|'
           'REPEATABLE READ|LOAD DATA|EXPLAIN ANALYZE|WITH RECURSIVE|LEFT JOIN|RIGHT JOIN|SHOW INDEX|SHOW CREATE TABLE').split('|')


def tokens(note, functions):
    text = normalized(note)
    terms = {k for k,v in ALIASES.items() if re.search(v,text)}
    for phrase in PHRASES:
        if re.search(r'(?<![A-Z_])'+phrase+r'(?![A-Z_])',text):
            terms.add(phrase)
    for w in re.findall(r'[A-Z][A-Z_0-9]+',text):
        if w in BASE or w in SPECIAL or w in ALIASES or w in functions or '_' in w and not w.startswith(('ER_','HA_','MYSQL_')):
            terms.add(w)
    if 'IN' in terms and re.search(r'(?<![A-Z_])IN(?![A-Z_])',text) is None:
        terms.discard('IN')
    if '预处理' in text and '语句' in text:
        terms.add('PREPARE')
    if 'ON DUPLICATE KEY UPDATE' in text:
        terms.add('ODKU')
    if re.search(r'\bIN\s*\(|\bIN\b.{0,2}列表',text):
        terms.add('IN')
    if 'ARRAY' in text and 'CAST' in text:
        terms.add('MVI')
    return sorted(w for w in terms if not any(w in k.split() and w!=k for k in terms))


def regex(name):
    return re.compile(SPECIAL.get(name, r'(?<![A-Z_0-9])'+re.escape(name)+r'(?![A-Z_0-9])'))


def group_hits(sqls, patterns, first=False):
    # Match each clause independently but never across different SQL groups.
    result = []
    for key, statements in sqls.items():
        if all(any(p.search(q) for q in statements) for p in patterns):
            result.append(key)
            if first:
                break
    return result


def notes():
    indexed = {}
    for v in range(22,42):
        for tag,suffix in [('F',''),('E','-extra')]:
            filename = HERE/f'notes/{v}{suffix}.tsv'
            if tag=='E' and v in (25,39):
                continue
            for n, line in enumerate(filename.read_text(encoding='utf8').splitlines(),1):
                ix, category, trigger, oracle = line.split('|')
                if int(ix)!=n or not trigger.strip() or not oracle.strip():
                    raise ValueError(line)
                indexed[f'8.0.{v}-{tag}{n:03}'] = category,trigger,oracle
    return indexed


def document_refs(release):
    """Literal wording in the original library, possibly a gap or negative example."""
    blacklist = set('MYSQL INNODB SERVER GROUP DEBUG FROM WHERE SELECT UPDATE ALTER TABLE JOIN NULL CREATE INSERT INDEX WITH SHOW DROP COLUMN USING INTO VALUES SYSTEM WHEN'.split())
    def markers(text):
        for w in re.findall('[A-Z][A-Z_0-9]{3,}',text.upper()):
            if w not in blacklist and not w.startswith('HTTP'):
                yield w
        for word in re.findall('[一-鿿]{4,}',text):
            for i in range(len(word)-3):
                yield word[i:i+4]
    queries=defaultdict(set)
    for key,(_,trigger,_) in release.items():
        for token in markers(trigger):
            queries[token].add(key)
    docs=ROOT/'docs/sql-8022'
    files=[docs/x['path'] for x in map(json.loads,(docs/'index.jsonl').read_text().splitlines())]
    files+=sorted((ROOT/'knowledge/8022').glob('*.md'))
    files+=[ROOT/'reviews/breadth-8022/combination-8022/branch-plans.jsonl']
    positions=defaultdict(list)
    for f in files:
        seen=set()
        for n,line in enumerate(f.read_text(encoding='utf8').splitlines(),1):
            for token in markers(line):
                if token in queries and token not in seen:
                    seen.add(token)
                    positions[token].append(f'{f.relative_to(ROOT)}#L{n}')
    refs={}
    for token,where in sorted(positions.items(),key=lambda v:(len(v[1]),-len(v[0]),v[0])):
        if len(where)>40:
            continue
        for key in queries[token]:
            refs.setdefault(key,(token,where[0]))
    return refs



def build(pack):
    from cases import designs
    library = [json.loads(line) for line in (ROOT/'breadth-8022/data/catalog.jsonl').read_text().splitlines()]
    functions = {x['name'].upper().split('(')[0] for x in library if x['kind']=='function'}
    features = {x['id']:normalized(json.dumps({k:x[k] for k in ('name','aliases','syntax','options','variants','axes','factors') if k in x},ensure_ascii=False)) for x in library}
    groups = {k:tuple(normalized(x) for x in v if x and x.strip()) for k,v in sql_groups(ROOT,pack)}
    groups = {k:q for k,q in groups.items() if q}
    volumes = defaultdict(Counter)
    for k,sql in groups.items():
        typ = k.split('/')[0]
        volumes[typ]['groups'] += 1
        volumes[typ]['sql'] += len(sql)
    print(dict(volumes),flush=True)
    if pack and volumes['pack']['groups']!=700:
        raise ValueError('unexpected transfer task count')
    (HERE/'scope.json').write_text(json.dumps(dict(catalog=len(features),groups=volumes),indent=2)+'\n')
    candidates = {k:s for k,s in groups.items() if not k.startswith('pack/')}
    release = notes()
    docs = document_refs(release)
    sources = read('sources.tsv')
    assert set(x['item'] for x in sources)==set(release)
    terms = {key:tokens(trig,functions) for key,(_,trig,_) in release.items()}

    names = set().union(*terms.values())
    compiled = {w:regex(w) for w in names}
    by_term = defaultdict(set)
    cat = defaultdict(set)
    for w,pattern in compiled.items():
        cat[w] = {k for k,s in features.items() if pattern.search(s)}
    # Dispatch by single identifier. Only attempt complex patterns where their literal can occur.
    ids = {w for w in names if w not in SPECIAL and ' ' not in w and '=' not in w}
    multi = {w:p for w,p in compiled.items() if w not in ids}
    for k,statements in candidates.items():
        text = '\n'.join(statements)
        for w in set(re.findall('[A-Z_0-9]+',text)) & ids:
            by_term[w].add(k)
        for w,p in multi.items():
            if p.search(text):
                by_term[w].add(k)
    rank = {k:i for i,k in enumerate(candidates)}
    cards = read('factors.tsv')
    designs_list = list(designs())
    old = {}
    for c in cards:
        ps = [re.compile(p,re.I) for p in c['signature'].split(';;')]
        hits = group_hits(groups,ps)
        main = [k for k in hits if not k.startswith('pack/')]
        addon = [k for k in hits if k.startswith('pack/')]
        new = {d['case_id']:[normalized(s['sql']) for s in d['steps']] for d in designs_list if c['id'] in d['factors']}
        matches = group_hits(new,ps)
        old[c['id']] = dict(id=c['id'],name=c['name'],main=len(main),example=next(iter(main),''),
                            transfer=len(addon) if pack else '未查',task=next(iter(addon),''),
                            related=len(new),example_new=next(iter(matches),''),signature_hits=len(matches))
    table('audit.tsv', list(old.values()))
    rows = []
    comp = Counter()
    for item in sources:
        key = item['item']
        category,trigger,oracle = release[key]
        words = terms[key]
        families = [r['id'] for r in cards if set(item['ids'].split(',')) & set(r['sources'].split(','))]
        score = Counter()
        topics = Counter()
        for w in words:
            score.update(by_term[w])
            topics.update(cat[w])
        base = sorted(score,key=lambda k:(-score[k],rank[k]))
        # Many R6 files include unrelated probes. Label this explicitly.
        hit = next(iter(base),'')
        if hit and len(words)>1 and score[hit]==len(words):
            # Prefer one concrete SQL over a group spanning different statements.
            same = next((k for k in base if score[k]==len(words) and not k.startswith('probe/')
                         and any(all(compiled[w].search(stmt) for w in words) for stmt in candidates[k])),None)
            hit = same or hit
        found = [w for w in words if hit in by_term[w]]
        missing = sorted(set(words)-set(found))
        nearest = sorted(topics,key=lambda k:(-topics[k],k))[:3]
        if not words:
            status = '无可比 SQL 标签'
        elif not hit:
            status = '仅目录相关' if nearest else '样本未检出'
        elif len(found)<len(words):
            status = '部分特征'
        elif len(words)==1:
            status = '单项命中'
        elif hit.startswith('probe/'):
            status = '探针文件共现'
        elif any(all(compiled[w].search(s) for w in words) for s in candidates[hit]):
            status = '同语句候选'
        else:
            status = '同组候选'
        if category not in ('SQL','事务','存储'):
            action = '专项环境核对'
        elif not words or re.search('未给|未披露|不明|待补|未说明|未提供|未公开',trigger):
            action = '补触发条件'
        elif status in ('同语句候选','同组候选'):
            action = '复核语义与判据'
        else:
            action = '补组合证据'
        comp[status]+=1
        excerpt,doc = docs.get(key,('',''))
        rows.append(dict(item=key,ids=item['ids'],category=category,trigger=trigger,oracle=oracle,
                         status=status,terms=','.join(words),catalog=','.join(nearest),anchor=hit,
                         steps=','.join(f'{w}@{next((n for n,q in enumerate(candidates[hit],1) if compiled[w].search(q)),0)}' for w in found),
                         matched=','.join(found),missing_in_anchor=','.join(missing),action=action,
                         doc_term=excerpt,doc=doc,cards=','.join(families),source=item['source']))
    table('issues.tsv',rows)
    print(comp)
    print('no matching new SQL', [k for k,d in old.items() if d['related'] and not d['signature_hits']])


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pack', type=Path, help='optional frozen ddl-unique/pack directory, compared separately')
    build(ap.parse_args().pack)
