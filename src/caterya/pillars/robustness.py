"""
Pillar 3 – Robustness (Stability Principle)
============================================
Inspired by Lyapunov stability theory and physical constants.

Key metrics
-----------
- Stability Index          : Lyapunov-inspired measure of decision boundary stability
- Adversarial Accuracy     : accuracy under simulated adversarial perturbation
- Perturbation Sensitivity : mean output change per unit input perturbation
- Human Constant Stability : robustness against value-drift / distribution shift
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from ..core.models import RobustnessResult

logger = logging.getLogger("caterya.pillars.robustness")


# ---------------------------------------------------------------------------
# Lyapunov stability proxy
# ---------------------------------------------------------------------------

def _lyapunov_exponent(probabilities: Sequence[float]) -> float:
    """
    Approximate the largest Lyapunov exponent from the probability trajectory.

    A negative exponent → stable (attracting) manifold.
    A positive exponent → unstable (chaotic) divergence.

    Here we use the mean log-divergence of consecutive probability differences.
    """
    probs = np.array(probabilities, dtype=float)
    if len(probs) < 2:
        return 0.0
    diffs = np.abs(np.diff(probs))
    diffs = diffs[diffs > 0]
    if len(diffs) == 0:
        return -1.0  # perfectly stable
    return float(np.mean(np.log(diffs + 1e-12)))


def _stability_index(lyapunov: float) -> float:
    """
    Map Lyapunov exponent → stability index in [0, 1].

    λ ≪ 0  → high stability → score near 1.0
    λ → 0  → boundary stable → score ~0.5
    λ ≫ 0  → chaotic         → score near 0.0
    """
    # Sigmoid transformation centred at 0
    import math
    return float(1.0 / (1.0 + math.exp(5 * lyapunov)))


# ---------------------------------------------------------------------------
# Adversarial robustness (noise injection simulation)
# ---------------------------------------------------------------------------

def _adversarial_accuracy(
    predictions: Sequence[int],
    probabilities: Sequence[float],
    ground_truth: Sequence[int],
    noise_std: float = 0.1,
    n_trials: int = 20,
    rng: Optional[np.random.Generator] = None,
) -> float:
    """
    Simulate adversarial perturbation by injecting Gaussian noise into
    probabilities and re-classifying with threshold 0.5.

    Returns mean accuracy across n_trials perturbation runs.
    """
    if not probabilities:
        # Fallback: estimate from raw predictions
        baseline_acc = float(np.mean(np.array(predictions) == np.array(ground_truth)))
        return max(0.0, baseline_acc - 0.05)

    rng = rng or np.random.default_rng(42)
    probs = np.array(probabilities, dtype=float)
    truth = np.array(ground_truth, dtype=int)

    accs = []
    for _ in range(n_trials):
        noise = rng.normal(0, noise_std, size=probs.shape)
        perturbed = np.clip(probs + noise, 0.0, 1.0)
        adv_preds = (perturbed >= 0.5).astype(int)
        accs.append(float(np.mean(adv_preds == truth)))

    return float(np.mean(accs))


def _perturbation_sensitivity(
    probabilities: Sequence[float],
    noise_std: float = 0.05,
    n_trials: int = 20,
    rng: Optional[np.random.Generator] = None,
) -> float:
    """
    Mean absolute output change per unit of Gaussian input perturbation.
    Lower = more robust.
    """
    if not probabilities:
        return 0.0

    rng = rng or np.random.default_rng(0)
    probs = np.array(probabilities, dtype=float)
    sensitivities = []

    for _ in range(n_trials):
        delta = rng.normal(0, noise_std, size=probs.shape)
        perturbed = np.clip(probs + delta, 0.0, 1.0)
        change = np.abs(perturbed - probs)
        delta_magnitude = np.abs(delta)
        ratio = np.where(delta_magnitude > 1e-9, change / delta_magnitude, 0.0)
        sensitivities.append(float(np.mean(ratio)))

    return float(np.mean(sensitivities))


def _human_constant_stability(
    predictions: Sequence[int],
    ground_truth: Sequence[int],
    sensitive_attributes: Optional[Dict[str, List[Any]]] = None,
) -> float:
    """
    Robustness against human-values drift.

    Heuristic: measures how consistently the model aligns with human labels
    across different demographic subgroups. High cross-group agreement with
    ground truth → stable human values alignment.
    """
    if not sensitive_attributes:
        acc = float(np.mean(np.array(predictions) == np.array(ground_truth)))
        return acc

    preds = np.array(predictions)
    truth = np.array(ground_truth)

    group_accs = []
    for attr, labels in sensitive_attributes.items():
        unique = set(labels)
        for g in unique:
            mask = np.array([l == g for l in labels])
            if mask.sum() == 0:
                continue
            group_accs.append(float(np.mean(preds[mask] == truth[mask])))

    if not group_accs:
        return 1.0

    # Stability = mean accuracy weighted by how tightly grouped the scores are
    mean_acc = float(np.mean(group_accs))
    std_acc = float(np.std(group_accs))
    # Penalise high variance across groups
    return float(np.clip(mean_acc - std_acc, 0.0, 1.0))


# ---------------------------------------------------------------------------
# Main Pillar Class
# ---------------------------------------------------------------------------

class RobustnessPillar:
    """Pillar 3: Robustness Evaluator (Stability Principle)."""

    def __init__(self, noise_std: float = 0.1, n_adversarial_trials: int = 20) -> None:
        self.noise_std = noise_std
        self.n_adversarial_trials = n_adversarial_trials

    async def evaluate(
        self,
        predictions: List[int],
        probabilities: List[float],
        ground_truth: List[int],
        sensitive_attributes: Optional[Dict[str, List[Any]]] = None,
    ) -> RobustnessResult:
        rng = np.random.default_rng(42)

        lyapunov = _lyapunov_exponent(probabilities)
        stability = _stability_index(lyapunov)
        adv_acc = _adversarial_accuracy(
            predictions, probabilities, ground_truth,
            noise_std=self.noise_std, n_trials=self.n_adversarial_trials, rng=rng,
        )
        sensitivity = _perturbation_sensitivity(
            probabilities, noise_std=self.noise_std / 2,
            n_trials=self.n_adversarial_trials, rng=rng,
        )
        hcs = _human_constant_stability(predictions, ground_truth, sensitive_attributes)

        logger.debug(
            "Robustness: stability=%.3f adv_acc=%.3f sensitivity=%.4f hcs=%.3f",
            stability, adv_acc, sensitivity, hcs,
        )

        return RobustnessResult(
            stability_index=round(stability, 4),
            lyapunov_exponent=round(lyapunov, 6),
            adversarial_accuracy=round(adv_acc, 4),
            perturbation_sensitivity=round(sensitivity, 4),
            human_constant_stability=round(hcs, 4),
        )
