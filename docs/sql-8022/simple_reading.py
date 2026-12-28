"""Render the same examples used by the offline catalog. Never connect to a server."""
import json
import checklist_results
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'breadth-8022/tools'))
try:
    import simple_cases, review_index
    readbacks = review_index.by_topic()
    from simple_cases import revise_gaps
    # Resolve optional proof modules while this library is on the search path.
    _designs = simple_cases.cases()
finally:
    sys.path.pop(0)


def summary(in_index=False):
    designs = _designs
    verified = sum(c['executed'] for c in designs)
    link = "index.jsonl" if in_index else "simple-cases/index.jsonl"
    label = "" if in_index else "**[补充用例](simple-cases/README.md)**　"
    return (f"{label}{len(designs)} 组独立 SQL 设计，"
            f"{verified} 组在目标构建两轮实测通过。按 `simple_cases` 关联[完整索引]({link})。"
            "原始分支和函数预编译状态保持不变。")


def render(item, sections):
    state = '两轮实测通过' if item['executed'] else '设计预期，未实测'

    lines = ['# ' + item['title'], '',
             f"[补充用例](README.md) · MySQL {item['target']} · `{item['case_id']}` · {state}", '',
             item['focus'], '', '## 初态与执行约定', '', item['conditions'],
             '逐步执行，记录响应与紧随其后的诊断。预期错误命中后继续下一步，其他错误停止本例并清理。'
             '每行用 JSON 数组表示，行内 null 表示 SQL NULL。顶层 null 表示无结果集，[] 表示有结果集但无行。计划只检查观察项。', '']
    if item['executed']:
        evidence = item['verification']['evidence']
        lines += ['按用例 ID 查看两轮实测的 SQL、返回行、诊断和清理记录。' +
                  ' · '.join(f'[第 {n} 轮](../../../{path})' for n,path in enumerate(evidence,1)), '']
    if item.get('source_branch'):
        lines += [f"关联历史分支 `{item['source_branch']}`。本例使用独立初态与判据。", '']
    for i, s in enumerate(item['steps'], 1):
        if s['expect_errno']:
            label = '预期错误 ' + str(s['expect_errno'])
        elif s.get('observe'):
            label = '计划观察'
        elif 'expect_rows' in s:
            label = '无结果集' if s['expect_rows'] is None else '预期行'
        else:
            label = '预期成功'
        if 'conn' in s:
            label = '会话 ' + s['conn'] + ' · ' + label
        if 'expect_affected' in s:
            label += f" · 影响 {s['expect_affected']} 行"
        if 'expect_types' in s:
            label += f" · 返回列类型码 {s['expect_types']}"
        if 'expect_warning_codes' in s:
            label += f" · 警告码 {s['expect_warning_codes']}"
        lines.extend([f'## {i} · {label}', '', '```sql', s['sql'] + ';', '```', ''])
        if 'expect_rows' in s:
            lines.extend(['```json', json.dumps(s['expect_rows'], ensure_ascii=False), '```', ''])
        if 'observe' in s:
            lines.extend([s['observe'], ''])
    lines += ['## 清理', '']
    if item['cleanup']:
        lines += ['仅删除本例已创建的对象，按以下顺序执行。', '',
                  '```sql', *[s + ';' for s in item['cleanup']], '```', '']
    lines += ['关闭本例全部会话，丢弃会话变量和设置。', '', '## 出处与范围', '',
              '手册覆盖多个 8.0 小版本。结果仅适用于页面列出的初态与目标构建。', '']
    for node in item['manual_nodes']:
        lines.append(f"- [{sections[node]} {node}](https://dev.mysql.com/doc/refman/8.0/en/{node}.html)")
    lines += ['', '关联目录项　' + ' · '.join(f"`{t}`" for t in item['topic_ids'])]
    return lines


def build(save, sections, catalog):
    cases = _designs
    ids = {r['id'] for r in catalog}
    assert len({item['case_id'] for item in cases}) == len(cases)
    refs = {}
    lines = ['# MySQL 8.0.22 · 补充测试用例', '',
             '[语句目录](../README.md) · [机器可读的全部步骤](index.jsonl) · '
             '[135 项 SQL 清单](checklist.tsv)', '',
             summary(in_index=True), '',
             f"共 {sum(len(c['steps']) for c in cases)} 步，清理另列。覆盖原清单中的 14 个补充点、精确写法和额外回归场景。"
             "每例按设计与两份记录逐步比较。未核实的项目保留候选状态。清单列出每个检查点的步骤范围，需从该用例第一步开始执行。", '',
             '各例隔离。双会话用例按步骤标记切换连接。预期错误需分步处理，不能把整页作为遇错即停的脚本。'
             '表与视图只在空测试库中创建，DDL 不依赖事务回滚清理。', '',
             '| 用例 | 步骤 | 核对重点 |', '|---|---:|---|']
    matrix = ['矩阵\t组合参数\t用例 ID\t步数\t验证范围\t文件']
    lines[6:6] = ['[组合参数表](matrix.tsv)覆盖写入冲突 72 组、NULL 与优化器 32 组、触发器 24 组、事务快照 12 组。', '']
    previous = None
    for c in sorted(cases,key=lambda c: bool(c.get('matrix'))):
        if c.get('matrix'):
            if c['matrix'] != previous:
                previous = c['matrix']
                lines += ['', '## 组合矩阵 · '+previous, '', '| 用例 | 步骤 | 核对重点 |', '|---|---:|---|']
            matrix.append('\t'.join([previous,json.dumps(c['factors'],ensure_ascii=False),c['case_id'],
                                      str(len(c['steps'])),c['status'],Path(c['path']).name]))
        assert set(c['topic_ids']) <= ids and c['executed'] == (c['status']=='verified_on_build')
        filename = Path(c['path']).name
        save('simple-cases/' + filename, render(c, sections))
        lines.append(f"| [{c['title']}]({filename}) | {len(c['steps'])} | {c['focus']} |")
    save('simple-cases/matrix.tsv',matrix)
    for c in cases:
        for sid in c['topic_ids']:
            refs.setdefault(sid, []).append({k: c[k] for k in ('case_id','title','path','status','executed')})
    lines += ['', '## 检索与复查', '',
              '按 case_id 去重。函数名与写表语句同名时指定 kind。操作符 NOT LIKE 也可从 SELECT WHERE 查到。', '',
              '```sh', "python3 -B breadth-8022/lookup.py 'RANGE + KEY'",
              "python3 -B breadth-8022/lookup.py --kind function REPLACE",
              'python3 -B breadth-8022/tools/test_simple_cases.py', '```']
    save('simple-cases/checklist.tsv', checklist_results.render(cases))
    save('simple-cases/README.md', lines)
    save('simple-cases/index.jsonl', [json.dumps(c, ensure_ascii=False) for c in cases])
    return refs
