from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
p=Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(2,1,figsize=(13,16),layout='constrained')
for ax,id,sub in zip(axs,['M01','F01'],['M01：眉間→鼻根・鼻底の面、唇/顎の立体が未合格','F01：上瞼・虹彩の見え方、鼻翼→頬、口元の立体が未合格']):
 f=p/'source'/f'docs__design__human-liv-g1-design-validation-r01__dv01__views__r09__{id}-facial.jpg'
 im=Image.open(f);ax.imshow(im);ax.axis('off');ax.set_title(sub,loc='left',fontsize=17)
fig.suptitle('WORLD132｜R09固定版の実画像を再取得・目視\n採用原画と旧3Dの比較資料そのまま（形状の再生成なし）',fontsize=21)
fig.savefig(p/'WORLD132-R09-recovered.jpg',dpi=125,pil_kwargs={'quality':88});plt.close(fig)
