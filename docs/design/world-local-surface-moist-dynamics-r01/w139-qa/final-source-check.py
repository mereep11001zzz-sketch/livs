D=ROOT/'w139-district';F=ROOT/'w139-food';H=ROOT/'w139-hydro'
old=read(P/'expiry-pre-fix.json');new=read(P/'expiry-final.json')
ck('district historical expiry evidence exact original old source SHA',old['ledger']['source_sha256']=='db5ceaea31f98b798dd9860b417b36286d04c3e0f191775eced3b9ce45f991c4' and old['ledger']['occurrences']==41 and old['ledger']['distinct_lots']==9 and old['ledger']['grams']==1744)
ck('district REJECTED historical pre-fix expiry before correction',old['ledger']['occurrences']==0,{'scope':'rejected original ledger, NOT corrected candidate','occurrences':41,'grams':1744})
for k,v in new.items():ck('district CORRECTED exact '+k+' and zero expired pieces',sha(D/(k+'.csv.gz'))==v['source_sha256'] and v['occurrences']==0 and v['grams']==0)
offrows=rows(D/'offsets.csv');J=read(D/'offsets.json');
for s in J['summary']:
 a=[r for r in offrows if int(r['offset'])==s['offset']];ck('district offset'+str(s['offset'])+' fairness summary independently',len(a)==8 and len({r['actor'] for r in a})==8 and sum(int(r['total']) for r in a)==s['total'] and min(int(r['total']) for r in a)==s['min_person'] and max(int(r['total']) for r in a)==s['max_person'] and min(int(r['worst7']) for r in a)==s['worst_rolling7'] and max(int(r['longest_consecutive_missed_meals']) for r in a)==s['max_missed_streak'] and sum(int(r['zero_days']) for r in a)==s['zero_persondays'])
ck('food quality gate no climate capacity proof',all(r['eligible_for_capacity_proof']=='False' and r['actual_climate_adopted']=='False' and r['rights_verified']=='False' for r in rows(F/'climate-quality-gate.csv')))
