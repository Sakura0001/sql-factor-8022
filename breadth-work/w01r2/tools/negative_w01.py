"""W01R2 negatives on disposable copies: old 9 + corr.help.417 reverse + excluded version/source; ABS control."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent; W=HERE.parent; ROOT=HERE.parents[2]; B=ROOT/'breadth-8022'
def rows(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def wr(p,rs): p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs))
def run(cwd,*args,timeout=180):
    p=subprocess.run([sys.executable,'-B',*args],cwd=cwd,capture_output=True,text=True,timeout=timeout); return p.returncode,p.stdout,p.stderr
def main():
    out={}
    with tempfile.TemporaryDirectory(prefix='w01r2-neg-') as td:
        base=Path(td); wb=base/'breadth-8022'; wb.mkdir(); shutil.copytree(B/'data',wb/'data'); shutil.copy2(B/'sources.json',wb/'sources.json'); (wb/'official').symlink_to(B/'official',target_is_directory=True)
        ww=base/'w01r2'; ww.mkdir(); shutil.copytree(W/'data',ww/'data'); shutil.copytree(W/'tools',ww/'tools'); (ww/'logs').mkdir(); shutil.copy2(W/'logs/build.json',ww/'logs/build.json')
        orig_corr=(W/'data/corrections.jsonl').read_bytes(); orig_help=(W/'data/help-map.jsonl').read_bytes(); orig_sec=(W/'data/sections.jsonl').read_bytes(); orig_cat=(B/'data/catalog.jsonl').read_bytes()
        def reset():
            (ww/'data/corrections.jsonl').write_bytes(orig_corr); (ww/'data/help-map.jsonl').write_bytes(orig_help); (ww/'data/sections.jsonl').write_bytes(orig_sec); (wb/'data/catalog.jsonl').write_bytes(orig_cat)
        def lk(*args):
            c,o,e=run(base,str(ww/'tools/lookup_w01.py'),'--breadth',str(wb),'--w01',str(ww),*args)
            try: d=json.loads(o)
            except Exception: d={'raw':o[-200:]}
            return c,d,o
        def control():
            c,d,o=lk('ABS'); return {'exit':c,'count':d.get('count'),'ids':[x['id'] for x in d.get('items',[])]}
        def case(mode):
            reset(); target=None; expect=None; unsafe=None; extra=None
            if mode=='missing_alias':
                rs=rows(ww/'data/corrections.jsonl')
                for r in rs:
                    if r['type']=='alias_add' and r['target_entry']=='fn.COUNT': r['add']['aliases']=[a for a in r['add']['aliases'] if a!='COUNT DISTINCT']
                wr(ww/'data/corrections.jsonl',rs); expect='probe COUNT DISTINCT'; target=['COUNT DISTINCT']
            elif mode=='wrong_binding':
                rs=rows(ww/'data/corrections.jsonl')
                for r in rs:
                    if r['type']=='alias_add' and r['target_entry']=='fn.COUNT': r['target_entry']='fn.SUM'
                wr(ww/'data/corrections.jsonl',rs); expect='probe COUNT DISTINCT'; target=['COUNT DISTINCT']; unsafe='fn.SUM'
            elif mode=='doc_to_behavior':
                rs=rows(wb/'data/catalog.jsonl'); e=next(x for x in rs if x['id']=='fn.SUBSTRING'); e['verification']='behavior'; wr(wb/'data/catalog.jsonl',rs); expect='function layer fn.SUBSTRING'; target=['SUBSTRING']; unsafe='behavior'
            elif mode=='wrong_help_link':
                rs=rows(ww/'data/help-map.jsonl'); h=next(x for x in rs if x['help_id']==417); h['secondary_links']=['fn.SUM']; h['proposed_links']=['fn.SUM']; wr(ww/'data/help-map.jsonl',rs); expect='help 417 secondary_links mismatch'; target=['--help-topic','417']; unsafe='fn.SUM'
            elif mode=='help81_links':
                rs=rows(ww/'data/help-map.jsonl'); h=next(x for x in rs if x['help_id']==81); h['primary_links']=['fn.SUM']; wr(ww/'data/help-map.jsonl',rs); expect='help 81 primary_links mismatch'; target=['--help-topic','81']; unsafe='fn.SUM'
            elif mode=='help81_node':
                rs=rows(ww/'data/help-map.jsonl'); h=next(x for x in rs if x['help_id']==81); h['manual_node']='MISSING_8022'; wr(ww/'data/help-map.jsonl',rs); expect='help 81 manual_node mismatch'; target=['--help-topic','81']; unsafe='MISSING_8022'
            elif mode=='help81_evidence':
                rs=rows(ww/'data/help-map.jsonl'); h=next(x for x in rs if x['help_id']==81); h['evidence_level']='behavior'; wr(ww/'data/help-map.jsonl',rs); expect='help 81 evidence_level mismatch'; target=['--help-topic','81']; unsafe='behavior'
            elif mode=='same_name_misbind':
                rs=rows(ww/'data/help-map.jsonl'); h=next(x for x in rs if x['help_id']==120); h['primary_links']=['15.1-TRUNCATE-TABLE']; wr(ww/'data/help-map.jsonl',rs); expect='help 120 primary_links mismatch'; target=['--help-topic','120']; unsafe='15.1-TRUNCATE-TABLE'
            elif mode=='excluded_behavior':
                rs=rows(ww/'data/sections.jsonl'); s=next(x for x in rs if x['node']=='invisible-columns'); s['w00_linked']=['15.1-CREATE-TABLE']; s['direct_entry_ids']=['15.1-CREATE-TABLE']; wr(ww/'data/sections.jsonl',rs); expect='section invisible-columns W00 links differ'; target=['--section','15.1.20.10','--full']; unsafe='branches'
            elif mode=='secondary':
                rs=rows(ww/'data/corrections.jsonl'); c=next(x for x in rs if x['id']=='corr.help.417'); c['add']['links']=['fn.SUM']; wr(ww/'data/corrections.jsonl',rs); expect='correction corr.help.417 links'; target=['--id','fn.SUM']; unsafe='417'
            elif mode=='excluded_version':
                rs=rows(wb/'data/catalog.jsonl'); e=next(x for x in rs if x['id']=='excluded.15.1.20.10'); e['detail']['introduced']='8.0.99'; wr(wb/'data/catalog.jsonl',rs); expect='excluded excluded.15.1.20.10 introduced mismatch'; target=['--section','15.1.20.10','--full']; unsafe='8.0.99'
            elif mode=='excluded_source':
                rs=rows(wb/'data/catalog.jsonl'); e=next(x for x in rs if x['id']=='excluded.15.1.20.10'); e['detail']['source']='https://example.invalid/x'; wr(wb/'data/catalog.jsonl',rs); expect='excluded excluded.15.1.20.10 source mismatch'; target=['--section','15.1.20.10','--full']; unsafe='example.invalid'
            vc,vo,ve=run(base,str(ww/'tools/verify_w01.py'),'--breadth',str(wb),'--w01',str(ww),'--out',str(base/'verify.json'),'--root',str(ROOT),'--quiet')
            try: errs=json.loads((base/'verify.json').read_text()).get('errors',[])
            except Exception: errs=[ve[-200:]]
            tc,tj,to=lk(*target) if target else (None,None,None); ctrl=control()
            extra_ok=True; extra_info={}
            if mode=='excluded_behavior':
                try: td=json.loads(to)
                except Exception: td={}
                query_ok=(tc==0 and td.get('entries')==[] and td.get('related_entries')==[] and '"branches"' not in to and '15.1-CREATE-TABLE' not in json.dumps(td.get('entries') or [],ensure_ascii=False))
                forged=False
            elif mode=='secondary':
                try: td=json.loads(to)
                except Exception: td={}
                rev=(td.get('items') or [{}])[0].get('w01',{}).get('help_secondary')
                c417,d417,_=lk('--help-topic','417'); ccount,dcount,_=lk('--id','fn.COUNT'); cname,dname,_=lk('COUNT DISTINCT')
                hh=dname.get('help_hits') or []
                extra_info={'fn_sum_reverse':rev,'help417_exit':c417,'help417_entries':[e['id'] for e in d417.get('entries',[])],'fn_count_reverse':(dcount.get('items') or [{}])[0].get('w01',{}).get('help_secondary'),'name_help_hits':[{'help_id':h.get('help_id'),'secondary_links':h.get('secondary_links')} for h in hh]}
                extra_ok=(rev==[] and c417==0 and extra_info['help417_entries']==['fn.COUNT'] and 417 in (extra_info['fn_count_reverse'] or []) and any(h.get('help_id')==417 and h.get('secondary_links')==['fn.COUNT'] for h in hh) and all('fn.SUM' not in json.dumps(h) for h in hh))
                forged=bool(td.get('items')) and rev is None
                query_ok=(tc==0 and extra_ok)
            elif mode in ('excluded_version','excluded_source'):
                try: td=json.loads(to)
                except Exception: td={}
                forged=bool(td.get('entries')) or tc==0
                query_ok=(tc!=0 and 'error' in td and not td.get('entries') and unsafe not in to)
            elif tc is not None:
                try: td=json.loads(to)
                except Exception: td={}
                forged=bool(td.get('entries')) or tc==0
                query_ok=(tc!=0 and 'error' in td and not td.get('entries') and (unsafe is None or unsafe not in to or mode in ('doc_to_behavior','help81_evidence')))
            else:
                query_ok=True; forged=False
            ok=(vc!=0 and any(expect in e for e in errs) and ctrl['exit']==0 and ctrl['count']==1 and query_ok)
            out[mode]={'verify_exit':vc,'errors':errs[:8],'verify_stderr':ve[-300:],'expected_fragment':expect,'target_query':{'args':target,'exit':tc,'has_entries':bool(json.loads(to).get('entries')) if tc is not None and to and to.strip().startswith('{') else None,'error':json.loads(to).get('error') if tc is not None and to and to.strip().startswith('{') else None,'unsafe_present':(unsafe in to) if unsafe and to else None},'extra':extra_info,'control':ctrl,'rejected':ok}
            print(mode,{'verify_exit':vc,'errors':len(errs),'target_exit':tc,'control':ctrl['count'],'rejected':ok},flush=True)
        for m in ['missing_alias','wrong_binding','doc_to_behavior','wrong_help_link','help81_links','help81_node','help81_evidence','same_name_misbind','excluded_behavior','secondary','excluded_version','excluded_source']: case(m)
    (W/'logs/negative.json').write_text(json.dumps({'cases':out,'all_rejected':all(v['rejected'] for v in out.values()),'method':'disposable copies; W00 data read-only copy; official read-only symlink; W01R2 tools/data copied; no database'},ensure_ascii=False,indent=2)+'\n')
    if not all(v['rejected'] for v in out.values()): raise SystemExit(1)
    print('PASS: 12/12 W01R2 negatives rejected; ABS control normal')
if __name__=='__main__': main()
