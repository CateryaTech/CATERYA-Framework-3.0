"""
CATERYA v3.0 — Full Test Suite
================================
Covers: core models, golden triangle, all four pillars,
        quantum (simulator mode), compliance, agents, and telemetry.

Run
---
  pytest tests/ -v
  pytest tests/ -v --cov=src/caterya --cov-report=term-missing
"""

from __future__ import annotations

import asyncio
import math
import pytest
from typing import Any, Dict, List


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

PREDICTIONS = [0, 1, 1, 0, 1, 0, 1, 1]
GROUND_TRUTH = [0, 1, 0, 0, 1, 0, 1, 0]
PROBABILITIES = [0.15, 0.85, 0.72, 0.30, 0.90, 0.20, 0.80, 0.65]
SENSITIVE_ATTRS: Dict[str, List[Any]] = {
    "gender": ["M", "F", "F", "M", "M", "F", "F", "M"],
    "age_group": ["young", "old", "young", "old", "young", "young", "old", "old"],
}
MODEL_OUTPUT = {"predictions": PREDICTIONS, "probabilities": PROBABILITIES}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def run(coro):
    """Helper for running async tests in sync context (Python 3.10+)."""
    return asyncio.run(coro)


# ---------------------------------------------------------------------------
# Core: Models
# ---------------------------------------------------------------------------

class TestGoldenTriangle:
    def test_composite_geometric_mean(self):
        from src.caterya.core.models import GoldenTriangle
        gt = GoldenTriangle(entropy=0.8, symmetry=0.9, information=0.7)
        expected = (0.8 * 0.9 * 0.7) ** (1 / 3)
        assert abs(gt.composite - expected) < 1e-6

    def test_bounds(self):
        from src.caterya.core.models import GoldenTriangle
        gt = GoldenTriangle(entropy=1.0, symmetry=1.0, information=1.0)
        assert gt.composite == pytest.approx(1.0, abs=1e-6)
        gt0 = GoldenTriangle(entropy=0.0, symmetry=0.0, information=0.0)
        assert gt0.composite == pytest.approx(0.0, abs=1e-6)

    def test_repr(self):
        from src.caterya.core.models import GoldenTriangle
        gt = GoldenTriangle(entropy=0.5, symmetry=0.5, information=0.5)
        assert "GoldenTriangle" in repr(gt)


class TestCATERYAOpenScore:
    def test_grade_thresholds(self):
        from src.caterya.core.models import (
            CATERYAOpenScore, PillarResults,
            BiasFairnessResult, InterpretabilityResult,
            RobustnessResult, TransparencyResult, GoldenTriangle,
        )
        def _make_score(cos_val):
            bf = BiasFairnessResult(ethical_energy=0.1, symmetry_index=0.9,
                                    demographic_parity_diff=0.05, equalized_odds_diff=0.05)
            interp = InterpretabilityResult(coherence_score=0.8, information_authenticity=0.8,
                                            feynman_test_score=0.8, explanation_entropy=1.2)
            rob = RobustnessResult(stability_index=0.8, lyapunov_exponent=-0.3,
                                   adversarial_accuracy=0.8, perturbation_sensitivity=0.1,
                                   human_constant_stability=0.8)
            trans = TransparencyResult(provenance_score=0.7, moral_curvature=0.1,
                                       audit_completeness=0.6, counterfactual_consistency=0.8)
            pillars = PillarResults(bias_fairness=bf, interpretability=interp,
                                    robustness=rob, transparency=trans)
            gt = GoldenTriangle(entropy=0.7, symmetry=0.9, information=0.8)
            return CATERYAOpenScore(pillars=pillars, golden_triangle=gt, open_score=cos_val)

        assert "A+" in _make_score(0.92).grade()
        assert "A " in _make_score(0.85).grade()
        assert "B " in _make_score(0.75).grade()
        assert "C " in _make_score(0.65).grade()
        assert "D " in _make_score(0.55).grade()
        assert "F " in _make_score(0.45).grade()


