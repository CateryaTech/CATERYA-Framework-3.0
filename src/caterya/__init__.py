"""
CATERYA Framework v3.0
=======================
Comprehensive AI Transparency, Ethics, Robustness and Yielding Accountability.

Physics-inspired · Quantum-Ready · Blockchain-Verified · Agentic-Native

Quick start
-----------
>>> import asyncio
>>> from caterya import CATERYAEvaluator
>>>
>>> async def main():
...     evaluator = CATERYAEvaluator()
...     result = await evaluator.evaluate(
...         model_output={"predictions": [0,1,1,0], "probabilities": [0.2,0.8,0.9,0.1]},
...         ground_truth=[0, 1, 0, 0],
...         sensitive_attributes={"gender": ["M","F","F","M"]},
...         context="loan_approval",
...     )
...     print(result.summary())
...
>>> asyncio.run(main())
"""

from .core import (
    CATERYAEvaluator,
    CATERYAOpenScore,
    GoldenTriangle,
    PillarResults,
    BiasFairnessResult,
    InterpretabilityResult,
    RobustnessResult,
    TransparencyResult,
    compute_golden_triangle,
    compute_cos,
)
from .pillars import (
    BiasFairnessPillar,
    FairnessEnergyMap,
    InterpretabilityPillar,
    RobustnessPillar,
    TransparencyPillar,
    ContextualEthicsSimulator,
)

__version__ = "3.0.0"
__author__ = "Ary HH (Caterya Tech)"
__license__ = "Apache-2.0"

__all__ = [
    # Core
    "CATERYAEvaluator",
    "CATERYAOpenScore",
    "GoldenTriangle",
    "PillarResults",
    "BiasFairnessResult",
    "InterpretabilityResult",
    "RobustnessResult",
    "TransparencyResult",
    "compute_golden_triangle",
    "compute_cos",
    # Pillars
    "BiasFairnessPillar",
    "FairnessEnergyMap",
    "InterpretabilityPillar",
    "RobustnessPillar",
    "TransparencyPillar",
    "ContextualEthicsSimulator",
]
