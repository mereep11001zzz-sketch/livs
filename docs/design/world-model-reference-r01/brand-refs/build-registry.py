import csv,json,gzip,hashlib
from pathlib import Path
from collections import Counter
P=Path(".")
original=json.loads((P/"W78-source.json").read_text())
w102=json.loads(Path("/tmp/livs-w102-root/brand-reference-register.json").read_text())
def read(name):
    with (P/name).open() as f:return list(csv.DictReader(f,delimiter="\t"))
src={r["id"]:r for r in read("functional-sources.tsv")}
sectors={r["sector"]:r for r in read("domestic-sector-map.tsv")}
w102_by={r["org_id"]:r for r in w102}
rights={"G22":{"source_license":"GPL-2.0-or-later (software; individual exceptions)","license_url":"https://www.blender.org/about/license/","media_license":"unverified","allow_asset_reuse":False,"note":"软件和功能參考不是媒體/圖像/原本取得權。The tool output authored by the LIVS team is separate."},"G29":{"source_license":"CC-BY-NC-SA-3.0 (guide content)","license_url":"https://www.ifixit.com/Wiki/Guide_Ownership","media_license":"commercial use prohibited by cited license; individual exceptions not checked","allow_asset_reuse":False,"note":"参照のみ。商用ゲームへの文章・画像・手順コピー不可。"}}
partial=set("G09 G15 G16 G18 G20 G21 G25 G26 L05 L07 L08 L09 L10 L11 L12 L13 L14 L17".split())
source_records=[]
for k,r in src.items():
    source_records.append({"source_id":"F-"+k,"scope_id":k,"referent_name":r["analogue"],"origin":"new_real_reference_proposal","source_url":r["source_url"],"retrieved_date":"2026-12-26","access_evidence":"official primary source returned indexed content; web result excerpt reviewed, not complete page audit","status":"partial_functional_reference" if k in partial else "initial_functional_reference","observed_fact":r["observed_fact"],"design_fields":r["LIVS_function_fields"].split(","),"remaining_gap":r["gap"],"rights":rights.get(k,{"source_license":"unverified","license_url":None,"media_license":"unverified (not open by default)","allow_asset_reuse":False,"note":"機能・事実の参照のみ。写真・図面・ロゴ・文章・製品外形をコピーしない。"}),"original_boundary":"LIVS独自の名称・意匠・ロゴ・寸法・材料・部品設計・UI・規格・組織・履歴を作る。公称値は参照であり採用設計値ではない。"})
refs=[]
for r in original:
    k=r["id"]; old=w102_by[k]
    assert old["brand_id"]==r["brand_id"] and old["country_id"]==r["country_id"] and old["sector"]==r["sector"]
    domestic=k.startswith("D-")
    if domestic:
        sector=sectors[r["sector"]]
        source_ids=["F-"+x for x in sector["source_ids"].split(",")]
        design_fields=sector["scope_specific_fields"]
        gap=sector["gaps"]
    else:
        source_ids=["F-"+k]
        design_fields=src[k]["LIVS_function_fields"]
        gap=src[k]["gap"]
    refs.append({"schema_version":"0.1.0","org_id":k,"brand_id":r["brand_id"],"country_id":r["country_id"],"sector":r["sector"],"original_product_example":r["product_example"],"original_required":r["required"],"W78_source":{"commit":"72b30f8fbf833685b3a2dd630f00b53fa539b0ac","path":"docs/design/world-brands-r01/organization-candidates.json","raw_key":k,"status":"candidate_only_not_actual"},"W102_proposed_referents":old["reference_targets"],"W102_original_status":old["official_source_status"],"source_ids":source_ids,"reference_granularity":"shared_sector" if domestic else "individual_candidate","official_source_status":"shared_sector_initial" if domestic else ("individual_partial" if k in partial else "individual_initial"),"design_fields":design_fields,"remaining_gap":gap,"original_content_rule":"独自のブランド/仕様/形状/機能/設計図/地域制度。既存アセット・商標・外観・コピーは転用しない。","brand_design_approved":False,"actual_facility_verified":False,"market_available":False,"product_artifact_verified":False})
(P/"source-register.json").write_text(json.dumps(source_records,ensure_ascii=False,indent=2)+"\n")
(P/"brand-reference-links.json").write_text(json.dumps(refs,ensure_ascii=False,indent=2)+"\n")
with (P/"domestic-sector-summary.csv").open("w",newline="") as f:
    writer=csv.writer(f);writer.writerow(["sector","D_candidate_count","shared_source_ids"])
    cnt=Counter(x["sector"] for x in refs if x["reference_granularity"]=="shared_sector")
    for k,n in cnt.items():writer.writerow([k,n,sectors[k]["source_ids"]])
print(Counter(r["official_source_status"] for r in refs),len(source_records))
