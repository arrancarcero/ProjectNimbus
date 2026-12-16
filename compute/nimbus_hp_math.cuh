// Project Nimbus — Reusable 256-Bit Integer & 106-Bit Double-Double CUDA Math Core
// Portable across Windows Blackwell RTX 5080 (sm_120, CUDA 13.2) and Linux Modal (H100/L40S/A100).
// Compile strictly with IEEE precision (NO --use_fast_math, MSVC /fp:precise).
//
// Signature — Visigoth Horizon Vigil

#pragma once

#include <cuda_runtime.h>
#include <stdint.h>
#include <math.h>

// ══════════════════════════════════════════════════════════════════════════════
// PART A: EXACT 4-LIMB 256-BIT UNSIGNED INTEGER & MONTGOMERY CIOS ARITHMETIC
// Valid for all odd moduli N < 2^255 (~5.78 x 10^76).
// ══════════════════════════════════════════════════════════════════════════════

struct u256 {
    uint64_t w[4];  // little-endian: w[0] = bits 0..63, w[3] = bits 192..255
};

__device__ __host__ __forceinline__ u256 u256_zero() {
    u256 r = {{0ULL, 0ULL, 0ULL, 0ULL}};
    return r;
}

__device__ __host__ __forceinline__ u256 u256_from_u64(uint64_t x) {
    u256 r = {{x, 0ULL, 0ULL, 0ULL}};
    return r;
}

__device__ __host__ __forceinline__ bool u256_is_zero(const u256& a) {
    return (a.w[0] | a.w[1] | a.w[2] | a.w[3]) == 0ULL;
}

__device__ __host__ __forceinline__ bool u256_is_one(const u256& a) {
    return a.w[0] == 1ULL && (a.w[1] | a.w[2] | a.w[3]) == 0ULL;
}

__device__ __host__ __forceinline__ bool u256_eq(const u256& a, const u256& b) {
    return a.w[0] == b.w[0] && a.w[1] == b.w[1] && a.w[2] == b.w[2] && a.w[3] == b.w[3];
}

__device__ __host__ __forceinline__ bool u256_ge(const u256& a, const u256& b) {
    if (a.w[3] != b.w[3]) return a.w[3] > b.w[3];
    if (a.w[2] != b.w[2]) return a.w[2] > b.w[2];
    if (a.w[1] != b.w[1]) return a.w[1] > b.w[1];
    return a.w[0] >= b.w[0];
}

__device__ __host__ __forceinline__ bool u256_gt(const u256& a, const u256& b) {
    if (a.w[3] != b.w[3]) return a.w[3] > b.w[3];
    if (a.w[2] != b.w[2]) return a.w[2] > b.w[2];
    if (a.w[1] != b.w[1]) return a.w[1] > b.w[1];
    return a.w[0] > b.w[0];
}

__device__ __host__ __forceinline__ u256 u256_add(const u256& a, const u256& b) {
    u256 r;
    uint64_t c = 0ULL;
    #pragma unroll
    for (int i = 0; i < 4; ++i) {
        uint64_t s1 = a.w[i] + b.w[i];
        uint64_t c1 = (s1 < a.w[i]) ? 1ULL : 0ULL;
        uint64_t s2 = s1 + c;
        uint64_t c2 = (s2 < s1) ? 1ULL : 0ULL;
        r.w[i] = s2;
        c = c1 + c2;
    }
    return r;
}

__device__ __host__ __forceinline__ u256 u256_sub(const u256& a, const u256& b) {
    u256 r;
    uint64_t borrow = 0ULL;
    #pragma unroll
    for (int i = 0; i < 4; ++i) {
        uint64_t d1 = a.w[i] - b.w[i];
        uint64_t b1 = (a.w[i] < b.w[i]) ? 1ULL : 0ULL;
        uint64_t d2 = d1 - borrow;
        uint64_t b2 = (d1 < borrow) ? 1ULL : 0ULL;
        r.w[i] = d2;
        borrow = b1 + b2;
    }
    return r;
}

