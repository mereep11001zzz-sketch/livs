"""F01 • R08 | Broad, overlapping supports, in millimetres.
Each field is evaluated on the same initial standing shell. The two fitted
garments use the same spatial frame as the underlying skin. Each vertex
retains its own R07 arm elevation and the original two discrete poses.
"""
import numpy as np
from field import g,gate
from control8 import offset as scaled
from control8 import validate
from figure import ARM,LEG,POSTURE


def shift(x,w,da=0.,dy=0.,dz=0.):
    return np.column_stack((np.sign(x)*w*da,w*dy,w*dz))


def girdle(p):
    x,y,z=p.T
    a=np.abs(x)
    # Reconnect the upper trapezius to the clavicle and acromion. The
    # previously local peak of the deltoid is distributed across its width.
    crest=4.48*g((a-110.6)/23.2,(y-11.9)/39.2)
    crest-=2.51*g((a-134.2)/12.9,(y-10.1)/11.4)
    crest+=.77*g((a-151.)/17.5,(y+4.)/30.)
    lift=crest*gate(z,1335.,1377.)
    # Anterior and posterior ends of the clavicular line remain distinct.
    line=1374.8-.086*(a-69.3)
    cl=gate(y,25.,59.)*gate(a,7.,34.)*gate(a,148.,105.)
    cl*=2.17*g((z-line)/10.7)-1.26*g((z-line-13.8)/13.1)
    scap=-4.83*g((a-82.-.26*(z-1289.))/32.,(z-1283.)/53.4)
    scap+=2.8*g((a-55.-.21*(z-1287.))/15.,(z-1283.)/61.)
    dy=cl+scap*gate(y,-21.,-52.)
    return shift(x,gate(z,1162.,1220.)*gate(z,1423.,1389.)*gate(a,5,37)*gate(a,195,164),dy=dy,dz=lift)


def deltoid(p):
    x,y,z=p.T
    a=np.abs(x)
    k=gate(a,71.,115.)*gate(z,1129.,1191.)*gate(z,1386.,1361.)
    f=gate(y,4.,45.)
    b=gate(y,6.,-38.)
    # Sweep the anterior head down and laterally toward the shaft.
    center=152.23-.293*(z-1315.)
    dy=4.51*g((a-center)/31.4,(z-1319.)/50.1)
    dy+=2.19*g((a-167.+.34*(z-1286.))/22.4,(z-1279.)/52.1)
    dy+=.43*g((a-135.+.38*(z-1305.))/21.8,(z-1281.)/45.5)
    # The transition to the upper arm runs obliquely below this cap.
    dy+=.22*g((a-159.5)/29.1,(z-1257.+.49*(a-159.5))/28.3)
    dy*=f
    dy-=b*(4.07*g((a-167.+.49*(z-1297.))/29.8,(z-1297.)/55.7)
           -1.94*g((a-157.)/28.7,(z-1247.+.28*(a-157.))/29.5))
    # Axillary fold, adjacent thoracic wall and the fabric in front.
    dy+=5.31*g((a-130.2)/19.7,(z-1261.)/47.6)*gate(y,5.,36.)
    dy-=3.1*g((a-124.4)/19.9,(z-1254.)/41.9)*gate(y,-2.,-36.)
    dz=3.37*g((a-125.6)/15.9,(z-1214.5)/31.8)*g((y-14.8)/40.)
    da=(2.69*g((z-1321.)/47.2)-1.91*g((z-1260.)/41.1)+1.86*g((z-1211.)/31.6))*gate(a,152.,201.)
    da-=1.25*g((a-128.)/20.8,(z-1220.)/32.5)*g((y-16.)/41.)
    return shift(x,k,da,dy,dz)


def arm_frame(p):
    x,y,z=p.T
    a=np.abs(x)
    cx,cy,rx,rf,rb=ARM(z)
    asym=np.where(x<0,6.71,1.93)*gate(z,1135.,844.)
    u=a-cx+asym
    v=y-cy-POSTURE(z)[1]
    # Do not extend a forearm change to an adjacent hip or waist.
    k=gate(a,125.+62.*gate(z,1113.,892.),150.+55.*gate(z,1113.,892.))
    return x,y,z,u,v,k


