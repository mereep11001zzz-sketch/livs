"""DV01 F01. Axial body profiles and standing-to-A deformation, in mm."""
import numpy as np
from field import curve, g, gate, sq, loft, cut, union, shell, grid
from portrait import neck, HEAD_ADVANCE

# z, lateral half breadth, depth of lateral point, anterior, posterior, exponent.
TRUNK = curve([
    (834,8,17,30,6,2.), (841,36,13,45,-22,2.1),
    (858,83,7,82,-63,2.25), (882,135,-5,95,-98,2.35),
    (909,157,-5,100,-110,2.32), (937,156,-3,104,-106,2.26),
    (965,145,0,106,-99,2.22), (990,134,4,103,-93,2.15),
    (1012,125,7,101,-87,2.08), (1049,110.6,9,97,-78,2.07),
    (1085,102.3,10,96,-75,2.05), (1106,102.31,9.9,96,-76,2.075),
    (1146,109.5,7,96,-85,2.14), (1190,121.6,3,96,-95,2.23),
    (1236,125.4,-2,99,-103,2.29), (1280,124.8,-5,96,-102,2.29),
    (1313,126,-6,87.3,-97,2.27), (1339,134.2,-6,79,-90,2.29),
    (1359,145.2,-6,69,-82,2.29), (1373,135.6,-5,59,-75,2.3),
    (1384,104,-3,46,-69,2.22), (1396,79.2,-1,40,-65,2.19),
    (1408,58,-1,30,-56,2.14), (1423,40,0,21,-43,2.),
    (1436,24,0,11,-27,2.0),
], False)

# z, lateral centre, anterior centre, lateral radius, anterior radius, back radius
ARM = curve([
    (831,247.5,38,21,29,29), (848,247,34,20.5,27.3,27.3),
    (868,245,29,19.9,26.8,26.7), (891,242,23,22.3,28,28),
    (932,234.5,13,28.1,31.2,32.1), (971,224.6,3,35,37.6,37.8),
    (1011,213,-7,40.6,42.2,41), (1039,205,-13,42.3,41.3,41.9),
    (1066,198,-16,42.09,38.5,41.5), (1087,192.4,-18,38.66,36.3,41.2),
    (1102,188.8,-18,36.45,36.7,40.0), (1135,181.1,-14,38.56,39.4,45),
    (1176,171.8,-10,39.5,45.9,49.6), (1207,169.4,-7.4,40.23,47.86,50.9),
    (1238,167.02,-5.51,39.39,48.47,50.88), (1260,164.4,-4.36,41.43,51.62,53.02),
    (1288,161.2,-4,44.2,55.84,57.81), (1312,156.6,-4,46.4,57,58.43),
    (1335,149.8,-5,45.2,51.6,52.3), (1357,143.2,-5,38.5,39,42),
    (1370,140.4,-6,26.6,26.2,30.2), (1377,138.6,-7,13.4,13.2,15.1),
    (1380,138,-7,3,3,3),
],False)
LEG = curve([
    (60,126,0,29.1,36,38), (89,126,0,31.5,34.2,39.4),
    (115,125.3,-.5,29.7,33,37), (139,124.6,-2.5,29.45,33.1,36.87),
    (162,124,-4.6,31.8,34.5,40.8), (196,123.1,-8.5,36.8,38.4,48.1),
    (240,122.2,-10.8,44.5,44.1,57.4), (283,121,-10.1,54.6,48.7,66.8),
    (322,119,-6.4,60.3,50.2,74.3), (363,116.3,-.8,63.2,52.3,75.9),
    (394,114,4.9,61.2,52.1,72.3), (431,111,11.8,55.4,51.1,63.6),
    (463,107.9,17.1,51.3,50.3,55.48), (491,101.1,22,53.1,51.4,50.7),
    (512,96,25.3,54.8,52.5,50.74), (536,91.6,27.7,57.2,53.2,53.61),
    (556,89.7,27.8,58.9,55.7,55.63), (579,89.3,26.3,60.6,60.7,59.74),
    (610,89.5,23.2,63.1,70.1,65), (654,90,19,68.1,79,76.7),
    (710,91.6,12,76.5,86.6,89.7), (765,92.6,5.8,83.3,91.6,100.2),
    (813,93,-2,88.6,92.9,109), (848,91.2,-8.6,88.2,92.8,118.6),
    (878,90.4,-12.7,85.35,91.8,124), (903,90,-15.5,78.2,88.6,119.6),
    (929,89,-16.1,66.5,82.9,105.6), (961,89.1,-14,52.4,70.8,81),
    (986,90,-8.2,33.1,45.8,55), (1009,90,-6,10,14,16)
],False)