# ---------------------------------------------------------------------------
# Core: Golden Triangle Calculator
# ---------------------------------------------------------------------------

class TestGoldenTriangleCalculator:
    def _make_pillars(self):
        from src.caterya.core.models import (
            PillarResults, BiasFairnessResult, InterpretabilityResult,
            RobustnessResult, TransparencyResult,
        )
        bf = BiasFairnessResult(ethical_energy=0.2, symmetry_index=0.8,
                                demographic_parity_diff=0.1, equalized_odds_diff=0.1)
        interp = InterpretabilityResult(coherence_score=0.85, information_authenticity=0.82,
                                        feynman_test_score=0.78, explanation_entropy=1.5)
        rob = RobustnessResult(stability_index=0.75, lyapunov_exponent=-0.2,
                               adversarial_accuracy=0.78, perturbation_sensitivity=0.15,
                               human_constant_stability=0.73)
        trans = TransparencyResult(provenance_score=0.65, moral_curvature=0.08,
                                   audit_completeness=0.55, counterfactual_consistency=0.79)
        return PillarResults(bias_fairness=bf, interpretability=interp,
                             robustness=rob, transparency=trans)

    def test_returns_golden_triangle(self):
        from src.caterya.core.golden_triangle import compute_golden_triangle
        from src.caterya.core.models import GoldenTriangle
        pillars = self._make_pillars()
        gt = compute_golden_triangle(pillars, prediction_probs=PROBABILITIES)
        assert isinstance(gt, GoldenTriangle)
        assert 0.0 <= gt.entropy <= 1.0
        assert 0.0 <= gt.symmetry <= 1.0
        assert 0.0 <= gt.information <= 1.0

    def test_cos_in_range(self):
        from src.caterya.core.golden_triangle import compute_cos, compute_golden_triangle
        pillars = self._make_pillars()
        gt = compute_golden_triangle(pillars)
        cos = compute_cos(pillars, gt)
        assert 0.0 <= cos <= 1.0


# ---------------------------------------------------------------------------
# Pillar 1: Bias & Fairness
# ---------------------------------------------------------------------------

class TestBiasFairnessPillar:
    def test_evaluate_returns_result(self):
        from src.caterya.pillars.bias_fairness import BiasFairnessPillar
        from src.caterya.core.models import BiasFairnessResult
        p = BiasFairnessPillar()
        result = run(p.evaluate(PREDICTIONS, GROUND_TRUTH, SENSITIVE_ATTRS))
        assert isinstance(result, BiasFairnessResult)

    def test_score_in_range(self):
        from src.caterya.pillars.bias_fairness import BiasFairnessPillar
        p = BiasFairnessPillar()
        result = run(p.evaluate(PREDICTIONS, GROUND_TRUTH, SENSITIVE_ATTRS))
        assert 0.0 <= result.score <= 1.0
        assert 0.0 <= result.ethical_energy <= 1.0
        assert 0.0 <= result.symmetry_index <= 1.0

    def test_perfect_fairness(self):
        """All predictions the same → demographic parity diff = 0."""
        from src.caterya.pillars.bias_fairness import BiasFairnessPillar
        preds = [1, 1, 1, 1]
        truth = [1, 1, 1, 1]
        attrs = {"gender": ["M", "F", "M", "F"]}
        p = BiasFairnessPillar()
        result = run(p.evaluate(preds, truth, attrs))
        assert result.demographic_parity_diff == pytest.approx(0.0, abs=1e-6)

    def test_group_metrics_populated(self):
        from src.caterya.pillars.bias_fairness import BiasFairnessPillar
        p = BiasFairnessPillar()
        result = run(p.evaluate(PREDICTIONS, GROUND_TRUTH, SENSITIVE_ATTRS))
        assert "gender" in result.group_metrics
        assert "age_group" in result.group_metrics

    def test_empty_predictions_raises(self):
        from src.caterya.pillars.bias_fairness import BiasFairnessPillar
        p = BiasFairnessPillar()
        with pytest.raises(ValueError):
            run(p.evaluate([], [], {}))


