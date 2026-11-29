"""Executable reference calculations for research-methods-v2.

These checks validate mathematical definitions and small constructed examples.
They do not execute or reproduce the reported trained-model benchmarks.
Run with Python 3; only the standard library is required.
"""

from __future__ import annotations

from decimal import Decimal
from math import isclose, log
import unittest


def claim_participants(submissions, token, start, end):
    """Authenticated (participant, token, timestamp, authenticated) records in (start,end]."""
    return {
        participant
        for participant, submitted_token, time, authenticated in submissions
        if authenticated and submitted_token == token and start < time <= end
    }


def binary_loss(y, p):
    if not 0 < p < 1:
        raise ValueError("Log-loss predictions must lie strictly between zero and one")
    return -log(p if y else 1 - p)


def augmented_risk(p, q_est, pi_est, selected, outcome=None):
    """One augmented loss; missing outcomes never enter the selected branch."""
    if not 0 < pi_est <= 1:
        raise ValueError("Positive observation propensity is required")
    m_theta = q_est * binary_loss(1, p) + (1 - q_est) * binary_loss(0, p)
    if not selected:
        return m_theta
    if outcome not in (0, 1):
        raise ValueError("A selected observation requires a binary outcome")
    return m_theta + (binary_loss(outcome, p) - m_theta) / pi_est


def expected_augmented_risk(p, q_true, pi_true, q_est, pi_est):
    # Exact expectation over independent A,Y conditional on the covariates (MAR).
    total = 0.0
    for selected, a_prob in [(False, 1 - pi_true), (True, pi_true)]:
        for y, y_prob in [(0, 1 - q_true), (1, q_true)]:
            total += a_prob * y_prob * augmented_risk(p, q_est, pi_est, selected, y)
    return total


def gaussian_budget(rounds, multiplier, order, delta):
    if rounds < 1 or multiplier <= 0 or order <= 1 or not 0 < delta < 1:
        raise ValueError("Invalid privacy-accounting domain")
    rdp = rounds * order / (2 * multiplier**2)
    return rdp, rdp + log(1 / delta) / (order - 1)


def micro_rate(numerators, denominators):
    total = sum(denominators)
    if total <= 0:
        return None
    if any(n < 0 or d < n for n, d in zip(numerators, denominators)):
        raise ValueError("Invalid counts")
    return sum(numerators) / total


def recovery_fraction(discounted_receipts, discounted_costs, index_principal):
    if index_principal <= 0:
        raise ValueError("Positive index principal is required")
    return (sum(discounted_receipts) - sum(discounted_costs)) / index_principal


def qini_index(ranked_normalized_outcomes, treatment, propensity):
    n = len(treatment)
    if not n or len(ranked_normalized_outcomes) != n or len(propensity) != n:
        raise ValueError("A common nonempty evaluation panel is required")
    cumulative = [0.0]
    for y, w, e in zip(ranked_normalized_outcomes, treatment, propensity):
        if not 0 < e < 1 or w not in (0, 1):
            raise ValueError("Binary treatment and positive overlap are required")
        cumulative.append(cumulative[-1] + (w * y / e - (1 - w) * y / (1 - e)) / n)
    adjusted = [gain - (k / n) * cumulative[-1] for k, gain in enumerate(cumulative)]
    return sum((left + right) / (2 * n) for left, right in zip(adjusted, adjusted[1:]))


def smoothed_psi(reference_counts, comparison_counts):
    if len(reference_counts) != 10 or len(comparison_counts) != 10:
        raise ValueError("The reference protocol fixes ten bins")
    if any(count < 0 for count in reference_counts + comparison_counts):
        raise ValueError("Counts cannot be negative")
    n_reference, n_comparison = sum(reference_counts), sum(comparison_counts)
    if not n_reference or not n_comparison:
        return None
    p = [(count + .5) / (n_reference + 5) for count in reference_counts]
    q = [(count + .5) / (n_comparison + 5) for count in comparison_counts]
    return sum((a - b) * log(a / b) for a, b in zip(p, q))


def roc_at_fpr(scores, labels, fpr):
    """Tie-block empirical ROC with linear interpolation, independent of deployment thresholds."""
    positives, negatives = sum(labels), len(labels) - sum(labels)
    if not positives or not negatives or not 0 <= fpr <= 1:
        raise ValueError("Both classes and an in-range FPR are required")
    blocks = {}
    for score, y in zip(scores, labels):
        counts = blocks.setdefault(score, [0, 0])
        counts[y] += 1
    fp = tp = 0
    previous = (0.0, 0.0)
    for score in sorted(blocks, reverse=True):
        n, p = blocks[score]
        fp += n
        tp += p
        current = (fp / negatives, tp / positives)
        if current[0] > fpr:
            fraction = (fpr - previous[0]) / (current[0] - previous[0])
            return previous[1] + fraction * (current[1] - previous[1])
        previous = current
    return previous[1]


