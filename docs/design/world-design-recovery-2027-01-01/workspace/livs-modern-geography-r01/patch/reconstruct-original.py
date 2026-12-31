import numpy as np,pathlib,hashlib,sys
p=pathlib.Path('w121-recovered/patch');b=pathlib.Path('w121-recovered/terrain-base');sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
a=np.load(p/'elevation-candidate.npz');z=a['height_m'].copy();l=a['landmask'].copy();s=a['oceanmask'].copy();q=np.load(p/'island-patch.npz');r0,r1,c0,c1=q['crop'];z[r0:r1,c0:c1]=q['height_m'];l[r0:r1,c0:c1]=q['landmask'];s[r0:r1,c0:c1]=q['oceanmask'];q=np.load(p/'terrain-C-patch.npz');r,c=q['rows'],q['cols'];z[r,c]=q['height_m'];l[r,c]=q['new_land'];s[r,c]=q['new_ocean'];
assert sha(l.astype('u1'))=='f20a768d0e5eef894f078fe83c87062798f8afa6e2dfda9ff6ac1ce5ca0bad7e';assert sha(s.astype('u1'))=='86244ce9bb496b2fb5339364981a02cfa394588e92c3ff557b855ff874eefdc4'
l.astype('u1').tofile(b/'D-land.bin');s.astype('u1').tofile(b/'D-sea.bin');z.tofile(b/'C-z.bin')
for n,pr,hash0 in [('D','C','c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff'),('F','D','f52c5c7be8364dc55d39e0546978bd95a2866f2b2a3ed937e616eb9e54ad01e7'),('K1','F','749788a8acf06e1444ee5c285715eb654eb1c1753ccad96c854c85ed2a5f3fdb'),('K2','K1','02a00db1c28aa8f58ce86fe07560fb51f0918f7edd3a21cd5528821abd7fe911'),('K3','K2','7a9fa121e88bfcfae09b0656f57b72c4fcfe2929567d8a08f726229d537d1584'),('K4','K3','19752a85946002018a7da0224ca86be51d122837d416bf37c158924117e1fdad'),('K5','K4','238cb9e2882a2feaa06c53fcf885c29c79fdea224fc66924c4414d3dc3fd6cc0'),('Hstrict','K5','64e08bc5b05b51e262c385ea3af12655a89b7a9f75535d4640cfc85a810bbf0b')]:
 f=p/f'{n}-from-{pr}.npz'
 if not f.exists() or f.stat().st_size==0:print('await',n);break
 q=np.load(f); print(n,q.files,flush=True)
 ids=q['cell_id'] if 'cell_id' in q.files else q['rows'].astype('i8')*3000+q['cols'];z.ravel()[ids]=q['height_m'];assert sha(z)==hash0,(n,sha(z));z.tofile(b/f'{n}-z.bin');print(n,'exact',hash0,flush=True)
