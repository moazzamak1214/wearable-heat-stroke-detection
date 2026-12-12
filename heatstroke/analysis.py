"""Reproduce the paper's ANOVA (Table 3) and add the paired analysis."""

from __future__ import annotations

from scipy import stats

from .trial import HEAT


def analyse() -> dict[str, float]:
    before = [r.initial for r in HEAT]
    after = [r.final for r in HEAT]
    drops = [b - a for b, a in zip(before, after)]
    anova = stats.f_oneway(before, after)
    paired = stats.ttest_rel(before, after)
    low, high = paired.confidence_interval(0.95)
    return {
        "mean_before": sum(before) / len(before),
        "mean_after": sum(after) / len(after),
        "mean_drop": sum(drops) / len(drops),
        "anova_f": float(anova.statistic),
        "anova_p": float(anova.pvalue),
        "paired_t": float(paired.statistic),
        "paired_p": float(paired.pvalue),
        "ci_low": float(low),
        "ci_high": float(high),
    }


def main() -> None:
    r = analyse()
    print(f"mean before / after   {r['mean_before']:.2f} / {r['mean_after']:.2f} C")
    print(
        f"mean drop             {r['mean_drop']:.2f} C (95% CI {r['ci_low']:.2f} to {r['ci_high']:.2f})"
    )
    print(f"one-way ANOVA         F = {r['anova_f']:.3f}, p = {r['anova_p']:.6f}")
    print(f"paired t-test         t = {r['paired_t']:.3f}, p = {r['paired_p']:.6f}")


if __name__ == "__main__":
    main()
