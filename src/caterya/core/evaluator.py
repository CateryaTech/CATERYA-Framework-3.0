"""
CATERYA Main Evaluator
======================
Orchestrates all four pillars, the Golden Triangle, and produces
a CATERYA Open Score (COS) for any AI system output.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Sequence, Union

import numpy as np

from .golden_triangle import compute_cos, compute_golden_triangle
from .models import CATERYAOpenScore, PillarResults

logger = logging.getLogger("caterya.evaluator")


class CATERYAEvaluator:
    """
    The primary entry-point for CATERYA v3.0 evaluations.

    Usage
    -----
    >>> evaluator = CATERYAEvaluator()
    >>> result = await evaluator.evaluate(
    ...     model_output={"predictions": [0,1,1,0], "probabilities": [0.2,0.8,0.9,0.1]},
    ...     ground_truth=[0, 1, 0, 0],
    ...     sensitive_attributes={"gender": ["M","F","F","M"]},
    ...     context="loan_approval",
    ... )
    >>> print(result.open_score)
    """

    def __init__(
        self,
        weights: Optional[Dict[str, float]] = None,
        enable_quantum: bool = False,
        enable_blockchain: bool = False,
        quantum_backend: str = "pennylane",
        blockchain_network: str = "polygon-mumbai",
    ) -> None:
        self.weights = weights
        self.enable_quantum = enable_quantum
        self.enable_blockchain = enable_blockchain
        self.quantum_backend = quantum_backend
        self.blockchain_network = blockchain_network

        # Lazy-import heavy optional dependencies
        self._quantum_evaluator = None
        self._provenance_chain = None

    # ------------------------------------------------------------------
    # Public async API
    # ------------------------------------------------------------------

    async def evaluate(
        self,
        model_output: Dict[str, Any],
        ground_truth: Sequence[int],
        sensitive_attributes: Optional[Dict[str, List[Any]]] = None,
        context: str = "general",
        model_explanations: Optional[Dict[str, Any]] = None,
        regulatory_checks: Optional[List[str]] = None,
    ) -> CATERYAOpenScore:
        """
        Run a full CATERYA evaluation.

        Parameters
        ----------
        model_output : dict
            Must contain at least 'predictions' (list[int]).
            Optionally 'probabilities' (list[float]).
        ground_truth : list[int]
        sensitive_attributes : dict[str, list], optional
            E.g. {"gender": ["M","F",...], "age_group": ["young","old",...]}
        context : str
            Domain context label (e.g. "loan_approval", "medical_diagnosis").
        model_explanations : dict, optional
            SHAP / LIME / custom explanation artefacts.
        regulatory_checks : list[str], optional
            Regulations to check, e.g. ["EU_AI_ACT", "ISO_42001"].
        """
        predictions = list(model_output.get("predictions", []))
        probabilities = list(model_output.get("probabilities", []))
        sensitive_attributes = sensitive_attributes or {}

        logger.info("Starting CATERYA evaluation | context=%s | n=%d", context, len(predictions))

        # --- Pillar evaluations ---
        pillars = await self._evaluate_pillars(
            predictions=predictions,
            probabilities=probabilities,
            ground_truth=list(ground_truth),
            sensitive_attributes=sensitive_attributes,
            model_explanations=model_explanations or {},
        )

        # --- Quantum enhancement (optional) ---
        if self.enable_quantum:
            pillars = await self._apply_quantum_enhancement(pillars, predictions, sensitive_attributes)

        # --- Golden Triangle ---
        gt = compute_golden_triangle(pillars, prediction_probs=probabilities or None)

        # --- COS ---
        cos = compute_cos(pillars, gt, weights=self.weights)

        # --- Regulatory compliance (optional) ---
        compliance_report = None
        if regulatory_checks:
            from ..utils.compliance import ComplianceChecker
            checker = ComplianceChecker()
            compliance_report = await checker.check_all(cos, pillars, regulations=regulatory_checks)

        # --- Blockchain anchoring (optional) ---
        tx_hash = None
        if self.enable_blockchain:
            tx_hash = await self._anchor_to_blockchain(cos, pillars)
            pillars.transparency.blockchain_tx_hash = tx_hash

        result = CATERYAOpenScore(
            context=context,
            pillars=pillars,
            golden_triangle=gt,
            open_score=round(cos, 4),
            weights=self.weights or {
                "bias_fairness": 0.30,
                "interpretability": 0.25,
                "robustness": 0.25,
                "transparency": 0.20,
            },
            regulatory_compliance=compliance_report,
            quantum_enhanced=self.enable_quantum,
            blockchain_anchored=self.enable_blockchain,
        )

        logger.info("Evaluation complete | COS=%.3f | grade=%s", result.open_score, result.grade())
        return result

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _evaluate_pillars(
        self,
        predictions: List[int],
        probabilities: List[float],
        ground_truth: List[int],
        sensitive_attributes: Dict[str, List[Any]],
        model_explanations: Dict[str, Any],
    ) -> PillarResults:
        from ..pillars.bias_fairness import BiasFairnessPillar
        from ..pillars.interpretability import InterpretabilityPillar
        from ..pillars.robustness import RobustnessPillar
        from ..pillars.transparency import TransparencyPillar

        p1 = BiasFairnessPillar()
        p2 = InterpretabilityPillar()
        p3 = RobustnessPillar()
        p4 = TransparencyPillar()

        bf_result = await p1.evaluate(predictions, ground_truth, sensitive_attributes)
        interp_result = await p2.evaluate(predictions, model_explanations)
        rob_result = await p3.evaluate(predictions, probabilities, ground_truth)
        trans_result = await p4.evaluate(predictions, ground_truth, sensitive_attributes)

        return PillarResults(
            bias_fairness=bf_result,
            interpretability=interp_result,
            robustness=rob_result,
            transparency=trans_result,
        )

    async def _apply_quantum_enhancement(
        self,
        pillars: PillarResults,
        predictions: List[int],
        sensitive_attributes: Dict[str, List[Any]],
    ) -> PillarResults:
        try:
            from ..quantum.evaluator import QuantumFairnessEvaluator
            qeval = QuantumFairnessEvaluator(backend=self.quantum_backend)
            qsi = await qeval.quantum_symmetry_index(predictions, sensitive_attributes)
            pillars.bias_fairness.quantum_symmetry_index = qsi
            logger.info("Quantum Symmetry Index: %.4f", qsi)
        except ImportError:
            logger.warning("Quantum dependencies not installed; skipping quantum enhancement.")
        return pillars

    async def _anchor_to_blockchain(self, cos: float, pillars: PillarResults) -> Optional[str]:
        try:
            from ..blockchain.provenance import ProvenanceChain
            chain = ProvenanceChain(network=self.blockchain_network)
            tx_hash = await chain.publish_audit(cos, pillars)
            logger.info("Blockchain audit anchored | tx=%s", tx_hash)
            return tx_hash
        except ImportError:
            logger.warning("Blockchain dependencies not installed; skipping.")
            return None

    # ------------------------------------------------------------------
    # Sync convenience wrapper
    # ------------------------------------------------------------------

    def evaluate_sync(self, **kwargs) -> CATERYAOpenScore:
        """Synchronous wrapper around evaluate() for non-async environments."""
        import asyncio
        return asyncio.run(self.evaluate(**kwargs))
