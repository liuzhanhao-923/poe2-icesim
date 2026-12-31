"""Strict JSON reader for offline profiles. All overrides are validated before simulation."""

import json
import math
import re
from pathlib import Path

BOOL = bool
PCT = (0, 100)
UNIT = (0, 1)
VALUE = (0, 10**12)
FLAGS = [
    "rem",
    "remRes",
    "remPot",
    "manyRem",
    "atm",
    "refraction",
    "repeat",
    "manySiphon",
    "bonusRem",
    "storm",
    "double",
    "tri",
    "con",
    "invoke",
    "coc",
    "hasCascadeV",
    "chi",
    "wardgem",
    "cvgem",
    "zgem",
]
FIELDS = {
    **dict.fromkeys(FLAGS, BOOL),
    "pool": (1, 10**7),
    "regen": VALUE,
    "rate": (0.05, 20),
    "manaEff": (0.01, 5),
    "hp": (1, 10**7),
    "maxhp": (1, 10**7),
    "hpRegen": VALUE,
    "es": VALUE,
    "charge": VALUE,
    "delay": (0, 120),
    "ward": VALUE,
    "share": PCT,
    "remLv": (0, 20, int),
    "remQ": PCT,
    "siphonQ": PCT,
}
BOSS = {
    "T": (1, 180),
    "limit": (0.01, 10**9),
    "overlap": UNIT,
    "move": UNIT,
    "mag": (-1, 10),
    "mode": (1, 10, int),
    "inv": (0.2, 60),
    "press": (0, 5),
    "siphon": BOOL,
    "exposure": (0, 10),
    "flask": VALUE,
    "flasks": (0, 200, int),
    "remnant": VALUE,
    "pick": UNIT,
    "shock": (0, 10),
    "force": (0, 2, int),
    "enemy": VALUE,
    "low": BOOL,
    "attack": VALUE,
    "pressureGap": (0.1, 60),
    "ignite": UNIT,
    "tri_gain": (0, 100),
    "tri_pre": PCT,
    "locktime": (0, 20),
    "liv": UNIT,
    "frozenBonus": (-1, 10),
    "frozenDur": (0.01, 60),
    "roll": UNIT,
    "freezeLoss": UNIT,
    "drainMult": (0, 20),
    "preload": BOOL,
    "initialMana": (0, 2),
    "glove": BOOL,
    "refresh": UNIT,
    "orb": (-1, 40, int),
    "orbSec": (0.05, 5),
    "orbCost": VALUE,
    "ballGap": (0.2, 90),
    "carry": (1, 10, int),
}
SURVIVAL = {
    "gap": (0.1, 15),
    "hit": (1, 10**9),
    "count": (1, 100, int),
    "kill": (0, 20),
    "imm": (0, 120),
    "pick": UNIT,
    "repeat": BOOL,
    "qual": PCT,
    "overflow": (1, 3),
    "wregen": UNIT,
    "grace": (0, 60),
    "flask": VALUE,
    "remhp": BOOL,
    "bonus": UNIT,
    "delay": (0, 30),
    "shock": UNIT,
    "interrupt": BOOL,
    "cd": (0, 120),
    "initial": (0, 3),
    "pressAfter": (1, 100, int),
    "pressLag": (0, 20),
    "orbValue": VALUE,
}
SKILL_KEYS = {"N", "NI", "W", "WI", "C", "D", "B"}
HIT = {
    "h": VALUE,
    "fr": (0, 1e6),
    "shock": PCT,
    "ignite": PCT,
    "crit": PCT,
    "cost": VALUE,
}
ENERGY = {"eg": VALUE, "energy": (1, 10**8), "ref": PCT}


def obj(x, where):
    if type(x) is not dict:
        raise ValueError(f"{where} must be an object")
    return x


def fields(x, required, optional, where):
    obj(x, where)
    missing = set(required) - x.keys()
    if missing:
        raise ValueError(f"{where} missing {min(missing)}")
    if set(x) - set(required) - set(optional):
        raise ValueError(f"{where} contains an unknown field")


def check(v, rule, path):
    if rule is BOOL:
        if type(v) is not bool:
            raise ValueError(f"{path} expects true or false")
        return
    lo, hi, *kind = rule
    if (
        type(v) not in (float, int)
        or (kind and type(v) is not int)
        or not (lo <= v <= hi)
    ):
        raise ValueError(
            f"{path} expects {'an integer' if kind else 'a number'} in [{lo}, {hi}]"
        )


def items(d, spec, where):
    for k, rule in spec.items():
        if k in d:
            check(d[k], rule, f"{where}.{k}")


def vector(x, n, rule, path):
    if type(x) is not list or len(x) != n:
        raise ValueError(f"{path} needs {n} entries")
    for i, v in enumerate(x):
        check(v, rule, f"{path}[{i}]")