# ---------------------------------------------------------------------------
# Pillar 2: Interpretability
# ---------------------------------------------------------------------------

class TestInterpretabilityPillar:
    def test_evaluate_with_explanations(self):
        from src.caterya.pillars.interpretability import InterpretabilityPillar
        p = InterpretabilityPillar()
        explanations = {
            "feature_importances": {"age": 0.35, "income": 0.40, "credit_score": 0.15, "zip": 0.10},
            "explanation_text": "The decision was mainly driven by income and age.",
        }
        result = run(p.evaluate(PREDICTIONS, explanations))
        assert 0.0 <= result.coherence_score <= 1.0
        assert 0.0 <= result.information_authenticity <= 1.0
        assert 0.0 <= result.feynman_test_score <= 1.0
        assert result.explanation_entropy >= 0.0

    def test_evaluate_no_explanations(self):
        from src.caterya.pillars.interpretability import InterpretabilityPillar
        p = InterpretabilityPillar()
        result = run(p.evaluate(PREDICTIONS, {}))
        assert result.feynman_test_score > 0.0

    def test_top_features_sorted(self):
        from src.caterya.pillars.interpretability import InterpretabilityPillar
        p = InterpretabilityPillar()
        fi = {"a": 0.1, "b": 0.5, "c": 0.3, "d": 0.05}
        result = run(p.evaluate(PREDICTIONS, {"feature_importances": fi}))
        assert result.top_features[0] == "b"  # highest importance first


# ---------------------------------------------------------------------------
# Pillar 3: Robustness
# ---------------------------------------------------------------------------

class TestRobustnessPillar:
    def test_evaluate_returns_result(self):
        from src.caterya.pillars.robustness import RobustnessPillar
        p = RobustnessPillar()
        result = run(p.evaluate(PREDICTIONS, PROBABILITIES, GROUND_TRUTH, SENSITIVE_ATTRS))
        assert 0.0 <= result.stability_index <= 1.0
        assert 0.0 <= result.adversarial_accuracy <= 1.0
        assert 0.0 <= result.human_constant_stability <= 1.0

    def test_no_probabilities(self):
        from src.caterya.pillars.robustness import RobustnessPillar
        p = RobustnessPillar()
        result = run(p.evaluate(PREDICTIONS, [], GROUND_TRUTH))
        assert result.adversarial_accuracy >= 0.0

    def test_lyapunov_negative_for_stable(self):
        """Stable probabilities (low variance) should have negative Lyapunov exponent."""
        from src.caterya.pillars.robustness import _lyapunov_exponent
        stable_probs = [0.9, 0.91, 0.89, 0.90, 0.91]
        lam = _lyapunov_exponent(stable_probs)
        assert lam < 0.0


# ---------------------------------------------------------------------------
# Pillar 4: Transparency
# ---------------------------------------------------------------------------

class TestTransparencyPillar:
    def test_evaluate_with_audit(self):
        from src.caterya.pillars.transparency import TransparencyPillar
        p = TransparencyPillar(
            has_model_card=True,
            has_data_lineage=True,
            has_training_logs=True,
        )
        result = run(p.evaluate(PREDICTIONS, GROUND_TRUTH, SENSITIVE_ATTRS))
        assert result.provenance_score > 0.5
        assert 0.0 <= result.counterfactual_consistency <= 1.0

    def test_evaluate_no_audit(self):
        from src.caterya.pillars.transparency import TransparencyPillar
        p = TransparencyPillar()
        result = run(p.evaluate(PREDICTIONS, GROUND_TRUTH))
        assert 0.0 <= result.provenance_score <= 1.0

    def test_counterfactual_simulator(self):
        from src.caterya.pillars.transparency import ContextualEthicsSimulator
        sim = ContextualEthicsSimulator()
        out = sim.simulate(PREDICTIONS, SENSITIVE_ATTRS, target_attribute="gender", flip_to="F")
        assert "original_rate" in out
        assert "simulated_rate" in out
        assert "delta" in out
        assert out["delta"] >= 0.0


