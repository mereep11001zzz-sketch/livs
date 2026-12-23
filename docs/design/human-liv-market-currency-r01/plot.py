import csv
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
plt.rcParams["font.family"]=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc").get_name()
plt.rcParams["axes.unicode_minus"]=False
R=list(csv.DictReader(open("outputs/market-summary.csv"))); F=list(csv.DictReader(open("outputs/fx-trace.csv")))
labels=["基準","原価↑","供給↓","品質↑","需要↑","競合なし","自由高値","自由安値","情報限定","高値＋情報限定"]
fig,axs=plt.subplots(2,2,figsize=(12,8),layout="constrained");fig.patch.set_facecolor("#f1f5f7")
x=np.arange(len(R));colors=["#337f99"]*6+["#c98442","#be635a","#337f99","#c98442"]
ax=axs[0,0]; ax.bar(x,[float(r["quote_A"]) for r in R],color=colors);ax.set_xticks(x,labels,rotation=32,ha="right");ax.set(title="01｜売り手の提示価格（架空X）",ylabel="価格");ax.grid(axis="y",alpha=.2)
ax=axs[0,1];ax.bar(x,[float(r["sold_A_median"]) for r in R],color="#20816c",label="A販売数");ax.bar(x,[float(r["unsold_A_median"]) for r in R],bottom=[float(r["sold_A_median"]) for r in R],color="#e1b197",label="A売れ残り")
ax.plot(x,[float(r["total_units_median"]) for r in R],"o--",color="#394e68",label="市場全販売数",lw=1.5,ms=4);ax.set_xticks(x,labels,rotation=32,ha="right");ax.set(title="02｜提示額と販売・売れ残り",ylabel="数量・中央値");ax.legend(fontsize=8);ax.grid(axis="y",alpha=.2)
ax=axs[1,0];ax.bar(x,[float(r["margin_A_median"]) for r in R],color=["#248271" if float(r["margin_A_median"])>=0 else "#b65e53" for r in R]);ax.axhline(0,color="#394e68");ax.set_xticks(x,labels,rotation=32,ha="right");ax.set(title="03｜Aの粗利（固定費・税は未計算）",ylabel="架空X・中央値");ax.grid(axis="y",alpha=.2)
ax=axs[1,1];sel=[r for r in F if r["event"] in ["exchange","stale","new_quote","purchase","electronic"]]
xx=np.arange(len(sel));ax.plot(xx,[int(r["buyer_X"]) for r in sel],"o-",color="#286ca0",label="X通貨残");ax.plot(xx,[int(r["buyer_Y"]) for r in sel],"o-",color="#248271",label="Y通貨残");ax.set_xticks(xx,["両替①","旧提示拒否","両替②","現地購入","電子支払い"],rotation=22,ha="right");ax.set(title="04｜通貨別残高と支払い",ylabel="各通貨の整数単位（合算しない）");ax.legend();ax.grid(alpha=.2)
fig.suptitle("LIVS｜市場の価格・購入判断・架空通貨の設計検証\n10条件 × 32乱数種の人工市場と、両替・現金・電子決済の数値試験",fontsize=16,fontweight="bold")
fig.savefig("market-evidence.png",dpi=115)
