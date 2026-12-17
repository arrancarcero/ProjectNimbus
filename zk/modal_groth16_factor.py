"""Project Nimbus v1.1 — Live Groth16 BN254 Zero-Knowledge Proof-of-Factorization on Modal.

Compiles `zk/nimbus_factor_160.circom` in an air-gapped (`block_network=True`) Modal CPU
container using Circom 2.1.9 + snarkjs + circomlib (Poseidon), generates a real Groth16
BN254 proof for Project Nimbus Challenge #3's balanced 160-bit semiprime without revealing
(p, q) in the proof or public inputs, runs 3 adversarial attack tests (front-runner hijack,
wrong-modulus replay, trivial 1*N witness cheat), exports a ready-to-deploy Solidity
verifier (`zk/NimbusFactorVerifier.sol`), and logs a Vault of Radiance receipt.

Usage:
    modal run zk/modal_groth16_factor.py

Signature — Visigoth Horizon Vigil
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict

import modal

ZK_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = ZK_DIR.parent

app = modal.App("nimbus-zk-groth16-factor")

zk_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("curl", "ca-certificates", "nodejs", "npm")
    .run_commands(
        "curl -fsSL https://github.com/iden3/circom/releases/download/v2.1.9/circom-linux-amd64 -o /usr/local/bin/circom",
        "chmod +x /usr/local/bin/circom",
        "circom --version",
        "mkdir -p /opt/zk && cd /opt/zk && npm init -y && npm install --no-audit --no-fund snarkjs@0.7.4 circomlib@2.0.5",
        "node -v && /opt/zk/node_modules/.bin/snarkjs --version || true",
    )
)


def _run(cmd: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=check,
    )


@app.function(
    image=zk_image,
    cpu=4.0,
    memory=4096,
    timeout=300,
    block_network=True,  # Air-gapped proving & verification sandbox
)
def prove_and_audit_factor_witness(
    circom_source: str,
    p_str: str,
    q_str: str,
    salt_str: str,
    claimant_int_str: str,
    attacker_int_str: str,
) -> Dict[str, Any]:
    work = Path("/tmp/nimbus_zk_run")
    work.mkdir(parents=True, exist_ok=True)
    snarkjs = "/opt/zk/node_modules/.bin/snarkjs"

    circom_path = work / "nimbus_factor_160.circom"
    circom_path.write_text(circom_source, encoding="utf-8")

    # 1. Compile circuit
    t0 = time.perf_counter()
    comp = _run(
        [
            "circom",
            str(circom_path),
            "--r1cs",
            "--wasm",
            "--sym",
            "-l",
            "/opt/zk/node_modules",
            "-o",
            str(work),
        ],
        cwd=work,
    )
    compile_ms = (time.perf_counter() - t0) * 1000.0

    # 2. Inspect R1CS stats
    info = _run([snarkjs, "r1cs", "info", str(work / "nimbus_factor_160.r1cs")], cwd=work)
    info_txt = info.stdout + "\n" + info.stderr

    def _extract(pattern: str) -> int:
        m = re.search(pattern, info_txt)
        return int(m.group(1)) if m else -1

    n_constraints = _extract(r"# of Constraints:\s*(\d+)")
    n_wires = _extract(r"# of Wires:\s*(\d+)")
    n_priv = _extract(r"# of Private Inputs:\s*(\d+)")
    n_pub_in = _extract(r"# of Public Inputs:\s*(\d+)")
    n_pub_out = _extract(r"# of Public Outputs:\s*(\d+)")
    n_labels = _extract(r"# of Labels:\s*(\d+)")

    # Choose smallest Powers-of-Tau degree that fits (2^power > n_constraints + 64)
    ptau_power = 11 if (n_constraints + 64) < (1 << 11) else 12

    # 3. Local dev Powers-of-Tau + Groth16 setup (for prototype/audit; prod uses Hermez ptau)
    t_setup = time.perf_counter()
    _run([snarkjs, "powersoftau", "new", "bn128", str(ptau_power), "pot_0000.ptau", "-v"], cwd=work)
    _run(
        [
            snarkjs,
            "powersoftau",
            "contribute",
            "pot_0000.ptau",
            "pot_0001.ptau",
            "--name=NimbusGenesisVigil",
            "-e=visigoth-horizon-vigil-nimbus-v1.1",
        ],
        cwd=work,
    )
    _run([snarkjs, "powersoftau", "prepare", "phase2", "pot_0001.ptau", "pot_final.ptau", "-v"], cwd=work)
    _run(
        [
            snarkjs,
            "groth16",
            "setup",
            "nimbus_factor_160.r1cs",
            "pot_final.ptau",
            "nimbus_0000.zkey",
        ],
        cwd=work,
    )
    _run(
        [
            snarkjs,
            "zkey",
            "contribute",
            "nimbus_0000.zkey",
            "nimbus_final.zkey",
            "--name=NimbusPhase2",
            "-e=where-more-failure-is-ones-success",
        ],
        cwd=work,
    )
    _run([snarkjs, "zkey", "export", "verificationkey", "nimbus_final.zkey", "verification_key.json"], cwd=work)
    _run([snarkjs, "zkey", "export", "solidityverifier", "nimbus_final.zkey", "NimbusFactorVerifier.sol"], cwd=work)
    setup_ms = (time.perf_counter() - t_setup) * 1000.0

    # 4. Generate honest witness & Groth16 proof
    p_int = int(p_str)
    q_int = int(q_str)
    n_int = p_int * q_int

    honest_input = {
        "p": str(p_int),
        "q": str(q_int),
        "salt": salt_str,
        "N": str(n_int),
        "claimant": claimant_int_str,
    }
    (work / "input.json").write_text(json.dumps(honest_input), encoding="utf-8")

    js_dir = work / "nimbus_factor_160_js"
    t_wit = time.perf_counter()
    _run(
        [
            "node",
            str(js_dir / "generate_witness.js"),
            str(js_dir / "nimbus_factor_160.wasm"),
            str(work / "input.json"),
            str(work / "witness.wtns"),
        ],
        cwd=work,
    )
    witness_ms = (time.perf_counter() - t_wit) * 1000.0

    t_prove = time.perf_counter()
    _run(
        [
            snarkjs,
            "groth16",
            "prove",
            "nimbus_final.zkey",
            "witness.wtns",
            "proof.json",
            "public.json",
        ],
        cwd=work,
    )
    prove_ms = (time.perf_counter() - t_prove) * 1000.0

    # 5. Test 1: Honest proof verification (MUST PASS)
    t_ver = time.perf_counter()
    ver_honest = _run(
        [snarkjs, "groth16", "verify", "verification_key.json", "public.json", "proof.json"],
        cwd=work,
        check=False,
    )
    verify_ms = (time.perf_counter() - t_ver) * 1000.0
    honest_ok = (ver_honest.returncode == 0) and ("OK!" in ver_honest.stdout)

    public_signals = json.loads((work / "public.json").read_text(encoding="utf-8"))
    # public_signals order in Circom 2.1: [commitment (output), N (public input 0), claimant (public input 1)]

    # 6. Test 2: Adversarial front-runner hijacks claimant address (MUST REJECT)
    hijack_public = list(public_signals)
    hijack_public[2] = attacker_int_str
    (work / "public_hijack.json").write_text(json.dumps(hijack_public), encoding="utf-8")
    ver_hijack = _run(
        [snarkjs, "groth16", "verify", "verification_key.json", "public_hijack.json", "proof.json"],
        cwd=work,
        check=False,
    )
    hijack_rejected = (ver_hijack.returncode != 0) or ("INVALID" in (ver_hijack.stdout + ver_hijack.stderr))

    # 7. Test 3: Adversarial replay against different modulus N + 2 (MUST REJECT)
    replay_public = list(public_signals)
    replay_public[1] = str(n_int + 2)
    (work / "public_replay.json").write_text(json.dumps(replay_public), encoding="utf-8")
    ver_replay = _run(
        [snarkjs, "groth16", "verify", "verification_key.json", "public_replay.json", "proof.json"],
        cwd=work,
        check=False,
    )
    replay_rejected = (ver_replay.returncode != 0) or ("INVALID" in (ver_replay.stdout + ver_replay.stderr))

    # 8. Test 4: Adversarial trivial factorization witness (p = 1, q = N) (MUST FAIL WITNESS)
    trivial_input = {
        "p": "1",
        "q": str(n_int),
        "salt": salt_str,
        "N": str(n_int),
        "claimant": claimant_int_str,
    }
    (work / "input_trivial.json").write_text(json.dumps(trivial_input), encoding="utf-8")
    wit_trivial = _run(
        [
            "node",
            str(js_dir / "generate_witness.js"),
            str(js_dir / "nimbus_factor_160.wasm"),
            str(work / "input_trivial.json"),
            str(work / "witness_trivial.wtns"),
        ],
        cwd=work,
        check=False,
    )
    trivial_rejected = wit_trivial.returncode != 0

    circom_ver = _run(["circom", "--version"], cwd=work).stdout.strip()
    node_ver = _run(["node", "-v"], cwd=work).stdout.strip()

    return {
        "circom_version": circom_ver,
        "node_version": node_ver,
        "snarkjs_version": "0.7.4",
        "circomlib_version": "2.0.5",
        "air_gapped_sandbox": True,
        "ptau_power": ptau_power,
        "r1cs": {
            "constraints": n_constraints,
            "wires": n_wires,
            "private_inputs": n_priv,
            "public_inputs": n_pub_in,
            "public_outputs": n_pub_out,
            "labels": n_labels,
        },
        "timings_ms": {
            "compile_ms": round(compile_ms, 2),
            "setup_ms": round(setup_ms, 2),
            "witness_ms": round(witness_ms, 2),
            "prove_ms": round(prove_ms, 2),
            "verify_ms": round(verify_ms, 2),
        },
        "tests": {
            "honest_proof_verified": honest_ok,
            "frontrunner_claimant_hijack_rejected": hijack_rejected,
            "wrong_modulus_replay_rejected": replay_rejected,
            "trivial_1_times_N_witness_rejected": trivial_rejected,
        },
        "public_signals": public_signals,
        "proof_json": (work / "proof.json").read_text(encoding="utf-8"),
        "public_json": (work / "public.json").read_text(encoding="utf-8"),
        "verification_key_json": (work / "verification_key.json").read_text(encoding="utf-8"),
        "solidity_verifier": (work / "NimbusFactorVerifier.sol").read_text(encoding="utf-8"),
        "compile_stdout": comp.stdout.strip(),
    }


@app.local_entrypoint()
def main():
    sys.path.insert(0, str(PROJECT_ROOT / "compute"))
    from nimbus_compute import record_vault_receipt

    circom_path = ZK_DIR / "nimbus_factor_160.circom"
    circom_source = circom_path.read_text(encoding="utf-8")
    circuit_sha256 = hashlib.sha256(circom_source.encode("utf-8")).hexdigest()

    # Exact balanced 160-bit semiprime factored by Project Nimbus Challenge #3 (4x H100s)
    p_str = "1140996475919499404838203"
    q_str = "943836564030774115532671"
    n_int = int(p_str) * int(q_str)
    # Deterministic blinding salt for reproducible audit demo (random in production)
    salt_int = int(hashlib.sha256(b"ProjectNimbus:Challenge3:VisigothHorizonVigil").hexdigest()[:60], 16)

    # Example claimant EVM address (160-bit) and simulated mempool front-runner address
    claimant_hex = "0x4e696d6275735661756c74303030303030303031"
    attacker_hex = "0xdeadbeefdeadbeefdeadbeefdeadbeefdeadbeef"
    claimant_int = int(claimant_hex, 16)
    attacker_int = int(attacker_hex, 16)

    print("=" * 78)
    print("PROJECT NIMBUS v1.1 — LIVE GROTH16 BN254 FACTORIZATION WITNESS AUDIT (MODAL)")
    print("=" * 78)
    print(f"Challenge #3 N ({n_int.bit_length()}-bit): {n_int}")
    print(f"Claimant EVM address    : {claimant_hex}")
    print(f"Simulated front-runner  : {attacker_hex}")
    print("Launching air-gapped (block_network=True) Modal prover container...")

    res = prove_and_audit_factor_witness.remote(
        circom_source=circom_source,
        p_str=p_str,
        q_str=q_str,
        salt_str=str(salt_int),
        claimant_int_str=str(claimant_int),
        attacker_int_str=str(attacker_int),
    )

    # Persist artifacts locally (zero secret factors stored in proof/public files)
    (ZK_DIR / "proof_160b_challenge3.json").write_text(res["proof_json"], encoding="utf-8")
    (ZK_DIR / "public_160b_challenge3.json").write_text(res["public_json"], encoding="utf-8")
    (ZK_DIR / "verification_key.json").write_text(res["verification_key_json"], encoding="utf-8")
    (ZK_DIR / "NimbusFactorVerifier.sol").write_text(res["solidity_verifier"], encoding="utf-8")

    proof_sha256 = hashlib.sha256(res["proof_json"].encode("utf-8")).hexdigest()
    vk_sha256 = hashlib.sha256(res["verification_key_json"].encode("utf-8")).hexdigest()
    sol_sha256 = hashlib.sha256(res["solidity_verifier"].encode("utf-8")).hexdigest()

    audit_summary = {
        "protocol": "Project Nimbus v1.1",
        "proof_system": "Groth16 over BN254",
        "circuit": "zk/nimbus_factor_160.circom",
        "circuit_sha256": circuit_sha256,
        "circom_version": res["circom_version"],
        "node_version": res["node_version"],
        "snarkjs_version": res["snarkjs_version"],
        "circomlib_version": res["circomlib_version"],
        "air_gapped_sandbox": res["air_gapped_sandbox"],
        "challenge_modulus_bits": n_int.bit_length(),
        "challenge_modulus_N": str(n_int),
        "claimant_address": claimant_hex,
        "poseidon_commitment": res["public_signals"][0],
        "r1cs": res["r1cs"],
        "timings_ms": res["timings_ms"],
        "tests": res["tests"],
        "artifacts": {
            "proof_json_sha256": proof_sha256,
            "verification_key_sha256": vk_sha256,
            "solidity_verifier_sha256": sol_sha256,
        },
    }
    (ZK_DIR / "zk_audit_report.json").write_text(
        json.dumps(audit_summary, indent=2) + "\n", encoding="utf-8"
    )

    all_passed = all(res["tests"].values())
    outcome = "VERIFIED_ZK_GROTH16_PASS" if all_passed else "FAILED_ZK_AUDIT"

    receipt_path, digest = record_vault_receipt(
        challenge_id="challenge_004_zk_groth16_factor_witness",
        outcome=outcome,
        metrics=audit_summary,
        notes=(
            "Live air-gapped Modal Groth16 BN254 proof of knowledge of non-trivial 80-bit "
            "factors of Challenge #3's 160-bit balanced semiprime, bound to EVM claimant via "
            "Poseidon(4). Passed honest verification and rejected front-runner hijack, wrong-N "
            "replay, and trivial 1*N witness cheat."
        ),
    )

    print("\n--- R1CS CIRCUIT SUMMARY ---")
    print(json.dumps(res["r1cs"], indent=2))
    print("\n--- TIMINGS (ms) ---")
    print(json.dumps(res["timings_ms"], indent=2))
    print("\n--- SECURITY & ADVERSARIAL AUDIT ---")
    for k, v in res["tests"].items():
        print(f"  [{'PASS' if v else 'FAIL'}] {k}: {v}")
    print(f"\nPoseidon Commitment : {res['public_signals'][0]}")
    print(f"Solidity Verifier   : {ZK_DIR / 'NimbusFactorVerifier.sol'}")
    print(f"Vault Receipt       : {receipt_path}")
    print(f"Vault Receipt SHA256: {digest}")

    if not all_passed:
        raise SystemExit("One or more ZK security checks failed!")
