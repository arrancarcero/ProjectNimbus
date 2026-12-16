// Project Nimbus — Exported 256-Bit & 106-Bit GPU Compute Kernels
// Compiles cleanly to Windows DLL (Blackwell sm_120) or Linux SO (Modal H100/L40S/A100).
//
// Signature — Visigoth Horizon Vigil

#include "nimbus_hp_math.cuh"
#include <stdio.h>
#include <stdlib.h>

#ifdef _WIN32
#define NIMBUS_EXPORT extern "C" __declspec(dllexport)
#else
#define NIMBUS_EXPORT extern "C" __attribute__((visibility("default")))
#endif

// ── Kernel 1: Exact 256-Bit Montgomery Multiplication Batch (Throughput + Verification) ──

__global__ void k_u256_mont_mul_batch(
    const u256* __restrict__ a_arr,
    const u256* __restrict__ b_arr,
    const u256* __restrict__ mod_arr,
    u256* __restrict__ out_arr,
    int n_items,
    int repeat_iters
) {
    int idx = blockIdx.x * blockDim.x + threadIdx.x;
    if (idx >= n_items) return;

    MontCtx256 ctx = mont_init_256(mod_arr[idx]);
    u256 am = mont_to_256(a_arr[idx], ctx);
    u256 bm = mont_to_256(b_arr[idx], ctx);
    u256 acc = am;
    for (int it = 0; it < repeat_iters; ++it) {
        acc = mont_mul_256(acc, bm, ctx.mod, ctx.n_prime);
    }
    out_arr[idx] = mont_from_256(acc, ctx);
}

// ── Kernel 2: Exact 256-Bit Binary GCD Batch ──────────────────────────────────

__global__ void k_u256_gcd_batch(
    const u256* __restrict__ a_arr,
    const u256* __restrict__ b_arr,
    u256* __restrict__ out_arr,
    int n_items
) {
    int idx = blockIdx.x * blockDim.x + threadIdx.x;
    if (idx >= n_items) return;
    out_arr[idx] = u256_gcd_binary(a_arr[idx], b_arr[idx]);
}

// ── Kernel 3: Exact 256-Bit 12-Base Strong Miller-Rabin Batch ─────────────────

__global__ void k_u256_mr_batch(
    const u256* __restrict__ n_arr,
    uint8_t* __restrict__ is_prime_out,
    int n_items
) {
    int idx = blockIdx.x * blockDim.x + threadIdx.x;
    if (idx >= n_items) return;
    is_prime_out[idx] = is_strong_probable_prime_256(n_arr[idx]) ? 1u : 0u;
}

// ── Kernel 4: Parallel Multi-Walk 256-Bit Brent Pollard-Rho Factoring ─────────
// Launches `num_walks` independent walks (distinct x0, c) on one 256-bit odd N.
// Uses 128-step product-accumulated GCD batching so ~99% of time stays in pure Montgomery squaring!

