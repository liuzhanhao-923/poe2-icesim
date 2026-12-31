"""Summarise repeated trials without including inputs or filenames in output."""

import math
import statistics

from . import __version__
from .engine import METRICS, defensive, offensive, scenario


def detail(values):
    ordered = sorted(values)
    n = len(ordered)

    def quantile(p):
        k = (n - 1) * p
        j = int(k)
        return ordered[j] + (k - j) * (ordered[min(j + 1, n - 1)] - ordered[j])

    return {
        "mean": statistics.fmean(ordered),
        "p10": quantile(0.1),
        "p90": quantile(0.9),
        "se": statistics.stdev(ordered) / math.sqrt(n) if n > 1 else None,
    }


def sample(mode, p, args, seed, trace=False):
    if mode == "boss":
        off = dict(p, skill=p.get("offSkill", p["skill"]))
        history = [] if trace else None
        vals = offensive((p, off), seed, resources=True, trace=history, **args)
        row = dict(zip(METRICS, vals, strict=True))
        row["duration"] = row.pop("killTime")
        return row, history
    return defensive(p, {**scenario(), **args}, seed, record=trace)


def evaluate(source, cases, trials, seed, trace=False, compare=None):
    paired = {}
    results = {}
    out = {
        "icesim": __version__,
        "source": source,
        "trials": trials,
        "seed": seed,
        "scenarios": results,
    }
    for key, (mode, p, params) in cases.items():
        columns = {}
        times = []
        first = None
        for i in range(trials):
            row, history = sample(mode, p, params, seed + i, trace and i == 0)
            if trace and i == 0:
                first = history
            for k, v in row.items():
                if not math.isfinite(v):
                    raise ValueError("non-finite trial result")
                columns.setdefault(k, []).append(v)
            if row.get("killed"):
                times.append(row["duration"])
        if compare and key in compare:
            columns_used = (
                ("dps", "coa", "triple", "stalled", "killed")
                if mode == "boss"
                else ("held", "through")
            )
            paired[key] = {k: columns[k] for k in columns_used}
        r = {"mode": mode, "metrics": {name: detail(v) for name, v in columns.items()}}
        if mode == "boss":
            r["discharge_model"] = (
                "per-hit" if p.get("_per_hit_discharge") else "full-panel" if p.get("_full_discharge") else "base-first" if "sources" in p["skill"]["D"] else "legacy-final-split"
            )
            r["kill_time_on_success"] = detail(times) if times else None
            r["target_active"] = bool(params.get("enemy"))
        if trace:
            r["first_trial"] = {
                "columns": (
                    [
                        "seconds",
                        "skill_index",
                        "hit",
                        "mana",
                        "atm_seconds",
                        "coa_before",
                        "invocation_before",
                        "cold",
                        "lightning",
                        "fire",
                        "shock_stacks",
                        "frozen",
                    ]
                    if mode == "boss"
                    else ["seconds", "event", "es", "hp", "ward"]
                ),
                "events": first,
            }
        results[key] = r
    if compare:
        a, b = compare
        metrics = {}
        for col, x in paired[a].items():
            y = paired[b][col]
            baseline = statistics.fmean(x)
            changes = [j - i for i, j in zip(x, y, strict=True)]
            metrics[col] = {
                "difference": detail(changes),
                "ratio_of_means": statistics.fmean(y) / baseline if baseline else None,
                "higher_fraction": statistics.fmean(int(t > 0) for t in changes),
            }
        out["comparison"] = {"baseline": a, "candidate": b, "metrics": metrics}
    return out


def display(data):
    lines = [
        f"IceSim {data['icesim']} | {data['source']} | trials={data['trials']} | seed={data['seed']}"
    ]
    for key, r in data["scenarios"].items():
        m = {k: v["mean"] for k, v in r["metrics"].items()}
        if r["mode"] == "boss":
            if r["discharge_model"] == "legacy-final-split":
                lines.append("Legacy v1 discharge (final split only). Use v4 for current guide comparisons.")
            b = r["metrics"]["dps"]
            line = (
                f"{key:14s} DPS {m['dps']:,.0f}  p10-p90 {b['p10']:,.0f}-{b['p90']:,.0f}"
                f"  COA {m['coa']:.2f}  discharge {m['disch']:.2f}  frozen {m['triple']:.2f}  failed COA {m['coaFail']:.2f}"
            )
            if r["target_active"]:
                line += f"  killed {m['killed']:.1%}"
                k = r["kill_time_on_success"]
                if k:
                    line += f"  seconds on kill {k['mean']:.2f}"
        else:
            line = (
                f"{key:14s} hits survived {m['held']:.2f}  all hits survived {m['through']:.1%}"
                f"  ES recharge {m['charge']:.1f}  ward from drops {m['orb'] + m['repeat']:.1f}"
            )
        lines.append(line)
    if "comparison" in data:
        c = data["comparison"]
        lines.append(f"Paired change: {c['candidate']} minus {c['baseline']}")
        for k, m in c["metrics"].items():
            diff = m["difference"]
            ratio = m["ratio_of_means"]
            if k == "killed" and not data["scenarios"][c["baseline"]]["target_active"]:
                continue
            delta = f"{ratio - 1:+.1%}" if ratio is not None else "n/a"
            lines.append(
                f"{k:14s} {diff['mean']:+,.3f}  relative {delta}  higher in {m['higher_fraction']:.1%}"
            )
    return "\n".join(lines)
