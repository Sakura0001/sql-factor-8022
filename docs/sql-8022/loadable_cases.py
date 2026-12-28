"""MySQL 8.0.22 loadable function reference. No library operations or execution."""
import re
DIGEST='5be0afa7d00030e95660817723f715c42ccbb6ad6e1d712ceded6c97da2db331'
C,D=('15.1-'+op+'-FUNCTION-LOADABLE' for op in ('CREATE','DROP'))
NOTES={
    C:'仅 B1 的 1126 和 B2 的 1064 有错误码判据。没有成功注册、调用、持久化或库文件状态的判据。8.0.22 不含 8.0.29 引入的 IF NOT EXISTS。',
    D:'仅 B1 有缺失名称的历史观察。区分非限定名和库限定名，区分语句附带的诊断和单独的诊断查询。未验证已注册对象的注销。'}
HOME=['# MySQL 8.0.22 · 可加载函数定义','',
      '2 个主题，8 个分支。4 个运行，33 条引用，30 个不同步骤。2 个分支只绑定错误码，3 个观察和 3 个候选。仅作离线文档复核。','',
      '[主题](index.jsonl) · [分支与历史](branches.jsonl) · [验收](../../../../reviews/breadth-8022/core-loop/E09R1/assessment.md)','']
CROSS=['## 联查','',
       '- 存储函数带函数体，见[存储例程](../e01r1/README.md)。限定库名的缺失对象对照不能证明全局可加载函数已被移除。',
       '- CREATE B1/B2 与 DROP B1 分别记录注册表、运行时清单和存储例程元数据的统计范围。跨来源计数不能相减推断变更。',
       '- 语句返回成功也可能带 Note。另见[会话与诊断](../m2r1/README.md)。']
RULE='仅核文档和历史。名称、库引用和权限仅作条件，各分支不生成可执行用例，不接触文件或服务。'
GAPS={
 C+'#B1':'前提为可加载函数声明。区分普通与聚合、返回类型和引用是否为空。未验证成功注册或返回值。#17 与 #18 均未筛选，分别返回一行计数和五行明细。',
 C+'#B2':'8.0.22 的 IF NOT EXISTS、缺少必需子句、返回类型及内置名分别判断。#14、15 用同一内置名，后者另带版本不支持的子句。存储例程查询无法证明可加载函数是否注册。',
 C+'#B3':'引用相同，函数名、聚合属性和返回类型同时变化。不能推导单因素因果。复用 B1 的步骤不转移绑定。',
 C+'#B4':'仅列受信环境、权限、版本与库兼容性前提。成功路径、注册前后状态、调用结果及重启后的可见性无证据。',
 C+'#B5':'区分 64 与 65 字符标识符、两类引用、存储函数成功与同名可加载声明失败。未验证名称冲突规则，配置值和路径省略。',
 D+'#B1':'C 为非限定名，C2 为库限定名。两者只观察缺失名称。仅 C 有独立诊断查询。两项全表计数没有变更前后对照，不证明移除了已有函数。',
 D+'#B2':'前提为已有可加载函数且已识别注册来源。注销结果、持久化和元数据变化均待核。',
 D+'#B3':'组件或插件管理的函数按其所有权和生命周期单列。没有直接注销或拒绝的实测证据。'}
HISTORY={}
def cases(sid,branches,count):
    return [NOTES[sid],'按实例级可加载函数与库级存储函数分开阅读。']+[None]*count

def revise(sid,line):
    # Abstract common legacy examples. Keep references and branch ids intact.
    if line.startswith('CREATE [AGGREGATE] FUNCTION'):
        return 'CREATE [AGGREGATE] FUNCTION <名称> RETURNS {STRING|INTEGER|REAL|DECIMAL} SONAME <库引用>'
    if line.startswith('DROP FUNCTION [IF EXISTS]'):
        return 'DROP FUNCTION [IF EXISTS] <非限定名称>'
    if line.startswith('`` ') or line.startswith('- `` 15.1-'):
        line=re.sub(r"(?i)\bSONAME\s+'[^']*'","SONAME <库引用>",line)
        line=re.sub(r'\b((?:CREATE (?:AGGREGATE )?|DROP )FUNCTION (?:IF (?:NOT )?EXISTS )?)[\w.]+',r'\1<名称>',line)
    if '实例已安装对应' in line:
        return '  - 前提　已有同名可加载函数，明确注册来源及 mysql 库 DELETE 权限。'
    if '实例中存在组件自带函数' in line:
        return '  - 前提　组件管理的函数须单独识别所有权，运行时清单行数不能证明来源。'
    if 'skip-grant-tables' in line:
        return ('| 残留与注册 | 注册来源 | 持久性待核 | 启动配置差异 | 历史未验证成功注册 |'
                if line.startswith('|') else '- 启动配置影响注册状态，当前仅列前提。')
    if line.startswith('| 元数据 |'):
        return '| 元数据 | 注册表与运行时清单 | 前后范围是否一致 | 缺少同名基线 | 未核实注销或持久化 |'
    if '升级共享库' in line or '升级需先' in line:
        return '- 共享库版本和可用性仅列为外部前提，未验证升级行为。'
    if line.startswith('- 对组件自带函数执行'):
        return '- 组件自带函数按所有权和生命周期单列，拒绝行为未验证。'
    if line.startswith('- 把 SONAME 从基名'):
        return '- 区分库基名和带路径的引用，历史错误见 B5。'
    if line.startswith('- 前提') or line.startswith('  - 前提'):
        line=line.replace('具备 CREATE 权限；对象不存在（IF NOT EXISTS/OR REPLACE 除外）','按 mysql 系统库 INSERT 权限和名称状态区分，后版本选项不计入 8.0.22')
        line=line.replace('目标对象存在（IF EXISTS 除外）；具备 DROP 权限','区分名称存在性和函数来源，按 mysql 系统库 DELETE 权限核对')
        if '@@plugin_dir' in line:
            return '  - 前提　仅记录可加载函数所需权限、名称及库可用性边界，配置值省略。'
    return (line.replace('重名只能先 DROP','同名处理须按函数来源区分')
            .replace('与现有存储函数同名时观察先报 1126','与存储函数同名的历史声明报 1126，未验证冲突优先级')
            .replace('来源/筛选/返回形态不同','来源和返回形态不同，两者均未筛选'))
