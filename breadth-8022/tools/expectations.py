"""Conditional expectations shared by the reading edition and the lookup projection.

The frozen catalog, its historical branch text and all evidence remain unchanged.
"""
SOURCES = {
    '15.1-CREATE-INDEX': ('不可见索引', 'invisible-indexes'),
    '15.2-INSERT-SELECT': ('InnoDB 的语句加锁规则', 'innodb-locks-set'),
    '15.2-WITH-RECURSIVE': ('递归 CTE 的终止条件', 'with'),
}

CTE_B2 = ('8.0.19 起，递归成员内的 LIMIT 可在达到指定行数时停止生成。'
          'R1/E-dml/r1-with-recursive.json 第 8 步无 WHERE，LIMIT 2 返回 1、2。'
          '第 11 步 LIMIT 10000 先触发深度上限，报 3636。')


def revise(row):
    """Revise only derived guidance. Copy nested fields shared with source rows."""
    sid = row['id']
    if sid == '15.1-CREATE-INDEX':
        row['options'] = [
            dict(opt, meaning='默认 VISIBLE，主键不可设 INVISIBLE。optimizer_switch 的 use_invisible_indexes '
                              '默认 off，优化器忽略不可见索引。设为 on 后可纳入候选，实际选择取决于计划。')
            if opt['item'] == 'VISIBLE | INVISIBLE' else opt for opt in row['options']]
        row['factors'] = [
            dict(f, boundary=['INVISIBLE × use_invisible_indexes=off/on'],
                 note='分别核 IS_VISIBLE、重复键拒绝、按主键排序的行集和 EXPLAIN。不可见的唯一索引仍执行唯一性检查。')
            if f['axis'] == '可见性' else f for f in row['factors']]
    elif sid == '15.2-INSERT-SELECT':
        row['limits'] = row['limits'].replace(
            'INSERT SELECT 持有源行共享锁',
            'InnoDB 源表与目标表独立且无额外锁定条件时，READ COMMITTED 对源表做一致性读，'
            'REPEATABLE READ 对源表扫描的记录加共享锁。目标表新插入的记录另有排他锁。')
        row['version_limits'] = [
            'E2/version-misc-extra.json 第 36–40 步为同表读写。另一会话更新同一源行先报 1205，'
            '写入方提交后重试成功。该观察不能推断不同隔离级别下的锁范围。'
            if v.startswith('INSERT ... SELECT 在事务中会对源行加共享锁') else v for v in row['version_limits']]
        row['axes'] = [
            dict(a, values=['单连接', '独立源表与目标表', '同表读写', 'READ COMMITTED', 'REPEATABLE READ'])
            if a['axis'] == '并发' else a for a in row['axes']]
        row['factors'] = [
            dict(f, boundary=['独立两表与同表读写', 'READ COMMITTED 与 REPEATABLE READ'],
                 abnormal=['同一源行更新等待或超时'],
                 note='固定主键等值查找，排除触发器和外键。事务提交前分别更新命中行和无关行，限时等待，回滚后重试并核两表行集。')
            if f['axis'] == '并发' else f for f in row['factors']]
        row['check'] = row['check'].replace('共享锁阻塞 1205 与提交后可见性',
                                            '不同隔离级别下的源行更新、等待或超时 1205、释放后的重试和可见性')
    elif sid == '15.2-WITH-RECURSIVE':
        row['options'] = [
            dict(opt, meaning='递归成员不再生成新行时结束。可用 WHERE 限定迭代范围，也可用内部 LIMIT 控制行数。')
            if opt['item'] == '锚点与递归部分的 WHERE 终止条件' else opt for opt in row['options']]
        row['exclusive'] = [
            'B2 以内部 LIMIT 约束生成行数，外层 LIMIT 约束最终输出。超出当前 cte_max_recursion_depth '
            '报 3636，1000 只是默认值。原分支中的前提以此处更正为准。'
            if v.startswith('LIMIT 或外层 LIMIT 不能替代') else v for v in row['exclusive']]
        row['variants'] = [
            '保存会话设置后将 cte_max_recursion_depth 设为 5，用从 1 递增到 10 的有界查询核 3636，限时并恢复原设置'
            if v.startswith('设置 cte_max_recursion_depth=5') else v for v in row['variants']]
        row['factors'] = [
            dict(f, abnormal=['有界递增查询超过较小的会话深度限制'],
                 note='分别记录生成行数、输出行数、当前深度上限和查询超时。')
            if f['axis'] == '终止' else f for f in row['factors']]
        row['branch_notes'] = {**row.get('branch_notes', {}), sid+'#B2': CTE_B2}
