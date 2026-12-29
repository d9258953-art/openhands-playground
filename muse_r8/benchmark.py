"""Run as python -m muse_r8.benchmark scan|report from the repository root."""
import argparse
import csv
import random
import sys
from collections import Counter
from itertools import product
from pathlib import Path

from .hybrid import Hybrid, Thresholds, decide
from .semantic import ACTIONS, classify

SEED = 8101


def load(name):
    rows = []
    for line in Path(__file__).with_name(name + '.txt').read_text(encoding='utf8').splitlines():
        tag, *texts = line.split()
        label = tag.rstrip('+')
        if label not in ACTIONS | {'ignore', 'clarify'}:
            raise ValueError(tag)
        rows.extend((label, tag.endswith('+'), t) for t in texts)
    random.Random(SEED).shuffle(rows)
    return rows


def prepare(model, rows):
    evidence = [model.evidence(text, has_referent=ctx) for _, ctx, text in rows]
    for e in evidence:
        if e.error:
            raise RuntimeError(f'{model.mode} evaluation aborted: {e.error}')
    return evidence


def metrics(rows, labels):
    hits = tp = fp = rejected = positives = 0
    for (expected, _, _), actual in zip(rows, labels, strict=True):
        positives += expected in ACTIONS
        hits += actual == expected
        rejected += actual not in ACTIONS
        tp += actual in ACTIONS and actual == expected
        fp += actual in ACTIONS and actual != expected
    return dict(hits=hits, total=len(rows), fp=fp, rejected=rejected, tp=tp, positives=positives,
                recall=round(tp / positives, 4), f1=round(2 * tp / (positives + tp + fp), 4))


def scan(model):
    rows = load('tune')
    features = prepare(model, rows)
    grid = ((.36, .46, .56), (.02, .05, .10), (.55, .68, .80))
    if model.mode == 'bge':
        grid = ((.74, .80, .86), (.05, .10, .15), (.72, .78, .84))
    records = []
    for r8, center, margin, veto in product((.45, .53, .63), *grid):
        t = Thresholds(r8, center, margin, veto)
        stats = metrics(rows, (decide(e, t).label for e in features))
        records.append(dict(mode=model.mode, r8=r8, center=center, margin=margin, veto=veto, **stats))
    writer = csv.DictWriter(sys.stdout, records[0].keys(), lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
    safe = [r for r in records if not r['fp']]
    if not safe:
        raise SystemExit('No safe configuration')
    best = max(safe, key=lambda r: (r['tp'], r['margin'], r['center'], r['r8'], -r['veto']))
    print('selected:', best, file=sys.stderr)


def report(model, thresholds):
    from .evaluate import CASES

    for name, rows in [('tune', load('tune')), ('validation', load('validation')), ('r8-public', CASES)]:
        original = [classify(t, has_referent=c).label for _, c, t in rows]
        print(name, 'r8-original', metrics(rows, original))
        for engine in (Hybrid(), model):
            results = [decide(e, thresholds) for e in prepare(engine, rows)]
            stats = metrics(rows, (r.label for r in results))
            paths = Counter(r.path for r in results if r.label in ACTIONS)
            print(name, engine.mode, stats, dict(paths))
            for (expected, _, text), r in zip(rows, results):
                if r.label != expected and r.label in ACTIONS:
                    print('FP:', text, r)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('task', choices=['scan', 'report'])
    parser.add_argument('--bge', metavar='LOCAL_DIR')
    parser.add_argument('--thresholds', type=float, nargs=4, metavar=('R8', 'CENTER', 'MARGIN', 'VETO'))
    args = parser.parse_args()
    engine = Hybrid(model_dir=args.bge) if args.bge is not None else Hybrid.simulation()
    if engine.bank is None:
        parser.error(engine.error)
    if args.task == 'scan':
        scan(engine)
    else:
        thresholds = Thresholds(*args.thresholds) if args.thresholds else engine.defaults
        print(engine.mode, thresholds)
        report(engine, thresholds)