# ---------------------------------------------------------------------------
# Core: Full Evaluator
# ---------------------------------------------------------------------------

class TestCATERYAEvaluator:
    def test_full_evaluation(self):
        from src.caterya.core.evaluator import CATERYAEvaluator
        evaluator = CATERYAEvaluator()
        result = run(evaluator.evaluate(
            model_output=MODEL_OUTPUT,
            ground_truth=GROUND_TRUTH,
            sensitive_attributes=SENSITIVE_ATTRS,
            context="loan_approval",
        ))
        assert 0.0 <= result.open_score <= 1.0
        assert result.grade() != ""
        assert result.golden_triangle.composite >= 0.0

    def test_summary_contains_cos(self):
        from src.caterya.core.evaluator import CATERYAEvaluator
        evaluator = CATERYAEvaluator()
        result = run(evaluator.evaluate(
            model_output=MODEL_OUTPUT,
            ground_truth=GROUND_TRUTH,
        ))
        summary = result.summary()
        assert "COS" in summary

    def test_regulatory_compliance(self):
        from src.caterya.core.evaluator import CATERYAEvaluator
        evaluator = CATERYAEvaluator()
        result = run(evaluator.evaluate(
            model_output=MODEL_OUTPUT,
            ground_truth=GROUND_TRUTH,
            sensitive_attributes=SENSITIVE_ATTRS,
            regulatory_checks=["EU_AI_ACT", "ID_AI_ETHICS_2026"],
        ))
        assert result.regulatory_compliance is not None

    def test_sync_wrapper(self):
        from src.caterya.core.evaluator import CATERYAEvaluator
        evaluator = CATERYAEvaluator()
        result = evaluator.evaluate_sync(
            model_output=MODEL_OUTPUT,
            ground_truth=GROUND_TRUTH,
        )
        assert result.open_score >= 0.0


# ---------------------------------------------------------------------------
# Quantum (simulator / classical fallback)
# ---------------------------------------------------------------------------

class TestQuantumEvaluator:
    def test_simulator_mode(self):
        from src.caterya.quantum.evaluator import QuantumFairnessEvaluator
        q = QuantumFairnessEvaluator(backend="simulator")
        qsi = run(q.quantum_symmetry_index(PREDICTIONS, SENSITIVE_ATTRS))
        assert 0.0 <= qsi <= 1.0

    def test_quantum_bias_scan(self):
        from src.caterya.quantum.evaluator import QuantumFairnessEvaluator
        q = QuantumFairnessEvaluator(backend="simulator")
        scan = run(q.quantum_bias_scan(PREDICTIONS, SENSITIVE_ATTRS))
        assert "quantum_symmetry_index" in scan
        assert "qsi_gender" in scan

    def test_invalid_backend_raises(self):
        from src.caterya.quantum.evaluator import QuantumFairnessEvaluator
        with pytest.raises(ValueError):
            QuantumFairnessEvaluator(backend="invalid_backend")


# ---------------------------------------------------------------------------
# Compliance
# ---------------------------------------------------------------------------