def trunk(x,y,z):
    a = np.sqrt(x*x+129.0)
    w,c,f,b,p = TRUNK(z)
    # Ribcage with a unified modest chest plane and a shallow central valley.
    front = 27.37*g((a-51.4+.07*(z-1233))/63.2, (z-1238)/55.7)
    front += 8.96*g((a-71.4+.13*(z-1227))/49.6, (z-1231)/36.3)
    front += 7.21*g((a-70.7+.17*(z-1275))/48.7,(z-1272)/54.6)
    front -= 4.8*g(a/22.6,(z-1273)/63.3)
    front -= 2.53*g((a-61.8)/50.3,(z-1192-.10*(a-55))/11.5)
    # Deltopectoral line, collarbone and sternal notch.
    clav = 1366.5 + 11.37*gate(a,0,50) - 4.1*gate(a,60,111)+1.9*gate(a,115,144)
    front += 6.24*g((z-clav)/7.34)*gate(a,5,25)*gate(a,154,111)
    front -= 5.74*g((a-91.4)/41.2, (z-clav-12.6)/12.1)
    front -= 3.86*g(a/14.6,(z-1372.5)/13.4)
    front -= 2.43*g((a-110.1-.21*(z-1297))/10.6,(z-1301)/48.7)
    front += 3.88*g((a-116.2+.27*(z-1277))/13.4,(z-1273)/42.1)
    # Abdomen and anterior pelvic transition. No intimate anatomy.
    front -= 1.8*g(a/10.1,(z-1127)/90.3)
    front += 3.2*g((a-34.2)/29.8,(z-1105)/102)
    front -= 2.34*g((a-59.4-.129*(z-1108))/10.5,(z-1105)/80)
    front -= 3.18*g(a/5.7,(z-1043.3)/8.84)
    front += 2.7*g((a-41.2)/52,(z-990)/36)
    front += 3.77*g((a-103.3)/19.4,(z-980.3-.19*(a-99))/20.4)
    front -= 3.57*g((a-91-.89*(z-944))/13.47,(z-946)/47.8)
    # Upper and lower back with restrained scapular and lumbar relief.
    back = 4.64*g(a/14,(z-1242)/174)
    back -= 3.93*g((a-27)/15.8,(z-1135)/162)
    back -= 5.75*g((a-76.6-.31*(z-1283))/35.5,(z-1289)/66)
    back += 3.15*g((a-53.7-.26*(z-1288))/12.4,(z-1274)/48)
    back += 2.18*g((a-51.1)/12.5,(z-982)/10.3)
    back += 4.62*g(a/24,(z-962)/81)
    yv = y-c-front*gate(y,19,65)-back*gate(y,-21,-61)
    return cut(loft(x,yv,w,np.where(y>c,f-c,c-b),p),834.9-z,6.1)


def arm(x,y,z):
    a = np.abs(x)
    # The deltoid wraps obliquely onto the humerus. Relax the turn on
    # the back and leave the acromion and elbow at their design heights.
    shape = z - gate(z,1166,1222)*gate(z,1345,1292)*(
        .191*np.clip(y+5.,-57.,57.)-.319*np.clip(a-160.,-35.,42.))
    cx,cy,rx,rf,rb = ARM(shape)
    u,v = a-cx,y-cy
    # Deltoid cap, anterior and posterior upper arm, elbow and radial line.
    outer = 2.69*g((shape-1300)/46.9) - .96*g((shape-1234)/25.1)
    outer += 1.07*g((z-1053)/21)
    outer += 2.39*g((z-856)/8.9)
    inner = 2.42*g((z-1104)/20.) - 2.35*g((z-1140)/27.)
    w = rx + outer*gate(u,0,25) + inner*gate(u,-5,-31)
    front = 4.46*g((u+7.8-.18*(z-1195))/25.7,(z-1185)/64.8)
    front -= 2.51*g((u-10.37+.449*(z-1223))/8.87,(z-1226)/37.6)
    front += 2.85*g((u-13.13+.311*(z-1275))/20.5,(z-1275)/57.2)
    front -= 4.21*g(u/26.,(z-1093-.16*u)/11.3)
    front += 2.92*g((u-11.4-.13*(z-1037))/20.8,(z-1042)/57)
    front -= 2.14*g((u+4.6-.29*(z-1048))/7.4,(z-1043)/40)
    front += 1.86*g((u+7.3)/8.2,(z-914)/85)
    back = 3.14*g((u+2.81)/24.,(z-1188)/60.)
    back += 2.47*g((u-20.1+.398*(z-1257.))/17.56,(z-1261.)/53.5)
    back += 4.54*g((u-4.85)/13.1,(z-1093.5)/17)
    back += 1.88*g((u-12.5)/11.1,(z-966)/48.4)
    vv = v-front*gate(v,0,27)+back*gate(v,0,-29)
    d = loft(u,vv,w,rb+(rf-rb)*gate(v,-12.,12.),2.11,w)
    return cut(d,z-1379.5,4.74)