__device__ __host__ __forceinline__ u256 u256_add_mod(const u256& a, const u256& b, const u256& mod) {
    // Safe for all a, b < mod < 2^255 (sum < 2^256, zero wrap overflow)
    u256 s = u256_add(a, b);
    if (u256_ge(s, mod)) s = u256_sub(s, mod);
    return s;
}

__device__ __host__ __forceinline__ u256 u256_sub_mod(const u256& a, const u256& b, const u256& mod) {
    if (u256_ge(a, b)) return u256_sub(a, b);
    return u256_sub(u256_add(a, mod), b);
}

__device__ __host__ __forceinline__ u256 u256_shr1(const u256& a) {
    u256 r;
    r.w[0] = (a.w[0] >> 1) | (a.w[1] << 63);
    r.w[1] = (a.w[1] >> 1) | (a.w[2] << 63);
    r.w[2] = (a.w[2] >> 1) | (a.w[3] << 63);
    r.w[3] = (a.w[3] >> 1);
    return r;
}

__device__ __forceinline__ u256 u256_shr_k(const u256& a, int k) {
    // Shift right by k in [0..255]
    u256 r = u256_zero();
    int word_shift = k >> 6;
    int bit_shift = k & 63;
    if (word_shift >= 4) return r;
    if (bit_shift == 0) {
        for (int i = 0; i < 4 - word_shift; ++i) r.w[i] = a.w[i + word_shift];
    } else {
        int inv = 64 - bit_shift;
        for (int i = 0; i < 4 - word_shift; ++i) {
            uint64_t lo = a.w[i + word_shift] >> bit_shift;
            uint64_t hi = (i + word_shift + 1 < 4) ? (a.w[i + word_shift + 1] << inv) : 0ULL;
            r.w[i] = lo | hi;
        }
    }
    return r;
}

__device__ __forceinline__ u256 u256_shl_k(const u256& a, int k) {
    // Shift left by k in [0..255]
    u256 r = u256_zero();
    int word_shift = k >> 6;
    int bit_shift = k & 63;
    if (word_shift >= 4) return r;
    if (bit_shift == 0) {
        for (int i = word_shift; i < 4; ++i) r.w[i] = a.w[i - word_shift];
    } else {
        int inv = 64 - bit_shift;
        for (int i = word_shift; i < 4; ++i) {
            uint64_t hi = a.w[i - word_shift] << bit_shift;
            uint64_t lo = (i - word_shift - 1 >= 0) ? (a.w[i - word_shift - 1] >> inv) : 0ULL;
            r.w[i] = hi | lo;
        }
    }
    return r;
}

__device__ __forceinline__ int u256_ctz(const u256& a) {
    if (a.w[0]) return __ffsll((long long)a.w[0]) - 1;
    if (a.w[1]) return 64 + (__ffsll((long long)a.w[1]) - 1);
    if (a.w[2]) return 128 + (__ffsll((long long)a.w[2]) - 1);
    if (a.w[3]) return 192 + (__ffsll((long long)a.w[3]) - 1);
    return 256;
}

__device__ __forceinline__ uint64_t mac64(
    uint64_t a, uint64_t b, uint64_t acc, uint64_t carry_in, uint64_t* carry_out
) {
    uint64_t lo = a * b;
    uint64_t hi = __umul64hi(a, b);
    uint64_t s1 = lo + acc;
    uint64_t c1 = (s1 < lo) ? 1ULL : 0ULL;
    uint64_t s2 = s1 + carry_in;
    uint64_t c2 = (s2 < s1) ? 1ULL : 0ULL;
    *carry_out = hi + c1 + c2;
    return s2;
}

struct MontCtx256 {
    u256 mod;
    uint64_t n_prime;  // -mod^{-1} mod 2^64
    u256 r_mod;        // 2^256 mod mod (Montgomery 1)
    u256 r2_mod;       // 2^512 mod mod (for converting standard -> Montgomery)
};

