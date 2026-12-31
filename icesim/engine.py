"""Two independent event models. Times are seconds. Hit splits are lightning, cold, fire.

Rounding belongs in the report. Every run uses its own random streams, and the
priority queue uses insertion order to break ties. See MODEL.md for assumptions.
"""

import heapq
import random


def discharge_parts(hit, shocked, cold_copies, ignited=True, *, full=False):
    """Final L/C/F weights relative to one all-ailment hit.

    sources[i][j] is the contribution of source i to output j after
    parallel conversion and Gain. Reweight the inputs before gating outputs.
    Version 3 uses the entire post-conversion hit for each copy.
    """
    parts = hit["parts"]
    if full:
        n = max(1, cold_copies)
        return [parts[0]*n*bool(shocked), parts[1]*cold_copies, parts[2]*n*bool(ignited)]
    if "sources" not in hit:  # Historical v1 inputs only.
        return [parts[0] * bool(shocked), parts[1] * cold_copies, parts[2] * bool(ignited)]
    copies = (bool(shocked), cold_copies, bool(ignited))
    out = []
    for enabled, weight, column in zip(copies, parts, zip(*hit["sources"])):
        if not enabled or not weight:
            out.append(0.0)
        else:
            amount = sum(n * x for n, x in zip(copies, column))
            out.append(weight * (amount / sum(column)))
    return out


def discharge_hits(hit, shocked, freeze_uses):
    """Yield post-conversion weights and remaining Freeze uses in spend order."""
    lightning, cold, fire = hit["parts"]
    yield [lightning if shocked else 0, cold if freeze_uses else 0, fire], max(0, freeze_uses - 1)
    for remaining in range(freeze_uses - 2, -1, -1):
        yield [0, cold, 0], remaining


