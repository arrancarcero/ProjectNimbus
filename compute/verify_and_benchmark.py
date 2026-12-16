"""Project Nimbus — Exactness Audit & RTX 5080 Blackwell Benchmark for the 256-Bit / 106-Bit Core.

Verifies EVERY GPU primitive against Python arbitrary-precision `int` and 50-digit `mpmath`,
demonstrates live factoring cleanly past the 128-bit arithmetic wall (up to 220-bit N),
and records a canonical SHA-256 Vault of Radiance receipt.

Signature — Visigoth Horizon Vigil
"""

from __future__ import annotations

import math
import random
import sys
import time
from pathlib import Path

import numpy as np

COMPUTE_DIR = Path(__file__).resolve().parent
if str(COMPUTE_DIR) not in sys.path:
    sys.path.insert(0, str(COMPUTE_DIR))

from nimbus_compute import NimbusHPCore, record_vault_receipt


def _is_prime_py(n: int) -> bool:
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for p in small:
        if n == p:
            return True
        if n % p == 0:
            return False
    d = n - 1
    s = 0
    while (d & 1) == 0:
        d >>= 1
        s += 1
    for a in small:
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _next_prime(x: int) -> int:
    if x <= 2:
        return 2
    if (x & 1) == 0:
        x += 1
    while not _is_prime_py(x):
        x += 2
    return x


