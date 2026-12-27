"""Recompute paired changes from numeric snapshots. No game or network required."""
import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
METRICS = dict(dps="秒伤（万）", es="护盾", phys="物理一击", delay="回盾延迟（秒）",
               NI="灌注冰环单击", D="解放单击", regen="每秒回蓝", casts="每分钟 COA 轮数",
               comet="彗星秒伤（万）", stun="眩晕门槛", ailment="异常门槛")


def compare(probability):
    data = json.loads((ROOT / "snapshots.json").read_text(encoding="utf-8"))
    p = probability
    for values in data.values():
        if "noProc" in values:
            values["dps"] = ((1-p)**2 * values["noProc"] + p*(1-p) *
                             (values["firstProc"] + values["secondProc"]) + p*p*values["bothProc"])
    rows = [["方案", "原组", "新组", "指标", "原值", "新值", "相对变化"]]

    def add(label, left, right, metrics="dps"):
        for metric in metrics.split():
            a, b = data[left][metric], data[right][metric]
            if not (math.isfinite(a) and a > 0 and math.isfinite(b) and b >= 0):
                raise ValueError((label, metric))
            rows.append([label, left, right, METRICS[metric], f"{a:.2f}", f"{b:.2f}", f"{b/a-1:+.2%}"])

    for scene, label in [("one", "一次"), ("mixed", "一半两次"), ("two", "两次"), ("half", "一半两次，计霜咬")]:
        add("冰环换电球，" + label, "hDel_"+scene, "hS_"+scene)
    for g in ("0", "0.5", "1"):
        add("关霜焰补火天雷，供能系数 "+g, "fire_off", "fire_"+g, "dps casts comet")
    add("失神双开，低档估算", "rhc_v", "am27Tri_cap")
    add("失神双开，浮动对照", "rhc_roll", "am27Tri_roll")
    add("失神双开，主情景", "rhc_v", "am27Tri_v", "dps es")
    add("失神双开，退回 +3 并补盾", "rhc_v", "am27Tri3_v", "dps es")
    for n in ("5", "7"):
        add("黄长杖换球杖，"+n+" 球", "rplainM", "sqW4_full"+n)
    add("黄法杖换球杖，权杖大法师五球", "sqArchGoldF", "sqArch4_full5")
    add("时迭，95 级蓝玉换三大点", "sqOptNearR", "sqOptNearD", "dps es")
    add("时迭，95 级棱镜换三大点", "sqOptNearP", "sqOptNearD")
    add("时迭，95 级力量传导，棱镜换三大点", "sqOptNearOldThreePP", "sqOptNearOldThreePD")
    add("时迭，97 级三个大点换四个", "sqOptHighNearTriDual", "sqOptHighNearFourDual", "dps es regen")
    add("棱镜，97 级三个大点换四个", "sqOptHighNearTriPrism", "sqOptHighNearFourPrism")
    add("时迭，97 级棱镜换四大点", "sqOptHighNearFourPrism", "sqOptHighNearFourDual")
    add("时迭，97 级四大点追高词缀", "sqOptHighNearFourDual", "sqOptHighNearFourMax")
    add("高阶护盾换五件威慑", "rplainM", "pagerQET", "dps es delay")
    add("高阶护盾换六件威慑", "rplainM", "pagerQT", "dps es delay")
    add("低阶灵巧换护盾", "rg6", "rz6", "es phys")
    add("中阶神射换护盾", "xt6", "xw6", "NI D es stun ailment delay")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proc", type=float, default=0.25, help="每次强化翻倍概率，0 到 1")
    parser.add_argument("--export", type=Path, help="导出到新 CSV")
    parser.add_argument("--check", action="store_true", help="核对默认结果")
    args = parser.parse_args()
    if not 0 <= args.proc <= 1 or (args.check and args.proc != 0.25):
        parser.error("概率须在 0 到 1 之间，--check 只用于默认概率")
    result = compare(args.proc)
    if args.check:
        with (ROOT / "comparison.csv").open(encoding="utf-8-sig", newline="") as f:
            if result != list(csv.reader(f)):
                raise SystemExit("默认结果与对照表不一致")
        print("OK", len(result)-1)
    elif not args.export:
        for row in result:
            print(*row, sep="\t")
    if args.export:
        with args.export.open("x", encoding="utf-8-sig", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(result)
