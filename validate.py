#!/usr/bin/env python3
"""Provjeri predictions.jsonl prije predaje (bez skorovanja).

  python3 validate.py --pred moje.jsonl --data ./data

Vrati exit 0 ako je sve u redu, 1 ako nešto fali. Ne treba nikakav server.
"""
import argparse
import json
import os
import sys

TASKS = ["tool_call", "classification", "ijekavica", "reading", "topic_sib200", "diacritics"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", required=True)
    ap.add_argument("--data", default="data")
    ap.add_argument("--allow-missing", action="store_true",
                    help="dozvoli djelimičnu predaju (npr. samo neki zadaci)")
    a = ap.parse_args()

    expected = {}
    for t in TASKS:
        p = os.path.join(a.data, t + ".jsonl")
        if not os.path.exists(p):
            print("[warn] nema %s" % p)
            continue
        for line in open(p, encoding="utf-8"):
            expected[json.loads(line)["id"]] = t

    seen, dup, bad = {}, 0, 0
    per_task = {t: 0 for t in TASKS}
    with open(a.pred, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except Exception as e:
                print("[greska] red %d nije JSON: %s" % (i, str(e)[:60]))
                bad += 1
                continue
            if "id" not in o:
                print("[greska] red %d nema 'id'" % i)
                bad += 1
                continue
            if "prediction" not in o and "pred" not in o and "output" not in o:
                print("[greska] red %d nema 'prediction'" % i)
                bad += 1
                continue
            if o["id"] in seen:
                dup += 1
            seen[o["id"]] = True
            t = expected.get(o["id"])
            if t is None:
                print("[greska] nepoznat id: %s" % o["id"])
                bad += 1
            else:
                per_task[t] += 1

    missing = [i for i in expected if i not in seen]
    print("predikcija: %d | ocekivano: %d | duplikata: %d | gresaka: %d | fali: %d"
          % (len(seen), len(expected), dup, bad, len(missing)))
    for t in TASKS:
        n = sum(1 for i, tt in expected.items() if tt == t)
        print("  %-14s %4d / %4d" % (t, per_task.get(t, 0), n))
    if missing and not a.allow_missing:
        print("\n[stop] fali %d itema (prvih 5: %s)" % (len(missing), missing[:5]))
        print("       pokreni sa --allow-missing ako predaješ djelimično")
        return 1
    if bad:
        return 1
    print("\nOK — format je ispravan. Skor: python3 score.py --pred %s --data %s" % (a.pred, a.data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
