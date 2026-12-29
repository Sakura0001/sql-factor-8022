"""Render the first-run instructions with one block per case, in diagnostic order."""
RUNS = [
 ('先排除无冲突误报和能力差异', 'HC01-plain-commit HC01-multi-commit HB-solo-alter-copy-empty HB-solo-alter-online-empty HB-solo-alter-default-overlap HP-inplace'),
 ('区分回放暂重、持久重复和重复建键', 'HC02-same HC02-split HC02-keep HC03-replace-commit HC03-replace-abort'),
 ('卡住删除已回放、事务未结束的窗口', 'HC04-tail-abort HC04-lead-abort HC04-both-abort HC04-full-abort'),
 ('比较释放与复用的事务结局', 'HC05-VIRTUAL-commit HC05-VIRTUAL-q HW-first-secondary-collision-commit HW-first-force-move-commit HW-first-force-move-savepoint HC06-solo-REP-COMMIT HC06-solo-REP-ROLLBACK'),
 ('核对空数组、重数、语句失败后的状态和历史行', 'HW-first-secondary-remove-commit HQ-first-1-empty HQ-first-0-empty HR-UNSIGNED-2-6 HR-UNSIGNED-6-2 HI-instant-abort')
]

def render(rows,proof):
    from correctness import brief
    selected={r['任务']:r for r in rows if r['级别']=='P0'}
    ids=[k for _,keys in RUNS for k in keys.split()]
    assert len(set(ids))==len(ids)==len(selected)==28 and selected.keys()==set(ids)
    out=['# 增补 P0 · 28 项操作卡','',
         '每轮先阅读[共用调度、分流与重试](../HISTORY.md)和[隔离规则](../PLAN.md)。下表按排查顺序排列，各组只领自己队列。A 为 DDL 连接，B、C 为写入或观察连接，O 协调时序。下列目标任务均未执行。','',
         '先读完整调度，再按前置条件初始化。没有单独指令时，A 在初态就绪后异步发出，O 确认目标可写窗口后才发写入，确认事务结束后放行 A 并等待终态。CONTROL 按文字同步执行一次。索引不存在时跳过引用该索引的语句，保留原定义与主键读回。','',
         '| 序号 | 组 | 任务 | 阶段 | 目标 |','|---:|---|---|---|---|']
    for i,k in enumerate(ids,1):
        r=selected[k]
        out.append(f"| {i} | {r['组']} | [{k}](#{k.lower()}) | {r['阶段']} | {r['标题']} |")
    for title,keys in RUNS:
        out+=['','## '+title]
        for k in keys.split():
            r=selected[k]
            out+=['','### '+k,'','**'+r['标题']+'**','',
                  ' · '.join([r['组']+' 组',r['阶段'],r['需求'],r['场景'],r['因子卡'] or '原条目推导',r['原始条目']]),'',
                  '**独立初态**','','```sql',r['独立初态'].replace('; ',';\n')+';','```','',
                  '**A 待发语句**','','```sql',r['会话A']+';','```','','**会话顺序**','']
            for step in r['调度'].split(' ｜ '):
                num,text=step.split('. ',1)
                out.append(num+'. `'+text+'`')
            out.extend(['','**终态**　'+r['终态与判据'],'',brief(proof[k]),'','**新连接读回**','','```sql',
                        r['新会话核对'].replace('; ',';\n')+';','```','',
                        '**失败与重试**　'+r['失败与重试'],'',
                        '**仅清理本例自建对象**　`'+r['清理']+'`'])
            if r['参考例']:
                out+=['','**历史参考**　'+' · '.join('`'+x+'`' for x in r['参考例'].split())]
    return '\n'.join(out)+'\n'