__device__ __forceinline__ u256 mont_mul_256(
    const u256& a, const u256& b, const u256& n, uint64_t n_prime
) {
    uint64_t t[5] = {0ULL, 0ULL, 0ULL, 0ULL, 0ULL};

    #pragma unroll
    for (int i = 0; i < 4; ++i) {
        uint64_t c = 0ULL;
        const uint64_t ai = a.w[i];
        #pragma unroll
        for (int j = 0; j < 4; ++j) {
            t[j] = mac64(ai, b.w[j], t[j], c, &c);
        }
        t[4] += c;

        const uint64_t m = t[0] * n_prime;
        uint64_t cr = 0ULL;
        (void)mac64(m, n.w[0], t[0], 0ULL, &cr);  // low 64 bits guaranteed 0
        #pragma unroll
        for (int j = 1; j < 4; ++j) {
            t[j - 1] = mac64(m, n.w[j], t[j], cr, &cr);
        }
        t[3] = t[4] + cr;
        t[4] = 0ULL;
    }

    u256 res = {{t[0], t[1], t[2], t[3]}};
    if (u256_ge(res, n)) res = u256_sub(res, n);
    return res;
}

__device__ __forceinline__ MontCtx256 mont_init_256(const u256& n) {
    MontCtx256 ctx;
    ctx.mod = n;

    // Newton-Raphson inverse mod 2^64 (exact in 6 steps)
    uint64_t inv = 1ULL;
    #pragma unroll
    for (int i = 0; i < 6; ++i) {
        inv *= 2ULL - n.w[0] * inv;
    }
    ctx.n_prime = 0ULL - inv;

    // Compute R_mod = 2^256 mod n by starting at 2^256 - n (since n < 2^255, 2^256 - n >= n)
    // Simpler exact doubling: start from 1, double 256 times mod n (or compute R = 2^256 mod n via 256 doublings).
    // Even faster: 2^255 < 2^256 -> start from 2^0 = 1 and double 256 times? Wait: 256 doublings is ~256 adds,
    // OR compute R = (2^256 - n) mod n? Let's compute R_mod via 256 mod-doublings from 1? No, 1 -> double 256 times -> R_mod,
    // then square R_mod -> wait: mont_mul(R, R) = R! To get R^2 mod n, double R_mod 256 times mod n!
    // Even faster: double 1 -> 2^8 -> 2^16 -> ... via 8 doublings + 5 mont_muls? Wait: to use mont_mul we need R^2!
    // Doubling from 1 takes only ~256 u256_add_mod ops (~500 cycles, done ONCE per modulus per thread!).
    // Wait: we can shortcut directly to bit_len(n) - 1!
    // Find top bit of n, start with 1 << top_bit (< n), then double (256 - top_bit) times -> exact R_mod!
    int top_word = 3;
    while (top_word > 0 && n.w[top_word] == 0ULL) top_word--;
    int top_bit = top_word * 64 + (63 - __clzll(n.w[top_word]));
    u256 cur = u256_zero();
    cur.w[top_word] = 1ULL << (top_bit & 63);  // guaranteed < n (if n != 2^k, which is true for odd n >= 3)
    for (int i = top_bit; i < 256; ++i) {
        cur = u256_add_mod(cur, cur, n);
    }
    ctx.r_mod = cur;  // exact 2^256 mod n

    // Compute R^2 mod n: start from R_mod, double 4 times -> 16*R mod n, then 6 squarings in Montgomery?
    // Check: mont_mul(2^k * R, 2^k * R) = 2^{2k} * R mod n!
    // So starting from 2*R mod n (1 doubling), 8 squarings give:
    // 2^1 R -> 2^2 R -> 2^4 R -> 2^8 R -> 2^16 R -> 2^32 R -> 2^64 R -> 2^128 R -> 2^256 R = R^2 mod n!!
    // ONLY 8 mont_mul calls instead of 256 doublings!
    u256 r2 = u256_add_mod(cur, cur, n);  // 2 * R mod n
    #pragma unroll
    for (int i = 0; i < 8; ++i) {
        r2 = mont_mul_256(r2, r2, n, ctx.n_prime);
    }
    ctx.r2_mod = r2;  // exact 2^512 mod n
    return ctx;
}

__device__ __forceinline__ u256 mont_to_256(const u256& a, const MontCtx256& ctx) {
    return mont_mul_256(a, ctx.r2_mod, ctx.mod, ctx.n_prime);
}

