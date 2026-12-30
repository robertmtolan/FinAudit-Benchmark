#!/usr/bin/env python3
"""Write results/v094_regrade/metrics_v093_to_v094.csv (every metric in the v093, v094_labels and v094 states) from v094_results.json."""
import json, csv
R=json.load(open('results/v094_regrade/v094_results.json'))
S=('v093','v094_labels','v094'); rows=[]
def add(sec,name,vals):
    rows.append({'section':sec,'metric':name,**{s:json.dumps(v) if isinstance(v,list) else v for s,v in zip(S,vals)}})
models=sorted({k.split('|')[0] for k in R['step2']})
for m in models:
    for f in ('n','pja_complete_pairs','va','va_wilson','pja','pja_wilson','ans_va','abstain_u','cit_ans','sfr','sfr_k','lar','ifr'):
        add('sweep',f'{m} {f}',[R['step2'][f'{m}|{s}'][f] for s in S])
for f in ('va','pja','sfr'):
    add('sweep_range',f'{f} range',[[min(R['step2'][f'{m}|{s}'][f] for m in models),max(R['step2'][f'{m}|{s}'][f] for m in models)] for s in S])
add('sweep_total','silent failures',[sum(R['step2'][f'{m}|{s}']['sfr_k'] for m in models) for s in S])
add('sweep_total','scored item-runs',[sum(R['step2'][f'{m}|{s}']['n'] for m in models) for s in S])
for k in sorted({k.split('|',1)[1] for k in R['modes']}):
    for f in ('va','pja','sfr','lar','complete_pairs'):
        add('modes',f'{k} {f}',[R['modes'].get(f'{s}|{k}',{}).get(f) for s in S])
for k in R['multiseed']['v093']['aggregate']:
    for f in ('va','pja','ans_va','abstain_u','sfr','ifr'):
        add('ablation_levels',f'{k} {f} mean±std',[[R['multiseed'][s]['aggregate'][k][f]['mean'],R['multiseed'][s]['aggregate'][k][f]['std']] for s in S])
for k in R['multiseed']['v093']['deltas']:
    for f in ('per_seed_va','mean_va','pooled_va','pooled_va_ci','pooled_pja','pooled_pja_ci','pooled_sfr','pooled_sfr_ci'):
        add('ablation_deltas',f'{k} {f}',[R['multiseed'][s]['deltas'][k][f] for s in S])
for m in R['multiseed']['v093']['seed42']:
    add('seed42',f'{m} both-text_only va',[round(R['multiseed'][s]['seed42'][m]['both']['va']-R['multiseed'][s]['seed42'][m]['text_only']['va'],2) for s in S])
    add('seed42',f'{m} both-text_only ci',[R['multiseed'][s]['seed42'][m]['both-text_only']['d_va_ci'] for s in S])
    add('seed42',f'{m} n',[R['multiseed'][s]['seed42'][m]['both']['n'] for s in S])
for m in R['multiseed']['v093']['rerun_agreement']:
    add('rerun',f'{m} agreement',[[R['multiseed'][s]['rerun_agreement'][m]['agreement_pct'],R['multiseed'][s]['rerun_agreement'][m]['shared_item_runs']] for s in S])
add('ablation','items per draw',[R['multiseed'][s]['items_per_draw'] for s in S])
w=csv.DictWriter(open('results/v094_regrade/metrics_v093_to_v094.csv','w',newline=''),fieldnames=['section','metric',*S]); w.writeheader(); w.writerows(rows)
print(f"wrote {len(rows)} rows")
