"""Run with python3 -B -m checks.audit_regression after rebuilding the live index."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from lab.mysql8022.archive import RunArchive
from lab.mysql8022.integrity import complete_runs, inspect_run
from lab.mysql8022.steps import judge, execute
from tools.factor_index import build as index
from checks.semantic import detect_constraint_not_enforced

ROOT = Path(__file__).resolve().parents[1]
PKG = 'T-type-tinyint'


def query(*args):
    return json.loads(subprocess.check_output(
        [sys.executable, '-B', 'lookup.py', *args, '--json'], cwd=ROOT))


class Regression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = complete_runs(ROOT / 'evidence/mysql-8.0.22' / PKG)

    def test_sealed_resume_and_tamper(self):
        with tempfile.TemporaryDirectory() as work:
            d = Path(work) / PKG / self.runs[-1].name
            shutil.copytree(self.runs[-1], d)
            with self.assertRaises(FileExistsError):
                RunArchive(work, PKG, d.name, {}, {}, resume=True).create()
            inspect_run(d)
            with (d / 'cases.jsonl').open('ab') as out:
                out.write(b' ')
            with self.assertRaises(ValueError):
                complete_runs(d.parent)
            (d / 'manifest.json').unlink()
            with self.assertRaises(FileNotFoundError):
                complete_runs(d.parent)

    def test_partial_run_cannot_displace_full(self):
        with tempfile.TemporaryDirectory() as work:
            d = self.runs[-1]
            records, env, summary = inspect_run(d)
            shutil.copytree(d, Path(work)/PKG/d.name)
            env['plan']['selected_cases'] = 1
            env['started_utc'] = '2099-01-01T00:00:00Z'
            summary.update(incomplete=True, incomplete_reason='partial_selection', selected_cases=1,
                           terminal_states={records[0]['terminal_state']:1}, run_id='sample')
            archive = RunArchive(work, PKG, 'sample', json.loads((d/'plan.json').read_text()), env).create()
            archive.append_case(records[0])
            archive.seal(summary)
            self.assertEqual([x.name for x in complete_runs(Path(work)/PKG)], [d.name])
            with self.assertRaises(FileExistsError):
                archive.append_case(records[0])
            summary.update(incomplete=False,run_id='mislabelled')
            archive = RunArchive(work,PKG,'mislabelled',json.loads((d/'plan.json').read_text()),env).create()
            archive.append_case(records[0])
            archive.seal(summary)
            with self.assertRaises(ValueError):
                complete_runs(Path(work)/PKG)

    def test_atomic_index(self):
        with tempfile.TemporaryDirectory() as work:
            old = Path(work)/'index'
            old.write_bytes(b'previous')
            with patch.object(index,'_populate',side_effect=ValueError('bad evidence')):
                with self.assertRaises(ValueError):
                    index.build(old)
            self.assertEqual(old.read_bytes(), b'previous')

    def test_assertions_fail_closed(self):
        record = dict(errno=0,truncated=True,rows=[[]],diagnostics=[],diagnostics_error='missing')
        for expected in ({"rows_count":1},{"rows":[[]]},{"warnings":[]},{"warnigns":[1]}):
            self.assertEqual(judge(record,expected)[0],'mismatch')
        class Cursor:
            description = [('x',3,None,None,None,True)]
            def execute(self,sql): pass
            def fetchmany(self,n): return [(1,),(2,)][:n]
            def fetchall(self): return []
        self.assertEqual(execute(Cursor(),'select',{'rows_count':1},1)['verdict'],'mismatch')
        self.assertEqual(execute(Cursor(),'select',{'rows_count':2},2)['verdict'],'match')

    def test_constraint_scope(self):
        steps = [dict(step_id='s1',phase='define',errno=0,expected={}),
                 dict(step_id='s2',phase='write',errno=1062,expected={'errno':1062},verdict='match')]
        ref = dict(run_id='run',case_ids=['c'],step_id='s1')
        claim = dict(claim_id='clm',statement='唯一索引生效，拒绝重复键',evidence=[ref])
        ctx = SimpleNamespace(claims=[({},claim)], record=lambda *args:{'steps':steps})
        self.assertEqual(detect_constraint_not_enforced(ctx)[0]['severity'],'violation')
        ref['step_id']='s2'
        self.assertEqual(detect_constraint_not_enforced(ctx),[])
        for text in ('默认值生效','与手册冲突'):
            claim['statement']=text
            ref['step_id']='s1'
            self.assertEqual(detect_constraint_not_enforced(ctx),[])

    def test_lookup_roundtrip(self):
        claim = 'clm.T-type-tinyint.deep-gen-default-write'
        summary = query('claims','--claim-id',claim)
        self.assertEqual(summary['build']['runs'],[self.runs[-1].name])
        item = summary['items'][0]
        self.assertEqual((item['status'],item['evidence_cases'],item['evidence_steps']),('verified',1,3))
        # fix-03 任务 06：默认只返回被引用的步骤（带 use/cited），--full 才返回完整上下文
        steps = query('evidence','--claim-id',claim)['items']
        self.assertEqual(len(steps),3)
        self.assertEqual({s['run_id'] for s in steps},{self.runs[-1].name})
        self.assertEqual({s['use'] for s in steps},{'support'})
        self.assertTrue(all(s['cited'] == 1 for s in steps))
        by_step = query('evidence','--step-id',steps[-1]['step_id'])['items']
        self.assertEqual([s['step_id'] for s in by_step],[steps[-1]['step_id']])
        for key in ('case_id','run_id','sql','verdict','terminal_state'):
            self.assertEqual(by_step[0][key], steps[-1][key])
        full = query('evidence','--claim-id',claim,'--full','--limit','50')['items']
        self.assertGreaterEqual(len(full), len(steps))
        self.assertIn('context', {s['use'] for s in full})
        cid = steps[0]['case_id']
        self.assertEqual(query('coverage','--case-id',cid)['items'][0]['claim_ids'],claim)
        historic = query('evidence','--case-id',cid,'--run-id',self.runs[-2].name)
        self.assertEqual(historic['build']['runs'],[self.runs[-2].name])
        self.assertTrue(historic['items'])
        self.assertEqual(sum(x['n'] for x in query('summary')['items'][0]['terminal_states']),
                         sum(json.loads(p.read_text())['denominator']['planned_cases']
                             for p in (ROOT/'plans/8022').glob('*.json')))

    def test_contrary_evidence_is_reachable(self):
        cid='clm.O-trigger-read-new-gen.new-g-allowed'
        claim=query('claims','--claim-id',cid)['items'][0]
        evidence=query('evidence','--claim-id',cid,'--limit','200')['items']
        self.assertEqual(claim['evidence_steps'],len(evidence))
        self.assertGreater(claim['contrary_cases'],0)
        # fix-04 A04/A05：分歧用例的目标已按 8.0.22 源码裁决并确认（终态 as_expected），
        # 反证仍必须可达，且每条反证用例都要能查到 expect=conflict 与方向分歧；
        # 结论状态保持 conflict，不得因为用例终态变化而升级。
        self.assertEqual(claim['status'],'conflict')
        contrary_case_ids={s['case_id'] for s in evidence}
        self.assertEqual(claim['contrary_cases'], len(contrary_case_ids))
        for case_id in sorted(contrary_case_ids):
            case=query('case',case_id)['items'][0]
            self.assertEqual(case['expect'],'conflict')
            result=case['results'][0]
            self.assertEqual(result['terminal_state'],'as_expected')
            self.assertEqual(result['reason_code'],'conflict_target_confirmed')
            divergence=json.loads(result['divergence_json'])
            self.assertEqual(divergence,{'manual_side':'rejected','adjudicated_side':'success'})

    def test_undefined_auto_increment_not_verified(self):
        for suffix in ('ai-explicit-negative','ai-upper-bound','ai-unsigned-upper-bound'):
            cid='clm.T-type-tinyint.deep-'+suffix
            self.assertEqual(query('claims','--claim-id',cid)['items'][0]['status'],'observed')
            self.assertEqual({s['terminal_state'] for s in query('evidence','--claim-id',cid,'--limit','50')['items']},
                             {'observed'})


if __name__ == '__main__':
    unittest.main()