def upper_arm(p):
    x,y,z,u,v,k=arm_frame(p)
    k*=gate(z,1008.,1051.)*gate(z,1301.,1242.)
    # Brachial plane, tendon and oblique antecubital hollow.
    f=gate(v,1.,32.)
    b=gate(v,-1.,-30.)
    dy=4.7*g((u+9.2-.122*(z-1178.))/26.4,(z-1173.)/62.5)
    dy+=1.92*g((u-18.+.31*(z-1178.))/18.8,(z-1171.)/50.8)
    dy-=1.76*g((u-12.4+.22*(z-1176.))/12.7,(z-1181.)/68.1)
    dy+=3.11*g((u+1.7)/28.4,(z-1094.-.14*u)/14.7)
    dy-=2.81*g((u+8.7)/22.9,(z-1095.-.32*u)/20.42)
    dy+=1.64*g((u-2.31-.19*(z-1120.))/10.8,(z-1110.)/34.7)
    dy*=f
    # A softer elbow tip held between the two heads of the triceps.
    dy-=b*(3.4*g((u-18.1+.18*(z-1201.))/24.5,(z-1197.)/60.7)
          +2.24*g((u+13.6)/20.7,(z-1172.)/64.)
          -1.07*g((u-2.64)/15.1,(z-1093.1)/19.78)
          +2.24*g((u+6.12)/21.,(z-1098.5)/28.7))
    da=2.95*g((z-1182.)/58.3)*gate(u,2.,36.)
    da-=1.48*g((z-1112.)/25.8)*gate(u,4.,32.)
    da-=1.65*g((z-1088.)/19.2,(v+2.6)/17.2)*gate(u,-7.,-28.)
    return shift(x,k,da,dy)


def forearm(p):
    x,y,z,u,v,k=arm_frame(p)
    k*=gate(z,832.,878.)*gate(z,1174.,1114.)
    # Brachioradialis crosses from the lateral elbow toward the thumb,
    # while the posterior ulnar edge runs straighter to the wrist.
    f=gate(v,-3.,30.)
    b=gate(v,2.,-27.)
    radial=u-14.8-.18*(z-1036.4)
    dy=4.48*g(radial/20.6,(z-1047.)/71.4)
    dy+=2.66*g((u+18.9-.246*(z-1021.6))/16.8,(z-1039.)/50.4)
    dy-=1.34*g((radial+21.1)/10.5,(z-1032.)/72.)
    dy+=1.52*g((u+3.1-.091*(z-969.))/11.,(z-946.)/79.1)
    dy*=f
    dy-=b*(2.47*g((u-14.5)/14.87,(z-986.)/75.5)
           +1.42*g((u+15.7)/15.1,(z-1040.)/43.3)
           -1.39*g((u-5.3)/11.31,(z-962.6)/73.6))
    da=2.03*g((z-1061.7)/46.3,(v-12.)/26.7)*gate(u,1.,28.)
    da-=2.23*g((z-1024.)/44.7,(v+2.7)/35.8)*gate(u,-7.,-32.)
    da+=1.62*g((z-966.4)/65.2)*gate(u,0.,30.)
    return shift(x,k,da,dy)


def carpus(p):
    x,y,z,u,v,k=arm_frame(p)
    k*=gate(z,781.,820.)*gate(z,959.,911.)
    # Replace the circular wrist bead with two offset bony landmarks
    # and the gliding extensor surface on the dorsal side of the hand.
    da=-1.94*g((z-855.2)/11.22)*gate(u,1.,18.6)
    da+=1.97*g((z-844.+.48*v)/24.3,(v+10.4)/16.3)*gate(u,1.,17.)
    da+=1.84*g((z-834.)/22.3,(v-12.7)/17.2)*gate(u,3.,18.)
    da+=1.37*g((z-850.)/19.,(v+3.1)/19.34)*gate(u,-1.,-18.2)
    da+=1.07*g((v-4.9-.076*(z-858.))/9.4,(z-862.)/51.7)*gate(u,4.,18.)
    dy=1.42*g((z-844.)/18.4,(u+6.6)/13.5)*gate(v,3.,19.)
    dy-=1.85*g((z-841.)/18.91,(u+7.1)/13.67)*gate(v,-2.,-18.)
    dy+=1.02*g((z-864.)/28.71,(u-8.4)/12.6)*gate(v,-1.,-19.)
    return shift(x,k,da,dy)


