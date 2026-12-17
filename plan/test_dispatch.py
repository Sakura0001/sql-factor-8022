"""Verify the plan and simulate progress in memory. No database or real approvals."""
import json
import tempfile
import unittest
from pathlib import Path

from dispatch import ROOT, compile_plan, eligibility, progress, render, validate


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.tasks = compile_plan()

    def test_plan(self):
        validate(self.tasks)
        for name,text in render(self.tasks).items():
            self.assertEqual((ROOT/name).read_text(encoding='utf8'), text)
        packages = {t["package"] for t in self.tasks.values() if 'package' in t}
        self.assertEqual(len(packages),380)
        self.assertEqual(len(self.tasks),1586)
        for package in packages:
            for suffix in 'DCER':
                t=self.tasks[package+'-'+suffix]
                self.assertEqual(t["owner"],'规划方复核' if suffix=='R' else '实施')
            execution = self.tasks[package+'-E']
            self.assertIn('B18',execution['depends_on'])
            if execution['batch']=='C':
                self.assertIn('G01',execution['depends_on'])

    def test_all_reachable(self):
        s={}
        state,_=eligibility(self.tasks,s)
        self.assertEqual({k for k,t in self.tasks.items() if state(t)=='ready'}, {'B01','B02','B03','B04','B05'})
        for _ in range(100):
            state,_=eligibility(self.tasks,s)
            available=[k for k,t in self.tasks.items() if state(t)=='ready']
            if not available:
                break
            for k in available:
                s[k]=dict(status='accepted',reviewer='simulation',ref='simulation')
        self.assertEqual(len(s),len(self.tasks))
        self.assertEqual(state(self.tasks['FINAL']),'accepted')
        s["B08"]={"status":"rework","ref":"simulation"}
        state,missing=eligibility(self.tasks,s)
        self.assertEqual(state(self.tasks['B18']),'suspended')
        self.assertIn('B08',missing(self.tasks['B18']))
        self.assertEqual(state(self.tasks['FINAL']),'suspended')
        self.assertEqual(state(self.tasks['B13']),'accepted')
        for t in self.tasks.values():
            if t.get('stage')=='E':
                self.assertEqual(state(t),'suspended')

    def test_blocked(self):
        for decision in ['blocked','assigned','rework','submitted']:
            s={"B01":{"status":decision,"ref":"simulation"}}
            state,missing=eligibility(self.tasks,s)
            self.assertEqual(state(self.tasks['B06']),'waiting')
            self.assertEqual(missing(self.tasks['B07']),['B01'])

    def test_bad_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'mock.json'
            for data in [{'fake':{}},{'B01':{'status':'accepted','ref':'demo'}}]:
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    progress(self.tasks,path)

    def test_cycle(self):
        self.tasks['B01']['depends_on']=['B06']
        with self.assertRaises(ValueError):
            validate(self.tasks)


if __name__=='__main__':
    unittest.main()
