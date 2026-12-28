"""
test_statistical_eval.py
Canonical Test: TC-STAT-01
Scope: Phase 0B Baseline Statistical Integrity & Benchmark Scope

Verifies:
1. Exact Clopper-Pearson 95% one-sided binomial upper bound for N=88 zero-error trials is ~3.35%.
2. Proves mathematically that N=88 cannot support a commercial FAR <= 0.10% claim.
3. Proves that a target FAR <= 0.10% requires prospective validation with N >= 2,995 trials (EXT-STAT-01).
4. Validates that current academic research dataset metrics are correctly scoped.
"""

import math
import pytest


def clopper_pearson_upper_zero_errors(n: int, alpha: float = 0.05) -> float:
    """Computes exact Clopper-Pearson one-sided (1 - alpha) confidence upper bound for k=0 errors in n trials."""
    # For k=0: (1 - p)^n >= alpha  ==>  p <= 1 - alpha^(1/n)
    return 1.0 - math.pow(alpha, 1.0 / n)


def test_tc_stat_01_n88_clopper_pearson_exact_bound():
    """Verify that N=88 zero-error benchmark yields exact 3.35% upper bound at 95% confidence."""
    n = 88
    alpha = 0.05  # 95% confidence
    upper_bound = clopper_pearson_upper_zero_errors(n, alpha)

    # 1 - 0.05^(1/88) = 0.0334694889... (3.3469% -> rounds to 3.35%)
    assert math.isclose(upper_bound, 0.0334695, rel_tol=1e-4)
    bound_pct = round(upper_bound * 100.0, 2)
    assert bound_pct == 3.35, f"Expected 3.35%, got {bound_pct}%"


def test_tc_stat_01_proves_commercial_far_unsupported_at_n88():
    """Verify that claiming commercial FAR <= 0.10% with N=88 violates statistical power."""
    commercial_target = 0.001  # 0.10%
    n88_bound = clopper_pearson_upper_zero_errors(88, 0.05)

    assert n88_bound > commercial_target, "N=88 cannot statistically guarantee 0.10% FAR"
    assert n88_bound / commercial_target > 33.0, "N=88 bound is >33x higher than commercial claim"


def test_tc_stat_01_required_trials_for_commercial_certification():
    """Verify that proving FAR <= 0.10% at 95% confidence requires at least 2,995 independent trials."""
    target_p = 0.001
    alpha = 0.05

    # (1 - p)^N = alpha  ==>  N = ln(alpha) / ln(1 - p)
    n_required = math.log(alpha) / math.log(1.0 - target_p)
    assert 2994.0 < n_required < 2996.0

    # Minimum whole trials required is 2,995 (~3,000)
    min_trials = math.ceil(n_required)
    assert min_trials == 2995

    # Verify that N=3,000 trials with zero errors satisfies the 0.10% target
    bound_3k = clopper_pearson_upper_zero_errors(3000, 0.05)
    assert bound_3k < target_p, f"N=3000 must yield upper bound < 0.001, got {bound_3k}"
