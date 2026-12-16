"""Project Nimbus — Reusable 256-Bit Integer & 106-Bit Double-Double GPU Compute Core.

Provides a unified Python interface over `nimbus_hp_sm120.dll` (Windows RTX 5080 Blackwell)
or `libnimbus_hp.so` (Linux Modal H100 / L40S / A100), plus canonical SHA-256 Vault of
Radiance receipt logging.

Signature — Visigoth Horizon Vigil
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import math
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

COMPUTE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = COMPUTE_DIR.parent
LEDGER_DIR = PROJECT_ROOT / "ledger"

U64_MASK = (1 << 64) - 1
MAX_U255 = (1 << 255) - 1


def int_to_u256_limbs(x: int) -> Tuple[int, int, int, int]:
    if x < 0 or x >= (1 << 256):
        raise ValueError(f"Integer out of 256-bit unsigned range: bit_length={x.bit_length()}")
    return (
        x & U64_MASK,
        (x >> 64) & U64_MASK,
        (x >> 128) & U64_MASK,
        (x >> 192) & U64_MASK,
    )


def u256_limbs_to_int(limbs: Sequence[int]) -> int:
    return (
        int(limbs[0])
        | (int(limbs[1]) << 64)
        | (int(limbs[2]) << 128)
        | (int(limbs[3]) << 192)
    )


def ints_to_limb_array(values: Sequence[int]) -> np.ndarray:
    arr = np.empty((len(values), 4), dtype=np.uint64)
    for i, v in enumerate(values):
        arr[i, 0] = v & U64_MASK
        arr[i, 1] = (v >> 64) & U64_MASK
        arr[i, 2] = (v >> 128) & U64_MASK
        arr[i, 3] = (v >> 192) & U64_MASK
    return np.ascontiguousarray(arr)


def limb_array_to_ints(arr: np.ndarray) -> List[int]:
    out: List[int] = []
    for i in range(arr.shape[0]):
        out.append(
            int(arr[i, 0])
            | (int(arr[i, 1]) << 64)
            | (int(arr[i, 2]) << 128)
            | (int(arr[i, 3]) << 192)
        )
    return out


def _sieve_prime_powers(B1: int) -> np.ndarray:
    """Return all prime powers p^k <= B1 as uint64 array for ECM Stage 1."""
    if B1 < 2:
        return np.empty(0, dtype=np.uint64)
    is_p = np.ones(B1 + 1, dtype=bool)
    is_p[:2] = False
    for p in range(2, int(math.isqrt(B1)) + 1):
        if is_p[p]:
            is_p[p * p : B1 + 1 : p] = False
    primes = np.flatnonzero(is_p)
    powers: List[int] = []
    for p_np in primes:
        p = int(p_np)
        pk = p
        while pk * p <= B1:
            pk *= p
        powers.append(pk)
    return np.array(powers, dtype=np.uint64)


def _suyama_curves(N: int, num_curves: int, seed: int) -> Tuple[Optional[int], np.ndarray, np.ndarray]:
    """Generate Suyama-parameterized Montgomery curves (x0, a24) mod N.

    Returns (lucky_factor_or_None, x0_limbs, a24_limbs).
    """
    x0_list: List[int] = []
    a24_list: List[int] = []
    rng_sigma = (seed % max(7, N - 10)) + 6

    for i in range(num_curves):
        sigma = (rng_sigma + i * 2654435761) % (N - 6) + 6
        u = (sigma * sigma - 5) % N
        v = (4 * sigma) % N
        diff = (v - u) % N
        # x0 = u^3 / v^3 -> in projective we can use x0 = u^3 mod N? Better: normalize Z=1 via inv(v^3)
        # a24 = (v - u)^3 * (3*u + v) / (16 * u^3 * v) mod N
        denom = (16 * pow(u, 3, N) * v) % N
        g = math.gcd(denom, N)
        if 1 < g < N:
            return g, np.empty((0, 4), dtype=np.uint64), np.empty((0, 4), dtype=np.uint64)
        if g == N:
            continue
        inv_denom = pow(denom, -1, N)
        a24 = (pow(diff, 3, N) * ((3 * u + v) % N) * inv_denom) % N
        # Projective starting point (u^3 : v^3) -> affine x0 = u^3 * v^{-3} mod N (Z0 = 1)
        v3 = pow(v, 3, N)
        gv = math.gcd(v3, N)
        if 1 < gv < N:
            return gv, np.empty((0, 4), dtype=np.uint64), np.empty((0, 4), dtype=np.uint64)
        x0 = (pow(u, 3, N) * pow(v3, -1, N)) % N
        x0_list.append(x0)
        a24_list.append(a24)

    return None, ints_to_limb_array(x0_list), ints_to_limb_array(a24_list)


class NimbusHPCore:
    """Native CUDA 256-bit integer & 106-bit double-double compute core."""

    def __init__(self, lib_path: Optional[Path] = None) -> None:
        if lib_path is None:
            if sys.platform == "win32":
                lib_path = COMPUTE_DIR / "nimbus_hp_sm120.dll"
                # Ensure CUDA 13.2 runtime DLLs are visible on Windows
                cuda_bin = Path(r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v13.2\bin")
                if cuda_bin.is_dir() and hasattr(os, "add_dll_directory"):
                    os.add_dll_directory(str(cuda_bin))
            else:
                lib_path = COMPUTE_DIR / "libnimbus_hp.so"

        self.lib_path = Path(lib_path)
        if not self.lib_path.is_file():
            raise FileNotFoundError(
                f"Compiled Nimbus CUDA library not found at {self.lib_path}. "
                f"Run build_sm120.cmd (Windows) or nvcc --shared (Linux) first."
            )

        self.lib = ctypes.CDLL(str(self.lib_path))
        self._bind_signatures()

    def _bind_signatures(self) -> None:
        c_u64_p = ctypes.POINTER(ctypes.c_uint64)
        c_u8_p = ctypes.POINTER(ctypes.c_uint8)
        c_dbl_p = ctypes.POINTER(ctypes.c_double)
        c_int_p = ctypes.POINTER(ctypes.c_int)

        self.lib.nimbus_device_info.argtypes = [
            ctypes.c_char_p, ctypes.c_int, c_int_p, c_int_p, c_dbl_p
        ]
        self.lib.nimbus_device_info.restype = ctypes.c_int

        self.lib.nimbus_u256_mont_mul_batch.argtypes = [
            c_u64_p, c_u64_p, c_u64_p, c_u64_p, ctypes.c_int, ctypes.c_int, c_dbl_p
        ]
        self.lib.nimbus_u256_mont_mul_batch.restype = ctypes.c_int

        self.lib.nimbus_u256_gcd_batch.argtypes = [c_u64_p, c_u64_p, c_u64_p, ctypes.c_int]
        self.lib.nimbus_u256_gcd_batch.restype = ctypes.c_int

        self.lib.nimbus_u256_mr_batch.argtypes = [c_u64_p, c_u8_p, ctypes.c_int, c_dbl_p]
        self.lib.nimbus_u256_mr_batch.restype = ctypes.c_int

        self.lib.nimbus_u256_pollard_brent.argtypes = [
            c_u64_p, ctypes.c_int, ctypes.c_int, ctypes.c_uint64,
            c_int_p, c_u64_p, c_u64_p, c_dbl_p,
        ]
        self.lib.nimbus_u256_pollard_brent.restype = ctypes.c_int

        self.lib.nimbus_u256_ecm_stage1.argtypes = [
            c_u64_p, c_u64_p, c_u64_p, c_u64_p,
            ctypes.c_int, ctypes.c_int, c_int_p, c_u64_p, c_dbl_p,
        ]
        self.lib.nimbus_u256_ecm_stage1.restype = ctypes.c_int

        self.lib.nimbus_dd106_dirichlet_sum.argtypes = [
            ctypes.c_double, ctypes.c_double,
            c_dbl_p, c_dbl_p, c_dbl_p, ctypes.c_int,
            c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p, c_dbl_p,
        ]
        self.lib.nimbus_dd106_dirichlet_sum.restype = ctypes.c_int

    def device_info(self) -> Dict[str, object]:
        buf = ctypes.create_string_buffer(256)
        maj, mn = ctypes.c_int(0), ctypes.c_int(0)
        vram = ctypes.c_double(0.0)
        rc = self.lib.nimbus_device_info(buf, 256, ctypes.byref(maj), ctypes.byref(mn), ctypes.byref(vram))
        if rc != 0:
            raise RuntimeError(f"CUDA device query failed (code {rc})")
        return {
            "gpu_name": buf.value.decode("utf-8", errors="replace"),
            "compute_capability": f"sm_{maj.value}{mn.value}",
            "vram_gb": round(vram.value, 2),
        }

    def mont_mul_batch(
        self, a_list: Sequence[int], b_list: Sequence[int], mod_list: Sequence[int], repeat_iters: int = 1
    ) -> Tuple[List[int], float]:
        n = len(a_list)
        a_arr = ints_to_limb_array(a_list)
        b_arr = ints_to_limb_array(b_list)
        m_arr = ints_to_limb_array(mod_list)
        o_arr = np.zeros((n, 4), dtype=np.uint64)
        ms = ctypes.c_double(0.0)
        rc = self.lib.nimbus_u256_mont_mul_batch(
            a_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            b_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            m_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            o_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            n, int(repeat_iters), ctypes.byref(ms),
        )
        if rc != 0:
            raise RuntimeError(f"nimbus_u256_mont_mul_batch failed (CUDA err {rc})")
        return limb_array_to_ints(o_arr), float(ms.value)

    def gcd_batch(self, a_list: Sequence[int], b_list: Sequence[int]) -> List[int]:
        n = len(a_list)
        a_arr = ints_to_limb_array(a_list)
        b_arr = ints_to_limb_array(b_list)
        o_arr = np.zeros((n, 4), dtype=np.uint64)
        rc = self.lib.nimbus_u256_gcd_batch(
            a_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            b_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            o_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            n,
        )
        if rc != 0:
            raise RuntimeError(f"nimbus_u256_gcd_batch failed (CUDA err {rc})")
        return limb_array_to_ints(o_arr)

    def is_prime_batch(self, n_list: Sequence[int]) -> Tuple[List[bool], float]:
        n = len(n_list)
        n_arr = ints_to_limb_array(n_list)
        o_arr = np.zeros(n, dtype=np.uint8)
        ms = ctypes.c_double(0.0)
        rc = self.lib.nimbus_u256_mr_batch(
            n_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            o_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            n, ctypes.byref(ms),
        )
        if rc != 0:
            raise RuntimeError(f"nimbus_u256_mr_batch failed (CUDA err {rc})")
        return [bool(x) for x in o_arr], float(ms.value)

    def pollard_brent(
        self, N: int, num_walks: int = 4096, max_batches_per_walk: int = 16, seed: int = 1337
    ) -> Dict[str, object]:
        if N <= 3 or (N & 1) == 0 or N > MAX_U255:
            raise ValueError("N must be an odd integer in [5 .. 2^255 - 1]")
        n_arr = np.array(int_to_u256_limbs(N), dtype=np.uint64)
        fac_arr = np.zeros(4, dtype=np.uint64)
        found = ctypes.c_int(0)
        steps = ctypes.c_uint64(0)
        ms = ctypes.c_double(0.0)
        rc = self.lib.nimbus_u256_pollard_brent(
            n_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            int(num_walks), int(max_batches_per_walk), ctypes.c_uint64(seed),
            ctypes.byref(found),
            fac_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            ctypes.byref(steps), ctypes.byref(ms),
        )
        if rc != 0:
            raise RuntimeError(f"nimbus_u256_pollard_brent failed (CUDA err {rc})")
        fac = u256_limbs_to_int(fac_arr) if found.value else None
        if fac is not None and (fac <= 1 or fac >= N or N % fac != 0):
            fac = None
        return {
            "found": fac is not None,
            "factor": fac,
            "cofactor": (N // fac) if fac is not None else None,
            "total_steps": int(steps.value),
            "elapsed_ms": float(ms.value),
        }

    def ecm_stage1(
        self, N: int, B1: int = 25000, num_curves: int = 4096, seed: int = 1337
    ) -> Dict[str, object]:
        if N <= 3 or (N & 1) == 0 or N > MAX_U255:
            raise ValueError("N must be an odd integer in [5 .. 2^255 - 1]")
        t0 = time.perf_counter()
        lucky, x0_arr, a24_arr = _suyama_curves(N, num_curves, seed)
        if lucky is not None:
            return {
                "found": True,
                "factor": lucky,
                "cofactor": N // lucky,
                "curves_run": num_curves,
                "B1": B1,
                "elapsed_ms": (time.perf_counter() - t0) * 1000.0,
                "note": "Found during Suyama curve parameterization",
            }
        pp_arr = _sieve_prime_powers(B1)
        n_arr = np.array(int_to_u256_limbs(N), dtype=np.uint64)
        fac_arr = np.zeros(4, dtype=np.uint64)
        found = ctypes.c_int(0)
        ms = ctypes.c_double(0.0)
        rc = self.lib.nimbus_u256_ecm_stage1(
            n_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            x0_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            a24_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            pp_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            len(pp_arr), int(x0_arr.shape[0]),
            ctypes.byref(found),
            fac_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            ctypes.byref(ms),
        )
        if rc != 0:
            raise RuntimeError(f"nimbus_u256_ecm_stage1 failed (CUDA err {rc})")
        fac = u256_limbs_to_int(fac_arr) if found.value else None
        if fac is not None and (fac <= 1 or fac >= N or N % fac != 0):
            fac = None
        return {
            "found": fac is not None,
            "factor": fac,
            "cofactor": (N // fac) if fac is not None else None,
            "curves_run": int(x0_arr.shape[0]),
            "B1": B1,
            "elapsed_ms": float(ms.value),
        }

    def dirichlet_sum_dd106(
        self,
        t_hi: float,
        t_lo: float,
        ln_m_hi: np.ndarray,
        ln_m_lo: np.ndarray,
        inv_sqrt_m: np.ndarray,
    ) -> Dict[str, float]:
        M = len(ln_m_hi)
        lhi = np.ascontiguousarray(ln_m_hi, dtype=np.float64)
        llo = np.ascontiguousarray(ln_m_lo, dtype=np.float64)
        inv = np.ascontiguousarray(inv_sqrt_m, dtype=np.float64)
        rhi, rlo, ihi, ilo, ms = (
            ctypes.c_double(0.0), ctypes.c_double(0.0),
            ctypes.c_double(0.0), ctypes.c_double(0.0),
            ctypes.c_double(0.0),
        )
        rc = self.lib.nimbus_dd106_dirichlet_sum(
            ctypes.c_double(t_hi), ctypes.c_double(t_lo),
            lhi.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            llo.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            inv.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            M,
            ctypes.byref(rhi), ctypes.byref(rlo),
            ctypes.byref(ihi), ctypes.byref(ilo),
            ctypes.byref(ms),
        )
        if rc != 0:
            raise RuntimeError(f"nimbus_dd106_dirichlet_sum failed (CUDA err {rc})")
        return {
            "re_hi": float(rhi.value),
            "re_lo": float(rlo.value),
            "im_hi": float(ihi.value),
            "im_lo": float(ilo.value),
            "elapsed_ms": float(ms.value),
        }


def record_vault_receipt(
    challenge_id: str,
    outcome: str,
    metrics: Dict[str, object],
    notes: str = "",
) -> Tuple[Path, str]:
    """Append a canonical SHA-256 signed Verification Receipt to Project Nimbus's Vault ledger."""
    LEDGER_DIR.mkdir(parents=True, exist_ok=True)
    receipt = {
        "protocol": "Project Nimbus v1.0",
        "signature": "Visigoth Horizon Vigil",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "challenge_id": challenge_id,
        "outcome": outcome,
        "metrics": metrics,
        "notes": notes,
    }
    canonical = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    receipt["receipt_sha256"] = digest

    out_path = LEDGER_DIR / f"{challenge_id}_{digest[:12]}.json"
    out_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    with open(LEDGER_DIR / "vault_ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(receipt, sort_keys=True) + "\n")
    return out_path, digest
