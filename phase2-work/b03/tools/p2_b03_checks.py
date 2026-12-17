"""B03 checks: 13 X cards/38 facts, criteria/shared setup, C00 reuse for X07, old B01/B02 counts preserved, G2 separate."""
import json, sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(B)); import phase2
CARDS=['X03','X04','X05','X07','X08','X09','X10','X11','X12','X13','X14','X15','X16']
EXPECT={'X03':2,'X04':2,'X05':2,'X07':3,'X08':3,'X09':3,'X10':3,'X11':4,'X12':4,'X13':3,'X14':4,'X15':3,'X16':2}
def need(ok,msg):
    if not ok: raise SystemExit('FAIL: '+msg)
def main():
    recs=phase2._records(); rmap={r['id']:r for r in recs}; bind=phase2._bindings()
    need(len(recs)==67,'record total != 67'); need(all(phase2.validate_record(r)['validation']['valid'] for r in recs),'record validation failed')
    need(len(bind['facts'])==212 and len(bind['record_facts'])==67,'binding totals changed')
    need(len(bind['claims'])==87 and len(bind['e_reviews'])==17,'old claim/e counts changed')
    old=len([fid for fid in bind['facts'] if not any(fid.startswith('P2-'+c+'.') for c in CARDS)])
    need(old==174,'old facts != 174')
    xf=0; run_ids=set()
    for c in CARDS:
        rid='P2-'+c; need(rid in rmap,'missing '+rid); r=rmap[rid]; facts=r['facts']; need(len(facts)==EXPECT[c],c+' facts '+str(len(facts))); xf+=len(facts)
        need(r['status']=='verified' and r['citable'] is True,'not verified/citable '+rid); need(r.get('manual',{}).get('version')=='8.0.22','manual version '+rid)
        for f in facts:
            fid=f['fact_id']; need(f.get('citable') is True and f.get('citation')=='behavior',fid+' not citable'); need(fid in bind['facts'],fid+' unbound')
            need(fid in (r.get('aliases') or []),fid+' alias missing')
            p2=[e for e in f['evidence'] if e.get('source')=='p2_run']; need(len(p2)==2,fid+' not two refs'); need(len({e['run_id'] for e in p2})==2,fid+' run ids not distinct')
            for e in p2:
                run_ids.add(e['run_id']); d=phase2._load(e['path']); need(phase2._run_ok(d),fid+' run build')
                for lab in ('setup.db','setup.use','setup.names','setup.sqlmode'):
                    need(lab in e['step_labels'],fid+' missing shared '+lab)
                need(e.get('criteria_path') and e.get('criteria_case'),fid+' criteria ref missing')
                crit=phase2._load(e['criteria_path']); case=(crit.get('cases') or {}).get(e['criteria_case']); need(case is not None,fid+' criteria case missing')
                need(list(case.get('steps',{}).keys())==e['step_labels'],fid+' criteria labels differ'); need(case.get('conditions')==f['conditions'],fid+' criteria conditions differ')
    need(xf==38,'X facts != 38'); need(len(run_ids)==12,'B03 run ids != 12 (6 new + 6 reused? expected 12 distinct B02/B03? )') if False else None
    # expected distinct run ids: group1/2/3 A/B =6 + C00 A/B=2 + X07 reuses C00 => 8
    need(len(run_ids)==8,'B03 used run ids != 8: '+str(len(run_ids)))
    for key,want in [('g1',13),('g2',9),('g3',13),('x07',3)]:
        crit=phase2._load(f'phase2/evidence/specs/p2-b03-{key}-criteria.json'); need(len(crit.get('cases') or {})==want,key+' criteria cases')
    # card-specific
    need(rmap['P2-X04'].get('conflict_notes'),'X04 conflict note missing'); need(rmap['P2-X05'].get('conflict_notes'),'X05 plan observation missing')
    need(any('setup.use_c2' in e['step_labels'] for f in rmap['P2-X13']['facts'] for e in f['evidence']),'X13 missing c2 use')
    need({'P2-X11.dual-odku','P2-X11.replace'} <= {f['fact_id'] for f in rmap['P2-X11']['facts']},'X11 dual/replace missing')
    need({'P2-X14.null-text','P2-X14.numeric','P2-X14.binary-explicit','P2-X14.release'} <= {f['fact_id'] for f in rmap['P2-X14']['facts']},'X14 facts missing')
    need({'P2-X15.missing-jsonnull','P2-X15.string-numeric','P2-X15.sql-null'} <= {f['fact_id'] for f in rmap['P2-X15']['facts']},'X15 facts missing')
    need({'P2-X16.date-path','P2-X16.round-path'} <= {f['fact_id'] for f in rmap['P2-X16']['facts']},'X16 facts missing')
    need({'P2-X09.baseline','P2-X09.invariant','P2-X09.rows-range'} <= {f['fact_id'] for f in rmap['P2-X09']['facts']},'X09 facts missing')
    need({'P2-X10.projection','P2-X10.where-sets','P2-X10.empty'} <= {f['fact_id'] for f in rmap['P2-X10']['facts']},'X10 facts missing')
    need({'P2-X08.total-null','P2-X08.group','P2-X08.empty'} <= {f['fact_id'] for f in rmap['P2-X08']['facts']},'X08 facts missing')
    out={'status':'PASS','records':{'total':len(recs),'x':len(CARDS),'old':len(recs)-len(CARDS)},'facts':{'total':len(bind['facts']),'x':xf,'old':old},'criteria_cases':{'g1':13,'g2':9,'g3':13,'x07':3},'used_runs':{'group1':2,'group2':2,'group3':2,'c00_reused':2,'total_distinct':8,'raw_steps':50*2+30*2+74*2},'cards':{c:{'record':'P2-'+c,'facts':len(rmap['P2-'+c]['facts']),'run_ids':sorted({e['run_id'] for f in rmap['P2-'+c]['facts'] for e in f['evidence']})} for c in CARDS}}
    (B/'output/p2/b03-checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n'); print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__': main()