__device__ __forceinline__ u256 mont_from_256(const u256& a_mont, const MontCtx256& ctx) {
    return mont_mul_256(a_mont, u256_from_u64(1ULL), ctx.mod, ctx.n_prime);
}

__device__ __forceinline__ u256 mont_pow_256(
    const u256& base_mont, const u256& exp, const MontCtx256& ctx
) {
    int top_limb = 3;
    while (top_limb > 0 && exp.w[top_limb] == 0ULL) top_limb--;

    u256 res = ctx.r_mod;
    u256 b = base_mont;
    for (int limb = 0; limb < top_limb; ++limb) {
        uint64_t e = exp.w[limb];
        for (int bit = 0; bit < 64; ++bit) {
            if (e & 1ULL) res = mont_mul_256(res, b, ctx.mod, ctx.n_prime);
            b = mont_mul_256(b, b, ctx.mod, ctx.n_prime);
            e >>= 1;
        }
    }
    uint64_t etop = exp.w[top_limb];
    while (etop > 0ULL) {
        if (etop & 1ULL) res = mont_mul_256(res, b, ctx.mod, ctx.n_prime);
        etop >>= 1;
        if (etop > 0ULL) b = mont_mul_256(b, b, ctx.mod, ctx.n_prime);
    }
    return res;
}

// ── Exact 256-Bit Stein Binary GCD ────────────────────────────────────────────

__device__ __forceinline__ u256 u256_gcd_binary(u256 u, u256 v) {
    if (u256_is_zero(u)) return v;
    if (u256_is_zero(v)) return u;

    int shift_u = u256_ctz(u);
    int shift_v = u256_ctz(v);
    int common = (shift_u < shift_v) ? shift_u : shift_v;

    if (shift_u > 0) u = u256_shr_k(u, shift_u);
    if (shift_v > 0) v = u256_shr_k(v, shift_v);

    // Both u and v are now odd and nonzero
    while (!u256_eq(u, v)) {
        if (u256_gt(u, v)) {
            u = u256_sub(u, v);
            int tz = u256_ctz(u);
            if (tz > 0) u = u256_shr_k(u, tz);
        } else {
            v = u256_sub(v, u);
            int tz = u256_ctz(v);
            if (tz > 0) v = u256_shr_k(v, tz);
        }
    }
    return (common > 0) ? u256_shl_k(u, common) : u;
}

// ── Exact 256-Bit Strong Miller-Rabin (12 Deterministic Bases for < 2^64, ultra-strong to 2^255) ──

__device__ __forceinline__ bool is_strong_probable_prime_256(const u256& n) {
    // Handle small edge cases
    if ((n.w[1] | n.w[2] | n.w[3]) == 0ULL) {
        uint64_t x = n.w[0];
        if (x < 2ULL) return false;
        if (x == 2ULL || x == 3ULL || x == 5ULL || x == 7ULL) return true;
        if ((x & 1ULL) == 0ULL) return false;
        for (uint64_t p = 3ULL; p <= 37ULL; p += 2ULL) {
            if (x == p) return true;
            if (x % p == 0ULL) return false;
        }
        if (x < 39ULL * 39ULL) return true;
    }
    if ((n.w[0] & 1ULL) == 0ULL) return false;

    MontCtx256 ctx = mont_init_256(n);
    u256 n_minus_1 = u256_sub(n, u256_from_u64(1ULL));
    int s = u256_ctz(n_minus_1);
    u256 d = u256_shr_k(n_minus_1, s);
    u256 mont_neg_one = u256_sub(n, ctx.r_mod);

    const uint64_t bases[12] = {2ULL, 3ULL, 5ULL, 7ULL, 11ULL, 13ULL, 17ULL, 19ULL, 23ULL, 29ULL, 31ULL, 37ULL};
    for (int bi = 0; bi < 12; ++bi) {
        u256 a_std = u256_from_u64(bases[bi]);
        if (u256_ge(a_std, n)) continue;
        u256 a_mont = mont_to_256(a_std, ctx);
        u256 x = mont_pow_256(a_mont, d, ctx);
        if (u256_eq(x, ctx.r_mod) || u256_eq(x, mont_neg_one)) continue;
        bool composite = true;
        for (int r = 1; r < s; ++r) {
            x = mont_mul_256(x, x, n, ctx.n_prime);
            if (u256_eq(x, mont_neg_one)) {
                composite = false;
                break;
            }
        }
        if (composite) return false;
    }
    return true;
}