def offensive(
    b,
    seed,
    T=30,
    limit=340,
    start=(3, 0, 0),
    overlap=0.75,
    move=0.18,
    mag=0,
    mode=3,
    storm="on",
    resources=False,
    inv=1.5,
    press=0.12,
    siphon=True,
    exposure=1,
    flask=400,
    flasks=4,
    remnant=None,
    pick=0.75,
    shock=1,
    force=None,
    invfactor=1,
    ecap=600,
    threshold=240,
    carry=3,
    eff=None,
    enemy=0,
    low=False,
    attack=0,
    extraRegen=0,
    ignite=0.45,
    tms=1,
    manualcost=1,
    tri_gain=14,
    tri_pre=0,
    locktime=1,
    wind=0.0,
    liv=0.0,
    trace=None,
    frozenBonus=None,
    frozenDur=4.8,
    remPower=1,
    triggerCost=1,
    roll=0,
    action=0.2,
    freezeLoss=0,
    drainMult=1,
    preload=1,
    regenFactor=1,
    speedFactor=1,
    initialMana=1,
    pressureGap=3,
    igenergy=1,
    after=None,
    until=8,
    repeatAt=0,
    glove=True,
    refresh=0,
    orb=-1,
    orbSec=0.5,
    orbCost=100,
    ballGap=5,
    fireCost=1,
):
    # 'on' means analytic ceiling, 'off' means none, 'tap' means initially leaving and using the 2s buff,
    # 'hold' integrates its escalating drain and turns it off as soon as the pool is exhausted
    v, v0 = b
    eff = eff or v["manaEff"]
    if v.get("fastBottle"):
        flasks = 0
    if v["remLv"]:
        if remnant is None:
            remnant = {18: 251, 19: 271, 20: 281}.get(v["remLv"], 251) + 2 * v["remQ"]
        remnant = (
            remPower * remnant * (1.4 if v["remRes"] else (1.25 if v["remPot"] else 1))
        )
    if v["invoke"] or v["coc"]:
        threshold = v["skill"]["V"]["energy"] or threshold
        ecap = v["skill"]["V"]["ecap"] or ecap
    if storm != "on":
        assert v0 is not None, "no storm-off capture"
    if not v["storm"]:
        storm = "off"
    R, J, P, U, A, B, H, Q = [
        random.Random(seed + osalt) for osalt in range(0, 800000, 100000)
    ]
    Z = random.Random(seed + 1000000)
    balls = 0
    nextBall = 0
    credits = 0
    S = random.Random(seed + 800000)
    L = random.Random(seed + 900000)
    q = []
    serial = 0

    def push(time, k, arg=0):
        nonlocal serial
        if time > T:
            return
        serial += 1
        heapq.heappush(q, (time, serial, k, arg))

    a, b, c = start
    dmg = [0.0] * 6
    aff = [0.0, tri_pre, 0.0]
    palette = [
        force if force is not None else A.randrange(3) for _ in range(2 + int(T / 12))
    ]
    # Mana is integrated only between events.
    M = v["pool"]
    mp = M * initialMana
    g = v["regen"] * regenFactor + extraRegen
    spent = 0
    wanted = 0
    atm = 0
    remready = 0
    dry = 0
    manaarea = 0
    fnum = 0
    nextsip = 0
    tempest = storm == "hold"
    drain = 0.01 * M if tempest else 0
    alive = 0
    time = 0
    hitSpill = 0
    poolBefore = 0
    poolCount = 0
    numleaks = 0
    manaFromRem = 0

    def add(x, over=False):
        nonlocal mp
        mp = min(2 * M if over else max(M, mp), mp + x)

    def step(t):
        nonlocal mp, time, atm, dry, manaarea, drain, tempest, alive
        dt = t - time
        if dt <= 0:
            return
        old = mp
        if tempest and drain > g and mp <= (drain - g) * dt:
            up = mp / (drain - g)
            alive += up
            tempest = False
            drain = 0
            mp = min(M, g * (dt - up))
            if old > 0.35 * M and v["atm"]:
                atm = time + (old - 0.35 * M) / (old / up if up else 1) + 4
            manaarea += (old * up + mp * (dt - up)) * 0.5
            dry += min(up, 0.35 * M / (old / up if up else 1)) + (
                min(0.35 * M / g, dt - up) if g else dt - up
            )
        else:
            if tempest:
                alive += dt
            mp = max(0, min(max(mp, M), mp + (g - drain) * dt))
            manaarea += 0.5 * (mp + old) * dt
            if old <= 0.35 * M and mp <= 0.35 * M:
                dry += dt
            elif old <= 0.35 * M:
                dry += dt * (0.35 * M - old) / (mp - old)
            elif mp <= 0.35 * M:
                cross = dt * (old - 0.35 * M) / (old - mp)
                dry += dt - cross
                if v["atm"]:
                    atm = time + cross + 4
        time = t

    def pay(cost):
        nonlocal mp, atm, tempest, drain, wanted, spent, fnum, nextsip
        raw = cost * (eff if mp <= 0.35 * M and resources else 1)
        if resources and mp <= 0.35 * M and t >= nextsip and fnum < flasks and flask:
            add(flask)
            fnum += 1
            nextsip = t + 2
            raw = cost * (eff if mp <= 0.35 * M else 1)
        wanted += raw
        if not resources:
            spent += raw
            return True
        if mp < raw and t >= atm:
            return False
        orig = mp
        scale = min(mp, raw)
        mp -= scale
        spent += scale
        if mp <= 0.35 * M < orig and v["atm"]:
            atm = t + 4
        if tempest:
            drain += 0.3 * scale * drainMult
            if not mp:
                tempest = False
                drain = 0
        return True

    def active():
        return storm == "on" or tempest or storm == "tap" and t <= 2 * tms

    def data(k):
        if after is not None and (t % repeatAt if repeatAt else t) >= until:
            return after[k]
        return (v if active() else v0)["skill"][k]

    def rem(j):
        nonlocal a, b, c
        x = [a, b, c]
        for e in (
            (j, P.choice([i for i in range(3) if i != j])) if v["refraction"] else (j,)
        ):
            if x[e] < carry:
                x[e] += 1
        a, b, c = x

    def sip(element):
        if siphon and S.random() < 0.05 + 0.001 * v["siphonQ"]:
            for _ in range(
                1 + int(S.random() < (0.35 * v["manySiphon"] + 0.10 * v["bonusRem"]))
            ):
                if S.random() < pick:
                    push(t + 0.65, "r", element)
                    if v["repeat"] and S.random() < pick:
                        push(t + 3.65, "r", element)

    wall = 0
    pending = False
    queued = False
    cold = frozen = burn = lock = shocklock = ready = power = invpower = finish = 0.0
    shocks = []
    n = ni = wi = ci = coa = dis = ice = use = buttons = misscoa = missv = stalls = 0
    vc = 0
    sumtri = 0
    weighted = 0
    hold = 0
    icd = 0
    exechits = 0

    def elem(z, idx, parts, fac=1, *, frozen_hit=None):
        nonlocal sumtri, weighted, finish, exechits
        extra = 1
        if v["con"]:
            # The optional Conflux model assumes the input includes the average bonus.
            # Strip it, then roll the active type for each 12s interval.
            choice = palette[int(t / 12)]
            parts = [
                val * ((1.72 if j == choice else 1) / 1.24)
                for j, val in enumerate(parts)
            ]
            extra = (1.72 if choice == 1 else 1) / 1.24
        fk = ["NI", "W", "C", "D", "C", "B"][idx]
        fb = (
            1 + frozenBonus
            if frozenBonus is not None
            else v.get("fmul", {}).get(fk, 1.187)
        )
        on_frozen = frozen > t if frozen_hit is None else frozen_hit
        consume = idx == 3 and (v.get("_full_discharge") or v.get("_per_hit_discharge", False))
        remaining = max(0, len(shocks) - int(consume))
        mult = (
            (1 + remaining * (0.15 if v["double"] else 0.20) * (1 + mag))
            * (fb if on_frozen else 1)
            * exposure
        )
        if v["tri"]:
            tr = 1 + 0.06 * int(sum(aff) // 30)
            sumtri += tr - 1
            weighted += 1
            mult *= tr
            if sum(parts) > 0:
                rec = [x * L.uniform(1 - roll, 1 + roll) for x in parts]
                key = rec.index(max(rec))
                for j in range(3):
                    aff[j] = min(100, max(0, aff[j] + (tri_gain if j == key else -3)))
        if (low or enemy and sum(dmg) >= enemy * 0.65) and idx < 4 and v["exec"][idx]:
            mult *= 1.30
            exechits += 1
        val = z["h"] * sum(parts) * fac * mult
        dmg[idx] += val
        if trace is not None:
            trace.append(
                [
                    round(t, 4),
                    idx,
                    round(val),
                    round(mp),
                    round(max(0, atm - t), 2),
                    int(power),
                    int(invpower),
                    a,
                    b,
                    c,
                    remaining if frozen_hit is not None else len(shocks),
                    int(on_frozen),
                ]
            )
        if not finish and enemy and sum(dmg) >= enemy:
            finish = t
        return mult * fac * extra

    def hit(k, idx, manual=True, factor=1):
        nonlocal \
            cold, \
            frozen, \
            burn, \
            power, \
            queued, \
            invpower, \
            remready, \
            coa, \
            misscoa, \
            ci, \
            c
        z = data(k)
        mult = elem(z, idx, z["parts"], factor)
        gain = 0
        if t >= frozen:
            cold += z["fr"] * mult * U.uniform(0.8, 1.2)
            if cold >= limit:
                cold = 0
                frozen = t + frozenDur
                sip(0)
                if manual:
                    gain += 10
        if (
            len(shocks) < (2 if v["double"] else 1)
            and t >= shocklock
            and J.random() < z["shock"] * 0.01 * shock
        ):
            shocks.append(t + 4.4)
            sip(1)
            if manual:
                gain += 1
        if (
            t >= lock
            and (
                t >= burn or (not glove and manual and refresh and Z.random() < refresh)
            )
            and J.random() < min(z["ignite"] * 0.01, (1 if k in ("C", "V") else ignite))
        ):
            burn = t + 5.5
            sip(2)
            if manual:
                gain += igenergy
            if glove and not queued:
                push(max(ready, t + J.uniform(0.033, 0.13)), "e")
                queued = True
        crit = H.random() < z["crit"] * 0.01
        if v["coc"] and manual and crit:
            extra = data("V")
            invpower += extra["ec"]
            if invpower >= threshold:
                invpower = threshold * 0.5 if Q.random() < extra["ref"] * 0.01 else 0
                push(t + 0.01, "critCast")
        if (
            resources
            and v["rem"]
            and t >= remready
            and (shocks or t < burn or t < frozen)
            and crit
        ):
            remready = t + 2
            for rep in range(
                1
                + int(
                    B.random() < (0.35 * v.get("manyRem", False) + 0.10 * v["bonusRem"])
                )
            ):
                if B.random() < pick:
                    rd = t + 0.65 + (5 if v["remRes"] else 0)
                    push(rd, "mana")
                    if v["repeat"] and B.random() < pick:
                        push(rd + 3, "mana")
        if gain:
            charge(gain)

    def charge(gain):
        nonlocal power, invpower, coa, ci, c, misscoa
        cm = data("C")
        power += gain * cm["eg"]
        if v["invoke"] and t >= icd:
            invpower = min(ecap, invpower + gain * data("V")["eg"] * invfactor)
        if power >= cm["energy"] > 0:
            power = cm["energy"] / 2 if J.random() < cm["ref"] * 0.01 else 0
            if pay((data("C")["cost"] + data("B")["cost"]) * triggerCost):
                coa += 1
                i = min(3, c)
                c -= i
                ci += i
                push(t + 0.55, "c", i)
                if S.random() < pick:
                    push(t + 1.05, "r", 2)
                    if v["repeat"] and S.random() < pick:
                        push(t + 4.05, "r", 2)
            else:
                misscoa += 1

    # Place a wall, cast a nova, and release wall segments after the nova.
    push(wind, "act")
    if a >= 2 and preload:
        push(3, "r")
        push(3.12, "r")
    if inv and v["invoke"]:
        for j in range(1, int(T / inv) + 1):
            push(j * inv, "press")
    if attack and v["share"]:
        for j in range(1, int(T / pressureGap) + 1):
            push(pressureGap * j, "att")
    while q:
        t, _, k, x = heapq.heappop(q)
        if t > T:
            break
        if resources:
            step(t)
        shocks = [i for i in shocks if i > t]
        if k == "r":
            rem(x)
        elif k == "mana":
            before = mp
            add(remnant, True)
            manaFromRem += mp - before
        elif k == "att":
            poolBefore += mp
            poolCount += 1
            old = mp
            mp = max(0, mp - attack * v["share"] / 100)
            if old < attack * v["share"] / 100:
                hitSpill += attack * v["share"] / 100 - old
                numleaks += 1
            if tempest and mp <= 0:
                tempest = False
                drain = 0
            if mp <= 0.35 * M < old and v["atm"]:
                atm = t + 4
        elif k == "credit":
            credits += x
            charge(x)
        elif k == "act":
            if hold > t:
                push(hold, "act")
                continue
            w = not pending and t >= wall
            if (
                orb >= 0
                and t >= nextBall
                and not pending
                and not w
                and c > 0
                and pay(orbCost)
            ):
                balls += 1
                nextBall = t + ballGap
                c -= min(c, fireCost)
                # K full unit-energy equivalents per cast spread over 2 s. No direct ball damage assumed.
                # Ground pulse energy is supplied by the caller as a sensitivity assumption.
                for jj in range(int(orb)):
                    push(t + orbSec + 2 * (jj + 0.5) / orb, "credit", 1.0)
                push(
                    t + orbSec + (R.uniform(0.32, 1.45) if R.random() < move else 0),
                    "act",
                )
                continue
            dur = R.uniform(0.94, 1.06) / (v["rate"] * speedFactor)
            if not pay(data("W" if w else "N")["cost"] * manualcost):
                stalls += 1
                push(t + action, "act")
                continue
            if w:
                wall = t + 2.85
                pending = True
            else:
                push(t + dur, "n")
                if pending:
                    push(t + dur + 0.04, "w")
                    pending = False
            push(t + dur + (R.uniform(0.32, 1.45) if R.random() < move else 0), "act")
        elif k == "n":
            n += 1
            i = int(a > 0)
            a -= i
            ni += i
            hit("NI" if i else "N", 0)
        elif k == "w":
            i = min(3, b)
            b -= i
            wi += i
            for j in range(6):
                if P.random() < overlap:
                    push(t + 0.027 * j, "h", j // 2 < i)
        elif k == "h":
            hit("W", 1)
            if x:
                hit("WI", 1)
        elif k in ("c", "v"):
            cascade = k == "c" or v["hasCascadeV"]
            for j in range(3 if cascade else 1):
                if not cascade or P.random() < overlap:
                    hit(
                        "C" if k == "c" else "V",
                        2 if k == "c" else 4,
                        False,
                        1 + (j < x),
                    )
            if k == "c" and liv:
                hit("B", 5, False, liv)
        elif k == "critCast":
            if pay(data("V")["cost"] * triggerCost):
                i = min(3, c)
                c -= i
                vc += i
                use += 1
                push(t + 0.55, "v", i)
            else:
                missv += 1
        elif k == "press":
            if invpower < threshold:
                continue
            rep = int(invpower // threshold)
            invpower -= threshold * rep
            buttons += 1
            icd = t + 0.2
            for j in range(rep):
                if Q.random() < data("V")["ref"] * 0.01:
                    invpower = min(ecap, invpower + threshold * 0.5)
            hold = t + press
            # also delay an in-progress scheduled action by the modeled cost of a keypress
            for j, y in enumerate(q):
                if y[2] == "act":
                    q[j] = (y[0] + press, *y[1:])
                    heapq.heapify(q)
                    break
            for j in range(rep):
                if not pay(data("V")["cost"] * triggerCost):
                    missv += 1
                    continue
                i = min(3, c)
                c -= i
                vc += i
                use += 1
                push(t + 0.55 + 0.1 * j, "v", i)
        elif k == "e":
            queued = False
            if t >= burn:
                continue
            f = frozen > t
            dis += 1
            ice += int(f)
            z = data("D")
            if v.get("_per_hit_discharge"):
                for parts, remaining in discharge_hits(z, shocks, mode * f):
                    elem(z, 3, parts, frozen_hit=remaining > 0)
            else:
                elem(z, 3, discharge_parts(z, shocks, mode * f, full=v.get("_full_discharge", False)))
            if shocks:
                shocks.pop(0)
                shocklock = t + locktime
            if f:
                frozen = t
                limit *= 1 + freezeLoss
            burn = t
            lock = t + locktime
            ready = t + 1.023
        if finish:
            break
    end = finish or T
    if resources:
        step(end)
    return [
        sum(dmg) / end,
        *[i / end for i in dmg],
        n,
        ni,
        wi,
        ci,
        coa,
        dis,
        ice,
        use,
        buttons,
        vc,
        misscoa,
        missv,
        min(stalls * action, end),
        spent / end,
        mp,
        manaarea / end / M if resources else 1,
        dry / end,
        fnum,
        alive if storm == "hold" else 0,
        sumtri / max(1, weighted),
        end,
        float(finish > 0),
        exechits,
        numleaks,
        hitSpill,
        poolBefore / max(1, poolCount),
        manaFromRem / end,
        wanted / end,
        balls,
        credits,
    ]


METRICS = [
    "dps",
    "nova",
    "wall",
    "comet",
    "ed",
    "invocation",
    "bomb",
    "casts",
    "infused",
    "wallLightning",
    "cometFire",
    "coa",
    "disch",
    "triple",
    "invcasts",
    "buttons",
    "invfire",
    "coaFail",
    "invFail",
    "stalled",
    "spentPerSec",
    "manaEnd",
    "avgMana",
    "lowTime",
    "pots",
    "drainSec",
    "affinity",
    "killTime",
    "killed",
    "executeHits",
    "leaks",
    "spill",
    "prehit",
    "remPerSec",
    "wantedPerSec",
    "balls",
    "credits",
]


def scenario(
    gap=1.5,
    hit=850,
    count=16,
    kill=0,
    imm=6,
    pick=0.75,
    repeat=True,
    qual=20,
    overflow=1.5,
    wregen=0.05,
    grace=3.95,
    flask=0,
    remhp=False,
    bonus=0.35,
    delay=0.65,
    shock=0.25,
    interrupt=True,
    cd=3,
    initial=1,
    pressAfter=2,
    pressLag=0.5,
):
    return locals()


def defensive(v, c, seed, record=False):
    W = v["ward"]
    E = v["es"]
    L = v["hp"]
    R = v["charge"]
    lag = v["delay"]
    kill, pick = c["kill"], c["pick"]
    imm = c["imm"]
    rand = random.Random(8891 + seed)
    orb = random.Random(90001 + seed)
    sx = random.Random(401 + seed)
    last = (c["count"] - 1) * c["gap"]
    events = [(j * c["gap"], 2, "hit") for j in range(c["count"])]
    if c["grace"] and v["cvgem"]:
        events.append((c["gap"] * (c["pressAfter"] - 1) + c["pressLag"], 0, "press"))

    # A manual recharge starts after the configured input lag.
    def drop(t, chance):
        if orb.random() >= chance:
            return False
        for _ in range(1 + int(orb.random() < c["bonus"])):
            if orb.random() < pick:
                events.append((t + c["delay"], 1, "orb"))
                if c["repeat"] and v["repeat"] and orb.random() < pick:
                    events.append((t + c["delay"] + 3, 1, "repeat"))
        return True

    if kill:
        u = rand.expovariate(kill)
        while u <= last:
            if v["zgem"] and sx.random() < c["shock"]:
                events.append((u, 1, "siphon"))
            if v["wardgem"]:
                drop(u, 0.25 + 0.0025 * c["qual"])
            u += rand.expovariate(kill)
    if imm and v["wardgem"]:
        u = 0.65
        nextfree = 0
        while u <= last:
            if u >= nextfree and drop(u, 0.50 + 0.0025 * c["qual"]):
                nextfree = u + c["cd"]
            u += imm
    es = E
    hp = L
    ward = min(c["initial"], c["overflow"]) * W
    time = 0
    ready = 1e9
    safe = -1
    done = 0
    acc = {
        a: 0
        for a in (
            "charge",
            "flask",
            "life",
            "siphon",
            "natural",
            "orb",
            "repeat",
            "wasted",
            "basePick",
            "echoPick",
        )
    }
    history = []
    press = False
    for t, _, who in sorted(events):
        if t > last:
            break
        dt = t - time
        # A full ES bar stops the protected recharge. Natural recovery never erases an overflow.
        z = min(E - es, max(0, t - max(ready, time)) * R)
        acc["charge"] += z
        es += z
        if es >= E:
            safe = -1
            ready = 1e9
        z = min(max(0, W - ward), dt * W * c["wregen"])
        acc["natural"] += z
        ward += z
        z = min(
            L - hp,
            dt
            * (
                v["hpRegen"] + (0.02 * v["maxhp"] if c["remhp"] and not v["chi"] else 0)
            ),
        )
        acc["life"] += z
        hp += z
        time = t
        if who == "press":
            if es < E:
                ready = t
                safe = t + c["grace"]
                press = True
        elif who == "siphon":
            z = min(0.04 * E, E - es)
            es += z
            acc[who] += z
            if es >= E:
                safe = -1
                ready = 1e9
        elif who in ("orb", "repeat"):
            val = c.get("orbValue", 205 * 1.25)
            z = min(max(0, c["overflow"] * W - ward), val)
            ward += z
            acc[who] += z
            acc["wasted"] += val - z
            acc["basePick" if who == "orb" else "echoPick"] += 1
        else:
            damage = c["hit"]
            e = min(damage, es)
            es -= e
            damage -= e
            if t >= safe and (e > 0 or c["interrupt"]):
                ready = t + lag
            if damage >= hp:
                damage -= max(0, hp - 1)
                hp = 1
                if damage > ward or ward <= 0:
                    if record:
                        history.append((time, "death", es, 0, 0))
                    break
                ward -= damage
            else:
                hp -= damage
            if c["flask"] and hp < 0.5 * L and acc["flask"] == 0:
                z = min(c["flask"], L - hp)
                acc["flask"] += z
                hp += z
            done += 1
        if record:
            history.append((t, who, es, hp, ward))
    return dict(
        held=done,
        through=int(done == c["count"]),
        absorbed=done * c["hit"],
        pressed=int(press),
        **acc,
    ), history