def leg(x,y,z):
    a = np.abs(x)
    cx,cy,r,rf,rb = LEG(z)
    u,v = a-cx,y-cy
    # Unequal medial and lateral muscle bellies, knee condyles, malleoli.
    outer = 2.53*g((z-649)/76) + 1.81*g((z-901)/37)
    outer -= 1.7*g((z-564)/24.8)
    outer += 2.4*g((z-509)/14.3) - 1.15*g((z-473)/19.6)
    outer += 3.52*g((z-373)/62.) + 3.53*g((z-668)/80.1)
    outer += 3.21*g((z-74.)/16.6)
    inner = 4.37*g((z-587)/40.9) - 1.4*g((z-549)/14.5) + 1.31*g((z-666)/70.8)
    inner += 2.11*g((z-525)/17.6) + 3.5*g((z-341)/52)
    inner += 3.97*g((z-95)/14.4)
    rx = r + outer*gate(u,0,32) + inner*gate(u,0,-35)
    # Anterior planes: sartorial transition, quadriceps envelope and patella.
    front = 8.94*g((u-7.4-.154*(z-676))/36.4,(z-703)/98.)
    front += 5.06*g((u-39.8-.12*(z-652))/26.8,(z-677)/77.3)
    front -= 3.62*g((u-27.8-.171*(z-672))/13.7,(z-669)/72)
    front -= 3.25*g((u+22.4-.24*(z-661))/14.8,(z-727)/101.)
    front += 6.46*g((u+31.3+.22*(z-600))/23.6,(z-591.7)/45.5)
    front += 7.06*g((u+1.4)/23.2,(z-531.5)/23.3)
    front -= 3.18*g((u+22)/9.72,(z-519.9)/20.6)
    front -= 2.46*g((u-21.2)/8.45,(z-509.6)/18.8)
    front += 3.62*g((u+1.31)/12.32,(z-488)/27.3)
    front += 2.51*g((u+4.45+.037*(z-370))/11.3,(z-354.9)/116.4)
    front += 1.61*g((u-16.12-.061*(z-354))/15.79,(z-354)/100.)
    front += 1.85*g((u+6.6)/6.27,(z-117)/61.3)
    # Posterior thigh, popliteal surface, split calf and calcaneal tendon.
    back = 6.32*g((u+23.1)/42.4,(z-852)/76.8)
    back -= 4.11*g((z-793.1+.169*u)/20.7,(u+8.7)/55.6)
    back += 6.76*g((u-20.7)/35.1,(z-691)/76.1)
    back += 6.72*g((u+26.8)/30.1,(z-653.4)/94.1)
    back += 8.62*g(u/42.7,(z-512.)/56.84)
    back -= 4.27*g((u-2.1)/27.5,(z-519.1)/38.4)
    back += 6.98*g((u-29.7)/22.4,(z-391)/48.7)
    back += 8.31*g((u+20.7)/29.6,(z-353.3)/58.2)
    back -= 2.26*g((u-4.6)/10.6,(z-374)/54.3)
    back += 3.28*g((u+1.5)/9.6,(z-141.3)/75.5)
    back += 6.81*g(u/18.9,(z-63.)/27.7) + 3.22*g(u/14.3,(z-96.)/46.9)
    vv = v-front*gate(v,11.,48.)+back*gate(v,-7.,-42.)
    d = loft(u,vv,rx,rb+(rf-rb)*gate(v,-14.,14.),2.07,rx)
    return cut(d,z-1003.,9.3)


def core(x,y,z):
    # Loft junctions are blended before extraction, not intersecting meshes.
    d = trunk(x,y,z)
    d = np.where(z<815, np.maximum(830-z,d), d)
    if z.min()<1030:
        d = union(d,leg(x,y,z), 10.1+gate(z,815,894)*23.2)
    if z.max()>1258:
        n = cut(neck(x,y,z),1287-z,27.)
        d = union(cut(d,z-1414.3,14.),n,1.+24.7*gate(z,1411,1375))
    if z.max()>832:
        ar = cut(arm(x,y,z),839-z,18.)
        d = union(d,ar,2.+gate(z,1193,1308)*24.8+gate(z,1322,1370)*9.81)
    return d