__global__ void k_u256_pollard_brent(
    u256 N,
    int num_walks,
    int max_batches_per_walk,
    uint64_t seed,
    int* __restrict__ found_flag,
    u256* __restrict__ factor_out,
    uint64_t* __restrict__ total_steps_out
) {
    int tid = blockIdx.x * blockDim.x + threadIdx.x;
    if (tid >= num_walks) return;

    MontCtx256 ctx = mont_init_256(N);

    // Deterministic SplitMix64 per-walk seed
    uint64_t s = seed ^ ((uint64_t)(tid + 1) * 0x9E3779B97F4A7C15ULL);
    auto next_u64 = [&]() -> uint64_t {
        s += 0x9E3779B97F4A7C15ULL;
        uint64_t z = s;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
        return z ^ (z >> 31);
    };

    u256 c_std = u256_from_u64((next_u64() % 0xFFFFFFFBULL) + 1ULL);
    u256 y_std = u256_from_u64((next_u64() % 0xFFFFFFFBULL) + 2ULL);
    u256 c_m = mont_to_256(c_std, ctx);
    u256 y_m = mont_to_256(y_std, ctx);

    const int M = 128;
    u256 q_m = ctx.r_mod;
    u256 x_m = y_m;
    u256 ys_m = y_m;
    uint64_t r = 1ULL;
    uint64_t steps_done = 0ULL;

    for (int batch_i = 0; batch_i < max_batches_per_walk; ++batch_i) {
        if (atomicAdd(found_flag, 0) != 0) break;

        x_m = y_m;
        for (uint64_t i = 0; i < r; ++i) {
            y_m = u256_add_mod(mont_mul_256(y_m, y_m, ctx.mod, ctx.n_prime), c_m, ctx.mod);
        }
        steps_done += r;

        uint64_t k = 0ULL;
        bool hit = false;
        while (k < r && !hit) {
            if (atomicAdd(found_flag, 0) != 0) break;
            ys_m = y_m;
            uint64_t lim = (r - k < (uint64_t)M) ? (r - k) : (uint64_t)M;
            q_m = ctx.r_mod;
            for (uint64_t i = 0; i < lim; ++i) {
                y_m = u256_add_mod(mont_mul_256(y_m, y_m, ctx.mod, ctx.n_prime), c_m, ctx.mod);
                u256 diff = u256_ge(x_m, y_m) ? u256_sub(x_m, y_m) : u256_sub(y_m, x_m);
                if (!u256_is_zero(diff)) {
                    q_m = mont_mul_256(q_m, diff, ctx.mod, ctx.n_prime);
                }
            }
            steps_done += lim;
            u256 q_std = mont_from_256(q_m, ctx);
            u256 g = u256_gcd_binary(q_std, N);
            k += lim;

            if (!u256_is_one(g)) {
                if (u256_eq(g, N)) {
                    // Backtrack step-by-step from ys_m
                    for (uint64_t b_i = 0; b_i < lim; ++b_i) {
                        ys_m = u256_add_mod(mont_mul_256(ys_m, ys_m, ctx.mod, ctx.n_prime), c_m, ctx.mod);
                        u256 diff = u256_ge(x_m, ys_m) ? u256_sub(x_m, ys_m) : u256_sub(ys_m, x_m);
                        u256 g2 = u256_gcd_binary(mont_from_256(diff, ctx), N);
                        if (!u256_is_one(g2)) {
                            g = g2;
                            break;
                        }
                    }
                }
                if (!u256_is_one(g) && !u256_eq(g, N)) {
                    if (atomicCAS(found_flag, 0, 1) == 0) {
                        *factor_out = g;
                    }
                    hit = true;
                    break;
                } else {
                    // Trivial cycle hit N -> restart with new c
                    c_m = mont_to_256(u256_from_u64((next_u64() % 0xFFFFFFFBULL) + 1ULL), ctx);
                    y_m = mont_to_256(u256_from_u64((next_u64() % 0xFFFFFFFBULL) + 2ULL), ctx);
                    r = 1ULL;
                    break;
                }
            }
        }
        if (hit) break;
        r = (r < (1ULL << 15)) ? (r << 1) : r;  // Cap r per batch for WDDM 2s TDR safety!
    }

    atomicAdd((unsigned long long*)total_steps_out, (unsigned long long)steps_done);
}

// ── Kernel 5: Parallel Multi-Curve 256-Bit Montgomery Lenstra ECM Stage 1 ─────
// Each thread runs an independent Montgomery curve with pre-supplied (x0, a24) in standard domain
// (constructed via Suyama parameterization on host so zero modular inversion is needed on GPU!).

