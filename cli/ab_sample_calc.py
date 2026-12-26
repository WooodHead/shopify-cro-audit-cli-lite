#!/usr/bin/env python3
"""
Zero-dependency A/B Test Sample Size & Revenue Lift Calculator (Python 3 stdlib only).

Usage:
  python3 ab_sample_calc.py --baseline-cvr 2.2 --mde-rel 15 --daily-sessions 1200 --aov 68
"""

from __future__ import annotations

import argparse
import json
import math
from typing import Any


def calculate_ab_plan(
    baseline_cvr_pct: float,
    mde_rel_pct: float,
    daily_sessions: int,
    aov_usd: float,
    confidence: float = 0.95,
    power: float = 0.80,
) -> dict[str, Any]:
    p1 = baseline_cvr_pct / 100.0
    p2 = min(0.99, p1 * (1.0 + mde_rel_pct / 100.0))
    if p1 <= 0 or p1 >= 1 or p2 <= p1 or daily_sessions <= 0:
        raise ValueError("Inputs must satisfy 0 < baseline_cvr < 100, mde_rel > 0, daily_sessions > 0")

    z_alpha = 1.959964 if abs(confidence - 0.95) < 1e-3 else (1.644854 if abs(confidence - 0.90) < 1e-3 else 2.575829)
    z_beta = 0.841621 if abs(power - 0.80) < 1e-3 else 1.281552

    p_bar = (p1 + p2) / 2.0
    num = (z_alpha * math.sqrt(2 * p_bar * (1 - p_bar)) + z_beta * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    n_per_variant = math.ceil(num / ((p2 - p1) ** 2))
    total_sessions = n_per_variant * 2
    est_days = math.ceil(total_sessions / daily_sessions)

    monthly_sessions = daily_sessions * 30
    base_rev = monthly_sessions * p1 * aov_usd
    lift_rev = monthly_sessions * p2 * aov_usd
    delta_monthly = lift_rev - base_rev

    return {
        "baseline_cvr_pct": round(baseline_cvr_pct, 3),
        "target_cvr_pct": round(p2 * 100, 3),
        "mde_rel_pct": round(mde_rel_pct, 2),
        "sample_per_variant": n_per_variant,
        "total_sessions_needed": total_sessions,
        "est_runtime_days": est_days,
        "est_baseline_monthly_rev_usd": round(base_rev, 2),
        "est_monthly_rev_lift_usd": round(delta_monthly, 2),
        "est_annual_rev_lift_usd": round(delta_monthly * 12, 2),
        "note": "Two-sided z-approximation. Run at least 14 full days to cover weekday/weekend cycles.",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="A/B test sample size and monthly revenue lift calculator")
    ap.add_argument("--baseline-cvr", type=float, required=True, help="Baseline conversion rate in percent, e.g. 2.2")
    ap.add_argument("--mde-rel", type=float, required=True, help="Relative minimum detectable lift in percent, e.g. 15")
    ap.add_argument("--daily-sessions", type=int, required=True, help="Average daily sessions on the tested page")
    ap.add_argument("--aov", type=float, default=65.0, help="Average order value in USD")
    ap.add_argument("--confidence", type=float, default=0.95, choices=[0.90, 0.95, 0.99])
    ap.add_argument("--json", action="store_true", help="Output JSON")
    args = ap.parse_args()

    res = calculate_ab_plan(args.baseline_cvr, args.mde_rel, args.daily_sessions, args.aov, args.confidence)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Baseline CVR: {res['baseline_cvr_pct']}% -> Target CVR: {res['target_cvr_pct']}% (+{res['mde_rel_pct']}% rel)")
        print(f"Sample / Variant: {res['sample_per_variant']:,} (Total: {res['total_sessions_needed']:,} sessions)")
        print(f"Est. Runtime: {res['est_runtime_days']} days ({args.daily_sessions:,} sessions/day)")
        print(f"Est. Monthly Lift: +${res['est_monthly_rev_lift_usd']:,.2f} (+${res['est_annual_rev_lift_usd']:,.2f}/yr)")
        print(res["note"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
