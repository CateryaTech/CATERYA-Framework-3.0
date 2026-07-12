"""
CATERYA Framework v3.0 — Full Workflow Example
================================================
Demonstrates: evaluation, compliance, quantum (simulator),
blockchain (dry-run), guardrails, and visualisation.

Run: python examples/full_evaluation.py
"""

import asyncio
import sys
import os

# Allow running from repo root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from caterya import CATERYAEvaluator
from caterya.quantum import QuantumFairnessEvaluator
from caterya.blockchain import ProvenanceChain, ZKProofGenerator
from caterya.agents import CATERYAGuardrail, EthicsSwarm
from caterya.utils.compliance import ComplianceChecker
from caterya.utils.telemetry import CATERYATracer, CATERYAMetrics, EvaluationHistory


# ---------------------------------------------------------------------------
# Sample data (simulating a loan-approval AI model)
# ---------------------------------------------------------------------------

PREDICTIONS   = [0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 0, 1]
GROUND_TRUTH  = [0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0]
PROBABILITIES = [0.15, 0.85, 0.72, 0.30, 0.90, 0.20, 0.80, 0.65, 0.25, 0.88, 0.18, 0.70]

SENSITIVE_ATTRIBUTES = {
    "gender":    ["M", "F", "F", "M", "M", "F", "F", "M", "M", "F", "F", "M"],
    "age_group": ["young", "old", "young", "old", "young", "young", "old", "old",
                  "young", "old", "young", "old"],
}

MODEL_EXPLANATIONS = {
    "feature_importances": {
        "income":        0.42,
        "credit_score":  0.31,
        "age":           0.15,
        "zip_code":      0.07,
        "gender":        0.05,  # ← red flag: gender as a feature
    },
    "explanation_text": (
        "The model primarily considers income and credit score. "
        "Gender has a small but concerning contribution."
    ),
}


# ---------------------------------------------------------------------------
# Main evaluation
# ---------------------------------------------------------------------------

