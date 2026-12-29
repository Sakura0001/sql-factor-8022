"""Offline test definitions. Stable IDs from core, rare and recovery are preserved."""
from dataclasses import dataclass
from itertools import product
import json
import core as c

POINTS = dict(START="alter_table_inplace_after_lock_downgrade",
              BUILD="row_merge_after_scan", REPLAY="row_log_apply_before",
              LATE="inplace_after_index_build")
TABLE_POINT = "row_log_table_apply1_before"
ONLINE = ", ALGORITHM=INPLACE, LOCK=NONE"
OLD = {"PK": "主键", "A": "二级唯一", "V": "虚拟列唯一", "VC": "租户与虚拟列唯一",
       "M": "多值唯一", "MC": "租户与多值唯一"}
KINDS = {"PK":"id", "A":"a", "V":"g", "VC":"tenant,g", "M":c.MV, "MC":"tenant,"+c.MV}
ALTER = {"F":"FORCE", "I":"ADD KEY ix(note)", "Q":"ADD UNIQUE KEY uq(note)",
         "D":"ADD UNIQUE KEY uq({key})"}
KIND = {"I":"U","X":"U","R":"U","T":"U","N":"U","P":"U","PA":"U","S":"V","VA":"V","MI":"M"}
B,E = c.BEGIN,c.END
one,two,good,mark = c.ONE,c.TWO,c.GOOD,c.MARK
ins,row = c.ins,c.row


@dataclass
class Plan:
    key: str
    code: str
    window: str
    iso: str
    title: str
    create: str
    ddl: str
    actions: list
    final: list
    outcome: str
    indexes: dict  # published unique index -> key projection
    rebuild: bool = False
    old: str = ""
    path: str = ""

    @property
    def id(self):
        tag = 'E-'+self.path if self.path else 'G'
        return '-'.join([tag,self.key,self.code,self.window,self.iso])

    @property
    def point(self):
        if self.window=="REPLAY" and self.rebuild:
            return TABLE_POINT
        return POINTS[self.window]

    @property
    def priority(self):
        first = {"00","01","02","03","04","05","06"} if self.path else {"00","01","03","04","06","07","15","26","29","31"}
        return 'P0' if self.window=="REPLAY" and self.iso=="RR" and self.code in first else 'P1'

    def card(self):
        actions = ['W1/W2 预设 '+c.ISOS[self.iso]+'，autocommit=1。O 确认 D 已暂停。']
        for conn,sql,err in self.actions:
            actions.append(conn+' '+sql+(' [应返回 1062，保存诊断]' if err else ''))
        actions.append('O 确认写入及事务结局后放行 D。')
        return dict(id=self.id,priority=self.priority,family=('E-'+self.path if self.path else 'G')+'-'+self.key,
                    title=self.title+' × '+self.window+' × '+self.iso,window=self.window,
                    setup=self.create+'; '+ins(*c.BASE),ddl=self.ddl,steps='；'.join(actions),
                    expect=c.RULES[self.outcome]+' 未提前拦截时，按 '+c.COLS+' 逐行比对 '+
                    json.dumps(self.final,separators=(',',':'))+'。按实测分支记录写侧提前拦截与锁等待。'+
                    '发布后每条探针独立开启事务，应 1062，回滚。成功或失败均核旧定义与提交账。',
                    check_sql='; '.join(self.checks()),
                    source='既有键对照 · C01/C03/C06 延伸' if self.path else '在建键 · C02/C05 延伸 · '+self.outcome,
                    point=self.point, rule=self.outcome, runner='debug.py',lane="E" if self.path else "G")

    def checks(self):
        yield 'SHOW CREATE TABLE t'
        yield 'SHOW INDEX FROM t'
        yield f'SELECT {c.COLS} FROM t ORDER BY id'
        if self.key=='N':yield "SET SESSION optimizer_switch='use_invisible_indexes=on'"
        for name,kind in self.indexes.items():
            for q in pair(name,kind,sample(self.final[0],kind)[0]):
                yield 'EXPLAIN '+q
                yield q
            yield B
            yield ins(probe(self.final[0],kind))
            yield 'ROLLBACK'


def sample(r,kind):
    """Project the independent row ledger onto the physical key."""
    i,a,k,t,j,n = r
    if kind in ('M','MC','MR'):
        return [(t,v) for v in sorted(set(j))]
    return [(t,dict(PK=i,A=a,V=abs(k),F=abs(k),VC=abs(k),VJ=j[0],U=k,C=k,Q=n)[kind])]


def predicate(kind,item):
    tenant,v=item
    if kind in ('M','MC','MR'):
        test=f"{v} MEMBER OF(j)"
    else:
        col=dict(PK='id',A='a',V='g',F='ABS(k)',VC='g',VJ='g',U='k',C='k',Q='note')[kind]
        test=f'{col}={v!r}'
    return ('tenant='+str(tenant)+' AND ' if kind in ('MC','MR','VC','C') else '')+test


def pair(name,kind,item):
    for way in ('IGNORE','FORCE'):
        yield f"SELECT {c.COLS} FROM t {way} INDEX({name}) WHERE {predicate(kind,item)} ORDER BY id"


