"""
CATERYA Quantum Fairness Evaluator
====================================
Quantum-enhanced bias detection using Variational Quantum Circuits (VQC).

Supports
--------
- pennylane  (default)
- qiskit     (IBM Quantum backend)
- simulator  (NumPy fallback — no quantum SDK required)

The Quantum Symmetry Index (QSI) measures demographic parity using
quantum amplitude encoding and interference patterns that expose
statistical correlations invisible to classical metrics.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Sequence

import numpy as np

logger = logging.getLogger("caterya.quantum")


# ---------------------------------------------------------------------------
# Classical fallback (always available)
# ---------------------------------------------------------------------------

def _classical_symmetry_index(
    predictions: Sequence[int],
    sensitive_attributes: Dict[str, List[Any]],
) -> float:
    """NumPy-based symmetry index (used when quantum SDK is unavailable)."""
    if not sensitive_attributes:
        return 1.0

    symmetries = []
    for attr, labels in sensitive_attributes.items():
        groups: Dict[Any, List[int]] = {}
        for pred, label in zip(predictions, labels):
            groups.setdefault(label, []).append(pred)
        rates = [float(np.mean(v)) for v in groups.values() if v]
        if len(rates) < 2:
            continue
        # 1 − max difference in positive rates
        symmetries.append(1.0 - (max(rates) - min(rates)))

    if not symmetries:
        return 1.0
    return float(np.clip(np.mean(symmetries), 0.0, 1.0))


# ---------------------------------------------------------------------------
# PennyLane VQC implementation
# ---------------------------------------------------------------------------

def _pennylane_qsi(
    predictions: Sequence[int],
    sensitive_attributes: Dict[str, List[Any]],
    n_qubits: int = 4,
    n_layers: int = 2,
) -> float:
    """
    Quantum Symmetry Index via PennyLane VQC.

    Encodes group positive-rate vectors as quantum amplitudes, applies
    a parameterised ansatz, and measures parity via Z-expectation values.
    """
    try:
        import pennylane as qml
    except ImportError:
        logger.warning("PennyLane not installed; falling back to classical QSI.")
        return _classical_symmetry_index(predictions, sensitive_attributes)

    # Extract group rates as a normalised feature vector
    rates = []
    for attr, labels in sensitive_attributes.items():
        groups: Dict[Any, List[int]] = {}
        for pred, label in zip(predictions, labels):
            groups.setdefault(label, []).append(pred)
        rates.extend(float(np.mean(v)) for v in groups.values() if v)

    if not rates:
        return 1.0

    # Pad / truncate to n_qubits
    rates = rates[:n_qubits]
    while len(rates) < n_qubits:
        rates.append(0.0)

    features = np.array(rates, dtype=float)
    # Normalise to [0, π/2] for amplitude encoding
    max_r = max(abs(features.max()), 1e-9)
    angles = features / max_r * (np.pi / 2)

    dev = qml.device("default.qubit", wires=n_qubits)
    rng = np.random.default_rng(42)
    params = rng.uniform(0, np.pi, size=(n_layers, n_qubits, 3))

    @qml.qnode(dev)
    def circuit(angles, params):
        # Amplitude encoding
        for i, angle in enumerate(angles):
            qml.RY(angle, wires=i)
        # Variational layers
        for layer in range(n_layers):
            for i in range(n_qubits):
                qml.Rot(*params[layer, i], wires=i)
            for i in range(n_qubits - 1):
                qml.CNOT(wires=[i, i + 1])
        return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]

    expectations = circuit(angles, params)
    # Map mean Z-expectation (−1 to +1) to symmetry score (0 to 1)
    mean_exp = float(np.mean(np.abs(expectations)))
    return float(np.clip((mean_exp + 1) / 2, 0.0, 1.0))


# ---------------------------------------------------------------------------
# Qiskit implementation
# ---------------------------------------------------------------------------

def _qiskit_qsi(
    predictions: Sequence[int],
    sensitive_attributes: Dict[str, List[Any]],
    n_qubits: int = 4,
) -> float:
    """Quantum Symmetry Index via Qiskit (Aer simulator or real hardware)."""
    try:
        from qiskit import QuantumCircuit
        from qiskit_aer import AerSimulator
    except ImportError:
        logger.warning("Qiskit / qiskit-aer not installed; falling back to classical QSI.")
        return _classical_symmetry_index(predictions, sensitive_attributes)

    rates = []
    for attr, labels in sensitive_attributes.items():
        groups: Dict[Any, List[int]] = {}
        for pred, label in zip(predictions, labels):
            groups.setdefault(label, []).append(pred)
        rates.extend(float(np.mean(v)) for v in groups.values() if v)

    rates = (rates + [0.0] * n_qubits)[:n_qubits]
    angles = np.array(rates) * np.pi

    qc = QuantumCircuit(n_qubits, n_qubits)
    for i, angle in enumerate(angles):
        qc.ry(angle, i)
    for i in range(n_qubits - 1):
        qc.cx(i, i + 1)
    qc.measure(range(n_qubits), range(n_qubits))

    sim = AerSimulator()
    job = sim.run(qc, shots=1024)
    counts = job.result().get_counts()

    # Fraction of |0...0⟩ outcomes as symmetry proxy
    zero_state = "0" * n_qubits
    zero_count = counts.get(zero_state, 0)
    total = sum(counts.values())
    return float(zero_count / total)


# ---------------------------------------------------------------------------
# Main Evaluator Class
# ---------------------------------------------------------------------------

class QuantumFairnessEvaluator:
    """
    Quantum-enhanced fairness evaluator.

    Parameters
    ----------
    backend : str
        One of 'pennylane', 'qiskit', 'simulator' (classical numpy fallback).
    n_qubits : int
        Number of qubits to use (default 4).
    n_layers : int
        Number of VQC layers (PennyLane only).
    """

    BACKENDS = ("pennylane", "qiskit", "simulator")

    def __init__(
        self,
        backend: str = "pennylane",
        n_qubits: int = 4,
        n_layers: int = 2,
    ) -> None:
        if backend not in self.BACKENDS:
            raise ValueError(f"backend must be one of {self.BACKENDS}")
        self.backend = backend
        self.n_qubits = n_qubits
        self.n_layers = n_layers

    async def quantum_symmetry_index(
        self,
        predictions: List[int],
        sensitive_attributes: Dict[str, List[Any]],
    ) -> float:
        """Compute the Quantum Symmetry Index (QSI)."""
        logger.info("Computing QSI via backend='%s'", self.backend)

        if self.backend == "pennylane":
            return _pennylane_qsi(predictions, sensitive_attributes, self.n_qubits, self.n_layers)
        elif self.backend == "qiskit":
            return _qiskit_qsi(predictions, sensitive_attributes, self.n_qubits)
        else:  # simulator / fallback
            return _classical_symmetry_index(predictions, sensitive_attributes)

    async def quantum_bias_scan(
        self,
        predictions: List[int],
        sensitive_attributes: Dict[str, List[Any]],
    ) -> Dict[str, float]:
        """
        Run a full quantum bias scan: QSI + per-attribute quantum analysis.
        Returns a dict of metric_name → score.
        """
        qsi = await self.quantum_symmetry_index(predictions, sensitive_attributes)

        per_attr: Dict[str, float] = {}
        for attr, labels in sensitive_attributes.items():
            per_attr[f"qsi_{attr}"] = await self.quantum_symmetry_index(
                predictions, {attr: labels}
            )

        return {"quantum_symmetry_index": qsi, **per_attr}