__global__ void k_u256_ecm_stage1_slice(
    u256 N,
    u256* __restrict__ x_arr,
    u256* __restrict__ z_arr,
    const u256* __restrict__ a24_arr,
    const uint64_t* __restrict__ prime_powers,
    int slice_start,
    int slice_end,
    int is_first_slice,
    int is_last_slice,
    int num_curves,
    int* __restrict__ found_flag,
    u256* __restrict__ factor_out
) {
    int cid = blockIdx.x * blockDim.x + threadIdx.x;
    if (cid >= num_curves) return;
    if (atomicAdd(found_flag, 0) != 0) return;

    MontCtx256 ctx = mont_init_256(N);
    MontPoint256 P;
    if (is_first_slice) {
        P.X = mont_to_256(x_arr[cid], ctx);
        P.Z = ctx.r_mod;
    } else {
        P.X = x_arr[cid];
        P.Z = z_arr[cid];
    }
    u256 a24_m = mont_to_256(a24_arr[cid], ctx);

    for (int i = slice_start; i < slice_end; ++i) {
        if ((i & 31) == 0 && atomicAdd(found_flag, 0) != 0) {
            x_arr[cid] = P.X;
            z_arr[cid] = P.Z;
            return;
        }
        P = ecm_ladder_u64_256(P, prime_powers[i], a24_m, ctx);
    }

    x_arr[cid] = P.X;
    z_arr[cid] = P.Z;

    // Check GCD at end of every slice for early exit (and always on last slice)
    u256 z_std = mont_from_256(P.Z, ctx);
    u256 g = u256_gcd_binary(z_std, N);
    if (!u256_is_one(g) && !u256_eq(g, N)) {
        if (atomicCAS(found_flag, 0, 1) == 0) {
            *factor_out = g;
        }
    }
    (void)is_last_slice;
}

// ── Kernel 6: Exact 106-Bit Double-Double Oscillatory Dirichlet Partial Sum ───
// Computes Re/Im of sum_{m=1..M} m^{-1/2} * exp(-i * t * ln(m)) using exact 106-bit phase reduction!

__global__ void k_dd106_dirichlet_sum(
    double t_hi,
    double t_lo,
    const double* __restrict__ ln_m_hi,
    const double* __restrict__ ln_m_lo,
    const double* __restrict__ inv_sqrt_m,
    int M,
    double* __restrict__ block_re_hi,
    double* __restrict__ block_re_lo,
    double* __restrict__ block_im_hi,
    double* __restrict__ block_im_lo
) {
    __shared__ double s_re_hi[256];
    __shared__ double s_re_lo[256];
    __shared__ double s_im_hi[256];
    __shared__ double s_im_lo[256];

    dd106 t_val = dd_make(t_hi, t_lo);
    dd106 acc_re = dd_make(0.0, 0.0);
    dd106 acc_im = dd_make(0.0, 0.0);

    int stride = gridDim.x * blockDim.x;
    for (int i = blockIdx.x * blockDim.x + threadIdx.x; i < M; i += stride) {
        double phase = dd_phase_radians_2pi(t_val, dd_make(ln_m_hi[i], ln_m_lo[i]));
        double s_val = sin(phase);
        double c_val = cos(phase);
        double w = inv_sqrt_m[i];
        acc_re = dd_add(acc_re, dd_two_prod(w, c_val));
        acc_im = dd_add(acc_im, dd_two_prod(-w, s_val));
    }

    int tid = threadIdx.x;
    s_re_hi[tid] = acc_re.hi;
    s_re_lo[tid] = acc_re.lo;
    s_im_hi[tid] = acc_im.hi;
    s_im_lo[tid] = acc_im.lo;
    __syncthreads();

    for (int offset = 128; offset > 0; offset >>= 1) {
        if (tid < offset) {
            dd106 r = dd_add(dd_make(s_re_hi[tid], s_re_lo[tid]), dd_make(s_re_hi[tid + offset], s_re_lo[tid + offset]));
            dd106 im = dd_add(dd_make(s_im_hi[tid], s_im_lo[tid]), dd_make(s_im_hi[tid + offset], s_im_lo[tid + offset]));
            s_re_hi[tid] = r.hi; s_re_lo[tid] = r.lo;
            s_im_hi[tid] = im.hi; s_im_lo[tid] = im.lo;
        }
        __syncthreads();
    }

    if (tid == 0) {
        block_re_hi[blockIdx.x] = s_re_hi[0];
        block_re_lo[blockIdx.x] = s_re_lo[0];
        block_im_hi[blockIdx.x] = s_im_hi[0];
        block_im_lo[blockIdx.x] = s_im_lo[0];
    }
}

// ══════════════════════════════════════════════════════════════════════════════
// C ABI EXPORTS
// ══════════════════════════════════════════════════════════════════════════════

