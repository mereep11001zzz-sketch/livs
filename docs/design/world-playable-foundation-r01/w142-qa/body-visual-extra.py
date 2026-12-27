from common import *
r=[]
b=json.loads((P/'body-bvh.json').read_text());p=json.loads((P/'body-bvh-preview.json').read_text())
ck(r,'full independent Blender nonadjacent BVH no pairs',b['nonadjacent_BVH_pairs']==0,b)
ck(r,'preview independent Blender nonadjacent BVH no pairs',p['nonadjacent_BVH_pairs']==0,p)
ck(r,'full surface matches preview geometry counts',p['vertices']==b['vertices'] and p['triangles']==b['triangles'],{'preview':p,'full':b})
board=ROOT/'w142-body/WORLD142-D-E-matched.jpg';s=ROOT/'w142-body/WORLD142-sections.jpg'
ck(r,'independent visual anatomy rear shelf / upper-thigh belt eliminated',False,{'matched_board_sha256':sha(board),'review':'Rear and front show a near-horizontal root band more pronounced than D; side shelf remains. Gluteal transition fails. Root pinch still apparent from rear-lower oblique. No natural anatomy pass.'})
ck(r,'independent visual natural integrated material shape',False,{'section_board_sha256':sha(s),'review':'Jagged disconnected tissue cross section outlines and no demonstrated clinical anatomical fit. Mathematical owner pairing does not repair these structures.'})
write('body-visual-extra',r)
