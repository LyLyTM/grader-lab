"""Benchmark tables for grader-lab. Run: PYTHONPATH=. python3 benchmarks/bench.py"""
from fractions import Fraction as F

from grader_lab.core import (
    GRADERS, bug_survival, corpus, eval_surface, grader_stats, human_rate,
    make_tolerance_abs, make_tolerance_rel, model_score, pairwise_disagreement,
)

ROWS = corpus()


def pct(x):
    return f"{float(x) * 100:.1f}%"


print(f"== Census: {len(ROWS)} (reference, answer) rows, "
      f"human accepts {pct(human_rate(ROWS))} ==")
print(f"{'grader':<20}{'accept':>8}{'false+':>8}{'false-':>8}{'accuracy':>10}")
for name, g in GRADERS.items():
    s = grader_stats(g, ROWS)
    print(f"{name:<20}{pct(s['accept_rate']):>8}{s['false_accept']:>8}"
          f"{s['false_reject']:>8}{pct(s['accuracy']):>10}")

print("\n== Pairwise disagreement (largest) ==")
names = list(GRADERS)
pairs = sorted(
    ((pairwise_disagreement(GRADERS[a], GRADERS[b], ROWS), a, b)
     for i, a in enumerate(names) for b in names[i + 1:]),
    reverse=True)
for d, a, b in pairs[:5]:
    print(f"{a} vs {b}: {d} = {pct(d)}")

print("\n== Tolerance sweep (absolute) ==")
for eps in (F(1, 1000), F(1, 100), F(1, 20), F(1, 10), F(1, 4)):
    s = grader_stats(make_tolerance_abs(eps), ROWS)
    print(f"eps={eps}: accept {pct(s['accept_rate'])}, "
          f"false+ {s['false_accept']}, false- {s['false_reject']}")
print("== Tolerance sweep (relative) ==")
for eps in (F(1, 1000), F(1, 100), F(1, 10)):
    s = grader_stats(make_tolerance_rel(eps), ROWS)
    print(f"eps={eps}: accept {pct(s['accept_rate'])}, "
          f"false+ {s['false_accept']}, false- {s['false_reject']}")

print("\n== Model style x grader score (ranking flips) ==")
styles = ("plain", "fraction", "boxed", "decimal2")
print(f"{'grader':<20}" + "".join(f"{s:>10}" for s in styles))
for name, g in GRADERS.items():
    print(f"{name:<20}" + "".join(
        f"{pct(model_score(g, s)):>10}" for s in styles))

print("\n== Copied-bug survival after 4 periods ==")
for k in (1, 5, 12, 25):
    for p in (F(1, 20), F(1, 5)):
        prob, exp = bug_survival(k, p, 4)
        print(f"copies={k:>2} p_edit={p}: P(>=1 buggy copy)={pct(prob)}, "
              f"E[buggy copies]={float(exp):.2f}")

print("\n== eval() surface: safe parser accepts? ==")
for payload, ok in eval_surface():
    print(f"{payload:<28} {'parsed' if ok else 'rejected'}")
