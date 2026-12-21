"""Selected W02D observation prompts. Retain only section names from the raw index."""
import json

NOTES = {
    'START-TRANSACTION': ('isolation-snapshot', '在首次普通读之前安排另一连接提交，比较显式快照与延迟创建快照。'),
    'SET-TRANSACTION': ('isolation-snapshot', '分别在新连接设置下一笔事务和整个会话的隔离级别，比较连续两笔事务的可见性。另测 READ ONLY 与 READ WRITE。'),
    'COMMIT': ('autocommit', '比较显式提交与 autocommit 从 0 切回 1，另开连接记录每次提交前后的值。'),
    'ROLLBACK': ('implicit-commit', '分别观察普通建表和临时建表前面的写入是否回滚，再单独检查表对象。'),
    'SAVEPOINT': ('autocommit', '在两次写入之间设点。另试同名覆盖，记录回退后的值。'),
    'ROLLBACK-TO-SAVEPOINT': ('autocommit', '回退后再读，区分数据恢复、事务结束与行锁释放三个观察点。'),
    'RELEASE-SAVEPOINT': ('autocommit', '释放保存点后再次引用该名称，记录诊断，再单独撤销整个事务。'),
    'LOCK-TABLES': ('locking-overview', '用全新连接分别持有 READ 和 WRITE，记录另一连接读写能否完成，避开事务开始带来的解锁。'),
    'UNLOCK-TABLES': ('locking-overview', '对比先前是否执行过 LOCK TABLES。记录等待解除和此前写入是否提交。'),
    'LOCK-INSTANCE-FOR-BACKUP': ('locking-overview', '单列 BACKUP_ADMIN 前提，在独立实例中区分建表和普通更新的等待情况。'),
    'UNLOCK-INSTANCE': ('locking-overview', '由持有备份锁的连接释放，复查等待。多持有者时分别记录每次释放。'),
    'XA-START': ('xa-states', '使用本轮唯一 XID，在前一分支已结束的空闲连接上开始。'),
    'XA-END': ('xa-states', '区分结束活动阶段与提交。观察 END 后、PREPARE 前的恢复列表。'),
    'XA-PREPARE': ('xa-states', '在 END 后准备。原连接保留至分支结束，勿直接复用于下一分支。'),
    'XA-RECOVER': ('xa-states', '只对照本轮 XID。区分没有匹配分支与缺少 XA_RECOVER_ADMIN 权限。'),
    'XA-COMMIT': ('xa-states', '比较 END 后直接 ONE PHASE 与 PREPARE 后普通 XA COMMIT，两轮使用不同 XID。'),
    'XA-ROLLBACK': ('xa-states', '独立对照 END 后和 PREPARE 后回滚，分别复查行值及 XID。')
}

def collect(root):
    path = root / 'breadth-work/w02d/index.jsonl'
    if not path.exists():
        return {}
    sections = {r['node']:r['section'] for r in map(json.loads, (root/'breadth-8022/data/sections.jsonl').read_text().splitlines())}
    raw = {r['id']:r for r in map(json.loads, path.read_text().splitlines())}
    result = {}
    for name, (key, note) in NOTES.items():
        topic = '15.3-' + name
        scenario = 'W02D-' + key.upper()
        nodes = []
        for rid in [topic,scenario]:
            row = raw[rid]
            assert row['version']=='8.0.22'
            src = row['nodes']
            nodes.extend(src if isinstance(src,list) else src.rsplit('nodes ',1)[-1].split(','))
        result[topic] = dict(scenario=scenario, path='tx-scenarios.md#'+key,
                             observation=note, nodes=list(dict.fromkeys(nodes)),
                             sections={n:sections[n] for n in nodes}, status='document_only')
    return result