def main() -> None:
    core = NimbusHPCore()
    dev = core.device_info()
    print("=" * 78)
    print(f"PROJECT NIMBUS — 256-BIT & 106-BIT GPU CORE VERIFICATION")
    print(f"Device: {dev['gpu_name']} ({dev['compute_capability']}, {dev['vram_gb']} GB VRAM)")
    print("=" * 78)

    rng = random.Random(20261216)

    # ── 1. Exact 256-Bit Montgomery CIOS Multiplication (64b..254b) ───────────
    n_test = 2048
    a_list, b_list, m_list = [], [], []
    for i in range(n_test):
        bits = (64, 128, 192, 254)[i % 4]
        mod = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        a = rng.randrange(1, mod)
        b = rng.randrange(1, mod)
        a_list.append(a)
        b_list.append(b)
        m_list.append(mod)

    gpu_out, ms_ver = core.mont_mul_batch(a_list, b_list, m_list, repeat_iters=7)
    mismatches = 0
    for a, b, mod, g in zip(a_list, b_list, m_list, gpu_out):
        ref = (a * pow(b, 7, mod)) % mod
        if g != ref:
            mismatches += 1
    assert mismatches == 0, f"256-bit Montgomery mismatch count: {mismatches}"

    # Throughput benchmark: 65,536 threads x 2,000 Montgomery muls = 131.07M 256-bit Mont muls
    n_bench = 65536
    rep_bench = 2000
    a_b = [a_list[i % n_test] for i in range(n_bench)]
    b_b = [b_list[i % n_test] for i in range(n_bench)]
    m_b = [m_list[i % n_test] for i in range(n_bench)]
    _, ms_bench = core.mont_mul_batch(a_b, b_b, m_b, repeat_iters=rep_bench)
    mmuls_per_sec = (n_bench * rep_bench) / (ms_bench / 1000.0) / 1e6
    print(f"[PASS] 256-bit Mont CIOS : {n_test}/{n_test} exact (64b-254b) | {mmuls_per_sec:,.1f} M mul/s ({ms_bench:.1f} ms)")

    # ── 2. Exact 256-Bit Binary GCD ───────────────────────────────────────────
    ga_list, gb_list = [], []
    for i in range(n_test):
        if i % 3 == 0:
            shared = rng.getrandbits(96) | 1
            ga_list.append(shared * (rng.getrandbits(120) | 1))
            gb_list.append(shared * (rng.getrandbits(120) | 1))
        elif i % 3 == 1:
            ga_list.append(rng.getrandbits(250) << 4)
            gb_list.append(rng.getrandbits(248) << 6)
        else:
            ga_list.append(rng.getrandbits(254) | 1)
            gb_list.append(rng.getrandbits(254) | 1)
    gpu_gcds = core.gcd_batch(ga_list, gb_list)
    for a, b, g in zip(ga_list, gb_list, gpu_gcds):
        assert g == math.gcd(a, b), f"256-bit GCD mismatch: {g} != {math.gcd(a, b)}"
    print(f"[PASS] 256-bit Binary GCD: {n_test}/{n_test} exact against Python math.gcd")

    # ── 3. Exact 256-Bit 12-Base Strong Miller-Rabin ──────────────────────────
    carmichaels = [561, 1105, 1729, 2465, 2821, 6601, 8911, 341550071728321]
    mersennes = [(1 << 61) - 1, (1 << 89) - 1, (1 << 107) - 1, (1 << 127) - 1]
    mr_nums = list(carmichaels) + list(mersennes)
    for bits in (64, 128, 192, 250):
        base = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        p = _next_prime(base)
        q = _next_prime(p + 2)
        mr_nums.append(p)
        mr_nums.append(q)
        if bits <= 125:
            mr_nums.append(p * q)
        else:
            mr_nums.append(p * 1000003)
    mr_gpu, ms_mr = core.is_prime_batch(mr_nums)
    for val, got in zip(mr_nums, mr_gpu):
        exp = _is_prime_py(val)
        assert got == exp, f"MR mismatch on {val.bit_length()}-bit {val}: got {got}, exp {exp}"
    print(f"[PASS] 256-bit Miller-Rabin: {len(mr_nums)}/{len(mr_nums)} exact (incl. Carmichaels, M127, 250b primes) in {ms_mr:.2f} ms")

    # ── 4A. Parallel 256-Bit Brent Pollard-Rho (96-bit balanced & 160-bit) ────
    p48 = _next_prime((1 << 47) + rng.getrandbits(46))
    q48 = _next_prime((1 << 47) + rng.getrandbits(46))
    N96 = p48 * q48
    res_rho96 = core.pollard_brent(N96, num_walks=4096, max_batches_per_walk=48, seed=4242)
    assert res_rho96["found"] and N96 % res_rho96["factor"] == 0
    print(
        f"[PASS] 256-bit Pollard-Brent (96-bit balanced N): found {res_rho96['factor'].bit_length()}-bit factor "
        f"in {res_rho96['elapsed_ms']:.1f} ms ({res_rho96['total_steps']:,} total steps across 4096 walks)"
    )

    # ── 4B. Parallel 256-Bit Montgomery Lenstra ECM Stage 1 (160-bit & 220-bit N!) ──
    # 160-bit N = 46-bit p * 114-bit q
    p46 = _next_prime((1 << 45) + rng.getrandbits(44))
    q114 = _next_prime((1 << 113) + rng.getrandbits(112))
    N160 = p46 * q114
    res_ecm160 = core.ecm_stage1(N160, B1=25000, num_curves=4096, seed=9001)
    assert res_ecm160["found"] and N160 % res_ecm160["factor"] == 0
    print(
        f"[PASS] 256-bit Montgomery ECM (160-bit N = 46b x 114b): pulled {res_ecm160['factor'].bit_length()}-bit factor "
        f"in {res_ecm160['elapsed_ms']:.1f} ms ({res_ecm160['curves_run']} curves, B1={res_ecm160['B1']})"
    )

    # 220-bit N = 44-bit p * 176-bit q (well past the 128-bit arithmetic wall!)
    p44 = _next_prime((1 << 43) + rng.getrandbits(42))
    q176 = _next_prime((1 << 175) + rng.getrandbits(174))
    N220 = p44 * q176
    res_ecm220 = core.ecm_stage1(N220, B1=25000, num_curves=4096, seed=9002)
    assert res_ecm220["found"] and N220 % res_ecm220["factor"] == 0
    print(
        f"[PASS] 256-bit Montgomery ECM (220-bit N = 44b x 176b): pulled {res_ecm220['factor'].bit_length()}-bit factor "
        f"in {res_ecm220['elapsed_ms']:.1f} ms ({res_ecm220['curves_run']} curves, B1={res_ecm220['B1']})"
    )

    # ── 5. Exact 106-Bit Double-Double Oscillatory Phase Sum at t = 10^12 ─────
    import mpmath as mp

    mp.mp.dps = 50
    M = 4096
    t_exact = mp.mpf("1000000000000.1234567890123456789")
    t_hi = float(t_exact)
    t_lo = float(t_exact - mp.mpf(t_hi))

    ln_hi = np.empty(M, dtype=np.float64)
    ln_lo = np.empty(M, dtype=np.float64)
    inv_sq = np.empty(M, dtype=np.float64)
    ref_re = mp.mpf(0)
    ref_im = mp.mpf(0)
    fp64_re = 0.0
    fp64_im = 0.0

    for idx in range(M):
        m = idx + 1
        lm = mp.log(m)
        l_h = float(lm)
        l_l = float(lm - mp.mpf(l_h))
        ln_hi[idx] = l_h
        ln_lo[idx] = l_l
        w = 1.0 / math.sqrt(m)
        inv_sq[idx] = w
        # 50-digit reference
        ph = t_exact * lm
        ref_re += mp.mpf(w) * mp.cos(ph)
        ref_im -= mp.mpf(w) * mp.sin(ph)
        # Raw FP64 comparison (to show why 106-bit matters at t = 10^12!)
        ph64 = t_hi * l_h
        fp64_re += w * math.cos(ph64)
        fp64_im -= w * math.sin(ph64)

    dd_res = core.dirichlet_sum_dd106(t_hi, t_lo, ln_hi, ln_lo, inv_sq)
    gpu_re = mp.mpf(dd_res["re_hi"]) + mp.mpf(dd_res["re_lo"])
    gpu_im = mp.mpf(dd_res["im_hi"]) + mp.mpf(dd_res["im_lo"])
    err_dd = float(mp.hypot(gpu_re - ref_re, gpu_im - ref_im))
    err_fp64 = float(mp.hypot(mp.mpf(fp64_re) - ref_re, mp.mpf(fp64_im) - ref_im))
    assert err_dd < 1e-10, f"106-bit phase sum error too large: {err_dd}"
    print(
        f"[PASS] 106-bit Dirichlet Sum (t=10^12, M={M}): "
        f"dd106 err = {err_dd:.2e} vs raw FP64 err = {err_fp64:.2e} "
        f"({err_fp64 / max(err_dd, 1e-30):,.0f}x more accurate!, {dd_res['elapsed_ms']:.2f} ms)"
    )

    # ── 6. Record Canonical SHA-256 Vault of Radiance Receipt ─────────────────
    metrics = {
        "device": dev,
        "u256_mont_exact_tests": n_test,
        "u256_mont_throughput_M_muls_per_sec": round(mmuls_per_sec, 2),
        "u256_gcd_exact_tests": n_test,
        "u256_mr_exact_tests": len(mr_nums),
        "pollard_brent_96b_balanced_ms": round(res_rho96["elapsed_ms"], 2),
        "ecm_stage1_160b_ms": round(res_ecm160["elapsed_ms"], 2),
        "ecm_stage1_220b_ms": round(res_ecm220["elapsed_ms"], 2),
        "dd106_dirichlet_t1e12_err": err_dd,
        "fp64_dirichlet_t1e12_err": err_fp64,
        "dd106_accuracy_gain_vs_fp64": round(err_fp64 / max(err_dd, 1e-30), 1),
    }
    receipt_path, receipt_sha = record_vault_receipt(
        challenge_id="nimbus_core_256_106_verify",
        outcome="WIN",
        metrics=metrics,
        notes="All 256-bit Montgomery CIOS, binary GCD, Miller-Rabin, Pollard-Brent, Montgomery ECM, and 106-bit double-double kernels verified exact on RTX 5080 Blackwell sm_120.",
    )
    print("=" * 78)
    print(f"[VAULT RECEIPT] {receipt_path}")
    print(f"[SHA-256]       {receipt_sha}")
    print("=" * 78)


if __name__ == "__main__":
    main()