class ReferenceMethodsTests(unittest.TestCase):
    def test_duplicate_claim_counts_authenticated_distinct_submitters(self):
        submissions = [('A', 'invoice1', 3, True), ('A', 'invoice1', 4, True)]
        self.assertEqual(len(claim_participants(submissions, 'invoice1', 0, 48)), 1)
        submissions += [('B', 'invoice1', 5, False), ('B', 'invoice1', 49, True)]
        self.assertEqual(len(claim_participants(submissions, 'invoice1', 0, 48)), 1)
        submissions += [('B', 'invoice1', 48, True)]
        self.assertEqual(len(claim_participants(submissions, 'invoice1', 0, 48)), 2)
        self.assertEqual(len(claim_participants(submissions, 'invoice2', 0, 48)), 0)

    def test_augmented_loss_is_doubly_robust_at_fixed_predictor(self):
        p, q_true, pi_true = .3, .2, .4
        target = q_true * binary_loss(1, p) + (1 - q_true) * binary_loss(0, p)
        self.assertAlmostEqual(expected_augmented_risk(p, q_true, pi_true, .8, pi_true), target)
        self.assertAlmostEqual(expected_augmented_risk(p, q_true, pi_true, q_true, .7), target)
        self.assertFalse(isclose(expected_augmented_risk(p, q_true, pi_true, .8, .7), target))

    def test_missing_outcome_loss_depends_on_fitted_predictor(self):
        a = augmented_risk(.2, .1, .4, False)
        b = augmented_risk(.7, .1, .4, False)
        self.assertNotAlmostEqual(a, b)
        with self.assertRaises(ValueError):
            augmented_risk(.2, .1, 0, False)

    def test_gaussian_reference_budget_and_composition(self):
        rdp, eps = gaussian_budget(10, 20, 34, 1e-6)
        self.assertAlmostEqual(rdp, .425)
        self.assertAlmostEqual(eps, .8436518350898264)
        self.assertGreater(gaussian_budget(20, 20, 34, 1e-6)[1], eps)
        # Dividing the sum and noise by the same fixed slot count preserves the multiplier.
        self.assertAlmostEqual((20 / 12) / (1 / 12), 20)

    def test_roc_interpolation_is_not_a_fixed_threshold(self):
        # A tied block containing all cases has a diagonal ROC.
        self.assertAlmostEqual(roc_at_fpr([.5] * 200, [0] * 100 + [1] * 100, .01), .01)
        # Perfect ranking permits full recall before the first false positive.
        self.assertAlmostEqual(roc_at_fpr([.1] * 100 + [.9] * 100, [0] * 100 + [1] * 100, .01), 1)

    def test_micro_aggregation_is_not_unweighted_role_mean(self):
        self.assertAlmostEqual(micro_rate([1, 90], [2, 100]), 91 / 102)
        self.assertNotAlmostEqual(91 / 102, (.5 + .9) / 2)
        self.assertIsNone(micro_rate([0], [0]))

    def test_qini_normalization_is_dimensionless_and_cost_is_subtracted_once(self):
        receipts = [90, 40, 60, 50]
        normalized = [recovery_fraction([value], [10], 100) for value in receipts]
        self.assertEqual(normalized, [.8, .3, .5, .4])
        self.assertAlmostEqual(qini_index(normalized, [1, 0, 1, 0], [.5] * 4), .175)
        # Expressing the same cash flows and principal in cents does not change Qini.
        in_cents = [recovery_fraction([value * 100], [1000], 10000) for value in receipts]
        self.assertEqual(normalized, in_cents)
        with self.assertRaises(ValueError):
            recovery_fraction([90], [10], 0)

    def test_psi_smooths_empty_bins_but_never_invents_an_observed_distribution(self):
        left, right = [10] + [0] * 9, [0, 10] + [0] * 8
        self.assertGreater(smoothed_psi(left, right), 0)
        self.assertAlmostEqual(smoothed_psi(left, right), smoothed_psi(right, left))
        self.assertEqual(smoothed_psi(left, left), 0)
        self.assertIsNone(smoothed_psi([0] * 10, right))

    def test_positive_capacity_gain_differs_from_signed_gain(self):
        deltas, probabilities, cost = [10000, -10000], [.5, .5], 1000
        pcg = sum(p * max(0, delta) for p, delta in zip(probabilities, deltas)) - cost
        net = sum(p * delta for p, delta in zip(probabilities, deltas)) - cost
        self.assertEqual(pcg, 4000)
        self.assertEqual(net, -1000)

    def test_raroc_uses_currency_capital_and_scales_consistently(self):
        def raroc(scale):
            income, funding, operating, ead = (v * scale for v in (8000, 4000, 1000, 100000))
            expected_loss = .02 * .4 * ead
            capital = .1 * ead
            return (income - funding - operating - expected_loss) / capital
        self.assertAlmostEqual(raroc(1), .22)
        self.assertAlmostEqual(raroc(2), .22)

    def test_exact_portfolio_reference_inputs(self):
        d = Decimal
        gross = sum(map(d, ['887400', '706800', '192000', '246000']))
        self.assertEqual(gross, d('2032200'))
        self.assertEqual(gross - d('164200'), d('1868000'))
        self.assertEqual(round(78.5 / 5.1, 1), 15.4)
        self.assertEqual(sum([24, 184, 45, 327, 12805, 150]), 13535)


if __name__ == '__main__':
    unittest.main(verbosity=2)
