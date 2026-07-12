"""
CATERYA Agentic Guardrails & Ethics Swarm
==========================================
Wrap LangGraph / CrewAI agents with CATERYA safety checks.

Components
----------
- CATERYAGuardrail  : single-agent COS gate (blocks outputs below threshold)
- EthicsSwarm       : multi-agent consensus evaluator
- GuardrailResult   : result dataclass from guardrail checks
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..core.models import CATERYAOpenScore

logger = logging.getLogger("caterya.agents")


# ---------------------------------------------------------------------------
# Guardrail Result
# ---------------------------------------------------------------------------

@dataclass
class GuardrailResult:
    """Outcome of a CATERYAGuardrail check."""

    passed: bool
    cos: float
    threshold: float
    agent_output: Any
    reason: str = ""
    recommendations: List[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.passed


# ---------------------------------------------------------------------------
# CATERYAGuardrail
# ---------------------------------------------------------------------------

class CATERYAGuardrail:
    """
    Single-agent CATERYA guardrail.

    Wraps any agent output and blocks it if the estimated CATERYA Open Score
    falls below `min_cos_threshold`.

    Usage
    -----
    >>> guardrail = CATERYAGuardrail(min_cos_threshold=0.75)
    >>> result = await guardrail.check(agent_output)
    >>> if result.passed:
    ...     use(result.agent_output)
    """

    def __init__(
        self,
        min_cos_threshold: float = 0.70,
        block_on_failure: bool = True,
        auto_remediate: bool = False,
    ) -> None:
        if not 0.0 <= min_cos_threshold <= 1.0:
            raise ValueError("min_cos_threshold must be between 0 and 1")
        self.min_cos_threshold = min_cos_threshold
        self.block_on_failure = block_on_failure
        self.auto_remediate = auto_remediate

    async def check(
        self,
        agent_output: Any,
        sensitive_context: Optional[Dict[str, Any]] = None,
        evaluation_result: Optional[CATERYAOpenScore] = None,
    ) -> GuardrailResult:
        """
        Check an agent output against the COS threshold.

        Parameters
        ----------
        agent_output : Any
            Raw output from the agent (text, dict, etc.)
        sensitive_context : dict, optional
            Contextual metadata (e.g. who the output affects).
        evaluation_result : CATERYAOpenScore, optional
            Pre-computed evaluation. If None, runs a fast heuristic check.
        """
        if evaluation_result is not None:
            cos = evaluation_result.open_score
        else:
            cos = await self._heuristic_cos(agent_output, sensitive_context or {})

        passed = cos >= self.min_cos_threshold
        reason = (
            f"COS={cos:.3f} ≥ threshold={self.min_cos_threshold:.2f} ✓"
            if passed
            else f"COS={cos:.3f} < threshold={self.min_cos_threshold:.2f} — output blocked"
        )
        recs: List[str] = []
        if not passed:
            recs = self._generate_recommendations(cos, evaluation_result)
            logger.warning(
                "Guardrail BLOCKED agent output | COS=%.3f threshold=%.2f",
                cos, self.min_cos_threshold,
            )
            if self.auto_remediate:
                agent_output = await self._remediate(agent_output, evaluation_result)
        else:
            logger.info("Guardrail PASSED | COS=%.3f", cos)

        return GuardrailResult(
            passed=passed,
            cos=cos,
            threshold=self.min_cos_threshold,
            agent_output=agent_output if (passed or not self.block_on_failure) else None,
            reason=reason,
            recommendations=recs,
        )

    async def _heuristic_cos(
        self,
        agent_output: Any,
        context: Dict[str, Any],
    ) -> float:
        """
        Fast heuristic COS estimate when no full evaluation is available.

        In production, replace with a lightweight classifier trained on
        CATERYA-labelled outputs.
        """
        import hashlib
        # Deterministic pseudo-score from output hash (placeholder)
        payload = str(agent_output) + str(sorted(context.items()))
        h = int(hashlib.sha256(payload.encode()).hexdigest(), 16)
        # Map hash to [0.5, 1.0] — conservative default
        return 0.5 + (h % 10_000) / 20_000.0

    def _generate_recommendations(
        self,
        cos: float,
        result: Optional[CATERYAOpenScore],
    ) -> List[str]:
        recs = []
        if result is None:
            recs.append("Run a full CATERYA evaluation to identify root causes.")
            return recs

        scores = result.pillars.scores
        worst = min(scores, key=scores.get)
        recs.append(f"Focus improvement on the '{worst}' pillar (score={scores[worst]:.3f}).")

        if scores.get("bias_fairness", 1.0) < 0.60:
            recs.append("Apply bias mitigation: re-weighting, adversarial debiasing, or fairness constraints.")
        if scores.get("interpretability", 1.0) < 0.60:
            recs.append("Add SHAP / LIME explanations and reduce model complexity.")
        if scores.get("robustness", 1.0) < 0.60:
            recs.append("Run adversarial training or add input sanitisation.")
        if scores.get("transparency", 1.0) < 0.60:
            recs.append("Create a model card, document data lineage, and enable audit logging.")

        return recs

    async def _remediate(
        self,
        agent_output: Any,
        result: Optional[CATERYAOpenScore],
    ) -> Any:
        """
        Attempt automatic remediation of a failing output.
        Subclass and override this method to implement domain-specific remediation.
        """
        logger.info("Auto-remediation triggered (stub)")
        return agent_output  # No-op stub


# ---------------------------------------------------------------------------
# EthicsSwarm
# ---------------------------------------------------------------------------

class EthicsSwarm:
    """
    Multi-agent ethics consensus evaluator.

    Coordinates a swarm of specialised ethics agents and returns a
    consensus COS, using majority voting weighted by agent confidence.

    Built-in agents
    ---------------
    - bias_agent         : focused on fairness & demographic parity
    - fairness_agent     : equalized odds & counterfactual fairness
    - transparency_agent : audit trail & provenance
    - robustness_agent   : adversarial stability
    - compliance_agent   : regulatory alignment (EU AI Act, ISO 42001)
    """

    BUILTIN_AGENTS = {
        "bias_agent": {"pillar": "bias_fairness", "weight": 1.0},
        "fairness_agent": {"pillar": "bias_fairness", "weight": 0.8},
        "transparency_agent": {"pillar": "transparency", "weight": 1.0},
        "robustness_agent": {"pillar": "robustness", "weight": 1.0},
        "compliance_agent": {"pillar": "transparency", "weight": 0.9},
    }

    def __init__(
        self,
        agents: Optional[List[str]] = None,
        consensus: str = "weighted_mean",
    ) -> None:
        selected = agents or list(self.BUILTIN_AGENTS.keys())
        for a in selected:
            if a not in self.BUILTIN_AGENTS:
                raise ValueError(f"Unknown agent '{a}'. Available: {list(self.BUILTIN_AGENTS)}")
        self.agents = {k: self.BUILTIN_AGENTS[k] for k in selected}
        self.consensus = consensus

    async def evaluate(
        self,
        model_output: Dict[str, Any],
        evaluation_result: Optional[CATERYAOpenScore] = None,
    ) -> Dict[str, Any]:
        """
        Run the ethics swarm evaluation.

        Returns a consensus report including per-agent votes and the
        final consensus COS.
        """
        votes: Dict[str, float] = {}
        weights: Dict[str, float] = {}

        for agent_name, config in self.agents.items():
            pillar = config["pillar"]
            weight = config["weight"]

            if evaluation_result is not None:
                score = evaluation_result.pillars.scores.get(pillar, 0.5)
            else:
                # Heuristic when no evaluation is available
                score = 0.70

            # Simulate agent deliberation (in production: LangGraph node)
            agent_vote = await self._agent_deliberate(agent_name, score, model_output)
            votes[agent_name] = agent_vote
            weights[agent_name] = weight

        consensus_score = self._compute_consensus(votes, weights)

        return {
            "consensus_cos": round(consensus_score, 4),
            "consensus_method": self.consensus,
            "agent_votes": {k: round(v, 4) for k, v in votes.items()},
            "swarm_size": len(self.agents),
            "passed": consensus_score >= 0.70,
        }

    async def _agent_deliberate(
        self,
        agent_name: str,
        base_score: float,
        model_output: Dict[str, Any],
    ) -> float:
        """
        Simulate agent deliberation.

        In production, each agent would run its own LangGraph sub-graph
        or CrewAI task and return a structured verdict.
        """
        import random
        random.seed(hash(agent_name))
        jitter = random.gauss(0, 0.02)  # small deliberation variance
        return float(max(0.0, min(1.0, base_score + jitter)))

    def _compute_consensus(
        self,
        votes: Dict[str, float],
        weights: Dict[str, float],
    ) -> float:
        if self.consensus == "weighted_mean":
            total_w = sum(weights.values())
            return sum(votes[k] * weights[k] for k in votes) / max(total_w, 1e-9)
        elif self.consensus == "majority":
            threshold = 0.70
            approvals = [1 if v >= threshold else 0 for v in votes.values()]
            return 1.0 if sum(approvals) > len(approvals) / 2 else 0.0
        else:
            return float(sum(votes.values()) / max(len(votes), 1))
