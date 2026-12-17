"""B03R1 checks: 13 X cards (49 behavior + 2 NEW.g conflict facts), 68 records/225 facts, conn/warnings criteria, objects/links."""
import json, sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(B)); import phase2
CARDS=['X03','X04','X05','X07','X08','X09','X10','X11','X12','X13','X14','X15','X16']
EXPECT={'X03':4,'X04':2,'X05':4,'X07':4,'X08':4,'X09':3,'X10':4,'X11':4,'X12':5,'X13':4,'X14':6,'X15':3,'X16':2}
def need(ok,msg):
    if not ok: raise SystemExit('FAIL: '+msg)
def main():
    recs=phase2._records(); rmap={r['id']:r for r in recs}; bind=phase2._bindings()
    need(len(recs)==68,'records != 68'); need(all(phase2.validate_record(r)['validation']['valid'] for r in recs),'record validation failed')
    need(len(bind['facts'])==225 and len(bind['record_facts'])==68,'binding totals'); need(len(bind['claims'])==87 and len(bind['e_reviews'])==17,'claim/e')
    old=len([fid for fid in bind['facts'] if not any(fid.startswith('P2-'+c+'.') or fid.startswith('P2-X04-NEWG.') for c in CARDS)])
    need(old==174,'old facts != 174')
    xf=0; used=set(); behavior=[]; conflict=[]
    for c in CARDS:
        rid='P2-'+c; r=rmap[rid]; facts=r['facts']; need(len(facts)==EXPECT[c],c+' facts'); xf+=len(facts)
        need(r['status']=='verified' and r['citable'] is True,'not verified '+rid); need(r.get('objects') and r.get('inputs') and r.get('links'),'association fields '+rid)
        need(r.get('manual',{}).get('version')=='8.0.22','manual version')
        for f in facts:
            fid=f['fact_id']; need(fid in bind['facts'],fid+' unbound'); need(fid in r['aliases'],fid+' alias')
            p2=[e for e in f['evidence'] if e.get('source')=='p2_run']; need(len(p2)==2 and len({e['run_id'] for e in p2})==2,fid+' not 2 runs')
            need(f.get('citable') is True,fid+' not citable'); behavior.append(fid)
            for e in p2:
                used.add(e['run_id']); d=phase2._load(e['path']); need(phase2._run_ok(d),'run build')
                for lab in ('setup.db','setup.use','setup.names','setup.sqlmode'): need(lab in e['step_labels'],fid+' shared '+lab)
                crit=phase2._load(e['criteria_path']); case=(crit.get('cases') or {}).get(e['criteria_case']); need(case,'criteria case')
                need(list(case['steps'].keys())==e['step_labels'],fid+' labels')
                steps=case['steps']
                for lab,exp in steps.items():
                    need('conn' in exp and 'warnings' in exp and 'warning_count' in exp,fid+' criteria lacks conn/warnings '+lab)
        if c=='X13':
            need(any('setup.use_c2' in e['step_labels'] for f in facts for e in f['evidence']),'X13 c2')
    # conflict record
    r=rmap['P2-X04-NEWG']; need(r['citation']=='conflict' and r['status']=='conflict' and r['citable'] is False,'X04-NEWG conflict header'); need(len(r['facts'])==2,'NEWG facts')
    for f in r['facts']:
        conflict.append(f['fact_id']); need(f['citable'] is False and f['citation']=='conflict',f['fact_id']+' citable'); need(f['fact_id'] in bind['facts'],'NEWG unbound')
        need(any(e.get('claim_id')=='clm.O-trigger-read-new-gen.new-g-allowed' for e in f['evidence']),'NEWG claim')
    need(len(behavior)==49,'behavior facts != 49'); need(len(conflict)==2,'conflict facts != 2'); need(len(used)==6,'used runs != 6: '+str(len(used)))
    crits={k:len(phase2._load(f'phase2/evidence/specs/p2-b03r1-{k}-criteria.json').get('cases') or {}) for k in ['g1','g2','g3']}
    need(crits=={'g1':18,'g2':15,'g3':16},'criteria counts '+str(crits))
    # X04 behavior record must not bind NEW.g; conflict record/control links
    need(all(not any(l.startswith('x04g') or l.startswith('x04ga') for l in e['step_labels']) for f in rmap['P2-X04']['facts'] for e in f['evidence']),'X04 behavior binds NEW.g')
    need(all('纯基列' in f['statement'] for f in rmap['P2-X04']['facts']),'X04 pure base wording')
    need(rmap['P2-X04'].get('links',{}).get('conflict_record')=='P2-X04-NEWG' and rmap['P2-X04-NEWG'].get('links',{}).get('control_record')=='P2-X04','X04 conflict links')
    # X03 corrected statement
    x03=next(f for f in rmap['P2-X03']['facts'] if f['fact_id']=='P2-X03.substring-insert')
    need("o 的完整值为 'abcdef'" in x03['statement'] and "gv 与 gs" in x03['statement'] and "读回 'abc'" in x03['statement'],'X03 statement not fixed')
    # X07 singles
    need({'P2-X07.unique-case','P2-X07.unique-space'} <= {f['fact_id'] for f in rmap['P2-X07']['facts']},'X07 unique singles')
    need({'P2-X08.all-null','P2-X09.multiset','P2-X09.rows-id'} <= {f['fact_id'] for r in [rmap['P2-X08'],rmap['P2-X09']] for f in r['facts']},'X08/X09 fixes')
    need({'P2-X10.projection','P2-X10.where-null','P2-X10.where-nonnull','P2-X10.where-empty'} <= {f['fact_id'] for f in rmap['P2-X10']['facts']},'X10 fixes')
    need({'P2-X13.connection-state','P2-X13.ordinary-ddl','P2-X13.temp-ddl'} <= {f['fact_id'] for f in rmap['P2-X13']['facts']},'X13 fixes')
    need({'P2-X14.binary-binding','P2-X14.release'} <= {f['fact_id'] for f in rmap['P2-X14']['facts']},'X14 fixes')
    # no R6 IDs as aliases (avoid lookup collision)
    for c in CARDS:
        for a in rmap['P2-'+c]['aliases']:
            need(not (a[0].isdigit() and '-' in a) and a!='P2-X04.after-new-g','R6 id in aliases '+a)
    out={'status':'PASS','records':{'total':len(recs),'x_cards':13,'old':54,'conflict_records':1},'facts':{'total':len(bind['facts']),'x_behavior':49,'x_conflict':2,'old':174},'criteria_cases':crits,'used_runs':{'new':6,'steps':78*2+69*2+97*2,'pairs':3},'corrections':['X03 o=abcdef/gv=gs=abc + AS(o)','X04 pure NEW.b base + NEW.g conflict','X05 noindex/index pre/post','X07 unique case/space singles','X08 all-NULL','X09 multiset/ROWS(val,id)','X10 empty/non-null inner','X11 reset state','X12 fixed factors','X13 state/roles','X14 fresh bindings/warnings','X15 same-path values','X16 zero warnings']}
    (B/'output/p2/b03r1-checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n'); print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__': main()
