"""Contract tests run on the synthetic example only."""

import copy
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from icesim import config, report
from icesim.engine import discharge_parts, discharge_hits
from icesim.__main__ import main

DEMO = Path(__file__).resolve().parents[1] / "examples" / "demo.json"


class ModelTest(unittest.TestCase):
    def setUp(self):
        self.d = config.load(DEMO)
        self.cases = config.resolve(self.d)

    def sample(self, key, seed=42, **params):
        mode, p, options = self.cases[key]
        return report.sample(mode, p, {**options, **params}, seed, True)

    def test_full_discharge(self):
        hit = {"parts": [10, 50, 20]}
        self.assertEqual(discharge_parts(hit, False, 3, full=True), [0, 150, 60])
        self.assertEqual(discharge_parts(hit, True, 0, full=True), [10, 0, 20])
        old = self.sample("on")[0]["dps"]
        self.d["version"] = 3
        self.cases = config.resolve(self.d)
        self.assertNotEqual(self.sample("on")[0]["dps"], old)
        self.assertNotIn("_full_discharge", self.d["profile"])

    def test_per_hit_discharge(self):
        panel = {"parts": [20, 60, 0]}
        hits = list(discharge_hits(panel, True, 3))
        self.assertEqual(hits, [([20, 60, 0], 2), ([0, 60, 0], 1), ([0, 60, 0], 0)])
        self.assertEqual(sum(sum(parts) for parts, _ in hits), 200)
        self.assertEqual(list(discharge_hits(panel, True, 0)), [([20, 0, 0], 0)])
        self.assertEqual(list(discharge_hits(panel, False, 1)), [([0, 60, 0], 0)])
        for uses in (0, 1, 3, 4):
            hit = {"parts": [37, 60, 5]}
            self.assertEqual(sum(sum(p) for p, _ in discharge_hits(hit, True, uses)), 42 + 60 * uses)
        self.d["version"] = 4
        self.cases = config.resolve(self.d)
        self.assertTrue(self.cases["on"][1]["_per_hit_discharge"])
        self.assertNotIn("_per_hit_discharge", self.d["profile"])
        metrics, log = self.sample("on", mode=3)
        hits = [e for e in log if e[1] == 3]
        self.assertGreater(metrics["triple"], 0)
        self.assertEqual(len(hits), metrics["disch"] + 2 * metrics["triple"])
        self.assertEqual(sum(e[-1] for e in hits), 2 * metrics["triple"])
        self.assertTrue(all(e[-2] <= 1 for e in hits))
        result = report.evaluate("synthetic", self.cases, 1, 42)
        self.assertEqual(result["scenarios"]["on"]["discharge_model"], "per-hit")

    def test_v4_storm_panel_and_last_freeze(self):
        self.d["version"] = 4
        profile = self.d["profile"]
        profile["offSkill"] = copy.deepcopy(profile["skill"])
        # Only the Lightning contribution changes. Keep Cold and Fire constant.
        profile["skill"]["D"].update(h=62500, parts=[0.4, 0.48, 0.12])
        self.cases = config.resolve(self.d)
        _, on = self.sample("on", frozenBonus=0)
        _, off = self.sample("on", storm="off", frozenBonus=0)
        _, boosted = self.sample("on", frozenBonus=1)
        def hits(log):
            return [e for e in log if e[1] == 3]
        self.assertTrue(any(x[2] > y[2] for x, y in zip(hits(on), hits(off), strict=True)))
        for i, (x, y, z) in enumerate(zip(hits(on), hits(off), hits(boosted), strict=True)):
            if i and x[0] == hits(on)[i-1][0]:
                self.assertEqual(x[2], y[2])
            self.assertAlmostEqual(z[2], x[2] * (1 + x[-1]), delta=1)

    def test_example(self):
        self.assertEqual(self.d["source"], "synthetic")
        self.assertEqual(len(self.cases), 8)
        for name in self.cases:
            result, log = self.sample(name)
            self.assertGreater(len(result), 0)
            self.assertEqual(sorted(r[0] for r in log), [r[0] for r in log])

    def test_seed_reproducible(self):
        before = copy.deepcopy(self.d)
        a = report.evaluate("synthetic", self.cases, 3, 55, True)
        b = report.evaluate(
            "synthetic", dict(reversed(list(self.cases.items()))), 3, 55, True
        )
        self.assertEqual(a, b)
        self.assertEqual(self.d, before)

    def test_known_trace(self):
        row, events = self.sample("on")
        self.assertAlmostEqual(row["dps"], 78723.35815170, places=4)
        self.assertEqual((row["coa"], row["disch"], row["triple"]), (5, 13, 3))
        self.assertEqual(len(events), 116)
        self.assertEqual(self.sample("echo")[0]["held"], 10)

    def test_original_trace_still_replays(self):
        self.d["version"] = 1
        del self.d["profile"]["skill"]["D"]["sources"]
        self.cases = config.resolve(self.d)
        self.assertAlmostEqual(self.sample("on")[0]["dps"], 82163.40333333, places=4)
        report_data = report.evaluate("synthetic", self.cases, 1, 42)
        self.assertEqual(report_data["scenarios"]["on"]["discharge_model"], "legacy-final-split")
        self.assertIn("Legacy v1 discharge", report.display(report_data))

    def test_discharge_consumed_bases_and_final_gate(self):
        # 20 L, 50 C, 20 F. 100% F->C. Parallel Gain L/C/F = 10/10/20%.
        hit = self.d["profile"]["skill"]["D"]
        hit["parts"] = [29 / 126, 79 / 126, 18 / 126]
        for shock, ice, ignite, expected in (
            (0, 0, 0, [0, 0, 0]),
            (0, 0, 1, [0, 0, 4]),
            (1, 0, 1, [24, 0, 8]),
            (0, 3, 1, [0, 187, 34]),
            (1, 1, 1, [29, 79, 18]),
            (1, 3, 1, [39, 189, 38]),
            (2, 4, 1, [44, 244, 48]),
            (1, 3, 0, [37, 167, 0]),
        ):
            with self.subTest(shock=shock, ice=ice, ignite=ignite):
                actual = discharge_parts(hit, shock, ice, ignite)
                for got, wanted in zip(actual, expected, strict=True):
                    self.assertAlmostEqual(126 * got, wanted)

    def test_no_fire_gain_no_fire_output(self):
        hit = {"parts": [0, 1, 0], "sources": [[0, 0, 0], [0, 5, 0], [0, 2, 0]]}
        self.assertEqual(discharge_parts(hit, False, 0), [0, 0, 0])

    def test_discharge_source_validation(self):
        for bad in [None, [1], [[0, 0, 0]] * 3, [[-1, 2, 3]] * 3, [[1, 2]] * 3]:
            d = copy.deepcopy(self.d)
            d["profile"]["skill"]["D"]["sources"] = bad
            with self.subTest(matrix=bad), self.assertRaises(ValueError):
                config.resolve(d)
        self.d["profile"]["offSkill"] = copy.deepcopy(self.d["profile"]["skill"])
        del self.d["profile"]["offSkill"]["D"]["sources"]
        with self.assertRaisesRegex(ValueError, "offSkill.D missing sources"):
            config.resolve(self.d)

    def test_damage_parts(self):
        for name in ("on", "off", "ball"):
            row, _ = self.sample(name)
            self.assertAlmostEqual(
                row["dps"],
                sum(
                    row[k]
                    for k in ("nova", "wall", "comet", "ed", "invocation", "bomb")
                ),
            )

    def test_cannot_freeze(self):
        row, _ = self.sample("hard_on")
        self.assertEqual(row["triple"], 0)
        self.assertGreater(row["disch"], 0)

    def test_glove_off(self):
        for label in ("off", "ball", "hard_off"):
            row, _ = self.sample(label)
            self.assertEqual(row["ed"], 0)
            self.assertEqual(row["disch"], 0)

    def test_orb_is_a_hypothesis(self):
        a, _ = self.sample("ball", orb=0)
        b, _ = self.sample("ball")
        self.assertEqual(a["credits"], 0)
        self.assertGreater(b["credits"], 0)
        self.assertLessEqual(b["credits"], b["balls"] * 6)

    def test_failed_coa(self):
        self.d["profile"].update(pool=200, regen=20, atm=False, rem=False)
        self.cases = config.resolve(self.d)
        row, _ = self.sample("on", flasks=0)
        self.assertGreater(row["stalled"], 0)
        self.assertGreaterEqual(row["manaEnd"], 0)

    def test_kill_vs_timeout(self):
        a = self.sample("on", enemy=1)[0]
        b = self.sample("on", enemy=1e10)[0]
        self.assertEqual(a["killed"], 1)
        self.assertLess(a["duration"], 30)
        self.assertEqual(b["killed"], 0)
        self.assertEqual(b["duration"], 30)

    def test_ward_above_one_life(self):
        self.d["profile"].update(
            es=100, hp=100, maxhp=100, ward=100, hpRegen=0, charge=0, wardgem=False
        )
        self.cases = config.resolve(self.d)
        row, log = self.sample("no_echo", hit=250, kill=0, wregen=0)
        self.assertEqual(row["held"], 1)
        self.assertEqual(log[0][2:], (0, 1, 49))
        self.assertEqual(log[-1][1], "death")

    def test_life_and_ward_boundary(self):
        self.d["profile"].update(
            es=0, hp=1, maxhp=1, chi=True, ward=100, hpRegen=0, charge=0, wardgem=False
        )
        self.cases = config.resolve(self.d)
        self.assertEqual(self.sample("echo", hit=100, kill=0, wregen=0)[0]["held"], 1)
        self.assertEqual(self.sample("echo", hit=101, kill=0, wregen=0)[0]["held"], 0)

    def test_remnant_echo_and_button(self):
        self.assertEqual(self.sample("no_echo")[0]["echoPick"], 0)
        self.assertGreater(self.sample("echo")[0]["echoPick"], 0)
        self.assertTrue(self.sample("recharge")[0]["pressed"])
        self.assertFalse(self.sample("echo")[0]["pressed"])

    def test_optional_tempest_off_and_zero_regen(self):
        p = self.d["profile"]
        p["offSkill"] = copy.deepcopy(p["skill"])
        p["regen"] = 0
        self.d["scenarios"]["on"]["params"]["storm"] = "hold"
        self.cases = config.resolve(self.d)
        res, _ = self.sample("on", flasks=0)
        self.assertLess(res["drainSec"], 30)

    def test_optional_invocation(self):
        p = self.d["profile"]
        p["invoke"] = True
        p["skill"]["V"] = {**p["skill"]["C"], "energy": 150, "ecap": 300, "ec": 50}
        self.cases = config.resolve(self.d)
        self.assertGreater(self.sample("on")[0]["buttons"], 0)
        p.update(invoke=False, coc=True)
        self.cases = config.resolve(self.d)
        self.assertGreater(self.sample("on")[0]["invcasts"], 0)

    def test_single_trial_uncertainty(self):
        self.assertEqual(
            report.detail([7]), {"mean": 7, "p10": 7, "p90": 7, "se": None}
        )

    def test_validation(self):
        invalid = [
            ("profile", {"rate": 0}),
            ("profile", {"invoke": True}),
            ("profile", {"chi": True}),
            ("profile", {"new_setting": True}),
            ("profile", {"pool": float("inf")}),
            ("profile", {"storm": "false"}),
            ("profile", {"remLv": 0}),
            ("on", {"storm": "hold"}),
            ("on", {"orb": 3}),
            ("on", {"orb": -5}),
            ("on", {"start": [3, 0]}),
            ("on", {"T": 0}),
            ("on", {"move": 1.5}),
            ("echo", {"count": True}),
            ("echo", {"imm": 0.001}),
            ("echo", {"gap": -1}),
        ]
        for name, patch in invalid:
            d = copy.deepcopy(self.d)
            part = d["profile"] if name == "profile" else d["scenarios"][name]["params"]
            part.update(patch)
            with self.subTest(name=name, patch=patch), self.assertRaises(ValueError):
                config.resolve(d)

    def test_invalid_split(self):
        self.d["profile"]["skill"]["D"]["parts"] = [0.1, 0.4, 0.1]
        with self.assertRaises(ValueError):
            config.resolve(self.d)

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            config.pairs([("a", 0), ("a", 1)])

    def test_comparison(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(
                main([str(DEMO), "--compare", "off", "on", "--json", "--trials", "10"]),
                0,
            )
        res = json.loads(buf.getvalue())
        c = res["comparison"]["metrics"]
        self.assertIsNone(c["triple"]["ratio_of_means"])
        means = [
            v["metrics"]["dps"]["mean"]
            for v in (res["scenarios"]["on"], res["scenarios"]["off"])
        ]
        self.assertAlmostEqual(c["dps"]["difference"]["mean"], means[0] - means[1])
        with redirect_stderr(io.StringIO()):
            self.assertEqual(main([str(DEMO), "--compare", "on", "echo"]), 2)

    def test_cli(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(
                main([str(DEMO), "--scenario", "on", "--trace", "--trials", "1"]), 0
            )
        data = json.loads(buf.getvalue())
        self.assertEqual(list(data["scenarios"]), ["on"])
        self.assertIn("first_trial", data["scenarios"]["on"])
        self.assertNotIn("profile", data)
        self.assertNotIn(str(DEMO), buf.getvalue())
        buf = io.StringIO()
        with redirect_stderr(buf):
            self.assertEqual(main([str(DEMO), "--json", "--scenario", "missing"]), 2)
        self.assertIn("error", json.loads(buf.getvalue()))


if __name__ == "__main__":
    unittest.main()
