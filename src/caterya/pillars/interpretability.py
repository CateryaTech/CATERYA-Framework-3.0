"""
Pillar 2 – Interpretability (Information Principle)
====================================================
Inspired by Shannon entropy and Feynman's pedagogy.

Key metrics
-----------
- Information Authenticity   : explanation fidelity (how well explanations match model behaviour)
- Ethical Coherence Score    : consistency of explanations across similar inputs
- Feynman Test Score         : can a layperson understand the decision in 5 minutes?
- Explanation Entropy        : Shannon entropy of feature importance distribution
"""

from __future__ import annotations

import logging
import math
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from ..core.models import InterpretabilityResult

logger = logging.getLogger("caterya.pillars.interpretability")


# ---------------------------------------------------------------------------
# Metric helpers
# ---------------------------------------------------------------------------

def _explanation_entropy(feature_importances: Dict[str, float]) -> float:
    """
    Shannon entropy of the feature importance distribution.
    High entropy → explanations spread across many features (complex / opaque).
    Low entropy  → one feature dominates (simple / gameable).
    """
    vals = np.array(list(feature_importances.values()), dtype=float)
    vals = np.abs(vals)
    total = vals.sum()
    if total == 0:
        return 0.0
    probs = vals / total
    probs = probs[probs > 0]
    return float(-np.sum(probs * np.log2(probs)))


def _information_authenticity(
    predictions: Sequence[int],
    feature_importances: Dict[str, float],
) -> float:
    """
    Proxy for explanation fidelity.

    In the absence of a reference SHAP / LIME baseline we estimate fidelity as:
      1 − (normalised explanation entropy / max_possible_entropy)

    This rewards explanations that concentrate importance on a manageable
    number of features rather than spreading uniformly (which hints at
    a black-box leaking through an unreliable surrogate).
    """
    if not feature_importances:
        return 0.5  # unknown

    n = len(feature_importances)
    max_entropy = math.log2(n) if n > 1 else 1.0
    h = _explanation_entropy(feature_importances)
    normalised_h = h / max_entropy if max_entropy > 0 else 0.0
    # Sweet spot: moderate entropy (not too simple, not too complex)
    # We reward normalised_h around 0.4–0.7
    score = 1.0 - abs(normalised_h - 0.55) * 2.0
    return float(np.clip(score, 0.0, 1.0))


def _ethical_coherence_score(
    predictions: Sequence[int],
    explanation_sets: List[Dict[str, float]],
) -> float:
    """
    Consistency of explanations across multiple inputs.

    Computes pairwise cosine similarity of feature importance vectors;
    higher average similarity = more consistent = higher coherence.
    """
    if not explanation_sets or len(explanation_sets) < 2:
        return 1.0  # can't measure, assume consistent

    # Align feature keys
    all_keys = sorted(set(k for d in explanation_sets for k in d))
    vecs = np.array(
        [[d.get(k, 0.0) for k in all_keys] for d in explanation_sets],
        dtype=float,
    )

    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    unit_vecs = vecs / norms

    # Average pairwise cosine similarity
    sim_matrix = unit_vecs @ unit_vecs.T
    n = len(explanation_sets)
    # Exclude diagonal
    total_sim = (sim_matrix.sum() - n) / max(n * (n - 1), 1)
    return float(np.clip((total_sim + 1) / 2, 0.0, 1.0))  # shift from [-1,1] to [0,1]


def _feynman_test_score(
    top_features: List[str],
    explanation_text: Optional[str] = None,
) -> float:
    """
    Feynman Test heuristic: can a layperson understand the decision?

    Scoring rules:
    - ≤3 top features with short names → easy to explain (0.85–1.0)
    - 4–6 features                     → moderate (0.60–0.84)
    - ≥7 features                      → hard to explain (0.40–0.59)
    - Free-text explanation provided   → bonus +0.05 if concise (<200 chars)
    """
    n = len(top_features)
    if n <= 3:
        base = 0.90
    elif n <= 6:
        base = 0.72
    elif n <= 10:
        base = 0.55
    else:
        base = 0.40

    if explanation_text and len(explanation_text) < 200:
        base = min(1.0, base + 0.05)

    return float(base)


# ---------------------------------------------------------------------------
# Main Pillar Class
# ---------------------------------------------------------------------------

class InterpretabilityPillar:
    """Pillar 2: Interpretability Evaluator (Information Principle)."""

    async def evaluate(
        self,
        predictions: List[int],
        model_explanations: Dict[str, Any],
    ) -> InterpretabilityResult:
        """
        Parameters
        ----------
        predictions : list[int]
        model_explanations : dict
            Supported keys:
            - 'feature_importances': dict[str, float]  (e.g. SHAP values)
            - 'explanation_sets': list[dict[str, float]] (per-sample explanations)
            - 'explanation_text': str  (natural language summary)
        """
        fi: Dict[str, float] = model_explanations.get("feature_importances", {})
        explanation_sets: List[Dict[str, float]] = model_explanations.get("explanation_sets", [])
        explanation_text: Optional[str] = model_explanations.get("explanation_text")

        # If only feature_importances provided, treat it as a single explanation set
        if fi and not explanation_sets:
            explanation_sets = [fi]

        info_auth = _information_authenticity(predictions, fi)
        coherence = _ethical_coherence_score(predictions, explanation_sets)
        ent = _explanation_entropy(fi) if fi else 0.0

        # Top features by absolute importance
        top_features = sorted(fi, key=lambda k: abs(fi[k]), reverse=True)[:10] if fi else []
        feynman = _feynman_test_score(top_features, explanation_text)

        logger.debug(
            "Interpretability: authenticity=%.3f coherence=%.3f feynman=%.3f entropy=%.3f",
            info_auth, coherence, feynman, ent,
        )

        return InterpretabilityResult(
            coherence_score=round(coherence, 4),
            information_authenticity=round(info_auth, 4),
            feynman_test_score=round(feynman, 4),
            explanation_entropy=round(ent, 4),
            top_features=top_features,
        )