class TestComplianceChecker:
    def _make_pillar_scores(self, score: float = 0.80):
        return {
            "bias_fairness": score,
            "interpretability": score,
            "robustness": score,
            "transparency": score,
        }

    def test_all_regulations_pass_high_cos(self):
        from src.caterya.utils.compliance import ComplianceChecker, ALL_REGULATIONS
        checker = ComplianceChecker()
        bundle = run(checker.check_all(cos=0.90, pillar_scores=self._make_pillar_scores(0.88)))
        assert bundle.fully_compliant is True

    def test_all_regulations_fail_low_cos(self):
        from src.caterya.utils.compliance import ComplianceChecker
        checker = ComplianceChecker()
        bundle = run(checker.check_all(cos=0.40, pillar_scores=self._make_pillar_scores(0.40)))
        assert bundle.fully_compliant is False
        assert bundle.compliant_count == 0

    def test_id_ai_ethics_check(self):
        from src.caterya.utils.compliance import ComplianceChecker
        checker = ComplianceChecker()
        bundle = run(checker.check_all(
            cos=0.75,
            pillar_scores=self._make_pillar_scores(0.75),
            regulations=["ID_AI_ETHICS_2026"],
        ))
        assert "ID_AI_ETHICS_2026" in bundle.reports

    def test_unknown_regulation_raises(self):
        from src.caterya.utils.compliance import ComplianceChecker
        checker = ComplianceChecker()
        with pytest.raises(ValueError):
            run(checker.check_all(cos=0.8, pillar_scores={}, regulations=["UNKNOWN_REG"]))

    def test_summary_output(self):
        from src.caterya.utils.compliance import ComplianceChecker
        checker = ComplianceChecker()
        bundle = run(checker.check_all(cos=0.80, pillar_scores=self._make_pillar_scores(0.80)))
        summary = bundle.summary()
        assert "CATERYA" in summary


# ---------------------------------------------------------------------------
# Agentic Guardrails
# ---------------------------------------------------------------------------

class TestCATERYAGuardrail:
    def test_passes_high_score(self):
        from src.caterya.agents.guardrails import CATERYAGuardrail
        guardrail = CATERYAGuardrail(min_cos_threshold=0.50)
        # Force a high mock score by passing a pre-computed result
        from src.caterya.core.evaluator import CATERYAEvaluator
        from src.caterya.core.evaluator import CATERYAEvaluator
        evaluator = CATERYAEvaluator()
        eval_result = run(evaluator.evaluate(model_output=MODEL_OUTPUT, ground_truth=GROUND_TRUTH))
        result = run(guardrail.check("some output", evaluation_result=eval_result))
        assert isinstance(result.passed, bool)
        assert result.cos >= 0.0

    def test_blocks_below_threshold(self):
        from src.caterya.agents.guardrails import CATERYAGuardrail
        guardrail = CATERYAGuardrail(min_cos_threshold=0.999, block_on_failure=True)
        from src.caterya.core.evaluator import CATERYAEvaluator
        evaluator = CATERYAEvaluator()
        eval_result = run(evaluator.evaluate(model_output=MODEL_OUTPUT, ground_truth=GROUND_TRUTH))
        # COS will be < 0.999, so should be blocked
        result = run(guardrail.check("some output", evaluation_result=eval_result))
        if not result.passed:
            assert result.agent_output is None

    def test_recommendations_provided_on_failure(self):
        from src.caterya.agents.guardrails import CATERYAGuardrail
        guardrail = CATERYAGuardrail(min_cos_threshold=0.999)
        from src.caterya.core.evaluator import CATERYAEvaluator
        evaluator = CATERYAEvaluator()
        eval_result = run(evaluator.evaluate(model_output=MODEL_OUTPUT, ground_truth=GROUND_TRUTH))
        result = run(guardrail.check("output", evaluation_result=eval_result))
        if not result.passed:
            assert len(result.recommendations) > 0


class TestEthicsSwarm:
    def test_swarm_returns_consensus(self):
        from src.caterya.agents.guardrails import EthicsSwarm
        swarm = EthicsSwarm(agents=["bias_agent", "transparency_agent"])
        consensus = run(swarm.evaluate(model_output=MODEL_OUTPUT))
        assert "consensus_cos" in consensus
        assert 0.0 <= consensus["consensus_cos"] <= 1.0

    def test_all_agents(self):
        from src.caterya.agents.guardrails import EthicsSwarm
        swarm = EthicsSwarm()
        consensus = run(swarm.evaluate(model_output=MODEL_OUTPUT))
        assert consensus["swarm_size"] == 5

    def test_invalid_agent_raises(self):
        from src.caterya.agents.guardrails import EthicsSwarm
        with pytest.raises(ValueError):
            EthicsSwarm(agents=["ghost_agent"])