def pelvis(p):
    x,y,z=p.T
    a=np.abs(x)
    k=gate(z,733.,826.)*gate(z,1170.,1088.)*gate(a,188.,160.)*gate(a,7.,28.)
    # Costal margin, iliac crest and the oblique posterolateral hip.
    waist=gate(y,4.,70.)
    oblique=a-87.2+.19*(z-1065.)
    front=2.92*g(oblique/21.9,(z-1062.)/82.1)
    front-=1.68*g((oblique+19.7)/17.72,(z-1059.3)/71.3)
    front+=2.34*g((a-53.)/32.6,(z-982.)/51.2)
    front+=2.37*g((a-84.8-.82*(z-943.6))/17.45,(z-941.)/51.7)
    back=3.48*g((a-74.5+.31*(z-945.))/46.2,(z-952.)/55.6)
    back+=1.89*g((a-32.1)/20.1,(z-1088.)/83.7)
    back-=1.53*g((a-98.)/37.,(z-867.2)/42.9)
    dy=front*waist-back*gate(y,9.,-57.)
    da=3.55*g((z-989.-.23*(y-4.))/47.2)*gate(a,85.,139.)
    da-=2.76*g((z-907.+.11*(y-13.))/47.7)*gate(a,104.,161.)
    da-=1.36*g((z-1058.)/47.)*gate(a,59.,105.)
    return shift(x,k,da,dy)


def leg_frame(p):
    x,y,z=p.T
    a=np.abs(x)
    cx,cy,r,rf,rb=LEG(z)
    u=a-cx
    v=y-cy-POSTURE(z)[0]
    region=gate(a,193.,165.)*gate(a,7.,29.)
    return x,y,z,u,v,region


def thigh(p):
    x,y,z,u,v,k=leg_frame(p)
    k*=gate(z,490.,567.)*gate(z,968.,861.)
    # A sweeping lateral belly and a lower medial teardrop lead to the
    # patella at different heights. The posterior fold remains oblique.
    f=gate(v,2.,48.)
    b=gate(v,-4.,-57.)
    front=3.14*g((u-37.46-.103*(z-677.))/33.6,(z-670.3)/107.)
    front-=2.63*g((u-23.1-.174*(z-661.))/21.45,(z-652.3)/83.7)
    front+=3.31*g((u+5.2-.14*(z-637.))/32.7,(z-647.)/86.5)
    front+=4.73*g((u+30.7+.073*(z-579.))/24.1,(z-585.4)/51.1)
    front+=1.87*g((u+18.1-.28*(z-712.))/21.4,(z-738.)/99.5)
    back=4.23*g((u+23.+.12*(z-679.))/26.9,(z-672.3)/109.)
    back+=2.87*g((u-29.4-.11*(z-690.))/21.8,(z-665.8)/86.6)
    back-=2.11*g((u+8.)/52.1,(z-829.9+.37*u)/31.)
    back+=2.38*g((u+8.)/58.2,(z-792.6+.18*u)/24.)
    dy=front*f-back*b
    da=3.83*g((z-693.2)/93.1,(v-9.)/52.)*gate(u,7.,54.)
    da-=2.37*g((z-808.+.32*v)/58.,(v-16.)/61.)*gate(u,13.,64.)
    da-=1.97*g((z-589.)/42.8,(v-13.5)/35.6)*gate(u,-9.,-44.)
    return shift(x,k,da,dy)


