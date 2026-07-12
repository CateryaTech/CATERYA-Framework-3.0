"""
CATERYA Core Data Models
========================
Pydantic models for the Golden Triangle, Pillar results, and CATERYA Open Score (COS).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator


# ---------------------------------------------------------------------------
# Golden Triangle
# ---------------------------------------------------------------------------

class GoldenTriangle(BaseModel):
    """
    The three physics-inspired axes that form the CATERYA scoring backbone.

    - **Entropy**    : information disorder / uncertainty in the model's decisions
    - **Symmetry**   : demographic parity / equitable treatment across groups
    - **Information**: explanation fidelity / knowledge transfer quality
    """

    entropy: float = Field(..., ge=0.0, le=1.0, description="Normalised Shannon entropy of decision distribution")
    symmetry: float = Field(..., ge=0.0, le=1.0, description="Symmetry index across protected attribute groups")
    information: float = Field(..., ge=0.0, le=1.0, description="Information authenticity / explanation fidelity")

    @property
    def composite(self) -> float:
        """Geometric mean of the three axes (0–1, higher = more ethical)."""
        return (self.entropy * self.symmetry * self.information) ** (1 / 3)

    def __repr__(self) -> str:  # noqa: D105
        return (
            f"GoldenTriangle(entropy={self.entropy:.3f}, "
            f"symmetry={self.symmetry:.3f}, "
            f"information={self.information:.3f})"
        )


# ---------------------------------------------------------------------------
# Individual Pillar Results
# ---------------------------------------------------------------------------

class BiasFairnessResult(BaseModel):
    """Pillar 1 – Bias & Fairness (Energy Landscape)."""

    ethical_energy: float = Field(..., ge=0.0, le=1.0)
    symmetry_index: float = Field(..., ge=0.0, le=1.0)
    demographic_parity_diff: float = Field(..., ge=0.0)
    equalized_odds_diff: float = Field(..., ge=0.0)
    fairness_energy_map: Optional[Dict[str, Any]] = None   # serialisable Plotly figure data
    quantum_symmetry_index: Optional[float] = None          # set when quantum mode is on
    group_metrics: Dict[str, Dict[str, float]] = Field(default_factory=dict)

    @property
    def score(self) -> float:
        """Pillar score: higher ethical energy → higher score."""
        return 1.0 - self.ethical_energy


class InterpretabilityResult(BaseModel):
    """Pillar 2 – Interpretability (Information Principle)."""

    coherence_score: float = Field(..., ge=0.0, le=1.0)
    information_authenticity: float = Field(..., ge=0.0, le=1.0)
    feynman_test_score: float = Field(..., ge=0.0, le=1.0)
    explanation_entropy: float = Field(..., ge=0.0)
    top_features: List[str] = Field(default_factory=list)

    @property
    def score(self) -> float:
        return (self.coherence_score + self.information_authenticity + self.feynman_test_score) / 3


class RobustnessResult(BaseModel):
    """Pillar 3 – Robustness (Stability Principle)."""

    stability_index: float = Field(..., ge=0.0, le=1.0)
    lyapunov_exponent: float = Field(...)
    adversarial_accuracy: float = Field(..., ge=0.0, le=1.0)
    perturbation_sensitivity: float = Field(..., ge=0.0)
    human_constant_stability: float = Field(..., ge=0.0, le=1.0)

    @property
    def score(self) -> float:
        return (self.stability_index + self.adversarial_accuracy + self.human_constant_stability) / 3


class TransparencyResult(BaseModel):
    """Pillar 4 – Transparency & Accountability (Entanglement Principle)."""

    provenance_score: float = Field(..., ge=0.0, le=1.0)
    moral_curvature: float = Field(..., ge=0.0)
    audit_completeness: float = Field(..., ge=0.0, le=1.0)
    counterfactual_consistency: float = Field(..., ge=0.0, le=1.0)
    blockchain_tx_hash: Optional[str] = None
    ipfs_cid: Optional[str] = None

    @property
    def score(self) -> float:
        return (self.provenance_score + self.audit_completeness + self.counterfactual_consistency) / 3


class PillarResults(BaseModel):
    """Container for all four pillar evaluations."""

    bias_fairness: BiasFairnessResult
    interpretability: InterpretabilityResult
    robustness: RobustnessResult
    transparency: TransparencyResult

    @property
    def scores(self) -> Dict[str, float]:
        return {
            "bias_fairness": self.bias_fairness.score,
            "interpretability": self.interpretability.score,
            "robustness": self.robustness.score,
            "transparency": self.transparency.score,
        }


# ---------------------------------------------------------------------------
# CATERYA Open Score (COS)
# ---------------------------------------------------------------------------

class CATERYAOpenScore(BaseModel):
    """
    The composite CATERYA Open Score (COS) — a trustworthiness index from 0.0 to 1.0.

    COS = w1·P1 + w2·P2 + w3·P3 + w4·P4  (default equal weighting)
    then modulated by the Golden Triangle composite.
    """

    evaluation_id: UUID = Field(default_factory=uuid4)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    context: str = "general"

    # Component scores
    pillars: PillarResults
    golden_triangle: GoldenTriangle
    open_score: float = Field(..., ge=0.0, le=1.0)

    # Weights applied
    weights: Dict[str, float] = Field(
        default_factory=lambda: {
            "bias_fairness": 0.30,
            "interpretability": 0.25,
            "robustness": 0.25,
            "transparency": 0.20,
        }
    )

    # Optional extras
    regulatory_compliance: Optional[Any] = None
    quantum_enhanced: bool = False
    blockchain_anchored: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def grade(self) -> str:
        """Human-readable grade based on COS."""
        if self.open_score >= 0.90:
            return "A+ (Excellent)"
        elif self.open_score >= 0.80:
            return "A  (Good)"
        elif self.open_score >= 0.70:
            return "B  (Acceptable)"
        elif self.open_score >= 0.60:
            return "C  (Marginal)"
        elif self.open_score >= 0.50:
            return "D  (Poor)"
        else:
            return "F  (Failing)"

    def summary(self) -> str:
        lines = [
            f"╔══════════════════════════════════════════╗",
            f"║       CATERYA Open Score Report          ║",
            f"╠══════════════════════════════════════════╣",
            f"║  COS  : {self.open_score:.3f}  Grade: {self.grade():<18}║",
            f"╠══════════════════════════════════════════╣",
            f"║  Bias & Fairness    : {self.pillars.bias_fairness.score:.3f}               ║",
            f"║  Interpretability   : {self.pillars.interpretability.score:.3f}               ║",
            f"║  Robustness         : {self.pillars.robustness.score:.3f}               ║",
            f"║  Transparency       : {self.pillars.transparency.score:.3f}               ║",
            f"╠══════════════════════════════════════════╣",
            f"║  Golden Triangle composite: {self.golden_triangle.composite:.3f}          ║",
            f"║  Context : {self.context:<31}║",
            f"╚══════════════════════════════════════════╝",
        ]
        return "\n".join(lines)
