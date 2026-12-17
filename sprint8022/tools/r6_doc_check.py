"""R6 consistency checks for short guide, README and current retrieval wording."""
import json,re
from pathlib import Path
B=Path(__file__).resolve().parents[1]
def need(x,why):
    if not x: raise SystemExit('FAIL: '+why)
def main():
    for name in ('r4/model-usage-guide.md','r5/model-usage-guide.md','r6/model-usage-guide.md'):
        g=(B/'output'/name).read_text()
        need('R6' in g,'guide title R6 '+name)
        for token in ('referenced_by_by_seq','factor_refs','--factor all --citation behavior','--factor V02 --citation behavior',
                      'charset:gbk','collation:gbk_chinese_ci','--category 字符集','--category 排序规则',
                      'BINARY --branches --proof --limit 1','R6 快速命令'):
            need(token in g,f'guide {name} missing {token}')
    rd=(B/'README.md').read_text()
    need('首周基础版 R6' in rd and 'mysql-8022-sprint8022-r6.zip' in rd and 'delivery-r6.md' in rd and 'output/r6/model-usage-guide.md' in rd,'README R6 links')
    need('其他 132 条' in rd and '其他 131 条' not in rd and '其余 131 项' not in rd,'README counts')
    need((B/'output/r6/inputs/cli.json').is_file() and (B/'output/r6/inputs/verify.json').is_file(),'R6 inputs')
    # guide commands are real lookup queries
    import sys
    sys.path.insert(0,str(B))
    import lookup
    for args in [('BINARY',),('13-BINARY',)]:
        need(lookup.query(*args,limit=1)['count']>=1,'guide lookup '+str(args))
    need(lookup.query(factor='V02',citation='behavior')['factor_count']==0,'guide factor filter')
    need(lookup.query('charset:gbk')['count']==1 and lookup.query('collation:gbk_chinese_ci')['count']==1,'guide ids')
    need(lookup.query('gbk',category='字符集')['count']==1 and lookup.query('gbk_chinese_ci',category='排序规则')['count']==1,'guide categories')
    # delivery-r6 relative links
    dp=B/'output/delivery-r6.md'
    if dp.is_file():
        txt=dp.read_text()
        for m in re.finditer(r'\[[^\]]+\]\(([^)]+)\)',txt):
            target=m.group(1).split('#')[0]
            if not target or target.startswith(('http:','https:','/')): continue
            need((B/'output'/target).resolve().exists(),'broken delivery-r6 link '+target)
    print(json.dumps({'status':'PASS','guide':'R6 tokens verified in R4/R5/R6 copies','README':'R6 links and 132 counts',
                      'inputs':'R6 review snapshots present'},ensure_ascii=False))
if __name__=='__main__': main()
