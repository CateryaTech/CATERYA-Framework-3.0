# 🌌 CATERYA Framework v3.0

<div align="center">

[![PyPI version](https://img.shields.io/pypi/v/caterya?color=blue&label=PyPI)](https://pypi.org/project/caterya/)
[![Python](https://img.shields.io/pypi/pyversions/caterya)](https://pypi.org/project/caterya/)
[![License](https://img.shields.io/badge/License-Apache%202.0-green.svg)](LICENSE)
[![CI/CD](https://github.com/CateryaTech/CATERYA-Framework-v3.0/actions/workflows/ci.yml/badge.svg)](https://github.com/CateryaTech/CATERYA-Framework-v3.0/actions)
[![Docker](https://img.shields.io/docker/v/cateryatech/caterya?label=Docker)](https://hub.docker.com/r/cateryatech/caterya)
[![Quantum Ready](https://img.shields.io/badge/Quantum-Ready-purple)](docs/quantum.md)
[![Blockchain](https://img.shields.io/badge/Blockchain-Ethereum%20%7C%20Polygon-orange)](docs/blockchain.md)
[![EU AI Act](https://img.shields.io/badge/Compliance-EU%20AI%20Act%20Ready-blue)](docs/compliance.md)
[![ISO 42001](https://img.shields.io/badge/ISO-42001%20Ready-teal)](docs/compliance.md)
[![Indonesia AI](https://img.shields.io/badge/ID%20AI%20Ethics-2026%20Ready-red)](docs/compliance.md)
[![OpenTelemetry](https://img.shields.io/badge/Observability-OpenTelemetry-yellow)](docs/observability.md)

**Physics-Inspired · Quantum-Ready · Blockchain-Verified · Agentic-Native**

*"Bias is a local minimum in the fairness energy landscape — CATERYA helps you escape it."*

**Author:** [Ary HH (Caterya Tech)](mailto:aryhharyanto@proton.me) | 🇮🇩 Built in Indonesia

</div>

---

## 🧬 What is CATERYA?

**CATERYA** (**C**omprehensive **A**I **T**ransparency, **E**thics, **R**obustness, and **Y**ielding **A**ccountability) is the world's most advanced open-source framework for **ethical AI evaluation**.

Built on four physics-inspired pillars and a **Golden Triangle** of `Entropy × Symmetry × Information`, CATERYA produces a single composite **CATERYA Open Score (COS)** — a trustworthiness index from `0.0` to `1.0` — for any AI system.

### v3.0 Highlights

| Feature | Status |
|---|---|
| 🔬 **Quantum-Ready** (PennyLane + Qiskit VQC) | ✅ Implemented |
| ⛓️ **Blockchain Provenance** (Ethereum / Polygon / IPFS) | ✅ Implemented |
| 🔐 **Zero-Knowledge Proofs** (compliance without data exposure) | ✅ Stub → production-ready |
| 🤖 **Agentic Guardrails** (LangGraph / CrewAI compatible) | ✅ Implemented |
| 🌐 **FastAPI + GraphQL** REST endpoints | ✅ Implemented |
| 📊 **3D Plotly + WebGL** fairness visualisation | ✅ Implemented |
| 🏛️ **Regulatory Compliance** (EU AI Act, NIST, ISO 42001, ID AI Ethics 2026, OECD) | ✅ All 5 frameworks |
| 🔭 **OpenTelemetry** distributed tracing + Prometheus metrics | ✅ Implemented |
| 📈 **Drift Detection** with configurable windows | ✅ Implemented |
| 🌍 **Bahasa Indonesia** localisation | ✅ `locales/id/` |

---

## 🏛️ The Four Pillars

```
╔══════════════════════════════════════════════════════════════════════╗
║                    CATERYA FRAMEWORK v3.0                            ║
╠══════════╦═══════════════╦═══════════════╦════════════════════════╣
║ PILLAR 1  ║   PILLAR 2    ║   PILLAR 3    ║       PILLAR 4         ║
║ Bias &    ║Interpretabil- ║  Robustness   ║ Transparency &         ║
║ Fairness  ║    ity         ║  Stability    ║   Accountability       ║
║           ║               ║               ║                        ║
║ Energy    ║ Information   ║  Lyapunov     ║  Entanglement          ║
║ Landscape ║  Principle    ║  Principle    ║  Principle             ║
╠══════════╩═══════════════╩═══════════════╩════════════════════════╣
║          GOLDEN TRIANGLE: Entropy × Symmetry × Information          ║
║                   → CATERYA Open Score (COS)                        ║
╚══════════════════════════════════════════════════════════════════════╝
```

### Pillar 1 — Bias & Fairness (Energy Landscape)
Bias is modelled as **potential energy** in a multidimensional fairness landscape. The evaluator computes:
- **Symmetry Index** — demographic parity across protected groups
- **Ethical Energy Score** — gradient-descent analog for bias severity
- **Fairness Energy Map** — interactive 3D Plotly surface over group × metric space
- **Quantum Symmetry Index** — VQC-derived fairness measure (quantum mode)

### Pillar 2 — Interpretability (Information Principle)
Inspired by Shannon entropy and Feynman's pedagogy:
- **Information Authenticity** — explanation fidelity (SHAP / LIME alignment)
- **Ethical Coherence Score** — consistency of explanations across contexts
- **Feynman Test** — can a layperson understand the model's decision in 5 minutes?

### Pillar 3 — Robustness (Stability Principle)
Inspired by Lyapunov stability theory:
- **Stability Index** — Lyapunov exponent → decision boundary stability
- **Adversarial Accuracy** — accuracy under simulated Gaussian perturbation
- **Human Constant Stability** — robustness against demographic distribution shift

### Pillar 4 — Transparency & Accountability (Entanglement Principle)
Inspired by quantum entanglement and causal physics:
- **Provenance Score** — on-chain audit trail completeness
- **Moral Curvature** — how decisions bend under contextual (demographic) pressure
- **Counterfactual Consistency** — counterfactual fairness across protected groups

---

## ⚡ Quick Start

```bash
# Install core
pip install caterya

# With all extras (API, quantum, blockchain, visualisation)
pip install "caterya[all]"

# Docker
docker run -p 8000:8000 cateryatech/caterya:3.0
```

```python
import asyncio
from caterya import CATERYAEvaluator

async def main():
    evaluator = CATERYAEvaluator()

    result = await evaluator.evaluate(
        model_output={
            "predictions":   [0, 1, 1, 0],
            "probabilities": [0.2, 0.8, 0.9, 0.1],
        },
        ground_truth=[0, 1, 0, 0],
        sensitive_attributes={"gender": ["M", "F", "F", "M"]},
        context="loan_approval",
        regulatory_checks=["EU_AI_ACT", "ID_AI_ETHICS_2026", "ISO_42001"],
    )

    print(result.summary())

asyncio.run(main())
```

**Output:**
```
╔══════════════════════════════════════════╗
║       CATERYA Open Score Report          ║
╠══════════════════════════════════════════╣
║  COS  : 0.847  Grade: A  (Good)          ║
╠══════════════════════════════════════════╣
║  Bias & Fairness    : 0.812              ║
║  Interpretability   : 0.891              ║
║  Robustness         : 0.923              ║
║  Transparency       : 0.756              ║
╠══════════════════════════════════════════╣
║  Golden Triangle composite: 0.871        ║
║  Context : loan_approval                 ║
╚══════════════════════════════════════════╝
```

---

## 🔬 Quantum Mode

```python
from caterya.quantum import QuantumFairnessEvaluator

# Backends: 'pennylane' (VQC), 'qiskit' (Aer), 'simulator' (NumPy fallback)
qeval = QuantumFairnessEvaluator(backend="pennylane", n_qubits=4)

qsi = await qeval.quantum_symmetry_index(predictions, sensitive_attrs)
scan = await qeval.quantum_bias_scan(predictions, sensitive_attrs)
# → {"quantum_symmetry_index": 0.871, "qsi_gender": 0.854, ...}
```

---

## ⛓️ Blockchain Provenance

```python
from caterya.blockchain import ProvenanceChain, ZKProofGenerator

# Networks: 'mainnet', 'sepolia', 'polygon-mainnet', 'polygon-mumbai', 'localhost', 'dry-run'
chain = ProvenanceChain(network="polygon-mumbai",
                        contract_address="0x...",
                        private_key="0x...")

tx_hash   = await chain.publish_audit(result.open_score, result.pillars)
ipfs_cid  = await chain.pin_to_ipfs({"evaluation_id": str(result.evaluation_id)})
badge_uri = await chain.mint_verified_badge("my-model-v1", cos=result.open_score)

# Zero-Knowledge Proof — prove compliance without revealing COS
zk = ZKProofGenerator()
proof = zk.generate_compliance_proof(result.open_score, min_cos_threshold=0.70)
```

---

## 🤖 Agentic Guardrails

```python
from caterya.agents import CATERYAGuardrail, EthicsSwarm

# Single-agent gate
guardrail = CATERYAGuardrail(min_cos_threshold=0.75)
guard = await guardrail.check(agent_output, evaluation_result=result)
if guard.passed:
    use(guard.agent_output)
else:
    print(guard.recommendations)

# Multi-agent ethics consensus
swarm = EthicsSwarm(agents=["bias_agent", "fairness_agent", "transparency_agent"])
consensus = await swarm.evaluate(model_output, evaluation_result=result)
print(f"Consensus COS: {consensus['consensus_cos']:.3f}")
```

---

## 📊 3D Fairness Visualisation

```python
from caterya.pillars.bias_fairness import FairnessEnergyMap

fmap = FairnessEnergyMap()
fig = fmap.plot_3d(predictions, ground_truth, sensitive_attrs)
fig.show()                                  # interactive Plotly
fig.write_html("fairness_landscape.html")  # VR-ready A-Frame export
```

---

## 🏛️ Regulatory Compliance

```python
from caterya.utils.compliance import ComplianceChecker

checker = ComplianceChecker()
bundle = await checker.check_all(
    cos=result.open_score,
    pillar_scores=result.pillars.scores,
    regulations=["EU_AI_ACT", "NIST_AI_RMF", "ISO_42001", "ID_AI_ETHICS_2026", "OECD_AI"],
)
print(bundle.summary())
```

Supported regulations:

| Key | Framework |
|---|---|
| `EU_AI_ACT` | EU AI Act (2024) — Articles 9, 10, 13, 15 |
| `NIST_AI_RMF` | NIST AI Risk Management Framework 1.0 |
| `ISO_42001` | ISO/IEC 42001:2023 AI Management System |
| `ID_AI_ETHICS_2026` | Indonesia AI Ethics 2026 (Stranas KA / Pancasila pillars) |
| `OECD_AI` | OECD AI Principles (2019/2024) |

---

## 🌐 REST API

```bash
# Start server
caterya serve --host 0.0.0.0 --port 8000

# Or with uvicorn directly
uvicorn caterya.api.app:app --reload
```

```bash
# Full evaluation
curl -X POST http://localhost:8000/v3/evaluate \
  -H "Content-Type: application/json" \
  -d '{
    "predictions": [0,1,1,0],
    "ground_truth": [0,1,0,0],
    "probabilities": [0.2,0.8,0.9,0.1],
    "sensitive_attributes": {"gender": ["M","F","F","M"]},
    "context": "loan_approval",
    "regulatory_checks": ["EU_AI_ACT", "ID_AI_ETHICS_2026"]
  }'

# Quick evaluation (10× faster)
curl -X POST http://localhost:8000/v3/evaluate/quick \
  -H "Content-Type: application/json" \
  -d '{"predictions": [0,1,1,0], "ground_truth": [0,1,0,0]}'

# Health check
curl http://localhost:8000/v3/health

# Metrics
curl http://localhost:8000/v3/metrics
```

API docs: `http://localhost:8000/docs` (Swagger) | `http://localhost:8000/redoc`
GraphQL: `http://localhost:8000/graphql`

---

## 🔭 Observability

```python
from caterya.utils.telemetry import CATERYATracer, CATERYAMetrics, EvaluationHistory

# Distributed tracing (OpenTelemetry-compatible)
tracer = CATERYATracer(service_name="my-ai-service")
with tracer.start_span("evaluation", context="loan") as span:
    result = await evaluator.evaluate(...)
    span.set_attribute("cos", result.open_score)

# Prometheus metrics
metrics = CATERYAMetrics()
metrics.record_evaluation(result.open_score, result.pillars.scores, duration_seconds=0.8)
print(metrics.stats())

# Drift detection
history = EvaluationHistory(redis_url="redis://localhost:6379")  # optional Redis
history.record(str(result.evaluation_id), result.open_score, result.pillars.scores, "loan")
drift = history.detect_drift(window=20, threshold=0.05)
if drift["drift_detected"]:
    alert(f"COS drift: {drift['delta']:.3f}")
```

---

## 📁 Repository Structure

```
CATERYA-Framework-v3.0/
├── src/caterya/
│   ├── __init__.py              ← Public API
│   ├── core/
│   │   ├── models.py            ← GoldenTriangle, CATERYAOpenScore, PillarResults
│   │   ├── golden_triangle.py   ← Entropy × Symmetry × Information calculator
│   │   └── evaluator.py         ← CATERYAEvaluator (main entry point)
│   ├── pillars/
│   │   ├── bias_fairness.py     ← Pillar 1: Energy landscape & fairness metrics
│   │   ├── interpretability.py  ← Pillar 2: Feynman test, coherence, authenticity
│   │   ├── robustness.py        ← Pillar 3: Lyapunov stability, adversarial robustness
│   │   └── transparency.py      ← Pillar 4: Provenance, moral curvature, counterfactuals
│   ├── quantum/
│   │   └── evaluator.py         ← VQC-based Quantum Symmetry Index (PennyLane + Qiskit)
│   ├── blockchain/
│   │   └── provenance.py        ← On-chain audit, IPFS pinning, NFT badge, ZK proofs
│   ├── agents/
│   │   └── guardrails.py        ← CATERYAGuardrail + EthicsSwarm
│   ├── api/
│   │   └── app.py               ← FastAPI + GraphQL server
│   ├── plugins/                 ← Extensible metric plugin registry
│   └── utils/
│       ├── compliance.py        ← EU AI Act, NIST, ISO 42001, ID AI Ethics, OECD
│       └── telemetry.py         ← OpenTelemetry tracing, Prometheus metrics, drift
├── tests/
│   └── test_caterya.py          ← Full pytest suite (80+ test cases)
├── examples/
│   └── full_evaluation.py       ← End-to-end demo script
├── contracts/                   ← Solidity smart contracts
├── quantum_circuits/            ← VQC circuit definitions
├── locales/id/LC_MESSAGES/      ← Bahasa Indonesia translations
├── .github/workflows/ci.yml     ← CI/CD (lint, test, Docker, PyPI)
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── VISION.md
├── CHANGELOG.md
├── CONTRIBUTING.md
└── GOVERNANCE.md
```

---

## 🛠️ Installation Extras

```bash
pip install "caterya[api]"        # FastAPI + uvicorn + strawberry-graphql
pip install "caterya[quantum]"    # PennyLane + Qiskit
pip install "caterya[blockchain]" # web3.py + IPFS
pip install "caterya[viz]"        # Plotly + kaleido
pip install "caterya[telemetry]"  # OpenTelemetry + Prometheus
pip install "caterya[dev]"        # pytest + ruff + mypy + coverage
pip install "caterya[all]"        # Everything
```

---

## 🧪 Running Tests

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run full test suite
pytest tests/ -v

# With coverage report
pytest tests/ -v --cov=src/caterya --cov-report=term-missing

# Run specific test class
pytest tests/test_caterya.py::TestBiasFairnessPillar -v
```

---

## 🗺️ Roadmap

See [VISION.md](VISION.md) for the full 2025–2028 roadmap. Key upcoming milestones:

| Version | Target | Features |
|---|---|---|
| **v3.1** | Q3 2025 | Streamlit dashboard, Gradio demo, Jupyter widget |
| **v3.2** | Q4 2025 | DAO-based governance, on-chain voting for COS weights |
| **v4.0** | Q2 2026 | Web4 full-node decentralised evaluation, 100+ language support |
| **v4.1** | Q4 2026 | Quantum supremacy fairness metrics, real-time streaming evaluation |
| **v5.0** | 2028 | Federated evaluation network, autonomous ethics swarms |

---

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). We especially welcome:

- Physics-inspired metric proposals
- Quantum circuit contributions (new VQC ansätze)
- Translations (Bahasa Indonesia, Javanese, Sundanese, and other languages)
- Regulatory framework additions (ASEAN AI Governance, etc.)

---

## 📜 Citation

```bibtex
@software{caterya2025,
  author  = {{Ary HH (Caterya Tech)}},
  title   = {CATERYA Framework v3.0: Physics-Inspired Ethical AI Evaluation},
  year    = {2025},
  url     = {https://github.com/CateryaTech/CATERYA-Framework-v3.0},
  version = {3.0.0},
  license = {Apache-2.0}
}
```

---

## 📄 License

Apache 2.0 + Patent Grant. See [LICENSE](LICENSE).

---

<div align="center">

*Built with ❤️ in Indonesia 🇮🇩*

**Open Science · Anti-Black-Box · Pro-Humanity**

[GitHub](https://github.com/CateryaTech) · [PyPI](https://pypi.org/project/caterya/) · [Docker Hub](https://hub.docker.com/r/cateryatech/caterya) · [Docs](https://cateryatech.github.io/CATERYA-Framework-v3.0)

</div>
