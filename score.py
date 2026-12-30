#!/usr/bin/env python3
"""BosnianBench — scorer (samo stdlib).

Ulaz:  predictions.jsonl, jedan red po itemu:
         {"id": "ij_000", "prediction": "Mlijeko je lijepo, a vrijeme je vedro."}
       (za tool_call prediction može biti i JSON objekat ili cijeli <tool_call> tekst)

Izlaz: JSON sa skorom po zadatku + Overall Index (prosjek 5 zadataka, 0-100).

  python3 score.py --pred moje.jsonl --data ./data
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
import unicodedata

TASKS = ["tool_call", "classification", "ijekavica", "reading", "topic_sib200", "diacritics"]


# ---------------------------------------------------------------- helpers
def norm_label(s):
    s = unicodedata.normalize("NFC", str(s or "")).strip().lower()
    return re.sub(r"\s+", " ", s)


def words(s):
    s = unicodedata.normalize("NFC", str(s or "")).lower()
    return re.findall(r"[a-zčćžšđ0-9]+", s.replace("đ", "đ"))


def norm_text(s):
    return " ".join(words(s))


def parse_tool_call(pred):
    """Vrati (name, args) iz bilo kojeg razumnog formata."""
    if isinstance(pred, dict):
        d = pred
    else:
        s = str(pred or "")
        seg = s.split("<tool_call>")[-1].split("</tool_call>")[0] if "<tool_call>" in s else s
        d = None
        for cand in (seg, s):
            cand = cand.strip()
            if not cand:
                continue
            try:
                d = json.loads(cand)
                break
            except Exception:
                m = re.search(r"\{.*\}", cand, re.S)
                if m:
                    try:
                        d = json.loads(m.group(0))
                        break
                    except Exception:
                        pass
        if d is None:
            return None, None
    if isinstance(d, str):
        try:
            d = json.loads(d)
        except Exception:
            return None, None
    if not isinstance(d, dict):
        return None, None
    if "function" in d and isinstance(d["function"], dict):
        d = d["function"]
    name = d.get("name") or d.get("tool") or d.get("function")
    args = d.get("arguments", d.get("args", d.get("parameters")))
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except Exception:
            args = {}
    return name, args if isinstance(args, dict) else {}


def norm_args(args):
    out = {}
    for k, v in (args or {}).items():
        if isinstance(v, str):
            out[k] = norm_label(v)
        elif isinstance(v, (int, float)):
            out[k] = ("num", float(v))
        elif isinstance(v, dict):
            out[k] = json.dumps(norm_args(v), sort_keys=True, ensure_ascii=False)
        else:
            out[k] = norm_label(str(v))
    return out


def f1_tokens(pred, gold):
    p, g = words(pred), words(gold)
    if not p and not g:
        return 1.0
    if not p or not g:
        return 0.0
    common = {}
    for w in p:
        common[w] = common.get(w, 0) + 1
    hit = 0
    for w in g:
        if common.get(w, 0) > 0:
            hit += 1
            common[w] -= 1
    if hit == 0:
        return 0.0
    prec, rec = hit / len(p), hit / len(g)
    return 2 * prec * rec / (prec + rec)


def macro_f1(pairs, labels):
    tp = {l: 0 for l in labels}
    fp = {l: 0 for l in labels}
    fn = {l: 0 for l in labels}
    for gold, pred in pairs:
        if gold == pred:
            tp[gold] += 1
        else:
            fp[pred] = fp.get(pred, 0) + 1
            fn[gold] = fn.get(gold, 0) + 1
    scores = []
    for l in labels:
        denom = 2 * tp[l] + fp[l] + fn[l]
        scores.append(0.0 if denom == 0 else 2 * tp[l] / denom)
    return sum(scores) / max(1, len(scores))


# ---------------------------------------------------------------- per-task
def score_tool_call(rows, preds):
    good_name = good_args = good_exact = n = 0
    errors = []
    for r in rows:
        n += 1
        p = preds.get(r["id"])
        name, args = parse_tool_call(p)
        gold = r["gold"]
        ok_name = name == gold["name"]
        ok_args = ok_name and norm_args(args) == norm_args(gold["arguments"])
        good_name += ok_name
        good_args += ok_args
        if ok_args:
            good_exact += 1
        elif len(errors) < 5:
            errors.append({"id": r["id"], "pred": str(p)[:120]})
    _v = [bool(preds.get(r["id"])) and (parse_tool_call(preds.get(r["id"]))[1] == r["gold"]["arguments"]) and (parse_tool_call(preds.get(r["id"]))[0] == r["gold"]["name"]) for r in rows]
    _lo, _hi = bootstrap_ci(_v)
    return {"task": "tool_call", "n": n, "score": 100.0 * good_exact / max(1, n), "ci95": [_lo, _hi],
            "name_acc": 100.0 * good_name / max(1, n),
            "args_acc": 100.0 * good_args / max(1, n),
            "examples_of_failures": errors}


def score_classification(rows, preds):
    pairs = []
    missing = 0
    for r in rows:
        p = preds.get(r["id"])
        if p is None:
            missing += 1
        pairs.append((norm_label(r["gold"]), norm_label(p)))
    acc = sum(1 for g, p in pairs if g == p) / max(1, len(pairs))
    labels = sorted({g for g, _ in pairs})
    _lo, _hi = bootstrap_ci([g == p for g, p in pairs])
    return {"task": "classification", "n": len(pairs), "score": 100.0 * acc, "ci95": [_lo, _hi],
            "accuracy": 100.0 * acc, "macro_f1": 100.0 * macro_f1(pairs, labels), "missing": missing}


def score_ijekavica(rows, preds):
    good = 0
    why = {"must": 0, "trap": 0, "similarity": 0, "empty": 0}
    for r in rows:
        p = norm_label(preds.get(r["id"]))
        if not p:
            why["empty"] += 1
            continue
        pw = set(words(p))
        if any(m not in pw for m in r["must"]):
            why["must"] += 1
            continue
        if any(t in pw for t in r["trap"]):
            why["trap"] += 1
            continue
        ratio = difflib.SequenceMatcher(None, norm_text(p), norm_text(r["gold"])).ratio()
        if ratio < 0.90:
            why["similarity"] += 1
            continue
        good += 1
    n = len(rows)
    _v = []
    for r in rows:
        p = norm_label(preds.get(r["id"]))
        pw = set(words(p))
        _v.append(bool(p) and all(m in pw for m in r["must"]) and not any(t in pw for t in r["trap"]) and difflib.SequenceMatcher(None, norm_text(p), norm_text(r["gold"])).ratio() >= 0.90)
    _lo, _hi = bootstrap_ci(_v)
    return {"task": "ijekavica", "n": n, "score": 100.0 * good / max(1, n), "ci95": [_lo, _hi],
            "passed": good, "reasons": why}


def score_reading(rows, preds):
    em = f1 = 0.0
    for r in rows:
        p = preds.get(r["id"]) or ""
        em += 1.0 if norm_text(p) == norm_text(r["gold"]) else 0.0
        f1 += f1_tokens(p, r["gold"])
    n = len(rows)
    _v = [1.0 if norm_text(preds.get(r["id"]) or "") == norm_text(r["gold"]) else 0.0 for r in rows]
    _lo, _hi = bootstrap_ci(_v)
    return {"task": "reading", "n": n, "score": 100.0 * f1 / max(1, n), "ci95": [_lo, _hi],
            "em": 100.0 * em / max(1, n), "f1": 100.0 * f1 / max(1, n)}


def score_diacritics(rows, preds):
    """Vrati dijakritike: word-level EM (glavni) + char accuracy (detalj)."""
    wem = 0
    ch_ok = ch_all = 0
    for r in rows:
        p = str(preds.get(r["id"]) or "").strip()
        if not p:
            ch_all += len(r["gold"])
            continue
        if " ".join(p.lower().split()) == " ".join(r["gold"].lower().split()):
            wem += 1
        # char accuracy preko poravnanja po riječima (do prvih N)
        pw, gw = p.split(), r["gold"].split()
        for a, b in zip(pw, gw):
            ch_all += max(len(a), len(b))
            ch_ok += sum(1 for x, y in zip(a, b) if x == y)
        ch_all += sum(len(w) for w in gw[len(pw):])
    n = len(rows)
    _v = [" ".join((str(preds.get(r["id"]) or "")).lower().split()) == " ".join(r["gold"].lower().split()) for r in rows]
    _lo, _hi = bootstrap_ci(_v)
    return {"task": "diacritics", "n": n, "score": 100.0 * wem / max(1, n),
            "ci95": [_lo, _hi], "word_em": 100.0 * wem / max(1, n),
            "char_acc": 100.0 * ch_ok / max(1, ch_all)}


def score_topic(rows, preds):
    pairs = [(norm_label(r["gold"]), norm_label(preds.get(r["id"]))) for r in rows]
    acc = sum(1 for g, p in pairs if g == p) / max(1, len(pairs))
    labels = sorted({g for g, _ in pairs})
    _lo, _hi = bootstrap_ci([g == p for g, p in pairs])
    return {"task": "topic_sib200", "n": len(pairs), "score": 100.0 * acc, "ci95": [_lo, _hi],
            "accuracy": 100.0 * acc, "macro_f1": 100.0 * macro_f1(pairs, labels)}


SCORERS = {"tool_call": score_tool_call, "classification": score_classification,
           "ijekavica": score_ijekavica, "reading": score_reading,
           "topic_sib200": score_topic, "diacritics": score_diacritics}


CHANCE = {"tool_call": 0.0, "classification": 25.0, "ijekavica": 0.0,
          "reading": 0.0, "topic_sib200": 100.0 / 7.0, "diacritics": 0.0}


def bootstrap_ci(values, n=1000, alpha=0.05):
    """95% CI za prosjek (binarne vrijednosti po itemu)."""
    import random as _r
    vals = [1.0 if v else 0.0 for v in values]
    if not vals:
        return None, None
    rng = _r.Random(12345)
    means = []
    k = len(vals)
    for _ in range(n):
        means.append(sum(vals[rng.randrange(k)] for _ in range(k)) / k)
    means.sort()
    lo = means[int(alpha / 2 * n)]
    hi = means[int((1 - alpha / 2) * n) - 1]
    return 100 * lo, 100 * hi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", required=True, help="predictions.jsonl")
    ap.add_argument("--data", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
    ap.add_argument("--tasks", default=",".join(TASKS))
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    preds = {}
    with open(a.pred, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            o = json.loads(line)
            if "id" not in o:
                sys.exit("svaki red mora imati 'id'")
            preds[o["id"]] = o.get("prediction", o.get("pred", o.get("output")))

    results = []
    for task in a.tasks.split(","):
        task = task.strip()
        if not task:
            continue
        p = os.path.join(a.data, task + ".jsonl")
        rows = [json.loads(l) for l in open(p, encoding="utf-8")]
        missing = sum(1 for r in rows if r["id"] not in preds)
        if missing:
            print("[warn] %s: %d/%d itema bez predikcije" % (task, missing, len(rows)))
        results.append(SCORERS[task](rows, preds))

    for r in results:
        ch = CHANCE.get(r["task"], 0.0)
        r["chance"] = round(ch, 2)
        r["above_chance"] = round(max(0.0, (r["score"] - ch) / max(1e-9, 100.0 - ch)) * 100.0, 2)
    _w = sum(r["n"] for r in results)
    overall = sum(r["score"] * r["n"] for r in results) / max(1, _w)
    adj = sum(r["above_chance"] * r["n"] for r in results) / max(1, _w)
    out = {"benchmark": "BosnianBench", "version": "2.0",
           "n_predictions": len(preds), "tasks": results,
           "overall_index": round(overall, 2),
           "overall_above_chance": round(adj, 2)}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if a.out:
        json.dump(out, open(a.out, "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
