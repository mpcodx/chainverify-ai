"""Web3.py EVM client, ABI loader, transaction builder, and signer abstraction."""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from eth_account import Account
from eth_hash.auto import keccak
from web3 import Web3
from web3.exceptions import TransactionNotFound, Web3Exception

from app.core.config import get_settings
from app.core.exceptions import ServiceUnavailableError

logger = logging.getLogger(__name__)

ABI_FILE = Path(__file__).resolve().parent / "abi" / "DocumentRegistry.json"


def load_document_registry_abi() -> list[dict[str, Any]]:
    if ABI_FILE.exists():
        data = json.loads(ABI_FILE.read_text(encoding="utf-8"))
        return data["abi"]
    raise FileNotFoundError(f"DocumentRegistry ABI not found at {ABI_FILE}")


@dataclass(frozen=True)
class OnChainVerificationResult:
    valid: bool
    exists: bool
    revoked: bool
    issuer: str
    issued_at: int
    revoked_at: int
    issuer_currently_authorized: bool
    current_block: int


@dataclass(frozen=True)
class BroadcastResult:
    tx_hash: str
    from_address: str
    to_address: str
    nonce: int


class BlockchainClient:
    """Real EVM Web3.py client with chain-ID check, gas estimation, and pluggable signer."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._w3: Web3 | None = None
        self._contract = None

    def _get_web3(self) -> Web3:
        if not self.settings.blockchain_enabled:
            raise ServiceUnavailableError("Blockchain integration is disabled in configuration")
        if self._w3 is None:
            self._w3 = Web3(
                Web3.HTTPProvider(self.settings.blockchain_rpc_url, request_kwargs={"timeout": 15})
            )
        if not self._w3.is_connected():
            raise ServiceUnavailableError("Unable to connect to EVM RPC node")
        actual_chain_id = self._w3.eth.chain_id
        if actual_chain_id != self.settings.blockchain_chain_id:
            raise ServiceUnavailableError(
                f"Chain ID mismatch: expected {self.settings.blockchain_chain_id}, got {actual_chain_id}"
            )
        return self._w3

    def _get_contract(self):
        w3 = self._get_web3()
        addr = self.settings.document_registry_address
        if not addr or addr == "0x0000000000000000000000000000000000000000":
            raise ServiceUnavailableError("DOCUMENT_REGISTRY_ADDRESS is not configured")
        checksum_addr = Web3.to_checksum_address(addr)
        abi = load_document_registry_abi()
        return w3.eth.contract(address=checksum_addr, abi=abi)

    def _get_signer_address_and_sign(self, tx_params: dict[str, Any]) -> tuple[str, bytes]:
        w3 = self._get_web3()
        if self.settings.signer_strategy == "kms":
            raise ServiceUnavailableError(
                "AWS KMS Ethereum EIP-1559 DER signature integration requires AWS_KMS_KEY_ID configuration"
            )
        private_key = self.settings.blockchain_signer_private_key
        if not private_key:
            raise ServiceUnavailableError(
                "BLOCKCHAIN_SIGNER_PRIVATE_KEY is not configured for local_key signing"
            )
        acct = Account.from_key(private_key)
        tx_params["from"] = acct.address
        tx_params["nonce"] = w3.eth.get_transaction_count(acct.address, "pending")
        tx_params["chainId"] = self.settings.blockchain_chain_id
        signed = acct.sign_transaction(tx_params)
        return acct.address, signed.raw_transaction

    def get_status(self) -> dict[str, Any]:
        if not self.settings.blockchain_enabled:
            return {
                "enabled": False,
                "connected": False,
                "network_name": self.settings.blockchain_network_name,
                "expected_chain_id": self.settings.blockchain_chain_id,
                "actual_chain_id": None,
                "block_number": None,
                "contract_address": self.settings.document_registry_address,
            }
        try:
            w3 = Web3(
                Web3.HTTPProvider(self.settings.blockchain_rpc_url, request_kwargs={"timeout": 5})
            )
            connected = w3.is_connected()
            chain_id = w3.eth.chain_id if connected else None
            block_num = w3.eth.block_number if connected else None
            return {
                "enabled": True,
                "connected": connected,
                "network_name": self.settings.blockchain_network_name,
                "expected_chain_id": self.settings.blockchain_chain_id,
                "actual_chain_id": chain_id,
                "network_matches": chain_id == self.settings.blockchain_chain_id,
                "block_number": block_num,
                "contract_address": self.settings.document_registry_address,
            }
        except Exception as exc:
            return {
                "enabled": True,
                "connected": False,
                "network_name": self.settings.blockchain_network_name,
                "expected_chain_id": self.settings.blockchain_chain_id,
                "error": str(exc),
                "contract_address": self.settings.document_registry_address,
            }

    def _build_and_send(self, fn_call) -> BroadcastResult:
        w3 = self._get_web3()
        private_key = self.settings.blockchain_signer_private_key
        if self.settings.signer_strategy == "local_key" and not private_key:
            raise ServiceUnavailableError("Blockchain signer private key is not configured")
        sender = Account.from_key(private_key).address if private_key else ""
        base_fee = w3.eth.gas_price
        tx_params: dict[str, Any] = {
            "from": sender,
            "gasPrice": int(base_fee * self.settings.gas_price_multiplier),
        }
        estimated_gas = fn_call.estimate_gas({"from": sender})
        tx_params["gas"] = int(estimated_gas * 1.2)
        built = fn_call.build_transaction(tx_params)
        from_addr, raw_tx = self._get_signer_address_and_sign(built)
        tx_hash = w3.eth.send_raw_transaction(raw_tx)
        return BroadcastResult(
            tx_hash=tx_hash.hex() if not tx_hash.hex().startswith("0x") else tx_hash.hex(),
            from_address=from_addr,
            to_address=built["to"],
            nonce=int(built["nonce"]),
        )

    def authorize_issuer(self, issuer_address: str, org_id: str) -> BroadcastResult:
        contract = self._get_contract()
        org_hash = keccak(org_id.encode("utf-8"))
        fn = contract.functions.authorizeIssuer(Web3.to_checksum_address(issuer_address), org_hash)
        return self._build_and_send(fn)

    def revoke_issuer(self, issuer_address: str) -> BroadcastResult:
        contract = self._get_contract()
        fn = contract.functions.revokeIssuer(Web3.to_checksum_address(issuer_address))
        return self._build_and_send(fn)

    def register_document(self, document_key_hex: str, commitment_hex: str) -> BroadcastResult:
        contract = self._get_contract()
        doc_key = bytes.fromhex(document_key_hex.removeprefix("0x"))
        commitment = bytes.fromhex(commitment_hex.removeprefix("0x"))
        fn = contract.functions.registerDocument(doc_key, commitment)
        return self._build_and_send(fn)

    def revoke_document(self, document_key_hex: str, reason_hash_hex: str) -> BroadcastResult:
        contract = self._get_contract()
        doc_key = bytes.fromhex(document_key_hex.removeprefix("0x"))
        reason_hash = bytes.fromhex(reason_hash_hex.removeprefix("0x"))
        fn = contract.functions.revokeDocument(doc_key, reason_hash)
        return self._build_and_send(fn)

    def check_receipt(self, tx_hash: str) -> dict[str, Any] | None:
        w3 = self._get_web3()
        try:
            receipt = w3.eth.get_transaction_receipt(tx_hash)
        except TransactionNotFound:
            return None
        current_block = w3.eth.block_number
        confirmations = max(0, current_block - int(receipt["blockNumber"]) + 1)
        return {
            "status": int(receipt["status"]),
            "block_number": int(receipt["blockNumber"]),
            "gas_used": int(receipt["gasUsed"]),
            "confirmations": confirmations,
        }

    def verify_document_on_chain(
        self, document_key_hex: str, commitment_hex: str
    ) -> OnChainVerificationResult:
        try:
            w3 = self._get_web3()
            contract = self._get_contract()
            doc_key = bytes.fromhex(document_key_hex.removeprefix("0x"))
            commitment = bytes.fromhex(commitment_hex.removeprefix("0x"))
            valid, exists, revoked, issuer, issued_at, revoked_at = (
                contract.functions.verifyDocument(doc_key, commitment).call()
            )
            issuer_auth = False
            if issuer and issuer != "0x0000000000000000000000000000000000000000":
                issuer_auth = bool(contract.functions.isAuthorizedIssuer(issuer).call())
            return OnChainVerificationResult(
                valid=bool(valid),
                exists=bool(exists),
                revoked=bool(revoked),
                issuer=str(issuer),
                issued_at=int(issued_at),
                revoked_at=int(revoked_at),
                issuer_currently_authorized=issuer_auth,
                current_block=int(w3.eth.block_number),
            )
        except ServiceUnavailableError:
            raise
        except (Web3Exception, Exception) as exc:
            raise ServiceUnavailableError(f"Blockchain read failed: {exc}") from exc

    def fetch_contract_events(self, from_block: int, to_block: int | str = "latest") -> list[dict[str, Any]]:
        contract = self._get_contract()
        events_out: list[dict[str, Any]] = []
        for event_name in (
            "IssuerAuthorized",
            "IssuerRevoked",
            "DocumentRegistered",
            "DocumentRevoked",
        ):
            event_cls = getattr(contract.events, event_name)
            logs = event_cls.get_logs(from_block=from_block, to_block=to_block)
            for log in logs:
                args = {
                    k: (v.hex() if isinstance(v, bytes) else v)
                    for k, v in dict(log["args"]).items()
                }
                events_out.append(
                    {
                        "event_name": event_name,
                        "tx_hash": log["transactionHash"].hex(),
                        "log_index": int(log["logIndex"]),
                        "block_number": int(log["blockNumber"]),
                        "contract_address": log["address"],
                        "args": args,
                    }
                )
        return events_out
