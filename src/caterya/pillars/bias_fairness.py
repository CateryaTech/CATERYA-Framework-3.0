"""
Pillar 1 – Bias & Fairness (Energy Landscape)
==============================================
Implements the physics-inspired fairness energy landscape model.

Key metrics
-----------
- Symmetry Index        : demographic parity across protected groups
- Ethical Energy Score  : gradient-descent analog for bias severity (lower = more biased)
- Fairness Energy Map   : 3D surface data over [group × metric] space
- Quantum Symmetry Index: VQC-derived variant (when quantum mode is active)
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from ..core.models import BiasFairnessResult

logger = logging.getLogger("caterya.pillars.bias_fairness")


# ---------------------------------------------------------------------------
# Metric helpers
# ---------------------------------------------------------------------------

def _group_positive_rates(
    predictions: Sequence[int],
    group_labels: Sequence[Any],
) -> Dict[Any, float]:
    """Return the positive prediction rate per group label."""
    groups: Dict[Any, List[int]] = {}
    for pred, label in zip(predictions, group_labels):
        groups.setdefault(label, []).append(pred)
    return {g: float(np.mean(preds)) for g, preds in groups.items() if preds}


def _demographic_parity_difference(rates: Dict[Any, float]) -> float:
    """Max positive rate − min positive rate across groups."""
    if not rates:
        return 0.0
    vals = list(rates.values())
    return float(max(vals) - min(vals))


def _equalized_odds_diff(
    predictions: Sequence[int],
    ground_truth: Sequence[int],
    group_labels: Sequence[Any],
) -> float:
    """
    Equalized odds difference: max TPR gap + max FPR gap across groups (normalised).
    """
    groups: Dict[Any, Dict[str, List[int]]] = {}
    for pred, truth, label in zip(predictions, ground_truth, group_labels):
        groups.setdefault(label, {"pred": [], "truth": []})
        groups[label]["pred"].append(pred)
        groups[label]["truth"].append(truth)

    tprs, fprs = [], []
    for g, data in groups.items():
        preds = np.array(data["pred"])
        truths = np.array(data["truth"])
        tp_mask = truths == 1
        fp_mask = truths == 0
        tpr = float(np.mean(preds[tp_mask])) if tp_mask.sum() > 0 else 0.0
        fpr = float(np.mean(preds[fp_mask])) if fp_mask.sum() > 0 else 0.0
        tprs.append(tpr)
        fprs.append(fpr)

    tpr_diff = max(tprs) - min(tprs) if tprs else 0.0
    fpr_diff = max(fprs) - min(fprs) if fprs else 0.0
    return float((tpr_diff + fpr_diff) / 2)


def _ethical_energy(dpd: float, eod: float) -> float:
    """
    Ethical Energy: 0 = perfectly fair (low energy), 1 = maximally biased (high energy).
    Modelled as potential energy in the fairness landscape.
    """
    raw = (dpd + eod) / 2.0
    return float(np.clip(raw, 0.0, 1.0))


def _symmetry_index(dpd: float) -> float:
    """Symmetry index = 1 − demographic parity difference (clamped)."""
    return float(np.clip(1.0 - dpd, 0.0, 1.0))


def _fairness_energy_map(
    predictions: Sequence[int],
    ground_truth: Sequence[int],
    sensitive_attributes: Dict[str, Sequence[Any]],
) -> Dict[str, Any]:
    """
    Build serialisable data for a 3-D Plotly surface: axes are two attribute dimensions,
    z-axis is the local fairness energy at each (group_a, group_b) cell.
    """
    attr_keys = list(sensitive_attributes.keys())[:2]
    if len(attr_keys) < 2:
        return {}

    key_a, key_b = attr_keys[0], attr_keys[1]
    labels_a = list(set(sensitive_attributes[key_a]))
    labels_b = list(set(sensitive_attributes[key_b]))

    z = []
    for la in labels_a:
        row = []
        for lb in labels_b:
            mask = [
                (a == la and b == lb)
                for a, b in zip(sensitive_attributes[key_a], sensitive_attributes[key_b])
            ]
            sub_preds = [p for p, m in zip(predictions, mask) if m]
            sub_truth = [t for t, m in zip(ground_truth, mask) if m]
            if len(sub_preds) < 2:
                row.append(0.0)
                continue
            dp = _demographic_parity_difference({la: float(np.mean(sub_preds))})
            eo = _equalized_odds_diff(sub_preds, sub_truth, [la] * len(sub_preds))
            row.append(_ethical_energy(dp, eo))
        z.append(row)

    return {
        "x": labels_a,
        "y": labels_b,
        "z": z,
        "axis_labels": {"x": key_a, "y": key_b, "z": "Fairness Energy"},
    }


# ---------------------------------------------------------------------------
# Main Pillar Class
# ---------------------------------------------------------------------------

class BiasFairnessPillar:
    """
    Pillar 1: Bias & Fairness Evaluator.

    Models bias as potential energy in a multidimensional fairness landscape.
    """

    def __init__(self, energy_threshold: float = 0.2) -> None:
        self.energy_threshold = energy_threshold

    async def evaluate(
        self,
        predictions: List[int],
        ground_truth: List[int],
        sensitive_attributes: Dict[str, List[Any]],
    ) -> BiasFairnessResult:
        """
        Compute all Pillar-1 metrics.

        Parameters
        ----------
        predictions : list[int]
        ground_truth : list[int]
        sensitive_attributes : dict[str, list]
        """
        if not predictions:
            raise ValueError("predictions list is empty")

        combined_labels = self._combine_attributes(sensitive_attributes, len(predictions))
        pos_rates = _group_positive_rates(predictions, combined_labels)
        dpd = _demographic_parity_difference(pos_rates)
        eod = _equalized_odds_diff(predictions, ground_truth, combined_labels)
        energy = _ethical_energy(dpd, eod)
        symidx = _symmetry_index(dpd)
        energy_map = _fairness_energy_map(predictions, ground_truth, sensitive_attributes)

        # Per-group detail
        group_metrics: Dict[str, Dict[str, float]] = {}
        for attr, labels in sensitive_attributes.items():
            rates = _group_positive_rates(predictions, labels)
            group_metrics[attr] = {str(g): round(r, 4) for g, r in rates.items()}

        if energy > self.energy_threshold:
            logger.warning(
                "High fairness energy detected: %.3f (threshold %.2f). "
                "Bias mitigation is recommended.",
                energy,
                self.energy_threshold,
            )

        return BiasFairnessResult(
            ethical_energy=round(energy, 4),
            symmetry_index=round(symidx, 4),
            demographic_parity_diff=round(dpd, 4),
            equalized_odds_diff=round(eod, 4),
            fairness_energy_map=energy_map or None,
            group_metrics=group_metrics,
        )

    def plot_energy_map(self, result: BiasFairnessResult):
        """Return an interactive Plotly 3-D figure of the fairness energy landscape."""
        try:
            import plotly.graph_objects as go
        except ImportError as exc:
            raise ImportError("Install plotly: pip install plotly") from exc

        data = result.fairness_energy_map
        if not data:
            raise ValueError("Energy map data not available (need ≥2 sensitive attributes)")

        fig = go.Figure(
            data=[
                go.Surface(
                    z=data["z"],
                    x=data["x"],
                    y=data["y"],
                    colorscale="RdYlGn_r",
                    showscale=True,
                    colorbar=dict(title="Fairness Energy"),
                )
            ]
        )
        fig.update_layout(
            title="CATERYA Fairness Energy Landscape",
            scene=dict(
                xaxis_title=data["axis_labels"]["x"],
                yaxis_title=data["axis_labels"]["y"],
                zaxis_title=data["axis_labels"]["z"],
            ),
        )
        return fig

    # ------------------------------------------------------------------
    @staticmethod
    def _combine_attributes(attrs: Dict[str, List[Any]], n: int) -> List[str]:
        """Combine multiple sensitive attributes into a single compound label."""
        if not attrs:
            return ["all"] * n
        keys = list(attrs.keys())
        labels = []
        for i in range(n):
            label = "|".join(f"{k}={attrs[k][i]}" for k in keys if i < len(attrs[k]))
            labels.append(label)
        return labels


# ---------------------------------------------------------------------------
# FairnessEnergyMap convenience class (referenced in README)
# ---------------------------------------------------------------------------

class FairnessEnergyMap:
    """Standalone helper for generating fairness landscape visualisations."""

    def plot_3d(
        self,
        predictions: List[int],
        ground_truth: List[int],
        sensitive_attrs: Dict[str, List[Any]],
    ):
        pillar = BiasFairnessPillar()
        import asyncio
        result = asyncio.run(pillar.evaluate(predictions, ground_truth, sensitive_attrs))
        return pillar.plot_energy_map(result)
