"""Run an offline comparison from a single JSON input file."""

import argparse
import json
import sys

from . import __version__, config, report


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python -m icesim",
        description="Offline spell rotation and survival trials",
    )
    parser.add_argument(
        "config",
        nargs="?",
        default="examples/demo.json",
        help="JSON input (default: examples/demo.json)",
    )
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument(
        "--scenario", action="append", help="run only this label (repeatable)"
    )
    parser.add_argument(
        "--trials", type=int, default=200, help="trials per scenario (1 to 10000)"
    )
    parser.add_argument("--seed", type=int, default=42, help="initial random seed")
    parser.add_argument(
        "--check", action="store_true", help="validate without running trials"
    )
    parser.add_argument(
        "--json", action="store_true", help="emit a machine-readable report"
    )
    parser.add_argument(
        "--trace", action="store_true", help="include first trial events and use JSON"
    )
    parser.add_argument(
        "--compare",
        nargs=2,
        metavar=("BASE", "CANDIDATE"),
        help="pair two compatible scenarios by random seed",
    )
    o = parser.parse_args(argv)
    try:
        if not 1 <= o.trials <= 10000 or not 0 <= o.seed <= 2**31 - 1:
            raise ValueError("trials or seed out of range")
        data = config.load(o.config)
        cases = config.resolve(data)
        if o.compare:
            if o.scenario:
                raise ValueError("select --compare or --scenario")
            a, b = o.compare
            if a == b or not set(o.compare) <= cases.keys():
                raise ValueError("select two different scenario labels")
            if cases[a][0] != cases[b][0]:
                raise ValueError("cannot pair boss and survival")
            keys = (
                (("T", 30), ("enemy", 0))
                if cases[a][0] == "boss"
                else (("count", 16), ("gap", 1.5), ("hit", 850))
            )
            if any(cases[a][2].get(k, d) != cases[b][2].get(k, d) for k, d in keys):
                raise ValueError("scenario windows or targets differ")
            o.scenario = o.compare
        if o.scenario:
            if not set(o.scenario) <= cases.keys():
                raise ValueError("unknown scenario")
            cases = {k: cases[k] for k in o.scenario}
        if o.check:
            result = {"valid": True, "source": data["source"], "scenarios": list(cases)}
            print(json.dumps(result))
            return 0
        result = report.evaluate(
            data["source"], cases, o.trials, o.seed, o.trace, o.compare
        )
        print(
            json.dumps(result, allow_nan=False, sort_keys=True)
            if (o.json or o.trace)
            else report.display(result)
        )
        return 0
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError):
        err = "Cannot read the input as a UTF-8 JSON document"
    except ValueError as exc:
        err = str(exc)
    if o.json or o.trace or o.check:
        print(json.dumps({"error": err}), file=sys.stderr)
    else:
        print("Input error: " + err, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
