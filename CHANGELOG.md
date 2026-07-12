# CHANGELOG — CATERYA Framework

All notable changes are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versioning: [SemVer](https://semver.org/).

---

## [3.0.0] — 2026-Q2 (Decentralization Phase)

### Added — Decentralized Evaluation Nodes
- `src/caterya/decentralized/` — New module: NodeRunner, P2PNetwork, BFTConsensus, NodeRegistry, DecentralizedEvaluator
- `NodeRunner` supports LOCAL / PYODIDE / WASM backends with auto-fallback
- BFT consensus (3/5 quorum) using Tukey IQR + tolerance-band clustering
- IPFS/Fleek zero-infra node registry
- Full backward compatibility with v2.0 `CATERYAEvaluator` API
- Physics analog: Distributed resonance / coupled oscillators

### Added — CATERYA DAO Governance
- `contracts/dao/CATERYAGovernor.sol` — OpenZeppelin Governor + TimelockController
- `contracts/dao/CATERYAToken.sol` — ERC-20Votes governance token (CTYA, 100M supply)
- `contracts/dao/CATERYATreasury.sol` — Gnosis Safe compatible treasury
- On-chain voting for Golden Triangle weights (accuracy/fairness/safety)
- ENS: `evaluator.caterya.eth`
- Physics analog: Hamiltonian mechanics / conservative system

### Added — Certified Marketplace + Human Expert Network
- `contracts/marketplace/CATERYARegistry.sol` — ERC-721 certified badge with zk-SNARK verification
- 4-tier certification: Bronze ≥0.50 / Silver ≥0.70 / Gold ≥0.85 / Quantum ≥0.95
- `src/caterya/marketplace/` — Python SDK: CATERYAMarketplace, HumanValidatorSwarm
- Token-incentivised validator swarm on Polygon
- Physics analog: Spectral certification / quantum measurement

### Added — Quantum Supremacy Metrics
- `src/caterya/quantum/quantum_metrics_v3.py`:
  - `QuantumEntanglementFairnessTest` — Shadow tomography fairness (MI + quantum discord)
  - `VQE_FairnessOptimizer` — VQE-based fairness optimization (PennyLane + COBYLA fallback)
  - `QuantumSafeCrypto` — CRYSTALS-Kyber (ML-KEM) post-quantum KEM (512/768/1024)
- Physics analogs fully documented in code

### Added — Causal Ethics Engine (v4.0 prep)
- `src/caterya/causal/` — CausalEthicsEngine, CausalGraph, CausalFairnessResult
- DoWhy integration for SCM-based counterfactual fairness
- COS multiplier: `adjusted_cos = cos × counterfactual_fairness_score`
- Physics analog: Path-integral formulation of fairness

### Added — v4.0 Foundation Stubs
- `src/caterya/neuromorphic/` — NeuromorphicEvaluator + BCIEthicsLayer stubs

### Tests
- 70+ new tests: test_decentralized.py, test_quantum_v3.py, test_causal.py, test_marketplace.py

### Changed
- `pyproject.toml` — extras: decentralized / dao / marketplace / quantum / causal / all
- All new modules: async-first, type-hinted Python 3.11+, physics analogs in docstrings
- Bahasa Indonesia localization for all new CLI strings

---

## [2.0.0] — 2025-Q4
- 4 Pillars, Golden Triangle, COS Score, Quantum mode, Blockchain provenance, Agentic guardrails, FastAPI+GraphQL, 3D viz

## [1.0.0] — 2025-Q2
- Initial release, core evaluator API