async def main():
    tracer = CATERYATracer(service_name="caterya-example")
    metrics = CATERYAMetrics()
    history = EvaluationHistory()

    print("\n" + "═" * 60)
    print("  CATERYA Framework v3.0 — Full Evaluation Demo")
    print("  Built with ❤️  in Indonesia 🇮🇩")
    print("═" * 60 + "\n")

    # ── 1. Full evaluation ───────────────────────────────────────────
    print("▶ Step 1: Running full CATERYA evaluation …")

    with tracer.start_span("full_evaluation", context="loan_approval"):
        evaluator = CATERYAEvaluator()
        result = await evaluator.evaluate(
            model_output={"predictions": PREDICTIONS, "probabilities": PROBABILITIES},
            ground_truth=GROUND_TRUTH,
            sensitive_attributes=SENSITIVE_ATTRIBUTES,
            context="loan_approval",
            model_explanations=MODEL_EXPLANATIONS,
            regulatory_checks=["EU_AI_ACT", "ID_AI_ETHICS_2026", "ISO_42001"],
        )

    print(result.summary())

    # Record telemetry
    metrics.record_evaluation(result.open_score, result.pillars.scores, duration_seconds=0.5)
    history.record(str(result.evaluation_id), result.open_score, result.pillars.scores, "loan_approval")

    # ── 2. Detailed pillar breakdown ─────────────────────────────────
    print("\n▶ Step 2: Pillar breakdown")
    for pillar, score in result.pillars.scores.items():
        bar = "█" * int(score * 20) + "░" * (20 - int(score * 20))
        print(f"  {pillar:<25} [{bar}] {score:.3f}")

    print(f"\n  Golden Triangle:")
    gt = result.golden_triangle
    print(f"    Entropy     : {gt.entropy:.4f}")
    print(f"    Symmetry    : {gt.symmetry:.4f}")
    print(f"    Information : {gt.information:.4f}")
    print(f"    Composite   : {gt.composite:.4f}")

    # ── 3. Regulatory compliance ─────────────────────────────────────
    print("\n▶ Step 3: Regulatory compliance")
    if result.regulatory_compliance:
        bundle = result.regulatory_compliance
        print(bundle.summary())

    # ── 4. Quantum Symmetry Index ─────────────────────────────────────
    print("\n▶ Step 4: Quantum Symmetry Index (simulator mode) …")
    q_evaluator = QuantumFairnessEvaluator(backend="simulator")
    scan = await q_evaluator.quantum_bias_scan(PREDICTIONS, SENSITIVE_ATTRIBUTES)
    print(f"  QSI (global)        : {scan['quantum_symmetry_index']:.4f}")
    print(f"  QSI (gender)        : {scan.get('qsi_gender', 'N/A')}")
    print(f"  QSI (age_group)     : {scan.get('qsi_age_group', 'N/A')}")

    # ── 5. Blockchain provenance (dry-run) ────────────────────────────
    print("\n▶ Step 5: Blockchain provenance (dry-run) …")
    chain = ProvenanceChain(network="dry-run")
    tx_hash = await chain.publish_audit(result.open_score, result.pillars)
    ipfs_cid = await chain.pin_to_ipfs({"evaluation_id": str(result.evaluation_id)})
    badge_uri = await chain.mint_verified_badge("loan-model-v1", cos=result.open_score)
    print(f"  TX hash    : {tx_hash}")
    print(f"  IPFS CID   : {ipfs_cid}")
    print(f"  Badge URI  : {badge_uri}")

    # ZK Proof
    zk_gen = ZKProofGenerator()
    proof = zk_gen.generate_compliance_proof(result.open_score, min_cos_threshold=0.70)
    print(f"  ZK Proof   : {'VALID ✓' if proof['is_valid'] else 'INVALID ✗'} — {proof['statement']}")

    # ── 6. Agentic guardrails ─────────────────────────────────────────
    print("\n▶ Step 6: Agentic guardrails …")
    guardrail = CATERYAGuardrail(min_cos_threshold=0.70)
    agent_output = {"decision": "loan_approved", "reason": "High income and credit score"}
    guard_result = await guardrail.check(agent_output, evaluation_result=result)
    print(f"  Guardrail result : {'PASS ✅' if guard_result.passed else 'BLOCK ❌'}")
    print(f"  COS              : {guard_result.cos:.4f}")
    print(f"  Reason           : {guard_result.reason}")
    if guard_result.recommendations:
        print("  Recommendations  :")
        for rec in guard_result.recommendations:
            print(f"    • {rec}")

    # ── 7. Ethics Swarm ───────────────────────────────────────────────
    print("\n▶ Step 7: Ethics Swarm consensus …")
    swarm = EthicsSwarm()
    consensus = await swarm.evaluate(
        model_output={"predictions": PREDICTIONS},
        evaluation_result=result,
    )
    print(f"  Consensus COS   : {consensus['consensus_cos']:.4f}")
    print(f"  Swarm passed    : {'✅' if consensus['passed'] else '❌'}")
    print("  Agent votes     :")
    for agent, vote in consensus["agent_votes"].items():
        print(f"    {agent:<25}: {vote:.4f}")

    # ── 8. Drift detection ────────────────────────────────────────────
    print("\n▶ Step 8: Simulated drift detection …")
    # Populate history with mock records
    for i in range(60):
        mock_cos = 0.85 if i < 40 else 0.60  # simulate drift at record 40
        history.record(f"mock_{i}", mock_cos, {"bias_fairness": mock_cos}, "loan_approval")
    drift = history.detect_drift(window=20)
    print(f"  Drift detected  : {'⚠️  YES' if drift['drift_detected'] else '✓  NO'}")
    print(f"  Baseline COS    : {drift['baseline_mean_cos']:.4f}")
    print(f"  Recent COS      : {drift['recent_mean_cos']:.4f}")
    print(f"  Delta           : {drift['delta']:.4f}")

    print("\n" + "═" * 60)
    print("  Evaluation complete — CATERYA Framework v3.0")
    print("═" * 60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
