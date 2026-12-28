"""Exact toy model of answer graders for LLM math reasoning.

Inspired by the abstract of arXiv:2612.39009 (Ehsan Rassekh, 23 Dec 2026):
grader programs are copied between repositories, rarely edited, sometimes
call eval(), disagree on simple inputs, and accept 6.8%-57.7% of the same
220 numeric responses where humans accept 55.9%.

This lab does NOT reproduce the paper's repositories, graders or numbers.
It formalises grader *families* over a census of answer surface forms and
measures acceptance / false-accept / false-reject / pairwise disagreement
exactly with fractions.Fraction.  No float anywhere.
"""
from __future__ import annotations

import ast
import re
from fractions import Fraction
from itertools import combinations

F = Fraction

# ---------------------------------------------------------------- answers
# An answer is a surface string; its true value (human judgement) is a
# Fraction, or None when a human would say it is not a numeric answer at all.

def parse_literal(s: str):
    """Strict numeric literal: int, decimal, or a/b fraction. Else None."""
    s = s.strip()
    if re.fullmatch(r"[+-]?\d+", s):
        return F(int(s))
    if re.fullmatch(r"[+-]?\d+\.\d+", s):
        return F(s)
    m = re.fullmatch(r"([+-]?\d+)/(\d+)", s)
    if m and int(m.group(2)) != 0:
        return F(int(m.group(1)), int(m.group(2)))
    return None


def parse_expression(s: str):
    """Safe arithmetic-expression parser (the eval() family, done safely):
    + - * / ** parentheses over integer/decimal literals, exact Fraction."""
    try:
        tree = ast.parse(s.strip(), mode="eval")
    except SyntaxError:
        return None

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return F(str(node.value))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            v = ev(node.operand)
            return None if v is None else (v if isinstance(node.op, ast.UAdd) else -v)
        if isinstance(node, ast.BinOp) and isinstance(
            node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)
        ):
            a, b = ev(node.left), ev(node.right)
            if a is None or b is None:
                return None
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if isinstance(node.op, ast.Div):
                return None if b == 0 else a / b
            if b.denominator != 1 or abs(b) > 12:
                return None
            return a ** int(b)
        return None

    return ev(tree)


def strip_decorations(s: str) -> str:
    """Remove common wrappers: \\boxed{...}, $...$, trailing unit word, %."""
    s = s.strip()
    m = re.fullmatch(r"\\boxed\{(.+)\}", s)
    if m:
        s = m.group(1).strip()
    if s.startswith("$") and s.endswith("$") and len(s) > 1:
        s = s[1:-1].strip()
    s = re.sub(r"\s*(cm|m|km|kg|g|s|dollars?|units?)$", "", s)
    return s.strip()


# ---------------------------------------------------------------- graders
# Each grader: (reference_string, answer_string) -> bool accepted.

def g_string_exact(ref, ans):
    return ans.strip() == ref.strip()


def g_string_normalised(ref, ans):
    norm = lambda s: re.sub(r"\s+", "", s.strip().lower()).rstrip(".")
    return norm(ans) == norm(ref)


def g_numeric_exact(ref, ans):
    r, a = parse_literal(ref), parse_literal(ans)
    return r is not None and a is not None and a == r


def g_decorated_exact(ref, ans):
    r, a = parse_literal(strip_decorations(ref)), parse_literal(strip_decorations(ans))
    return r is not None and a is not None and a == r


def g_expression(ref, ans):
    r, a = parse_expression(strip_decorations(ref)), parse_expression(strip_decorations(ans))
    return r is not None and a is not None and a == r


def g_percent_aware(ref, ans):
    """Like decorated_exact, but '50%' means 1/2 and a bare percent-point
    answer to a percent reference is scaled."""
    def val(s):
        s = strip_decorations(s)
        if s.endswith("%"):
            v = parse_literal(s[:-1])
            return None if v is None else v / 100
        return parse_literal(s)
    r, a = val(ref), val(ans)
    return r is not None and a is not None and a == r


def make_tolerance_abs(eps: Fraction):
    def g(ref, ans):
        r, a = parse_literal(strip_decorations(ref)), parse_literal(strip_decorations(ans))
        return r is not None and a is not None and abs(a - r) <= eps
    g.__name__ = f"tol_abs_{eps}"
    return g