def knee(p):
    x,y,z,u,v,k=leg_frame(p)
    k*=gate(z,372.,450.)*gate(z,668.,602.)
    # Rebalance the broad anterior knee, recessed joint line, obliquely
    # inserted quadriceps tendon and tissue on either side of the patella.
    front=2.35*g((u+22.7)/12.6,(z-516.3)/29.1)
    front+=2.45*g((u-21.64)/13.38,(z-511.1)/27.8)
    front-=2.49*g((u+1.31)/14.67,(z-488.)/32.4)
    front+=4.03*g((u+2.6)/27.1,(z-493.)/28.5)
    front-=2.87*g((u+2.01)/25.67,(z-532.)/26.)
    front+=4.23*g((u+.84+.13*(z-536.))/24.7,(z-537.9)/28.3)
    front-=2.83*g((u+1.4)/26.4,(z-567.+.22*u)/27.3)
    front+=3.53*g((u-32.4)/18.64,(z-550.1)/37.4)
    front+=1.92*g((u+32.5)/18.6,(z-538.)/36.7)
    front-=1.11*g(u/36.,(z-508.-.148*u)/16.6)
    # Run the patellar ligament into a long tibial slope. Keep the top
    # of the patella, soften only the abrupt return on the lower side.
    front+=.63*g((u+2.14)/24.76,(z-516.2-.096*u)/17.2)
    front-=.88*g((u+2.81)/25.04,(z-539.)/19.46)
    front-=.99*g((u+.43)/27.17,(z-490.68)/16.1)
    # Continue the hamstrings around the back of the flexion plane.
    back=2.38*g((u-23.61-.069*(z-521.))/15.76,(z-524.6)/74.9)
    back+=2.82*g((u+28.7-.062*(z-534.))/14.87,(z-537.)/69.7)
    back-=3.12*g((u+2.4)/27.1,(z-512.-.14*u)/28.4)
    dy=front*gate(v,4.,38.)-back*gate(v,-4.,-39.)
    da=2.11*g((z-521.1)/25.1,(v+9.4)/22.5)*gate(u,8.,42.)
    da-=2.57*g((z-531.)/34.6,(v-1.1)/27.1)*gate(u,-5.,-41.)
    da+=1.51*g((z-556.3)/18.1,(v-7.)/33.46)*gate(u,-3.,-39.)
    return shift(x,k,da,dy)


def shin(p):
    x,y,z,u,v,k=leg_frame(p)
    k*=gate(z,72.,146.)*gate(z,554.,467.)
    # Asymmetrical gastrocnemius origins, soleus and the tibial plane.
    medial=g((u+18.7+.113*(z-369.))/28.54,(z-369.)/82.)
    lateral=g((u-23.1-.08*(z-406.))/23.45,(z-406.)/61.)
    back=3.26*medial+3.92*lateral-1.88*g((u-.11*(z-377.))/15.61,(z-386.)/66.)
    back+=2.94*g((u+3.82)/38.42,(z-236.)/85.61)
    ridge=u+6.21+.064*(z-337.)
    front=-1.42*g((ridge-1.65)/12.05,(z-338.)/126.)
    front+=2.61*g((ridge-12.47)/24.1,(z-365.)/123.1)
    front+=1.74*g((ridge+12.6)/23.76,(z-413.1)/78.4)
    dy=front*gate(v,-3.,34.)-back*gate(v,4.,-52.)
    da=-2.27*g((z-359.4)/48.,(v+14.2)/37.5)*gate(u,-8.,-46.)
    da+=2.49*g((z-408.8)/50.,(v+11.2)/31.)*gate(u,9.,46.)
    da-=1.79*g((z-286.)/84.)*gate(u,7.,42.)
    return shift(x,k,da,dy)


