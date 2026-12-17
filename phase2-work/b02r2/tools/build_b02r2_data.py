"""B02R2 offline repair: aliases from final facts + text/condition fixes for HEX/CONCAT/IFNULL/SUM; no DB."""
import json, copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SRC=ROOT/'phase2-work/candidate-b02r1/sprint8022'; DST=ROOT/'phase2-work/candidate-b02r2/sprint8022'
def read(p): return json.loads(Path(p).read_text())
def lines(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def wr_json(p,o): Path(p).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def wr_lines(p,rows): Path(p).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows))
recs=lines(SRC/'phase2/records.jsonl'); bind=read(SRC/'phase2/fact-bindings.json')
# text fixes for facts and record summaries/questions
STMT={
 'P2-F-HEX.binary-edge':"HEX 的尾零、尾空格、空串与 NULL：HEX('')=''、X'4100'→'4100'（尾零）、X'4120'→'4120'（尾空格）、X'414200'→'414200'（尾零）、X'00'→'00'（独立 00）、HEX(NULL)=NULL。内部 00 见 internal-zero。",
 'P2-F-CONCAT.binary-type':"二进制端（#12）：HEX(CONCAT(X'41',X'42'))='4142'、CHARSET=COLLATION='binary'；HEX(CONCAT(X'41','B'))='4142'、CHARSET='binary'。纯文本端（#6）见 plain-text-probe。",
 'P2-F-CONCAT.plain-text-probe':"仅纯文本端（#6）：CONCAT('A','B') 的 HEX='4142'、CHARSET='utf8mb4'、COLLATION='utf8mb4_0900_ai_ci'；二进制端（CHARSET/COLLATION='binary'）见 binary-type 的 #12，不在本事实引用范围内。",
 'P2-F-IFNULL.direct':"同构同种子两表的直接查询：b02e.t_ifnull_direct 与 b02f.t_ifnull 同结构、同种子、同 fallback='fallback'；行 1 NULL→'fallback'/CONCAT 包装 '[fallback]'；行 2 ''→''/'[]'；行 3 'A'→'A'/'[A]'。方括号仅来自 CONCAT 包装。",
 'P2-F-IFNULL.persisted':"CTAS 持久化读回（#37 为 CONCAT('[',v,']') 包装）：t_ifnull_p 的 v 为 varchar；列存值行 1 NULL→'fallback'、行 2 ''→''、行 3 'A'→'A'；方括号 '[fallback]'、'[]'、'[A]' 只来自 CONCAT 包装，不属于列存值；不替代 direct 直接查询。",
 'P2-F-SUM.group':"分组 A/B：A 组 COUNT(*)=3（计全部行）、COUNT(n)=2（计 n 非空行）、CAST(SUM(n) AS CHAR)='3'、CAST(SUM(d) AS CHAR)='3.30'、SUM(f)=4.0；B 组 COUNT(*)=2、COUNT(n)=1、CAST(SUM(n) AS CHAR)='10'、CAST(SUM(d) AS CHAR)='10.00'、SUM(f)=10.0。COUNT(*) 与 COUNT(n) 不同；各 SUM 仅针对所测表达式并忽略 NULL；AVG 未测。",
}
COND={
 'P2-F-HEX.binary-edge':{'inputs':"X'4100', X'4120', X'414200', X'00', empty, NULL",'note':'尾零/尾空格/独立 00/空串/NULL；内部 00 另见 internal-zero'},
 'P2-F-HEX.internal-zero':{'note':'内部 00 且两侧有非零字节；本事实只承担内部零分工'},
 'P2-F-CONCAT.binary-type':{'note':'二进制端 #12；纯文本端见 plain-text-probe #6'},
 'P2-F-CONCAT.plain-text-probe':{'note':'只引纯文本 #6；二进制端见 binary-type #12，不在本事实引用范围内'},
 'P2-F-IFNULL.direct':{'table':'b02e.t_ifnull_direct(id INT, v VARCHAR(5))','source_table':'b02f.t_ifnull','same_shape_seed_fallback':True},
 'P2-F-IFNULL.persisted':{'tables':'b02f.t_ifnull(id INT, v VARCHAR(5)); b02f.t_ifnull_p AS SELECT id, IFNULL(v,\'fallback\') AS v FROM b02f.t_ifnull','readback':"CONCAT('[',v,']') 包装；方括号不属于列存值"},
 'P2-F-SUM.group':{'count_note':'COUNT(*) 计全部行；COUNT(n) 计 n 非空行；SUM 忽略 NULL；AVG 未测'},
}
SUMMARY={
 'P2-F-HEX':'HEX 对数字/字符串/二进制/表列；尾零、尾空格、空串与 NULL 归 binary-edge，内部 00 归 internal-zero；8.0.22 双跑。',
 'P2-F-CONCAT':'CONCAT 空串/NULL、二进制端（binary-type #12）与纯文本端（plain-text-probe #6）分开、表列；8.0.22 双跑。',
 'P2-F-IFNULL':'IFNULL 直接查询（b02e.t_ifnull_direct 与 b02f.t_ifnull 同构同种子同 fallback）与 CTAS 持久化（CONCAT 包装读回）分开；8.0.22 双跑。',
 'P2-F-SUM':'SUM 空表/全 NULL/分组与精确 DECIMAL/近似 DOUBLE；明确 COUNT(*)=3 与 COUNT(n)=2 的区别，AVG 未测；8.0.22 双跑。',
}
QUESTIONS={
 'P2-F-SUM':{'Q14':'SUM 与 COUNT 独立；group 中 COUNT(*)=3 计全部行、COUNT(n)=2 计 n 非空行；SUM 忽略 NULL、AVG 未测；不挂唯一键/V08b。'},
}
GAPS={
 'P2-F-HEX':'尾零、尾空格、独立 00、空串、NULL 归 binary-edge；内部 00 410042 归 internal-zero；负整数/64 位边界与其他长度未测。',
 'P2-F-CONCAT':'plain-text-probe 只引纯文本 #6，binary-type 引二进制 #12；长串、多参数、其他字符集与 CONCAT_WS 未测。',
 'P2-F-IFNULL':'直接查询用 b02e.t_ifnull_direct，物化输入为 b02f.t_ifnull，两表同构同种子同 fallback；混合类型非 NULL、索引与字符集未测。',
}
recmap={r['id']:r for r in recs}
# apply facts/bindings/criteria conditions
crit_files={}
for rec in recs:
    rec['schema']='p2-b02r2-record/1'
    for f in rec['facts']:
        fid=f['fact_id']
        if fid in STMT:
            f['statement']=STMT[fid]; bind['facts'][fid]['statement']=STMT[fid]
        if fid in COND:
            f['conditions'].update(COND[fid]); bind['facts'][fid]['conditions'].update(copy.deepcopy(COND[fid]))
        # loc criteria conditions sync
        for e in f['evidence']:
            cp=e.get('criteria_path')
            if cp and e.get('criteria_case') and 'p2-b02r1' in cp:
                crit_files.setdefault(cp,read(DST/cp))
                if e['criteria_case'] in (crit_files[cp].get('cases') or {}):
                    case=crit_files[cp]['cases'][e['criteria_case']]
                    case['conditions']=copy.deepcopy(f['conditions'])
    if rec['id'] in SUMMARY: rec['summary']=SUMMARY[rec['id']]
    if rec['id'] in QUESTIONS: rec['questions']=copy.deepcopy(QUESTIONS[rec['id']])
    if rec['id'] in GAPS: rec['gaps']=[GAPS[rec['id']]]
    # aliases: from final facts, preserve old order, append missing, dedupe
    seen=set(); aliases=[]
    for a in rec.get('aliases') or []:
        if a not in seen: seen.add(a); aliases.append(a)
    for f in rec['facts']:
        fid=f['fact_id']
        if fid not in seen: seen.add(fid); aliases.append(fid)
    rec['aliases']=aliases
# also sync criteria conditions for any fact in bindings? all covered by records
for cp,data in crit_files.items():
    data['note']='B02R2 criteria: B02R1 independent per-fact criteria with shared setup/DDL/seed/base/change and diagnostic; conditions kept in sync with B02R2 text/condition repairs.'
    wr_json(DST/cp,data)
wr_lines(DST/'phase2/records.jsonl',recs)
bind['authored_from']='A03/B01 records preserved; B02R1 criteria/shared prerequisites/four-class interception preserved; B02R2 adds aliases from final facts and repairs HEX/CONCAT/IFNULL/SUM statements+conditions; no DB runs.'
wr_json(DST/'phase2/fact-bindings.json',bind)
# verify aliases and report added
added=[]
for rec in recs:
    # compare to source aliases
    pass
print(json.dumps({'records':len(recs),'facts':len(bind['facts']),'criteria_files':list(crit_files),'alias_complete':all(all(f['fact_id'] in r['aliases'] for f in r['facts']) for r in recs)},ensure_ascii=False))