def check_skills(x, p, where, version):
    needed = SKILL_KEYS | ({"V"} if p["invoke"] or p["coc"] else set())
    fields(x, needed, set(), where)
    for k, v in x.items():
        spec = HIT.copy()
        if k in ("C", "V"):
            spec.update(ENERGY)
        if k == "V":
            spec.update({"ecap": (1, 1e6), "ec": VALUE})
        path = f"{where}.{k}"
        required = set(spec) | {"parts"}
        if k == "D" and version == 2:
            required.add("sources")
        fields(v, required, {"sources"} if k == "D" and version >= 3 else set(), path)
        items(v, spec, path)
        vector(v["parts"], 3, UNIT, path + ".parts")
        if not math.isclose(sum(v["parts"]), 1, abs_tol=1e-5):
            raise ValueError(
                path + ".parts must sum to 1 in lightning, cold, fire order"
            )
        if "sources" in v:
            rows = v["sources"]
            if type(rows) is not list or len(rows) != 3:
                raise ValueError(path + ".sources needs 3 input rows")
            for i, row in enumerate(rows):
                vector(row, 3, VALUE, f"{path}.sources[{i}]")
            for j, column in enumerate(zip(*rows)):
                if v["parts"][j] and not sum(column):
                    raise ValueError(f"{path}.sources lacks weights for output {j}")
        if k == "V" and not v["energy"] <= v["ecap"] <= 10 * v["energy"]:
            raise ValueError("V.ecap must hold 1 to 10 casts")


def check_profile(p, version):
    fields(p, set(FIELDS) | {"skill", "exec"}, {"fmul", "offSkill"}, "profile")
    items(p, FIELDS, "profile")
    vector(p["exec"], 4, BOOL, "profile.exec")
    if p["hp"] > p["maxhp"]:
        raise ValueError("hp cannot exceed maxhp")
    if p["chi"] and p["hp"] != 1:
        raise ValueError("chi requires hp=1")
    if p["rem"] and p["remLv"] not in (18, 19, 20):
        raise ValueError("remLv must be 18, 19 or 20 when rem is active")
    if p["remRes"] and p["remPot"]:
        raise ValueError("choose remRes or remPot")
    if p["invoke"] and p["coc"]:
        raise ValueError("choose invoke or coc")
    if p["con"] and p["tri"]:
        raise ValueError("choose con or tri in this model")
    check_skills(p["skill"], p, "skill", version)
    if "offSkill" in p:
        check_skills(p["offSkill"], p, "offSkill", version)
    if "fmul" in p:
        fields(p["fmul"], set(), {"NI", "W", "C", "D", "B"}, "fmul")
        for val in p["fmul"].values():
            check(val, (0, 10), "fmul")


def resolve(data):
    """Compile every named scenario. Profile overrides replace a whole top-level field."""
    fields(data, {"profile", "scenarios", "version", "source"}, set(), "config")
    if type(data["version"]) is not int or data["version"] not in (1, 2, 3, 4):
        raise ValueError("version must be 1, 2, 3 or 4")
    if data["source"] not in ("synthetic", "custom"):
        raise ValueError("source must be synthetic or custom")
    check_profile(data["profile"], data["version"])
    cases = obj(data["scenarios"], "scenarios")
    if not 1 <= len(cases) <= 64:
        raise ValueError("expected 1 to 64 scenarios")
    out = {}
    for key, case in cases.items():
        if not re.fullmatch("[a-zA-Z][a-zA-Z0-9_-]{0,47}", key):
            raise ValueError("invalid scenario label")
        fields(case, {"mode", "params"}, {"profile"}, "scenario")
        p = {**data["profile"], **obj(case.get("profile", {}), "override")}
        check_profile(p, data["version"])
        mode = case["mode"]
        a = obj(case["params"], "params").copy()
        if mode == "boss":
            fields(a, set(), set(BOSS) | {"start", "storm"}, "boss")
            items(a, BOSS, key)
            if "start" in a:
                vector(a["start"], 3, (0, 10, int), "start")
            if a.get("orb", -1) >= 0 and a.get("glove", True):
                raise ValueError("ball scenarios require glove=false")
            if a.get("attack", 0) and not p["share"]:
                raise ValueError("attack requires a positive share")
            if "force" in a and not p["con"]:
                raise ValueError("force needs con=true")
            storm = a.get("storm", "on" if p["storm"] else "off")
            if storm not in ("on", "off", "hold", "tap"):
                raise ValueError("invalid storm mode")
            if storm != "off" and not p["storm"]:
                raise ValueError("supply a storm-on profile first")
            if p["storm"] and storm != "on" and "offSkill" not in p:
                raise ValueError(
                    "supply offSkill for a second snapshot without Mana Tempest"
                )
            a["storm"] = storm
        elif mode == "survival":
            fields(a, set(), SURVIVAL, "survival")
            items(a, SURVIVAL, key)
            if 0 < a.get("imm", 0) < 0.1:
                raise ValueError("imm must be zero or at least 0.1")
            if a.get("hit", 1) % 1:
                raise ValueError("use integer post-mitigation hits")
        else:
            raise ValueError("mode must be boss or survival")
        if mode == "boss" and data["version"] == 3:
            p["_full_discharge"] = True
        if mode == "boss" and data["version"] == 4:
            p["_per_hit_discharge"] = True
        out[key] = (mode, p, a)
    return out


def pairs(rows):
    result = {}
    for k, v in rows:
        if k in result:
            raise ValueError("duplicate JSON key")
        result[k] = v
    return result


def load(path):
    with Path(path).open("rb") as f:
        buf = f.read(1_048_577)
    if len(buf) > 1_048_576:
        raise ValueError("configuration exceeds 1 MiB")
    return json.loads(buf.decode("utf-8-sig"), object_pairs_hook=pairs)