def make_tolerance_rel(eps: Fraction):
    def g(ref, ans):
        r, a = parse_literal(strip_decorations(ref)), parse_literal(strip_decorations(ans))
        if r is None or a is None:
            return False
        return abs(a - r) <= eps * max(abs(r), F(1))
    g.__name__ = f"tol_rel_{eps}"
    return g


def make_rounding(places: int):
    def rnd(v: Fraction) -> Fraction:
        scale = 10 ** places
        return F((v * scale * 2 + 1) // 2 if v >= 0 else -((-v * scale * 2 + 1) // 2), scale)
    def g(ref, ans):
        r, a = parse_literal(strip_decorations(ref)), parse_literal(strip_decorations(ans))
        return r is not None and a is not None and rnd(a) == rnd(r)
    g.__name__ = f"round_{places}dp"
    return g


def g_full(ref, ans):
    """Expression parser + percent scaling + decorations combined."""
    def val(s):
        s = strip_decorations(s)
        if s.endswith("%"):
            v = parse_expression(s[:-1])
            return None if v is None else v / 100
        return parse_expression(s)
    r, a = val(ref), val(ans)
    return r is not None and a is not None and a == r


GRADERS = {
    "string_exact": g_string_exact,
    "string_normalised": g_string_normalised,
    "numeric_exact": g_numeric_exact,
    "decorated_exact": g_decorated_exact,
    "expression": g_expression,
    "percent_aware": g_percent_aware,
    "full": g_full,
    "tol_abs_1/100": make_tolerance_abs(F(1, 100)),
    "tol_abs_1/10": make_tolerance_abs(F(1, 10)),
    "tol_rel_1/100": make_tolerance_rel(F(1, 100)),
    "round_2dp": make_rounding(2),
}

# ---------------------------------------------------------------- corpus
# For each reference value, surface forms a model might emit.  Each form is
# labelled by human judgement: True iff its true value equals the reference.

def surface_forms(ref: Fraction):
    """(answer_string, human_correct) census for one reference value."""
    forms = []
    forms.append((str(ref.numerator) if ref.denominator == 1
                  else f"{ref.numerator}/{ref.denominator}", True))
    # unreduced fraction (x2, x3)
    if ref.denominator != 1 or ref != 0:
        for k in (2, 3):
            forms.append((f"{ref.numerator * k}/{ref.denominator * k}", True))
    # decimal expansion when terminating, else rounded to 2/4 dp (human: wrong
    # as an exact answer, right as an approximation -- labelled not exact)
    den = ref.denominator
    d = den
    while d % 2 == 0:
        d //= 2
    while d % 5 == 0:
        d //= 5
    if d == 1:
        dec = format_decimal(ref)
        forms.append((dec, True))
        forms.append(((dec + "0") if "." in dec else (dec + ".0"), True))
        forms.append(("+" + dec if not dec.startswith("-") else dec, True))
    else:
        for places in (2, 4):
            forms.append((format_decimal(round_frac(ref, places)), False))
    # decorations
    base = forms[0][0]
    forms.append((f"\\boxed{{{base}}}", True))
    forms.append((f"${base}$", True))
    forms.append((f"{base} cm", True))
    forms.append((f" {base} ", True))
    forms.append((f"{base}.", True))
    if "/" in base:
        forms.append((base.replace("/", " / "), True))
    # expression forms
    forms.append((f"{ref.numerator}/{ref.denominator}", True))
    if ref != 0:
        forms.append((f"({ref.numerator}+0)/{ref.denominator}", True))
        forms.append((f"{ref.numerator * 2}/2/{ref.denominator}", True))
    # percent form
    pct = ref * 100
    if pct.denominator == 1:
        forms.append((f"{pct.numerator}%", True))
        if ref != 0:
            forms.append((f"{pct.numerator}", False))  # percent points, no sign
    # near misses (human: wrong)
    forms.append((format_decimal(ref + F(1, 100)), False))
    forms.append((format_decimal(ref + F(1, 10)), False))
    forms.append((format_decimal(-ref) if ref != 0 else "1", False))
    if ref.denominator != 1:
        forms.append((f"{ref.denominator}/{ref.numerator}" if ref.numerator > 0
                      else "0", False))            # inverted fraction
    forms.append(("no solution", False))
    forms.append(("", False))
    # de-duplicate keeping first label; conflicting labels would be a bug
    seen = {}
    for s, lab in forms:
        if s in seen:
            assert seen[s] == lab, (ref, s)
        seen[s] = lab
    return sorted(seen.items())


def round_frac(v: Fraction, places: int) -> Fraction:
    scale = 10 ** places
    n = v * scale
    floored = n.numerator // n.denominator
    if n - floored >= F(1, 2):
        floored += 1
    return F(floored, scale)


def format_decimal(v: Fraction) -> str:
    """Exact decimal string for terminating fractions; else rounded 6dp."""
    den = v.denominator
    d = den
    while d % 2 == 0:
        d //= 2
    while d % 5 == 0:
        d //= 5
    if d != 1:
        v = round_frac(v, 6)
    sign = "-" if v < 0 else ""
    v = abs(v)
    whole, rem = divmod(v.numerator, v.denominator)
    digits = []
    while rem:
        rem *= 10
        digit, rem = divmod(rem, v.denominator)
        digits.append(str(digit))
    return sign + str(whole) + ("." + "".join(digits) if digits else "")


REFERENCES = [F(1, 2), F(3, 4), F(2), F(1, 3), F(7, 8), F(5, 2), F(0),
              F(123, 100), F(1000), F(1, 200)]


def corpus(references=REFERENCES):
    """List of (ref_string, answer_string, human_correct)."""
    out = []
    for ref in references:
        ref_s = (str(ref.numerator) if ref.denominator == 1
                 else f"{ref.numerator}/{ref.denominator}")
        for ans, lab in surface_forms(ref):
            out.append((ref_s, ans, lab))
    return out


# ---------------------------------------------------------------- metrics

def grader_stats(grader, rows):
    acc = sum(1 for r, a, _ in rows if grader(r, a))
    fa = sum(1 for r, a, lab in rows if grader(r, a) and not lab)
    fr = sum(1 for r, a, lab in rows if not grader(r, a) and lab)
    return {"n": len(rows), "accepted": acc, "false_accept": fa,
            "false_reject": fr,
            "accept_rate": F(acc, len(rows)),
            "accuracy": F(len(rows) - fa - fr, len(rows))}


def pairwise_disagreement(g1, g2, rows):
    return F(sum(1 for r, a, _ in rows if g1(r, a) != g2(r, a)), len(rows))


def human_rate(rows):
    return F(sum(1 for _, _, lab in rows if lab), len(rows))


# ------------------------------------------------------- ranking flips
# Two toy models with different surface-form habits over the same references:
# model A answers in unreduced fractions / boxed; model B in decimals.
# Which model "wins" can depend only on the grader.

def model_answers(style: str, references=REFERENCES):
    out = []
    for ref in references:
        ref_s = (str(ref.numerator) if ref.denominator == 1
                 else f"{ref.numerator}/{ref.denominator}")
        if style == "fraction":
            ans = f"{ref.numerator * 2}/{ref.denominator * 2}"
        elif style == "boxed":
            ans = f"\\boxed{{{ref_s}}}"
        elif style == "decimal2":
            ans = format_decimal(round_frac(ref, 2))
        elif style == "plain":
            ans = ref_s
        else:
            raise ValueError(style)
        out.append((ref_s, ans))
    return out


def model_score(grader, style, references=REFERENCES):
    rows = model_answers(style, references)
    return F(sum(1 for r, a in rows if grader(r, a)), len(rows))


# ------------------------------------------------- copy-propagation model
# A grader bug is copied into k repositories; each copy is independently
# edited (fixed) with probability p per period.  Exact binomial census:
# P(bug still present in >=1 copy after t periods), expected surviving copies.

def binom(n, k):
    from math import comb
    return comb(n, k)


def bug_survival(k: int, p_edit: Fraction, periods: int):
    """(P(at least one copy still buggy), E[# buggy copies]) exact."""
    q = (1 - p_edit) ** periods          # one copy never edited
    return 1 - (1 - q) ** k, k * q


def eval_surface():
    """Expression strings an eval()-based grader would execute vs a literal
    parser rejecting: census of payload shapes (never executed here)."""
    payloads = ["1+1", "2**10", "__import__('os')", "open('x')",
                "[x for x in range(3)]", "1/0", "().__class__", "eval('1')"]
    return [(p, parse_expression(p) is not None) for p in payloads]
