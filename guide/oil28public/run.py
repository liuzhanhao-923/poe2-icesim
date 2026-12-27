"""Replay helmet changes against the accompanying IceNova-1.0 snapshot."""
import argparse
import copy
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "changes.json").read_text(encoding="utf-8"))


def apply(target, delta):
    for key, value in delta.items():
        if key not in target:
            raise KeyError(f"Unknown input field: {key}")
        if isinstance(value, dict):
            apply(target[key], value)
        else:
            target[key] = copy.deepcopy(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, default=HERE.parent / "IceNova-1.0")
    parser.add_argument("--defense", action="store_true", help="Print saved defense panel values only")
    parser.add_argument("--runs", type=int, default=1200)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    print("Saved panel: name ES physical elemental chaos EHP poison_immune")
    for name, row in DATA["defense"].items():
        print(name, *(row[k] for k in ("es", "phys", "elem", "chaos", "ehp", "poison")))
    if args.defense:
        return
    root = args.engine.resolve()
    if not all((root / f).is_file() for f in ("replay.py", "bossInputs.json")):
        parser.error("Pass --engine with the path to the trusted IceNova-1.0 folder")
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("ice_replay", root / "replay.py")
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    baseline = engine.D[DATA["base"]]
    if (baseline["es"], baseline["hp"], baseline["lv"]) != (9677, 552, 95):
        parser.error("Unexpected rhl, use the matching IceNova-1.0 snapshot")
    values = {}
    for name, patch in DATA["variants"].items():
        row = copy.deepcopy(baseline)
        apply(row, DATA["variants"]["Base"])
        if name != "Base":
            apply(row, patch)
        for key in ("es", "phys", "elem", "chaos"):
            if row[key] != DATA["defense"][name][key]:
                raise ValueError(f"Inconsistent {name}/{key}")
        row["id"] = "oil28" + name
        engine.D[row["id"]] = row
    print("name/cold_copies/threshold   DPS_in_10000   vs_Base   frozen_discharges")
    checks = DATA["checks"]
    if len(checks) != 16:
        raise ValueError("Expected 16 reference cases")
    order = sorted(checks, key=lambda key: not key.startswith("Base/"))
    for key in order:
        name, copies, threshold = key.split("/")
        options = dict(conSec=8, wallFrac=16/17, limit=int(threshold), mode=int(copies))
        result = engine.estimate(("oil28" + name, "v", options, args.runs))
        values[key] = result["dps"]
        gain = result["dps"] / values["Base/3/" + threshold] - 1
        measured = [round(result["dps"]/10000, 2), round(result["triple"], 2)]
        print(f"{key:24} {measured[0]:8.2f} {gain:+8.2%} {measured[1]:8.2f}", flush=True)
        if args.runs == 1200 and measured != checks[key]:
            raise ValueError(f"Mismatch for {key}: {measured} vs {checks[key]}")
    print("16 reference cases verified" if args.runs == 1200 else "Custom run count, reference check skipped")


if __name__ == "__main__":
    main()