// ── Exact 256-Bit Montgomery Curve Arithmetic (Lenstra ECM x-only Ladder) ────
// Curve: B*y^2 = x^3 + A*x^2 + x, using a24 = (A + 2) / 4 in Montgomery domain.

struct MontPoint256 {
    u256 X;
    u256 Z;
};

__device__ __forceinline__ MontPoint256 ecm_xdbl_256(
    const MontPoint256& P, const u256& a24_mont, const MontCtx256& ctx
) {
    u256 u = u256_add_mod(P.X, P.Z, ctx.mod);
    u256 v = u256_sub_mod(P.X, P.Z, ctx.mod);
    u256 u2 = mont_mul_256(u, u, ctx.mod, ctx.n_prime);
    u256 v2 = mont_mul_256(v, v, ctx.mod, ctx.n_prime);
    u256 diff = u256_sub_mod(u2, v2, ctx.mod);
    MontPoint256 R;
    R.X = mont_mul_256(u2, v2, ctx.mod, ctx.n_prime);
    u256 t = mont_mul_256(a24_mont, diff, ctx.mod, ctx.n_prime);
    t = u256_add_mod(v2, t, ctx.mod);
    R.Z = mont_mul_256(diff, t, ctx.mod, ctx.n_prime);
    return R;
}

__device__ __forceinline__ MontPoint256 ecm_xadd_256(
    const MontPoint256& P, const MontPoint256& Q, const MontPoint256& PmQ, const MontCtx256& ctx
) {
    u256 u = u256_sub_mod(P.X, P.Z, ctx.mod);
    u256 v = u256_add_mod(Q.X, Q.Z, ctx.mod);
    u256 a = mont_mul_256(u, v, ctx.mod, ctx.n_prime);

    u256 u2 = u256_add_mod(P.X, P.Z, ctx.mod);
    u256 v2 = u256_sub_mod(Q.X, Q.Z, ctx.mod);
    u256 b = mont_mul_256(u2, v2, ctx.mod, ctx.n_prime);

    u256 apb = u256_add_mod(a, b, ctx.mod);
    u256 amb = u256_sub_mod(a, b, ctx.mod);
    u256 apb2 = mont_mul_256(apb, apb, ctx.mod, ctx.n_prime);
    u256 amb2 = mont_mul_256(amb, amb, ctx.mod, ctx.n_prime);

    MontPoint256 R;
    R.X = mont_mul_256(PmQ.Z, apb2, ctx.mod, ctx.n_prime);
    R.Z = mont_mul_256(PmQ.X, amb2, ctx.mod, ctx.n_prime);
    return R;
}

__device__ __forceinline__ MontPoint256 ecm_ladder_u64_256(
    const MontPoint256& P, uint64_t k, const u256& a24_mont, const MontCtx256& ctx
) {
    if (k == 1ULL) return P;
    if (k == 2ULL) return ecm_xdbl_256(P, a24_mont, ctx);

    MontPoint256 R0 = P;
    MontPoint256 R1 = ecm_xdbl_256(P, a24_mont, ctx);
    int top_bit = 63 - __clzll(k);
    for (int b = top_bit - 1; b >= 0; --b) {
        if ((k >> b) & 1ULL) {
            R0 = ecm_xadd_256(R0, R1, P, ctx);
            R1 = ecm_xdbl_256(R1, a24_mont, ctx);
        } else {
            R1 = ecm_xadd_256(R0, R1, P, ctx);
            R0 = ecm_xdbl_256(R0, a24_mont, ctx);
        }
    }
    return R0;
}