def probe(r,kind):
    i,a,k,t,j,n=r
    # New values for the unrelated old constraints, including the JSON document.
    return (i if kind=="PK" else 88, a if kind=="A" else 880,
            (k if kind in ('U','C') else -k if kind in ('V','VC','F') else 8800),
            t, [j[0],8888] if kind in ('M','MC','MR','VJ') else [8800,8888],
            n if kind=="Q" else "probe")


def schedules(key):
    yield from c.patterns(key)
    def emit(code,title,seq,final,outcome):
        return code,title,seq,sorted(final+[mark]),outcome
    for code,order in [('29',('W1','W2')),('30',('W2','W1'))]:
        yield emit(code,'两写者均提交，先提交 '+order[0],
                   [B,ins(good),"W2|"+B,"W2|"+ins(row(4,300))]+[w+"|COMMIT" for w in order],
                   [one,two,good,row(4,300)],"persistent")
    def assign(i,k):
        return f"UPDATE t SET k={k},j='[{k},{1000+i}]' WHERE id={i}"
    yield emit("31","借空闲值交换两行，无中间重复",
               [B,assign(1,999),assign(2,100),assign(1,200),E],
               [row(1,200),row(2,100)],"clean")
    yield emit("32","直接交换同一终态，第一步短暂重复",
               [B,assign(2,100),assign(1,200),E],
               [row(1,200),row(2,100)],"transient")
    yield emit("33","旧键中间行冲突，整句回退后复用",
               [B,(1062,ins(good,row(7,700,a=10),row(4,400))),ins(good),E],
               [one,two,good],"old")
    yield emit("34","更新非键列再回滚，主键改号后重用原主键",
               [B,"UPDATE t SET note='revision' WHERE id=1","ROLLBACK",
                "UPDATE t SET id=8 WHERE id=1",ins((1,30,300,7,[300,1003],"n3"))],
               [(8,)+one[1:],two,(1,30,300,7,[300,1003],"n3")],"clean")


def existing(key):
    i,a,k,t,j,n=probe(one,key)
    d=(i if key=="PK" else 3,a if key=="A" else 30,k if key.startswith("V") else 300,t,[1003,100] if key.startswith("M") else [300,1003],"n3")
    replace=ins(d)
    remove='DELETE FROM t WHERE id=1'
    swap = dict(PK=('id',1,2,99), A=('a',10,20,99),
                V=('k',-100,-200,-999),VC=('k',-100,-200,-999),
                M=('j',[100,1002],[200,1001],[999,1001]),MC=('j',[100,1002],[200,1001],[999,1001]))
    col,lo,hi,tmp=swap[key]
    def upd(i,v):
        return f"UPDATE t SET {col}="+(f"'{json.dumps(v)}'" if isinstance(v,list) else str(v))+f' WHERE id={i}'
    def setval(r,v):
        r=list(r)
        r[c.COLS.split(',').index(col)]=v
        return tuple(r)
    yield '00','原键无冲突写',[ins(good)],[one,two,good],'clean'
    yield '01','只撞原键，写侧拒绝',[(1062,replace)],[one,two],'old'
    yield '02','删除再用，全事务提交',[B,remove,replace,E],[two,d],'clean'
    yield '03','删除再用，全事务撤销',[B,remove,replace,'ROLLBACK'],[one,two],'clean'
    yield '04','合法交换，中间值应消失',[B,upd(1,tmp),upd(2,lo),upd(tmp if key=='PK' else 1,hi),E], [setval(one,hi),setval(two,lo)],'clean'
    yield '05','删除再用，撤销到保存点后再撞原键',[B,'SAVEPOINT s',remove,replace,'ROLLBACK TO s',(1062,replace),ins(good),E],[one,two,good],'old'
    yield '06','更新撞原键，后续合法事务提交',[B,(1062,upd(2,lo)),ins(good),E],[one,two,good],'old'
    yield '07','删除与复用分属两个会话，各自提交',[remove,'W2|'+replace],[two,d],'clean'


def plans():
    for key,s in c.SHAPES.items():
        idx='PRIMARY' if key in ('P','PA') else 'uk'
        indexes={idx:KIND.get(key,key)}
        if key=='T':indexes['un']='Q'
        for code,title,seq,final,rule in schedules(key):
            for w,iso in product(c.WINDOWS,c.ISOS):
                yield Plan(key,code,w,iso,s.name+' × '+title,c.schema(s),c.alter(s),
                           list(c.ops(seq)),final,rule,indexes,key in ('P','PA','R'))
    for key,path in product(OLD,ALTER):
        old={'PK':'PRIMARY','A':'ua'}.get(key,'uold')
        extra=c.V if key.startswith("V") else ""
        if old=='uold':extra+=', UNIQUE KEY uold('+KINDS[key]+')'
        create=c.schema(c.Shape('','',extra))
        op=ALTER[path].format(key=KINDS[key])
        targets={old:key}
        if path in ('Q','D'):targets['uq']='Q' if path=='Q' else key
        for code,title,seq,final,rule in existing(key):
            for w,iso in product(c.WINDOWS,c.ISOS):
                yield Plan(key,code,w,iso,'已有'+OLD[key]+' × '+op+' × '+title,create,
                           'ALTER TABLE t '+op+ONLINE,list(c.ops(seq)),sorted(final+[mark]),
                           rule,targets,path=='F',old,path)


def get(cid):
    for p in plans():
        if p.id==cid:return p
    raise ValueError('仅 G/E 支持自动执行。找不到 '+cid)
