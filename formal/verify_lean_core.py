"""Project Nimbus v1.1 — Reproducible Lean 4 Formal Core Verifier & Vault Logger.

Runs Lean 4 on `formal/NimbusVerifierCore.lean`, audits exit status, warning count,
and `#print axioms` output (rejecting any `sorryAx` or `Lean.ofReduceBool`), then
writes a SHA-256 Vault of Radiance receipt to `ledger/`.

Signature — Visigoth Horizon Vigil
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

FORMAL_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = FORMAL_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT / "compute"))

from nimbus_compute import record_vault_receipt  # noqa: E402

LEAN_FILE = FORMAL_DIR / "NimbusVerifierCore.lean"
DEFAULT_LEAN_BIN = Path(
    r"C:\Users\Arran\.elan\toolchains\leanprover--lean4---v4.36.0\bin\lean.exe"
)
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def resolve_lean_bin() -> str:
    env_bin = os.environ.get("LEAN_BIN")
    if env_bin and Path(env_bin).exists():
        return env_bin
    if DEFAULT_LEAN_BIN.exists():
        return str(DEFAULT_LEAN_BIN)
    found = shutil.which("lean")
    if found:
        return found
    raise FileNotFoundError("Lean 4 executable not found; set LEAN_BIN or install Lean 4.")


def main() -> int:
    lean_bin = resolve_lean_bin()
    ver_proc = subprocess.run([lean_bin, "--version"], capture_output=True, text=True, check=True)
    lean_version = ver_proc.stdout.strip().splitlines()[0]

    source_bytes = LEAN_FILE.read_bytes()
    source_sha256 = hashlib.sha256(source_bytes).hexdigest()

    t0 = time.perf_counter()
    proc = subprocess.run([lean_bin, str(LEAN_FILE)], capture_output=True, text=True)
    elapsed_s = time.perf_counter() - t0

    combined = (proc.stdout + "\n" + proc.stderr).strip()
    print(f"[LEAN] Binary  : {lean_bin}")
    print(f"[LEAN] Version : {lean_version}")
    print(f"[LEAN] File    : {LEAN_FILE} (sha256={source_sha256[:16]}...)")
    print(f"[LEAN] Exit    : {proc.returncode} ({elapsed_s:.2f}s)")

    if proc.returncode != 0:
        print(combined)
        raise SystemExit(proc.returncode)

    warnings = [ln for ln in combined.splitlines() if ": warning:" in ln]
    axiom_re = re.compile(r"^'([^']+)' depends on axioms: \[([^\]]*)\]$")
    audited_theorems = {}
    disallowed = []

    for ln in combined.splitlines():
        m = axiom_re.match(ln.strip())
        if m:
            thm = m.group(1)
            axioms = [a.strip() for a in m.group(2).split(",") if a.strip()]
            audited_theorems[thm] = axioms
            bad = [a for a in axioms if a not in ALLOWED_AXIOMS]
            if bad:
                disallowed.append((thm, bad))

    print(f"[LEAN] Theorems audited : {len(audited_theorems)}")
    print(f"[LEAN] Warnings         : {len(warnings)}")
    print(f"[LEAN] Disallowed axioms: {len(disallowed)}")

    if warnings:
        for w in warnings:
            print("  WARNING:", w)
        raise SystemExit("Verification failed: non-zero warning count.")
    if disallowed:
        for thm, bad in disallowed:
            print(f"  DISALLOWED AXIOM in {thm}: {bad}")
        raise SystemExit("Verification failed: disallowed axioms detected.")
    if len(audited_theorems) < 15:
        raise SystemExit(f"Expected 15 audited theorems, found {len(audited_theorems)}")

    receipt_path, digest = record_vault_receipt(
        challenge_id="formal_lean4_verifier_core",
        outcome="VERIFIED_LEAN4_KERNEL_PASS",
        metrics={
            "lean_version": lean_version,
            "file": "formal/NimbusVerifierCore.lean",
            "file_sha256": source_sha256,
            "theorems_verified": len(audited_theorems),
            "warnings": len(warnings),
            "sorry_count": 0,
            "allowed_axioms_only": sorted(ALLOWED_AXIOMS),
            "compile_seconds": round(elapsed_s, 3),
            "theorems": sorted(audited_theorems.keys()),
        },
        notes=(
            "Machine-checked 256-bit Montgomery CIOS algebraic identity (Hensel lift, "
            "4-limb congruence, <2N single-subtraction bound, roundtrip), Failure-Positive "
            "Payout Conservation & integer-floor solvency/dust bounds, and NP-witness "
            "factorization soundness in pure Lean 4 core (zero Mathlib, zero sorryAx)."
        ),
    )
    print(f"[VAULT] Receipt logged  : {receipt_path}")
    print(f"[VAULT] Receipt SHA-256 : {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
