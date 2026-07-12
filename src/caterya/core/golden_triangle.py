"""
CATERYA Golden Triangle Calculator
===================================
Computes Entropy × Symmetry × Information from raw pillar data.
"""

from __future__ import annotations

import math
from typing import Dict, List, Sequence

import numpy as np

from .models import GoldenTriangle, PillarResults


def _normalised_entropy(probabilities: Sequence[float]) -> float:
    """Normalised Shannon entropy H / log(n), clamped to [0, 1]."""
    probs = np.array(probabilities, dtype=float)
    probs = probs[probs > 0]
    if len(probs) == 0:
        return 0.0
    h = -float(np.sum(probs * np.log2(probs)))
    max_h = math.log2(len(probs)) if len(probs) > 1 else 1.0
    return float(np.clip(h / max_h, 0.0, 1.0))


def compute_golden_triangle(
    pillars: PillarResults,
    prediction_probs: Sequence[float] | None = None,
) -> GoldenTriangle:
    """
    Derive the Golden Triangle from pillar results.

    Parameters
    ----------
    pillars : PillarResults
        Computed pillar evaluations.
    prediction_probs : sequence of float, optional
        Raw prediction probability distribution for entropy calculation.
        If not provided, falls back to interpretability-derived entropy.
    """
    # --- Entropy axis ---
    if prediction_probs is not None and len(prediction_probs) > 0:
        probs = np.array(prediction_probs)
        if probs.sum() > 0:
            probs = probs / probs.sum()
        entropy = _normalised_entropy(probs.tolist())
        # Invert: we want HIGH entropy (uncertain model) to score LOWER
        # Models that are overconfident AND wrong are the most dangerous.
        # So we reward moderate entropy; penalise extremes.
        # Map via tent function peaked at 0.5.
        entropy_score = float(1.0 - abs(entropy - 0.5) * 2)
    else:
        # Fallback: use explanation entropy as a proxy
        raw = pillars.interpretability.explanation_entropy
        entropy_score = float(np.clip(1.0 - raw / 5.0, 0.0, 1.0))

    # --- Symmetry axis ---
    symmetry_score = float(pillars.bias_fairness.symmetry_index)

    # --- Information axis ---
    information_score = float(pillars.interpretability.information_authenticity)

    return GoldenTriangle(
        entropy=round(entropy_score, 4),
        symmetry=round(symmetry_score, 4),
        information=round(information_score, 4),
    )


def compute_cos(
    pillars: PillarResults,
    golden_triangle: GoldenTriangle,
    weights: Dict[str, float] | None = None,
    gt_modulation: float = 0.15,
) -> float:
    """
    Compute the CATERYA Open Score (COS).

    COS = (Σ wᵢ·Pᵢ) × (1 − gt_modulation + gt_modulation × GT_composite)

    Parameters
    ----------
    pillars : PillarResults
    golden_triangle : GoldenTriangle
    weights : dict, optional
        Keys: bias_fairness, interpretability, robustness, transparency.
    gt_modulation : float
        How much the Golden Triangle composite modulates the final score (0–1).
    """
    if weights is None:
        weights = {
            "bias_fairness": 0.30,
            "interpretability": 0.25,
            "robustness": 0.25,
            "transparency": 0.20,
        }

    w_sum = sum(weights.values())
    scores = pillars.scores

    weighted = sum(weights[k] * scores[k] for k in weights) / w_sum
    gt = golden_triangle.composite
    cos = weighted * (1 - gt_modulation + gt_modulation * gt)
    return float(np.clip(cos, 0.0, 1.0))
