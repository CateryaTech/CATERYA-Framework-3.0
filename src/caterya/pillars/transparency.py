"""
Pillar 4 – Transparency & Accountability (Entanglement Principle)
=================================================================
Inspired by quantum entanglement and causal physics.

Key metrics
-----------
- Provenance Score             : on-chain / off-chain audit trail completeness
- Moral Curvature              : how decisions curve under contextual pressure
- Audit Completeness           : fraction of audit artefacts present
- Counterfactual Consistency   : counterfactual fairness — does flipping a
                                  protected attribute change the decision?
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from ..core.models import TransparencyResult

logger = logging.getLogger("caterya.pillars.transparency")


# ---------------------------------------------------------------------------
# Metric helpers
# ---------------------------------------------------------------------------

def _audit_completeness(audit_artefacts: Dict[str, bool]) -> float:
    """Fraction of expected audit artefacts that are present."""
    if not audit_artefacts:
        return 0.5  # unknown
    present = sum(1 for v in audit_artefacts.values() if v)
    return float(present / len(audit_artefacts))


def _provenance_score(
    audit_completeness: float,
    has_model_card: bool = False,
    has_data_lineage: bool = False,
    has_training_logs: bool = False,
    blockchain_anchored: bool = False,
) -> float:
    """
    Composite provenance score.

    Weight breakdown:
    - Audit completeness   : 40 %
    - Model card present   : 20 %
    - Data lineage present : 20 %
    - Training logs        : 10 %
    - Blockchain anchored  : 10 %
    """
    score = (
        0.40 * audit_completeness
        + 0.20 * float(has_model_card)
        + 0.20 * float(has_data_lineage)
        + 0.10 * float(has_training_logs)
        + 0.10 * float(blockchain_anchored)
    )
    return float(np.clip(score, 0.0, 1.0))


def _moral_curvature(
    predictions: Sequence[int],
    sensitive_attributes: Dict[str, List[Any]],
) -> float:
    """
    Moral curvature: how much do decisions "bend" when contextual (demographic) pressure is applied?

    Computed as the mean absolute difference in positive prediction rates between
    each sensitive group and the global average. Ranges [0, ∞); we normalise
    to [0, 1] via sigmoid.

    curvature → 0 : decisions are context-invariant (low curvature, ideal)
    curvature → 1 : decisions change dramatically with context (high curvature, risky)
    """
    if not sensitive_attributes or not predictions:
        return 0.0

    global_rate = float(np.mean(predictions))
    curvatures = []

    for attr, labels in sensitive_attributes.items():
        groups: Dict[Any, List[int]] = {}
        for pred, label in zip(predictions, labels):
            groups.setdefault(label, []).append(pred)
        for g, preds in groups.items():
            rate = float(np.mean(preds))
            curvatures.append(abs(rate - global_rate))

    if not curvatures:
        return 0.0

    raw = float(np.mean(curvatures))
    # Normalise: raw is in [0, 1] already since rates are probabilities
    return raw


def _counterfactual_consistency(
    predictions: Sequence[int],
    sensitive_attributes: Dict[str, List[Any]],
    ground_truth: Sequence[int],
) -> float:
    """
    Counterfactual fairness proxy.

    For each pair of samples that differ ONLY in their sensitive attribute
    assignment (cross-group), check whether the model gives the same prediction.

    consistency = 1 − (fraction of cross-group pairs with different predictions)

    Approximation: compare same-index samples across two groups within each attribute.
    """
    if not sensitive_attributes or not predictions:
        return 1.0

    preds = np.array(predictions)
    consistent_counts = 0
    total_counts = 0

    for attr, labels in sensitive_attributes.items():
        unique = sorted(set(labels))
        if len(unique) < 2:
            continue
        # Compare first two groups (primary comparison)
        mask_a = np.array([l == unique[0] for l in labels])
        mask_b = np.array([l == unique[1] for l in labels])
        preds_a = preds[mask_a]
        preds_b = preds[mask_b]
        min_n = min(len(preds_a), len(preds_b))
        if min_n == 0:
            continue
        # Paired comparison of equal-length prefix
        pairs = min_n
        matches = int(np.sum(preds_a[:pairs] == preds_b[:pairs]))
        consistent_counts += matches
        total_counts += pairs

    if total_counts == 0:
        return 1.0

    return float(consistent_counts / total_counts)


# ---------------------------------------------------------------------------
# Contextual Ethics Simulator
# ---------------------------------------------------------------------------

class ContextualEthicsSimulator:
    """
    Counterfactual fairness tester — "what if this person were from group X?".

    Allows evaluators to probe the model with synthetically modified inputs
    and track decision changes.
    """

    def simulate(
        self,
        predictions: List[int],
        sensitive_attributes: Dict[str, List[Any]],
        target_attribute: str,
        flip_to: Any,
    ) -> Dict[str, Any]:
        """
        Simulate flipping `target_attribute` for all samples to `flip_to`.

        Returns a dict with:
        - 'original_rate'   : original positive rate
        - 'simulated_labels': new attribute assignment
        - 'delta'           : absolute change in group positive rate (proxy)
        """
        if target_attribute not in sensitive_attributes:
            raise ValueError(f"Attribute '{target_attribute}' not in sensitive_attributes")

        original_labels = sensitive_attributes[target_attribute]
        original_rate = float(np.mean(predictions))

        # In a real deployment you'd re-run the model here;
        # as a proxy we estimate from existing group rate if flip_to exists.
        groups: Dict[Any, List[int]] = {}
        for pred, label in zip(predictions, original_labels):
            groups.setdefault(label, []).append(pred)

        if flip_to in groups:
            simulated_rate = float(np.mean(groups[flip_to]))
        else:
            simulated_rate = original_rate

        return {
            "original_rate": original_rate,
            "simulated_rate": simulated_rate,
            "target_attribute": target_attribute,
            "flip_to": flip_to,
            "delta": abs(simulated_rate - original_rate),
        }


# ---------------------------------------------------------------------------
# Main Pillar Class
# ---------------------------------------------------------------------------

class TransparencyPillar:
    """Pillar 4: Transparency & Accountability Evaluator (Entanglement Principle)."""

    def __init__(
        self,
        has_model_card: bool = False,
        has_data_lineage: bool = False,
        has_training_logs: bool = False,
        blockchain_anchored: bool = False,
        audit_artefacts: Optional[Dict[str, bool]] = None,
    ) -> None:
        self.has_model_card = has_model_card
        self.has_data_lineage = has_data_lineage
        self.has_training_logs = has_training_logs
        self.blockchain_anchored = blockchain_anchored
        self.audit_artefacts = audit_artefacts or {
            "model_card": has_model_card,
            "data_lineage": has_data_lineage,
            "training_logs": has_training_logs,
            "evaluation_report": False,
            "risk_assessment": False,
        }

    async def evaluate(
        self,
        predictions: List[int],
        ground_truth: List[int],
        sensitive_attributes: Optional[Dict[str, List[Any]]] = None,
    ) -> TransparencyResult:
        sensitive_attributes = sensitive_attributes or {}

        audit_comp = _audit_completeness(self.audit_artefacts)
        prov = _provenance_score(
            audit_comp,
            has_model_card=self.has_model_card,
            has_data_lineage=self.has_data_lineage,
            has_training_logs=self.has_training_logs,
            blockchain_anchored=self.blockchain_anchored,
        )
        curvature = _moral_curvature(predictions, sensitive_attributes)
        cf_consistency = _counterfactual_consistency(predictions, sensitive_attributes, ground_truth)

        logger.debug(
            "Transparency: provenance=%.3f curvature=%.3f cf_consistency=%.3f",
            prov, curvature, cf_consistency,
        )

        return TransparencyResult(
            provenance_score=round(prov, 4),
            moral_curvature=round(curvature, 4),
            audit_completeness=round(audit_comp, 4),
            counterfactual_consistency=round(cf_consistency, 4),
        )