def axial(step=3.65):
    half = grid(0,36,2.65,145,step,289,step*.906)
    x = np.r_[-half[:0:-1],half]
    y = grid(-178,165,step)
    z = grid(150,496,step,562,step*.85,827,step,854,step*.77,889,step*.77,
             1126,step,1390,step*.854,1418,step*.70)
    p,t = shell(x,y,z,core)
    wrist_cap = (np.abs(p[:,0])>197) & (p[:,2]<853.999)
    t = t[~np.any(wrist_cap[t],axis=1)]
    take, idx = np.unique(t,return_inverse=True)
    return p[take],idx.reshape(-1,3)


POSE_BAND = curve([
    (638,187.,198.), (890,185.,198.), (933,169.,196.), (963,154.,181.),
    (1001,141.,167.), (1048,123.,155.), (1091,114.,149.), (1142,114.,139.),
    (1172,118.,133.), (1190,123.,129.9), (1200,124.,129.), (1210,124.6,129.5),
    (1225,122.1,135.5), (1250,107.,151.), (1280,91.,173.), (1310,77.,199.),
    (1340,70.,227.), (1416,68.,240.)
],False)


def weights_A(p):
    # The torso side and the inner arm receive separate support around the axilla.
    x,y,z = p.T
    a = np.abs(x)
    lo,hi = POSE_BAND(z)
    return gate(a,lo,hi)*gate(z,611,654)*gate(z,1454,1377)


# Sagittal balance. Keep the heel and ankle datum fixed while the knees,
# pelvis and thorax settle over the supporting feet. The forearm follows a
# slightly different path. Values between the R02 and R03 references remain
# a proposed posture, not a thickness inferred from a garment silhouette.
POSTURE = curve([
    (0,0.,0.), (175,0.,0.), (314,-1.4,0.), (404,1.4,0.),
    (528,11.96,0.), (649,14.83,22.35), (773,17.85,22.35),
    (852,20.26,20.98), (917,21.33,16.47), (1008,21.79,12.26),
    (1089,21.23,9.47), (1178,22.63,6.84), (1300,21.76,3.27),
    (1355,19.71,5.53), (1417,15.86,15.86), (1442,HEAD_ADVANCE,HEAD_ADVANCE),
    (1700,HEAD_ADVANCE,HEAD_ADVANCE)
],False)


def relaxed(p):
    # A small difference in forearm abduction places the two resting
    # wrists at unequal distances from the hips in the adopted drawing.
    q = p.copy()
    x,y,z = p.T
    w = weights_A(p)*gate(z,1135.,844.)
    q[:,0] -= np.where(x<0.,6.71,1.93)*w
    trunk,arm = POSTURE(z)
    # Blend without folding the shoulder or moving one side of a seam.
    arm_weight = weights_A(p)
    a = np.abs(x)
    deltoid = gate(a,83.,184.)*gate(z,1410.,1358.)
    w = gate(z,1132.,1260.)
    arm_weight = arm_weight*(1.-w)+w*deltoid
    q[:,1] += trunk+(arm-trunk)*arm_weight
    return q


def diffuse_A(p,t):
    # Smooth only across the actual shoulder surface, never across the air gap.
    from field import adjacency
    w = weights_A(p)
    a,y,z = p.T
    region = (np.abs(a)>26)&(z>1100)&(z<1450)
    sub = t[region[t].all(axis=1)]
    ids, local = np.unique(sub,return_inverse=True)
    A = adjacency(p[ids],local.reshape(-1,3))
    norm = 1./A.sum(axis=1).A.ravel()
    u = w[ids]
    scale = .64*gate(z[ids],1120,1170)*gate(z[ids],1442,1372)
    scale *= gate(np.abs(a[ids]),37,86)
    for i in range(112):
        u += scale*((A@u)*norm-u)
    # Distribute anterior rib movement more broadly below the armhole.
    x = np.abs(a[ids])
    free = gate(x,124.8,128.55) + gate(z[ids],1191.,1257.)
    belt = gate(z[ids],1129.,1204.)*gate(x,49.,114.)
    u += (belt*.036-u*.49)*gate(free,1.0,.0)
    for _ in range(25):
        u += scale*((A@u)*norm-u)
    w[ids] = np.clip(u,0.,1.)
    return w


def pose_A(p,weight=None):
    x,y,z = p.T
    a = np.abs(x)
    if weight is None:
        weight = weights_A(p)
    theta = np.deg2rad(31.5)*weight
    u,v = a-153.,z-1304.
    new_x = np.sign(x)*(153.+u*np.cos(theta)-v*np.sin(theta))
    new_z = 1304.+u*np.sin(theta)+v*np.cos(theta)+5.6*weight
    return np.column_stack((new_x,y,new_z))
