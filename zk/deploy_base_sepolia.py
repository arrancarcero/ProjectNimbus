"""Project Nimbus v1.1 — One-Command Base Sepolia Testnet Deployer.

Deploys the pre-audited `Groth16Verifier` (`zk/NimbusFactorVerifier.sol`) and
`NimbusBountyVault` (`zk/NimbusBountyVault.sol`) bytecode from `zk/compiled_artifacts.json`
directly to Base Sepolia Testnet (Chain ID 84532), then runs a live on-chain `eth_call`
against `verifyProof(...)` using Challenge #3's real Groth16 BN254 proof.

Requirements (local):
    pip install web3
    $env:BASE_SEPOLIA_PRIVATE_KEY = "0x..."   # Testnet wallet with small Base Sepolia ETH
    python zk/deploy_base_sepolia.py

Never commit private keys or `.env` files.

Signature — Visigoth Horizon Vigil
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ZK_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = ZK_DIR.parent

BASE_SEPOLIA_RPC = os.environ.get("BASE_SEPOLIA_RPC", "https://sepolia.base.org")
BASE_SEPOLIA_CHAIN_ID = 84532
BASESCAN_BASE = "https://sepolia.basescan.org"


def main() -> int:
    try:
        from web3 import Web3
    except ImportError:
        print("Missing dependency: install with `pip install web3`", file=sys.stderr)
        return 1

    pk = os.environ.get("BASE_SEPOLIA_PRIVATE_KEY", "").strip()
    if not pk:
        print(
            "Set your Base Sepolia testnet private key first:\n"
            '  $env:BASE_SEPOLIA_PRIVATE_KEY = "0x<your-testnet-key>"\n'
            "  python zk/deploy_base_sepolia.py\n\n"
            "Get free Base Sepolia ETH from Coinbase / Alchemy Base Sepolia faucet.",
            file=sys.stderr,
        )
        return 1

    artifacts_path = ZK_DIR / "compiled_artifacts.json"
    calldata_path = ZK_DIR / "challenge3_solidity_calldata.json"
    if not artifacts_path.exists():
        print(f"Missing {artifacts_path}; run `modal run zk/modal_evm_verify.py` first.", file=sys.stderr)
        return 1

    artifacts = json.loads(artifacts_path.read_text(encoding="utf-8"))
    calldata = json.loads(calldata_path.read_text(encoding="utf-8"))

    w3 = Web3(Web3.HTTPProvider(BASE_SEPOLIA_RPC))
    if not w3.is_connected():
        raise RuntimeError(f"Could not connect to Base Sepolia RPC: {BASE_SEPOLIA_RPC}")

    chain_id = w3.eth.chain_id
    if chain_id != BASE_SEPOLIA_CHAIN_ID:
        raise RuntimeError(f"Expected Base Sepolia chain_id {BASE_SEPOLIA_CHAIN_ID}, got {chain_id}")

    acct = w3.eth.account.from_key(pk)
    bal_eth = w3.from_wei(w3.eth.get_balance(acct.address), "ether")
    print("=" * 76)
    print("PROJECT NIMBUS v1.1 — BASE SEPOLIA TESTNET DEPLOYMENT")
    print("=" * 76)
    print(f"RPC      : {BASE_SEPOLIA_RPC} (chain_id={chain_id})")
    print(f"Deployer : {acct.address} (balance={bal_eth:.6f} ETH)")
    if bal_eth < 0.0005:
        raise RuntimeError("Insufficient Base Sepolia ETH (< 0.0005 ETH); fund wallet from faucet first.")

    def _deploy(name: str, ctor_args: tuple = ()):
        art = artifacts[name]
        contract = w3.eth.contract(abi=art["abi"], bytecode=art["bytecode"])
        nonce = w3.eth.get_transaction_count(acct.address)
        gas_price = w3.eth.gas_price
        tx_builder = contract.constructor(*ctor_args)
        est_gas = tx_builder.estimate_gas({"from": acct.address})
        tx = tx_builder.build_transaction(
            {
                "from": acct.address,
                "nonce": nonce,
                "chainId": chain_id,
                "gas": int(est_gas * 1.2),
                "maxFeePerGas": int(gas_price * 2),
                "maxPriorityFeePerGas": w3.to_wei(0.01, "gwei"),
            }
        )
        signed = acct.sign_transaction(tx)
        raw = getattr(signed, "raw_transaction", None) or signed.rawTransaction
        tx_hash = w3.eth.send_raw_transaction(raw)
        print(f"[DEPLOY] {name} tx: {tx_hash.hex()} ...")
        rc = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=180)
        if rc.status != 1:
            raise RuntimeError(f"{name} deployment reverted!")
        print(f"         Address : {rc.contractAddress} (gas={rc.gasUsed})")
        print(f"         Explorer: {BASESCAN_BASE}/address/{rc.contractAddress}")
        return rc.contractAddress, w3.eth.contract(address=rc.contractAddress, abi=art["abi"]), tx_hash.hex()

    verifier_addr, verifier_c, v_tx = _deploy("Groth16Verifier")
    vault_addr, vault_c, b_tx = _deploy("NimbusBountyVault", (verifier_addr,))

    # Live on-chain verification check against Base Sepolia BN254 ecPairing precompile
    pA = [int(x) for x in calldata["pA"]]
    pB = [[int(x) for x in row] for row in calldata["pB"]]
    pC = [int(x) for x in calldata["pC"]]
    pub = [int(x) for x in calldata["pubSignals"]]

    ok_live = verifier_c.functions.verifyProof(pA, pB, pC, pub).call()
    print(f"\n[LIVE ON-CHAIN CHECK] Base Sepolia verifyProof(Challenge #3) => {ok_live}")

    out = {
        "network": "base-sepolia",
        "chain_id": chain_id,
        "deployer": acct.address,
        "Groth16Verifier": {
            "address": verifier_addr,
            "tx_hash": v_tx,
            "explorer": f"{BASESCAN_BASE}/address/{verifier_addr}",
        },
        "NimbusBountyVault": {
            "address": vault_addr,
            "tx_hash": b_tx,
            "explorer": f"{BASESCAN_BASE}/address/{vault_addr}",
        },
        "live_challenge3_verifyProof": bool(ok_live),
    }
    deploy_file = ZK_DIR / "base_sepolia_deployment.json"
    deploy_file.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"[SAVED] {deploy_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
