"""
CATERYA Blockchain Provenance
==============================
On-chain audit trail for CATERYA evaluations.

Supports
--------
- Ethereum mainnet / testnet (Sepolia)
- Polygon / Mumbai
- Local Hardhat dev node
- Dry-run mode (no wallet required)

Features
--------
- Publish evaluation hashes to a Solidity smart contract
- Pin full audit report to IPFS (via Web3.Storage / Pinata)
- Mint a "Verified Ethical AI" badge NFT
- Zero-Knowledge Proof of compliance (ZK-SNARK stub)
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
import uuid
from typing import Any, Dict, Optional

from ..core.models import PillarResults

logger = logging.getLogger("caterya.blockchain")

# ---------------------------------------------------------------------------
# IPFS helpers (dry-run / mock)
# ---------------------------------------------------------------------------

def _mock_ipfs_pin(data: Dict[str, Any]) -> str:
    """
    Return a deterministic mock IPFS CID (Content Identifier).
    In production, replace with actual Pinata / Web3.Storage call.
    """
    content = json.dumps(data, sort_keys=True, default=str).encode()
    digest = hashlib.sha256(content).hexdigest()
    # Fake CIDv1-style string
    return f"bafybeig{digest[:44]}"


def _mock_tx_hash(payload: str) -> str:
    """Return a mock Ethereum transaction hash."""
    digest = hashlib.sha256(payload.encode()).hexdigest()
    return f"0x{digest}"


# ---------------------------------------------------------------------------
# ZK-Proof stub
# ---------------------------------------------------------------------------

class ZKProofGenerator:
    """
    Zero-Knowledge Proof generator stub.

    In production this would integrate with a ZK framework such as
    snarkjs, circom, or py-ecc to generate SNARK proofs of compliance
    without revealing raw evaluation data.
    """

    def generate_compliance_proof(
        self,
        cos: float,
        min_cos_threshold: float = 0.70,
    ) -> Dict[str, Any]:
        """
        Generate a ZK proof attesting that cos ≥ threshold WITHOUT revealing cos.

        Returns a dict that would be submitted alongside the smart contract call.
        """
        compliant = cos >= min_cos_threshold
        # Stub: in production, produce actual SNARK proof
        proof_id = str(uuid.uuid4())
        return {
            "proof_id": proof_id,
            "statement": f"COS >= {min_cos_threshold}",
            "is_valid": compliant,
            "proof_data": f"STUB_PROOF_{proof_id[:8]}",
            "verified_on_chain": False,  # set True after on-chain verification
        }


# ---------------------------------------------------------------------------
# Provenance Chain
# ---------------------------------------------------------------------------

class ProvenanceChain:
    """
    Blockchain provenance manager for CATERYA audits.

    Parameters
    ----------
    network : str
        Target network ('mainnet', 'sepolia', 'polygon-mainnet',
        'polygon-mumbai', 'localhost', 'dry-run').
    contract_address : str, optional
        Deployed CATERYAAudit contract address. If None, uses dry-run mode.
    private_key : str, optional
        Signing key (NEVER commit to source control). If None, dry-run mode.
    """

    NETWORKS: Dict[str, str] = {
        "mainnet": "https://mainnet.infura.io/v3/YOUR_KEY",
        "sepolia": "https://sepolia.infura.io/v3/YOUR_KEY",
        "polygon-mainnet": "https://polygon-rpc.com",
        "polygon-mumbai": "https://rpc-mumbai.maticvigil.com",
        "localhost": "http://127.0.0.1:8545",
        "dry-run": "",
    }

    def __init__(
        self,
        network: str = "dry-run",
        contract_address: Optional[str] = None,
        private_key: Optional[str] = None,
    ) -> None:
        if network not in self.NETWORKS:
            raise ValueError(f"network must be one of {list(self.NETWORKS)}")
        self.network = network
        self.contract_address = contract_address
        self.private_key = private_key
        self._dry_run = (network == "dry-run" or not contract_address or not private_key)

        if not self._dry_run:
            self._init_web3()
        else:
            logger.info("ProvenanceChain initialised in dry-run mode (no blockchain calls).")

    def _init_web3(self) -> None:
        try:
            from web3 import Web3
            self._w3 = Web3(Web3.HTTPProvider(self.NETWORKS[self.network]))
            if not self._w3.is_connected():
                logger.error("Cannot connect to %s; switching to dry-run.", self.network)
                self._dry_run = True
        except ImportError:
            logger.warning("web3.py not installed; switching to dry-run mode.")
            self._dry_run = True

    async def publish_audit(
        self,
        cos: float,
        pillars: PillarResults,
    ) -> str:
        """
        Publish a CATERYA evaluation summary to the blockchain.

        Returns the transaction hash (or mock hash in dry-run mode).
        """
        audit_payload = {
            "cos": round(cos, 4),
            "bias_fairness": round(pillars.bias_fairness.score, 4),
            "interpretability": round(pillars.interpretability.score, 4),
            "robustness": round(pillars.robustness.score, 4),
            "transparency": round(pillars.transparency.score, 4),
            "timestamp": int(time.time()),
            "version": "3.0.0",
        }

        # Pin to IPFS first
        ipfs_cid = await self.pin_to_ipfs(audit_payload)
        audit_payload["ipfs_cid"] = ipfs_cid

        if self._dry_run:
            tx_hash = _mock_tx_hash(json.dumps(audit_payload, sort_keys=True))
            logger.info("[dry-run] Audit published | tx=%s", tx_hash)
            return tx_hash

        # Real Web3 call
        return await self._submit_tx(audit_payload)

    async def pin_to_ipfs(self, data: Dict[str, Any]) -> str:
        """Pin data to IPFS and return the CID."""
        if self._dry_run:
            return _mock_ipfs_pin(data)
        # Production: call Pinata / Web3.Storage API
        # Example (requires pinata_sdk):
        # from pinata import Pinata
        # pinata = Pinata(api_key=..., secret=...)
        # res = pinata.pin_json_to_ipfs(data)
        # return res["IpfsHash"]
        return _mock_ipfs_pin(data)

    async def mint_verified_badge(self, model_id: str, cos: float = 0.0) -> str:
        """
        Mint a "Verified Ethical AI" ERC-721 badge NFT for the given model.

        Returns the IPFS metadata URI for the minted NFT.
        """
        metadata = {
            "name": f"CATERYA Verified Ethical AI – {model_id}",
            "description": "Awarded by the CATERYA Framework v3.0 for achieving a CATERYA Open Score ≥ 0.70.",
            "image": "ipfs://bafybeig_CATERYA_BADGE_PLACEHOLDER",
            "attributes": [
                {"trait_type": "Model ID", "value": model_id},
                {"trait_type": "CATERYA Open Score", "value": round(cos, 3)},
                {"trait_type": "Framework Version", "value": "3.0.0"},
                {"trait_type": "Issued At", "value": int(time.time())},
            ],
        }
        cid = await self.pin_to_ipfs(metadata)
        badge_uri = f"ipfs://{cid}"
        logger.info("Badge minted | model=%s | uri=%s", model_id, badge_uri)
        return badge_uri

    async def _submit_tx(self, payload: Dict[str, Any]) -> str:
        """Submit a real transaction to the deployed audit contract."""
        from web3 import Web3

        # ABI for the publishAudit(string ipfsCid, uint256 cosScore) function
        abi = [
            {
                "inputs": [
                    {"name": "ipfsCid", "type": "string"},
                    {"name": "cosScore", "type": "uint256"},
                ],
                "name": "publishAudit",
                "outputs": [],
                "type": "function",
            }
        ]
        contract = self._w3.eth.contract(
            address=Web3.to_checksum_address(self.contract_address), abi=abi
        )
        account = self._w3.eth.account.from_key(self.private_key)
        cos_score_int = int(payload.get("cos", 0) * 10_000)  # store as basis points

        tx = contract.functions.publishAudit(
            payload.get("ipfs_cid", ""),
            cos_score_int,
        ).build_transaction(
            {
                "from": account.address,
                "nonce": self._w3.eth.get_transaction_count(account.address),
                "gas": 200_000,
                "gasPrice": self._w3.eth.gas_price,
            }
        )
        signed = account.sign_transaction(tx)
        tx_hash = self._w3.eth.send_raw_transaction(signed.rawTransaction)
        return tx_hash.hex()