def ankle(p):
    x,y,z,u,v,k=leg_frame(p)
    k*=gate(z,38.,66.)*gate(z,269.,181.)*gate(y,88.,45.)
    # Preserve the heel pad length and floor. The tendon descends between
    # differently elevated malleoli and joins its support just above the pad.
    h=u+2.9+.041*(z-96.)
    groove=2.1*g((h-13.7)/9.2,(z-99.1)/42.9)+1.89*g((h+14.)/8.6,(z-102.)/46.)
    dy=(groove-1.53*g(h/13.31,(z-94.1)/51.4))*gate(v,0.,-34.)
    dy+=gate(v,8.,29.)*(1.44*g((u+9.6)/12.3,(z-111.7)/52.9)
                        -1.72*g((u-8.51)/10.1,(z-102.4)/32.2))
    da=1.78*g((z-76.)/16.2,(v+7.1)/17.6)*gate(u,10.,24.)
    da-=1.56*g((z-97.4)/16.8,(v-3.9)/16.5)*gate(u,-7.,-23.)
    da-=1.06*np.tanh(u/12.)*gate(v,2.,-27.)*g((z-109.)/42.4)
    return shift(x,k,da,dy)


# Coarse bounds accelerate evaluation. The influence already vanishes on
# every boundary. The underlying mesh remains one connected surface.
PARTS=[
    ('U01.crest',girdle,(1162.,1423.),('Body','Bra')),
    ('U01.axilla',deltoid,(1129.,1386.),('Body','Bra')),
    ('U02.posterior',upper_arm,(1008.,1301.),('Body','Bra','Briefs')),
    ('U03.radial',forearm,(832.,1174.),('Body','Bra','Briefs')),
    ('U03.carpus',carpus,(781.,959.),('Body',)),
    ('T03.ilium',pelvis,(733.,1170.),('Body','Briefs','Bra')),
    ('L01.thigh',thigh,(490.,968.),('Body','Briefs')),
    ('L01.patella',knee,(372.,668.),('Body',)),
    ('L02.tibia',shin,(72.,554.),('Body',)),
    ('L02.heel',ankle,(38.,269.),('Body',)),
]


def rotate(p,pose,d,weight):
    # Transport each offset through the corresponding preserved shoulder
    # rotation. No new arm weights or animated constraints are introduced.
    from figure import pose_A
    if not np.allclose(pose_A(p,weight),pose,rtol=0,atol=1.e-10):
        raise ValueError('Pose correspondence changed')
    theta=np.deg2rad(31.5)*weight
    c,s=np.cos(theta),np.sin(theta)
    sign=np.sign(p[:,0])
    x,y,z=d.T
    return np.column_stack((x*c-sign*s*z,y,sign*s*x+c*z))


def textile(name,binding):
    # Distribute a thinner edge along the independent binding normal.
    # Keep all inner samples on the same surface as in the skin-only test.
    q,n,fraction,edge,band=binding
    x,y,z=q.T
    a=np.abs(x)
    if name=='Bra':
        strap=gate(z,1203.,1338.)*gate(a,24.,73.)
        pit=gate(a,82.,114.)*g((z-1229.)/59.)
        hem=gate(band,38.,5.)
        turn=.57*strap+.34*pit+.56*hem
        turn+=.43*g(edge/5.7)*(.89+.11*strap)
    else:
        # No reduction at the central saddle, and no movement of the
        # lower thigh support away from the leg openings.
        turn=(.67*g(edge/5.29)+.26*g(band/19.73))*gate(a,16.,58.)
    return -n*(fraction*turn)[:,None]


def apply(p,pose,t,name,weight,binding=None,coefficients=None):
    validate(coefficients)
    offset=np.zeros_like(p)
    for key,fn,(z0,z1),names in PARTS:
        if name not in names:continue
        ids=np.flatnonzero((p[:,2]>z0)&(p[:,2]<z1))
        if not len(ids):continue
        d=fn(p[ids])
        offset[ids]+=scaled(key,p[ids],d,coefficients)
    if binding is not None:
        offset+=scaled('C01.'+name,p,textile(name,binding),coefficients)
    i=np.where(np.linalg.norm(offset,axis=1)>1.e-5)[0]
    d=offset[i]
    e=rotate(p[i],pose[i],d,weight[i])
    return i,d,e
