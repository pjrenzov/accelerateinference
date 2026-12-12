"""Verify matching replay and quantify ordinary monitoring differences."""
from pathlib import Path
import collections,csv,json,statistics,hashlib
from analyze import j,jl,write_csv
R=Path(__file__).resolve().parent.parent
def compare():
    root=R/'results'; grouped=collections.defaultdict(list); rows=[]
    for f in sorted((root/'baseline').glob('*/summary.json')):
        b=j(f); other=root/'profile'/f.parent.name
        if not (other/'summary.json').exists():continue
        p=j(other/'summary.json')
        bp=(f.parent/'plan.json').read_bytes(); pp=(other/'plan.json').read_bytes()
        assert bp==pp,f'plan mismatch: {f.parent.name}'
        br={x['id']:x for x in jl(f.parent/'requests.jsonl')}; pr={x['id']:x for x in jl(other/'requests.jsonl')}
        assert br.keys()==pr.keys()
        both=[rid for rid in br if br[rid]['status']==pr[rid]['status']=='ok']
        token_mismatch=sum(any(br[rid]['usage'][k]!=pr[rid]['usage'][k] for k in ('prompt_tokens','completion_tokens')) for rid in both)
        row=dict(stage=p['stage'],rate=p['rate'],arrivals=p['n'],plan_sha256=hashlib.sha256(bp).hexdigest(),paired_completions=len(both),paired_token_count_mismatches=token_mismatch)
        for key in ('tt95','e2e50','completed_rps','missed','errors','timeout','tokens_per_s'):
            row['base_'+key]=b[key]; row['prof_'+key]=p[key]
        if b['e2e50'] and p['e2e50']: row['e2e50_diff_pct']=100*(p['e2e50']/b['e2e50']-1)
        if both:
            diff=[(pr[k]['end']-pr[k]['sent'])-(br[k]['end']-br[k]['sent']) for k in both]
            row['paired_median_e2e_diff_s']=statistics.median(diff)
        rows.append(row)
        if p['stage'].startswith('short') and b['passed'] and p['passed']:
            grouped[p['rate']].append(row)
    write_csv(R/'matched-replays.csv',rows)
    common=[r for r,g in grouped.items() if len(g)>=2]
    if not common:return
    # The lowest common steady rate is least affected by the onset of backlog.
    group=grouped[min(common)]
    result={'rate':min(common),'stages':[r['stage'] for r in group]}
    for metric in ('e2e50','tt95','completed_rps'):
        bv=[r['base_'+metric] for r in group]; pv=[r['prof_'+metric] for r in group]
        result[metric]={'base':bv,'profile':pv,'difference_pct':100*(statistics.mean(pv)/statistics.mean(bv)-1),
            'largest_within_image_repeat_spread_pct':max(100*(max(v)-min(v))/statistics.mean(v) for v in (bv,pv))}
    (R/'steady-overhead.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':compare()
