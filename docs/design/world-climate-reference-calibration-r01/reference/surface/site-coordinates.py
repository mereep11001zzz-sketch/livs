#!/usr/bin/env python3
import json,math,sys
from pathlib import Path
anchors=[('C1-S',82,21),('C1-P',82,38),('C1-I',131.4,34.5181),('C1-N',100,61),('C2-M',20.52,51.26),('C2-S',22,38),('C3-T',7.8,6.51),('C3-D',8,24),('C3-S',20,-24),('C4-P',-100,43),('C4-W',-118,49),('C5-T',-56.64,-10.99),('C5-S',-63,-38),('C6-D',82,-27),('C6-E',102,-26),('C7-I',-6,-85.815),('C7-C',60,-63)]
def source(lon,lat,shift=False):
 x=lon/180;y=math.sin(math.radians(lat))
 if shift: x=(x+2*475/3000+1)%2-1;y=y+2*32/1500
 a=(x+.035*math.sin(math.pi*y*1.4)+.035*math.cos(math.pi*x-y*2)*(1-y*y)+.009*math.sin(3*math.pi*x+y*2)*(1-y*y)+1)%2-1
 b=y+(1-y*y)*(.038*math.sin(math.pi*x+y*1.5)-.025*math.cos(2*math.pi*x-y*2)+.008*math.sin(3*math.pi*x+y*2))
 return [a*180,math.degrees(math.asin(b))]
sites=[]
for k,x,y in anchors:sites.append(dict(id=k,kind='W110_fixed_anchor_R03_continuous_source',livs_lon_lat=[x,y],earth_lon_lat=source(x,y,k.startswith('C6')),R04_C6_inverse_shift=k.startswith('C6')))
# Five local geographic motifs (not R03-warped country centroids or proposed capital positions).
for k,lo,la,label in [('ARE',54.38,24.45,'Abu Dhabi'),('QAT',51.53,25.29,'Doha'),('KWT',47.98,29.38,'Kuwait City'),('OMN',58.41,23.61,'Muscat'),('PSX',35.14,31.73,'Battir')]:
 sites.append(dict(id=k,kind='Earth_geographic_motif',earth_lon_lat=[lo,la],label=label,livs_lon_lat=None,approximate_reference_coordinate=True))
# Additional contrast, only auxiliary not replacing the five.
sites.append(dict(id='OMN-DHOFAR',kind='supplementary_Earth_geographic_motif',earth_lon_lat=[54.10,17.02],label='Salalah (Dhofar coast)',livs_lon_lat=None,approximate_reference_coordinate=True))
Path(sys.argv[1] if len(sys.argv)>1 else 'sites.json').write_text(json.dumps(sites,indent=2)+'\n')
