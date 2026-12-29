"""Blueflame Discharge for the V6 snapshots only, in lightning/cold/fire order.

discharge.json stores the sums of min and max base damage (twice the mean),
then percent cold gained as lightning, lightning gained as cold, global cold
gain and global fire gain. All 100% converted fire still feeds cold. The
generic frozen-target multiplier remains in replay.py, outside this split.
"""
import json
from pathlib import Path


def raw(row, shock, copies, ignite=True):
    """Filter sources, apply conversion and parallel gains, then filter outputs."""
    lightning, cold, fire, ice_storm, lightning_storm, cold_gain, fire_gain = row
    lightning *= bool(shock)
    cold *= copies
    fire *= bool(ignite)
    base = lightning + cold + fire
    return (
        lightning + cold * ice_storm / 100 if shock else 0,
        cold + fire + (base * cold_gain + lightning * lightning_storm) / 100 if copies else 0,
        base * fire_gain / 100 if ignite else 0,
    )


def prepare(panels):
    """Keep the exact SE full-hit shares and scale each by its own base ratio."""
    rows = json.loads(Path(__file__).with_name("discharge.json").read_text("utf-8"))
    for key, panel in panels.items():
        z = panel["skill"]["D"]
        row = rows[key.removesuffix("_plain")]
        full = raw(row, True, 1)
        if any(bool(x) != bool(p) for x, p in zip(full, z["parts"])):
            raise ValueError("Mismatched discharge panel: " + key)
        z["_discharge"] = {
            (shock, copies): tuple(
                p * (x / d) if d else 0
                for p, x, d in zip(z["parts"], raw(row, shock, copies), full)
            )
            for shock in (False, True) for copies in range(5)
        }


def discharge(z, shock, copies):
    """Frostflame already requires ignite. Do not renormalize partial hits."""
    return z["_discharge"][bool(shock), copies]

