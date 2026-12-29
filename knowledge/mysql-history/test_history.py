"""Offline regression checks for the published history supplement."""
import contextlib
import io
import json
import unittest
from collections import Counter

from cases import designs
from compare import HERE, notes, read
from history import search
from publish import validate, link_sources


class History(unittest.TestCase):
    def query(self, *argv):
        text=io.StringIO()
        with contextlib.redirect_stdout(text):
            self.assertEqual(search([*argv,'--json','--limit','0']),0)
        return json.loads(text.getvalue())

    def test_inventory(self):
        rows,refs=link_sources()
        self.assertEqual(len(notes()),1922)
        self.assertEqual(Counter(s['item'].split('-')[1][0] for s in rows),{'F':1605,'E':317})
        self.assertEqual({r['item'] for r in rows if not r['ids']},{'8.0.30-F026','8.0.41-F028'})
        self.assertEqual(len({n for r in rows for n in r['ids'].split(',') if n}),2627)
        self.assertEqual(len({r['source'] for r in rows}),20)
        self.assertEqual(len(read('versions.tsv')),20)
        self.assertEqual(len([r for r in rows if '多值' in r['trigger'] and r['cards']]),16)
        for r in read('cards.tsv'):
            self.assertTrue(all(refs[n] for n in r['sources'].split(',')),r['id'])

    def test_bug_scenarios(self):
        rows = read('bug-scenarios.tsv')
        by_item = {r['条目ID']: r for r in rows}
        self.assertEqual(len(rows), len(by_item))
        for r in rows:
            self.assertEqual(r['来源'], 'MySQL 开源问题')
            self.assertTrue(all(v and v.strip() for v in r.values()), r['条目ID'])
        issues = read('issues.tsv')
        for issue in issues:
            r = by_item[issue['item']]
            self.assertEqual(r['Bug编号'], issue['ids'] or '未编号')
            self.assertEqual(r['官方链接'], issue['source'])
            self.assertEqual(r['版本'], issue['item'].split('-')[0])
            self.assertEqual(r['类别'], issue['category'])
            kind = '修复说明' if '-F' in issue['item'] else '其他变更'
            self.assertTrue(r['记录性质'].startswith(kind))
        ids = {n for issue in issues for n in issue['ids'].split(',')}
        standalone = set()
        for report in read('reports.tsv'):
            n = report['bug_id']
            matches = [r for r in rows if n in r['Bug编号'].split(',')]
            self.assertEqual(len(matches), 1, n)
            self.assertIn(report['status'], matches[0]['记录性质'])
            if n not in ids:
                standalone.add('BUG-' + n)
                self.assertEqual(matches[0]['版本'], report['reported_versions'])
                self.assertEqual(matches[0]['官方链接'], 'https://bugs.mysql.com/bug.php?id=' + n)
        self.assertEqual(set(by_item), {r['item'] for r in issues} | standalone)
        self.assertEqual(by_item['BUG-109544']['触发场景'], '多值唯一索引 × REPLACE × 元素顺序')

    def test_number_lookup(self):
        self.assertEqual(self.query('--kind','card','R01')['total'],1)
        self.assertEqual(self.query('--kind','issue','--version','8.0.41')['total'],60)
        self.assertEqual(self.query('--kind','issue','#115511')['items'][0]['item'],'8.0.41-F015')
        self.assertEqual(self.query('--kind','issue','106207')['items'][0]['cards'],'R01')
        self.assertEqual(self.query('--kind','issue','101284')['items'][0]['cards'],'Q14')
        self.assertEqual(self.query('--diff','R01')['total'],6)

    def test_proof(self):
        defs={d['case_id']:d for d in designs()}
        validate(defs,HERE/'proof')
        self.assertEqual(Counter(d['state'] for d in defs.values()),{'双轮符合':750,'双轮差异':49})
        self.assertEqual(sum(d['steps_run'] for d in defs.values()),7610)
        frozen=[json.loads(l) for l in (HERE/'cases.jsonl').read_text().splitlines()]
        self.assertEqual(json.loads(json.dumps(list(defs.values()))),frozen)
        for r in read('results.tsv'):
            self.assertEqual(defs[r['case_id']]['state'],r['state'])
        self.assertEqual(len(read('results.tsv')),len(defs))

    def test_status_boundary(self):
        rs=read('audit.tsv')
        self.assertEqual(len(rs),76)
        self.assertEqual(sum(not int(r['main']) for r in rs),61)
        self.assertEqual(sum(not int(r['main']) and int(r['related'])>0 for r in rs),49)
        self.assertEqual(sum(not int(r['related']) for r in rs),15)
        self.assertTrue(all(r['status'] and r['action'] for r in read('issues.tsv')))
        self.assertFalse(any('未执行' in r['state'] for r in read('results.tsv')))
        self.assertIn('Not a Bug',self.query('--kind','report','109544')['items'][0]['status'])

    def test_embedded_data(self):
        page=(HERE/'index.html').read_text(encoding='utf8')
        data=json.loads(page.split('id="data">',1)[1].split('</script>',1)[0])
        self.assertEqual(data['issues'],read('issues.tsv'))
        self.assertEqual(data['cards'],read('cards.tsv'))
        self.assertEqual(data['results'],read('results.tsv'))
        self.assertEqual(data['cases'],[json.loads(line) for line in (HERE/'cases.jsonl').read_text().splitlines()])


if __name__=='__main__':
    unittest.main()