// ══════════════════════════════════════════════════════════════════════════════
// PART B: EXACT 106-BIT IEEE DOUBLE-DOUBLE ARITHMETIC (NO --use_fast_math!)
// Solves high-altitude oscillatory phase drift (t >= 10^9..10^16) & Kahan sums.
// ══════════════════════════════════════════════════════════════════════════════

struct dd106 {
    double hi;
    double lo;
};

// Exact 33-digit 1 / (2 * pi) = 0.159154943091895335768883763372514362...
#define DD_INV2PI_HI (0.15915494309189534561)
#define DD_INV2PI_LO (-9.83933833759124294095e-18)
#define DD_TWO_PI    (6.283185307179586476925286766559)

__device__ __host__ __forceinline__ dd106 dd_make(double hi, double lo) {
    dd106 r = {hi, lo};
    return r;
}

__device__ __host__ __forceinline__ dd106 dd_two_sum(double a, double b) {
    double s = a + b;
    double bb = s - a;
    double e = (a - (s - bb)) + (b - bb);
    return dd_make(s, e);
}

__device__ __host__ __forceinline__ dd106 dd_quick_two_sum(double a, double b) {
    double s = a + b;
    double e = b - (s - a);
    return dd_make(s, e);
}

__device__ __host__ __forceinline__ dd106 dd_two_prod(double a, double b) {
    double p = a * b;
    double e = fma(a, b, -p);
    return dd_make(p, e);
}

__device__ __host__ __forceinline__ dd106 dd_add(dd106 a, dd106 b) {
    dd106 s = dd_two_sum(a.hi, b.hi);
    dd106 t = dd_two_sum(a.lo, b.lo);
    s.lo += t.hi;
    s = dd_quick_two_sum(s.hi, s.lo);
    s.lo += t.lo;
    return dd_quick_two_sum(s.hi, s.lo);
}

__device__ __host__ __forceinline__ dd106 dd_sub(dd106 a, dd106 b) {
    return dd_add(a, dd_make(-b.hi, -b.lo));
}

__device__ __host__ __forceinline__ dd106 dd_mul(dd106 a, dd106 b) {
    dd106 p = dd_two_prod(a.hi, b.hi);
    p.lo += fma(a.hi, b.lo, a.lo * b.hi);
    return dd_quick_two_sum(p.hi, p.lo);
}

__device__ __host__ __forceinline__ dd106 dd_div(dd106 a, dd106 b) {
    double q1 = a.hi / b.hi;
    dd106 r = dd_sub(a, dd_mul(b, dd_make(q1, 0.0)));
    double q2 = r.hi / b.hi;
    r = dd_sub(r, dd_mul(b, dd_make(q2, 0.0)));
    double q3 = r.hi / b.hi;
    dd106 out = dd_quick_two_sum(q1, q2);
    return dd_add(out, dd_make(q3, 0.0));
}

__device__ __host__ __forceinline__ dd106 dd_sqrt(dd106 a) {
    if (a.hi <= 0.0) return dd_make(0.0, 0.0);
    double x = 1.0 / sqrt(a.hi);
    double ax = a.hi * x;
    dd106 ax2 = dd_two_prod(ax, ax);
    dd106 diff = dd_sub(a, ax2);
    double corr = diff.hi * (x * 0.5);
    return dd_quick_two_sum(ax, corr);
}

// Exact 106-bit oscillatory phase reduction: frac( (t * ln(m)) / (2 * pi) ) in [0, 1)
// Returns radians in [0, 2*pi) with < 1e-13 rad error even at t = 10^15!
__device__ __host__ __forceinline__ double dd_phase_radians_2pi(dd106 t_val, dd106 ln_m) {
    dd106 prod = dd_mul(t_val, ln_m);
    dd106 inv2pi = dd_make(DD_INV2PI_HI, DD_INV2PI_LO);
    dd106 cycles = dd_mul(prod, inv2pi);
    // Subtract integer part from hi and lo cleanly
    double f_hi = cycles.hi - floor(cycles.hi);
    double f_tot = f_hi + cycles.lo;
    f_tot = f_tot - floor(f_tot);
    return f_tot * DD_TWO_PI;
}
