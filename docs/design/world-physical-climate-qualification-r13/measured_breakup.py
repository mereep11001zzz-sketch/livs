"""Physical lab comparison, not an independent fit or natural-cloud validation.
Source: Grzegorczyk et al. 2023, https://doi.org/10.5194/acp-23-13505-2023
9 rows numeric subset of CC BY 4.0 table via Zenodo public web-rendered CSV
https://zenodo.org/records/8348271/files/Graupel_graupel_number_CKE_mass_size.csv?download=1.
Raw download denied 403: rows copied from web-indexed content, no claim file checksum.
"""
import csv,json,math,numpy as np
from scipy.special import ndtr
from ice_model import cke
A=1.9e8;C=1e8;gamma=.78
def pred(K,D,area_factor=1.): 
 a=math.pi*D**2*A*area_factor
 return -a*math.expm1(-(C*K/a)**gamma)
def calc():
 rows=[]
 for r in csv.DictReader(open('measured-graupel.csv')):
  x={k:(v if k=='experiment' else float(v)) for k,v in r.items()}
  K=x['energy_J'];D=min(x['D1_mm'],x['D2_mm'])*1e-3
  # Published coefficients; nominal 2 mm reference and measured D sensitivity.
  n=pred(K,D);n0=pred(K,.002);lo=pred(max(0,K-x['energy_error_J']),D);hi=pred(K+x['energy_error_J'],D)
  # R12 2->3 always upper bound three products (not same as measured secondary fragments);
  # cannot produce >3 fragments in one event, regardless of speed.
  x.update(D_small=D,published_fit_measuredD=n,published_fit_nominalD=n0,projected_area_sensitivity=pred(K,D,.25),fit_min_cke=lo,fit_max_cke=hi,
    cke_recomputed=cke(x['m1_kg'],x['m2_kg'],x['impact_speed_m_s']),r12_max_products=3,relative_error_measuredD=abs(n-x['count'])/x['count'],relative_error_nominalD=abs(n0-x['count'])/x['count'],
    measured_interval_intersects_fit_interval=bool(max(lo,x['count']-x['count_error'])<=min(hi,x['count']+x['count_error'])))
  # Published fragment size PDF (log D in micrometres, mu=4.86 sigma=.69).
  # Compute exact truncated moments, using detection floor 25um and max small
  # parent diameter; outside probability is reported NOT artificially renormalized.
  # Density and fracture work are separate sensitivities, not measured.
  mu=4.86;sig=.69;low=25.;high=D*1e6
  def moment(k):
   return math.exp(k*mu+.5*k*k*sig*sig)*(ndtr((math.log(high)-mu-k*sig*sig)/sig)-ndtr((math.log(low)-mu-k*sig*sig)/sig))
  x['fsd_supported_probability']=moment(0)
  sens=[]
  for rho in (50.,100.,334.,917.):
   fragment_mass_per_expected_count=math.pi/6*rho*moment(3)*1e-18
   # total fragment mass demand from the original fit; no silently normalized mass.
   mass=n*fragment_mass_per_expected_count
   for W in (.05,.3):
    work=n*(math.pi/2)*moment(2)*1e-12*W
    sens.append(dict(rho=rho,W=W,expected_fragment_mass=mass,small_parent_mass=min(x['m1_kg'],x['m2_kg']),mass_fraction=mass/min(x['m1_kg'],x['m2_kg']),work_fraction=work/K,within_mass=bool(mass<=min(x['m1_kg'],x['m2_kg'])),within_total_energy=bool(work<=K)))
  x['sensitivity']=sens;rows.append(x)
 return rows
if __name__=='__main__':
 r=calc();json.dump(r,open('measured-breakup-results.json','w'),indent=2)
 print([(x['experiment'],x['count'],round(x['published_fit_measuredD'],2),round(x['published_fit_nominalD'],2)) for x in r])
 print('mean abs relative error',np.mean([x['relative_error_measuredD'] for x in r]),np.mean([x['relative_error_nominalD'] for x in r]),'interval overlap',sum(x['measured_interval_intersects_fit_interval'] for x in r),'budget cases',sum(y['within_total_energy'] and y['within_mass'] for x in r for y in x['sensitivity']))