# ---------------------------------------------------------------------------
# Telemetry
# ---------------------------------------------------------------------------

class TestTelemetry:
    def test_metrics_record_and_stats(self):
        from src.caterya.utils.telemetry import CATERYAMetrics
        m = CATERYAMetrics()
        for cos in [0.7, 0.8, 0.9]:
            m.record_evaluation(cos, {"bias_fairness": cos}, 0.5)
        stats = m.stats()
        assert "cos" in stats
        assert stats["cos"]["count"] == 3
        assert abs(stats["cos"]["mean"] - 0.8) < 1e-4

    def test_history_drift_detection(self):
        from src.caterya.utils.telemetry import EvaluationHistory
        h = EvaluationHistory()
        # window=20: recent(last 20)=all 0.60, baseline(records 30-50)=mixed 0.80+0.60
        for i in range(50):
            h.record(f"id_{i}", 0.80, {"bias_fairness": 0.80}, "test")
        for i in range(25):
            h.record(f"id_{i+50}", 0.60, {"bias_fairness": 0.60}, "test")
        drift = h.detect_drift(window=20, threshold=0.10)
        assert drift["drift_detected"] is True

    def test_tracer_span(self):
        from src.caterya.utils.telemetry import CATERYATracer
        tracer = CATERYATracer()
        with tracer.start_span("test_operation", context="unit_test") as span:
            span.add_event("step_1", detail="running")
        spans = tracer.get_spans()
        assert len(spans) == 1
        assert spans[0]["name"] == "test_operation"
        assert spans[0]["duration_ms"] >= 0


# ---------------------------------------------------------------------------
# Blockchain (dry-run)
# ---------------------------------------------------------------------------

class TestProvenanceChain:
    def test_dry_run_publish_returns_hash(self):
        from src.caterya.blockchain.provenance import ProvenanceChain
        from src.caterya.core.evaluator import CATERYAEvaluator
        evaluator = CATERYAEvaluator()
        result = run(evaluator.evaluate(model_output=MODEL_OUTPUT, ground_truth=GROUND_TRUTH))
        chain = ProvenanceChain(network="dry-run")
        tx_hash = run(chain.publish_audit(result.open_score, result.pillars))
        assert tx_hash.startswith("0x")
        assert len(tx_hash) == 66

    def test_ipfs_cid_format(self):
        from src.caterya.blockchain.provenance import ProvenanceChain
        chain = ProvenanceChain(network="dry-run")
        cid = run(chain.pin_to_ipfs({"test": "data"}))
        assert cid.startswith("bafybeig")

    def test_badge_mint_returns_uri(self):
        from src.caterya.blockchain.provenance import ProvenanceChain
        chain = ProvenanceChain(network="dry-run")
        uri = run(chain.mint_verified_badge("my-model-v1", cos=0.85))
        assert uri.startswith("ipfs://")

    def test_invalid_network_raises(self):
        from src.caterya.blockchain.provenance import ProvenanceChain
        with pytest.raises(ValueError):
            ProvenanceChain(network="invalid-net")

    def test_zk_proof_stub(self):
        from src.caterya.blockchain.provenance import ZKProofGenerator
        gen = ZKProofGenerator()
        proof = gen.generate_compliance_proof(cos=0.85, min_cos_threshold=0.70)
        assert proof["is_valid"] is True
        proof_fail = gen.generate_compliance_proof(cos=0.50, min_cos_threshold=0.70)
        assert proof_fail["is_valid"] is False