NIMBUS_EXPORT int nimbus_device_info(char* name_buf, int name_cap, int* cc_major, int* cc_minor, double* vram_gb) {
    int dev = 0;
    cudaDeviceProp prop;
    cudaError_t err = cudaGetDeviceProperties(&prop, dev);
    if (err != cudaSuccess) return (int)err;
    if (name_buf && name_cap > 0) {
        snprintf(name_buf, (size_t)name_cap, "%s", prop.name);
    }
    if (cc_major) *cc_major = prop.major;
    if (cc_minor) *cc_minor = prop.minor;
    if (vram_gb) *vram_gb = (double)prop.totalGlobalMem / (1024.0 * 1024.0 * 1024.0);
    return 0;
}

NIMBUS_EXPORT int nimbus_u256_mont_mul_batch(
    const uint64_t* a_limbs,
    const uint64_t* b_limbs,
    const uint64_t* mod_limbs,
    uint64_t* out_limbs,
    int n_items,
    int repeat_iters,
    double* elapsed_ms
) {
    size_t bytes = (size_t)n_items * sizeof(u256);
    u256 *d_a = nullptr, *d_b = nullptr, *d_m = nullptr, *d_o = nullptr;
    if (cudaMalloc(&d_a, bytes) != cudaSuccess) return -1;
    if (cudaMalloc(&d_b, bytes) != cudaSuccess) { cudaFree(d_a); return -2; }
    if (cudaMalloc(&d_m, bytes) != cudaSuccess) { cudaFree(d_a); cudaFree(d_b); return -3; }
    if (cudaMalloc(&d_o, bytes) != cudaSuccess) { cudaFree(d_a); cudaFree(d_b); cudaFree(d_m); return -4; }

    cudaMemcpy(d_a, a_limbs, bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(d_b, b_limbs, bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(d_m, mod_limbs, bytes, cudaMemcpyHostToDevice);

    cudaEvent_t ev0, ev1;
    cudaEventCreate(&ev0);
    cudaEventCreate(&ev1);
    int threads = 256;
    int blocks = (n_items + threads - 1) / threads;
    cudaEventRecord(ev0);
    k_u256_mont_mul_batch<<<blocks, threads>>>(d_a, d_b, d_m, d_o, n_items, repeat_iters);
    cudaEventRecord(ev1);
    cudaError_t err = cudaEventSynchronize(ev1);
    float ms = 0.0f;
    cudaEventElapsedTime(&ms, ev0, ev1);
    if (elapsed_ms) *elapsed_ms = (double)ms;

    if (err == cudaSuccess) {
        cudaMemcpy(out_limbs, d_o, bytes, cudaMemcpyDeviceToHost);
    }
    cudaEventDestroy(ev0);
    cudaEventDestroy(ev1);
    cudaFree(d_a); cudaFree(d_b); cudaFree(d_m); cudaFree(d_o);
    return (int)err;
}

NIMBUS_EXPORT int nimbus_u256_gcd_batch(
    const uint64_t* a_limbs,
    const uint64_t* b_limbs,
    uint64_t* out_limbs,
    int n_items
) {
    size_t bytes = (size_t)n_items * sizeof(u256);
    u256 *d_a = nullptr, *d_b = nullptr, *d_o = nullptr;
    if (cudaMalloc(&d_a, bytes) != cudaSuccess) return -1;
    if (cudaMalloc(&d_b, bytes) != cudaSuccess) { cudaFree(d_a); return -2; }
    if (cudaMalloc(&d_o, bytes) != cudaSuccess) { cudaFree(d_a); cudaFree(d_b); return -3; }

    cudaMemcpy(d_a, a_limbs, bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(d_b, b_limbs, bytes, cudaMemcpyHostToDevice);
    int blocks = (n_items + 255) / 256;
    k_u256_gcd_batch<<<blocks, 256>>>(d_a, d_b, d_o, n_items);
    cudaError_t err = cudaDeviceSynchronize();
    if (err == cudaSuccess) {
        cudaMemcpy(out_limbs, d_o, bytes, cudaMemcpyDeviceToHost);
    }
    cudaFree(d_a); cudaFree(d_b); cudaFree(d_o);
    return (int)err;
}

NIMBUS_EXPORT int nimbus_u256_mr_batch(
    const uint64_t* n_limbs,
    uint8_t* is_prime_out,
    int n_items,
    double* elapsed_ms
) {
    size_t n_bytes = (size_t)n_items * sizeof(u256);
    u256* d_n = nullptr;
    uint8_t* d_o = nullptr;
    if (cudaMalloc(&d_n, n_bytes) != cudaSuccess) return -1;
    if (cudaMalloc(&d_o, (size_t)n_items) != cudaSuccess) { cudaFree(d_n); return -2; }
    cudaMemcpy(d_n, n_limbs, n_bytes, cudaMemcpyHostToDevice);

    cudaEvent_t ev0, ev1;
    cudaEventCreate(&ev0); cudaEventCreate(&ev1);
    int blocks = (n_items + 255) / 256;
    cudaEventRecord(ev0);
    k_u256_mr_batch<<<blocks, 256>>>(d_n, d_o, n_items);
    cudaEventRecord(ev1);
    cudaError_t err = cudaEventSynchronize(ev1);
    float ms = 0.0f;
    cudaEventElapsedTime(&ms, ev0, ev1);
    if (elapsed_ms) *elapsed_ms = (double)ms;

    if (err == cudaSuccess) {
        cudaMemcpy(is_prime_out, d_o, (size_t)n_items, cudaMemcpyDeviceToHost);
    }
    cudaEventDestroy(ev0); cudaEventDestroy(ev1);
    cudaFree(d_n); cudaFree(d_o);
    return (int)err;
}

NIMBUS_EXPORT int nimbus_u256_pollard_brent(
    const uint64_t* n_limbs,
    int num_walks,
    int max_batches_per_walk,
    uint64_t seed,
    int* found_out,
    uint64_t* factor_limbs_out,
    uint64_t* total_steps_out,
    double* elapsed_ms
) {
    u256 N = {{n_limbs[0], n_limbs[1], n_limbs[2], n_limbs[3]}};
    int* d_found = nullptr;
    u256* d_factor = nullptr;
    uint64_t* d_steps = nullptr;
    if (cudaMalloc(&d_found, sizeof(int)) != cudaSuccess) return -1;
    if (cudaMalloc(&d_factor, sizeof(u256)) != cudaSuccess) { cudaFree(d_found); return -2; }
    if (cudaMalloc(&d_steps, sizeof(uint64_t)) != cudaSuccess) { cudaFree(d_found); cudaFree(d_factor); return -3; }

    cudaMemset(d_found, 0, sizeof(int));
    cudaMemset(d_factor, 0, sizeof(u256));
    cudaMemset(d_steps, 0, sizeof(uint64_t));

    cudaEvent_t ev0, ev1;
    cudaEventCreate(&ev0); cudaEventCreate(&ev1);
    int blocks = (num_walks + 255) / 256;
    cudaEventRecord(ev0);
    k_u256_pollard_brent<<<blocks, 256>>>(N, num_walks, max_batches_per_walk, seed, d_found, d_factor, d_steps);
    cudaEventRecord(ev1);
    cudaError_t err = cudaEventSynchronize(ev1);
    float ms = 0.0f;
    cudaEventElapsedTime(&ms, ev0, ev1);
    if (elapsed_ms) *elapsed_ms = (double)ms;

    if (err == cudaSuccess) {
        int h_found = 0;
        u256 h_fac = u256_zero();
        uint64_t h_steps = 0ULL;
        cudaMemcpy(&h_found, d_found, sizeof(int), cudaMemcpyDeviceToHost);
        cudaMemcpy(&h_fac, d_factor, sizeof(u256), cudaMemcpyDeviceToHost);
        cudaMemcpy(&h_steps, d_steps, sizeof(uint64_t), cudaMemcpyDeviceToHost);
        if (found_out) *found_out = h_found;
        if (factor_limbs_out) {
            for (int i = 0; i < 4; ++i) factor_limbs_out[i] = h_fac.w[i];
        }
        if (total_steps_out) *total_steps_out = h_steps;
    }

    cudaEventDestroy(ev0); cudaEventDestroy(ev1);
    cudaFree(d_found); cudaFree(d_factor); cudaFree(d_steps);
    return (int)err;
}

NIMBUS_EXPORT int nimbus_u256_ecm_stage1(
    const uint64_t* n_limbs,
    const uint64_t* x0_limbs,
    const uint64_t* a24_limbs,
    const uint64_t* prime_powers,
    int n_prime_powers,
    int num_curves,
    int* found_out,
    uint64_t* factor_limbs_out,
    double* elapsed_ms
) {
    u256 N = {{n_limbs[0], n_limbs[1], n_limbs[2], n_limbs[3]}};
    size_t c_bytes = (size_t)num_curves * sizeof(u256);
    size_t pp_bytes = (size_t)n_prime_powers * sizeof(uint64_t);

    u256 *d_x = nullptr, *d_z = nullptr, *d_a24 = nullptr, *d_fac = nullptr;
    uint64_t* d_pp = nullptr;
    int* d_found = nullptr;

    if (cudaMalloc(&d_x, c_bytes) != cudaSuccess) return -1;
    if (cudaMalloc(&d_z, c_bytes) != cudaSuccess) { cudaFree(d_x); return -2; }
    if (cudaMalloc(&d_a24, c_bytes) != cudaSuccess) { cudaFree(d_x); cudaFree(d_z); return -3; }
    if (cudaMalloc(&d_pp, pp_bytes) != cudaSuccess) { cudaFree(d_x); cudaFree(d_z); cudaFree(d_a24); return -4; }
    if (cudaMalloc(&d_found, sizeof(int)) != cudaSuccess) { cudaFree(d_x); cudaFree(d_z); cudaFree(d_a24); cudaFree(d_pp); return -5; }
    if (cudaMalloc(&d_fac, sizeof(u256)) != cudaSuccess) { cudaFree(d_x); cudaFree(d_z); cudaFree(d_a24); cudaFree(d_pp); cudaFree(d_found); return -6; }

    cudaMemcpy(d_x, x0_limbs, c_bytes, cudaMemcpyHostToDevice);
    cudaMemset(d_z, 0, c_bytes);
    cudaMemcpy(d_a24, a24_limbs, c_bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(d_pp, prime_powers, pp_bytes, cudaMemcpyHostToDevice);
    cudaMemset(d_found, 0, sizeof(int));
    cudaMemset(d_fac, 0, sizeof(u256));

    // WDDM-safe slicing: <= 512 prime powers per kernel launch + early-exit check between slices!
    cudaEvent_t ev0, ev1;
    cudaEventCreate(&ev0); cudaEventCreate(&ev1);
    int blocks = (num_curves + 255) / 256;
    const int SLICE = 512;
    cudaError_t err = cudaSuccess;
    int h_found = 0;

    cudaEventRecord(ev0);
    for (int s = 0; s < n_prime_powers; s += SLICE) {
        int e = (s + SLICE < n_prime_powers) ? (s + SLICE) : n_prime_powers;
        k_u256_ecm_stage1_slice<<<blocks, 256>>>(
            N, d_x, d_z, d_a24, d_pp, s, e, (s == 0) ? 1 : 0, (e == n_prime_powers) ? 1 : 0,
            num_curves, d_found, d_fac
        );
        err = cudaDeviceSynchronize();
        if (err != cudaSuccess) break;
        cudaMemcpy(&h_found, d_found, sizeof(int), cudaMemcpyDeviceToHost);
        if (h_found != 0) break;
    }
    cudaEventRecord(ev1);
    cudaEventSynchronize(ev1);
    float ms = 0.0f;
    cudaEventElapsedTime(&ms, ev0, ev1);
    if (elapsed_ms) *elapsed_ms = (double)ms;

    if (err == cudaSuccess) {
        u256 h_fac = u256_zero();
        cudaMemcpy(&h_found, d_found, sizeof(int), cudaMemcpyDeviceToHost);
        cudaMemcpy(&h_fac, d_fac, sizeof(u256), cudaMemcpyDeviceToHost);
        if (found_out) *found_out = h_found;
        if (factor_limbs_out) {
            for (int i = 0; i < 4; ++i) factor_limbs_out[i] = h_fac.w[i];
        }
    }

    cudaEventDestroy(ev0); cudaEventDestroy(ev1);
    cudaFree(d_x); cudaFree(d_z); cudaFree(d_a24); cudaFree(d_pp); cudaFree(d_found); cudaFree(d_fac);
    return (int)err;
}

NIMBUS_EXPORT int nimbus_dd106_dirichlet_sum(
    double t_hi,
    double t_lo,
    const double* ln_m_hi,
    const double* ln_m_lo,
    const double* inv_sqrt_m,
    int M,
    double* re_hi_out,
    double* re_lo_out,
    double* im_hi_out,
    double* im_lo_out,
    double* elapsed_ms
) {
    size_t d_bytes = (size_t)M * sizeof(double);
    int blocks = (M + 255) / 256;
    if (blocks > 512) blocks = 512;
    size_t b_bytes = (size_t)blocks * sizeof(double);

    double *d_lhi = nullptr, *d_llo = nullptr, *d_inv = nullptr;
    double *d_rhi = nullptr, *d_rlo = nullptr, *d_ihi = nullptr, *d_ilo = nullptr;
    if (cudaMalloc(&d_lhi, d_bytes) != cudaSuccess) return -1;
    if (cudaMalloc(&d_llo, d_bytes) != cudaSuccess) { cudaFree(d_lhi); return -2; }
    if (cudaMalloc(&d_inv, d_bytes) != cudaSuccess) { cudaFree(d_lhi); cudaFree(d_llo); return -3; }
    cudaMalloc(&d_rhi, b_bytes); cudaMalloc(&d_rlo, b_bytes);
    cudaMalloc(&d_ihi, b_bytes); cudaMalloc(&d_ilo, b_bytes);

    cudaMemcpy(d_lhi, ln_m_hi, d_bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(d_llo, ln_m_lo, d_bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(d_inv, inv_sqrt_m, d_bytes, cudaMemcpyHostToDevice);

    cudaEvent_t ev0, ev1;
    cudaEventCreate(&ev0); cudaEventCreate(&ev1);
    cudaEventRecord(ev0);
    k_dd106_dirichlet_sum<<<blocks, 256>>>(t_hi, t_lo, d_lhi, d_llo, d_inv, M, d_rhi, d_rlo, d_ihi, d_ilo);
    cudaEventRecord(ev1);
    cudaError_t err = cudaEventSynchronize(ev1);
    float ms = 0.0f;
    cudaEventElapsedTime(&ms, ev0, ev1);
    if (elapsed_ms) *elapsed_ms = (double)ms;

    if (err == cudaSuccess) {
        double* h_rhi = (double*)malloc(b_bytes);
        double* h_rlo = (double*)malloc(b_bytes);
        double* h_ihi = (double*)malloc(b_bytes);
        double* h_ilo = (double*)malloc(b_bytes);
        cudaMemcpy(h_rhi, d_rhi, b_bytes, cudaMemcpyDeviceToHost);
        cudaMemcpy(h_rlo, d_rlo, b_bytes, cudaMemcpyDeviceToHost);
        cudaMemcpy(h_ihi, d_ihi, b_bytes, cudaMemcpyDeviceToHost);
        cudaMemcpy(h_ilo, d_ilo, b_bytes, cudaMemcpyDeviceToHost);

        dd106 tot_re = dd_make(0.0, 0.0);
        dd106 tot_im = dd_make(0.0, 0.0);
        for (int b = 0; b < blocks; ++b) {
            tot_re = dd_add(tot_re, dd_make(h_rhi[b], h_rlo[b]));
            tot_im = dd_add(tot_im, dd_make(h_ihi[b], h_ilo[b]));
        }
        if (re_hi_out) *re_hi_out = tot_re.hi;
        if (re_lo_out) *re_lo_out = tot_re.lo;
        if (im_hi_out) *im_hi_out = tot_im.hi;
        if (im_lo_out) *im_lo_out = tot_im.lo;
        free(h_rhi); free(h_rlo); free(h_ihi); free(h_ilo);
    }

    cudaEventDestroy(ev0); cudaEventDestroy(ev1);
    cudaFree(d_lhi); cudaFree(d_llo); cudaFree(d_inv);
    cudaFree(d_rhi); cudaFree(d_rlo); cudaFree(d_ihi); cudaFree(d_ilo);
    return (int)err;
}
