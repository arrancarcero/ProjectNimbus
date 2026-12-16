"""Project Nimbus — Modal Multi-GPU Burst Engine for the 256-Bit & 106-Bit CUDA Core.

Compiles the EXACT same `nimbus_hp_math.cuh` + `nimbus_hp_kernels.cu` natively for
Modal datacenter GPUs (A100 sm_80, L40S sm_89, H100 sm_90) with strict IEEE precision
(NO --use_fast_math) and fans out 256-bit ECM / Pollard-Rho / 106-bit high-altitude sweeps
across parallel GPUs.

Signature — Visigoth Horizon Vigil
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Dict, List

import modal

APP_NAME = "project-nimbus-hp256"
COMPUTE_LOCAL = Path(__file__).resolve().parent

app = modal.App(APP_NAME)

nimbus_cuda_image = (
    modal.Image.from_registry(
        "nvidia/cuda:12.4.1-devel-ubuntu22.04", add_python="3.11"
    )
    .pip_install("numpy>=1.26.0", "mpmath>=1.3.0")
    .add_local_file(str(COMPUTE_LOCAL / "nimbus_hp_math.cuh"), remote_path="/app/nimbus_hp_math.cuh", copy=True)
    .add_local_file(str(COMPUTE_LOCAL / "nimbus_hp_kernels.cu"), remote_path="/app/nimbus_hp_kernels.cu", copy=True)
    .add_local_file(str(COMPUTE_LOCAL / "nimbus_compute.py"), remote_path="/app/nimbus_compute.py", copy=True)
    .run_commands(
        "nvcc -O3 --shared -Xcompiler -fPIC "
        "-gencode arch=compute_80,code=sm_80 "
        "-gencode arch=compute_89,code=sm_89 "
        "-gencode arch=compute_90,code=sm_90 "
        "-o /app/libnimbus_hp.so /app/nimbus_hp_kernels.cu"
    )
    .env({"PYTHONPATH": "/app"})
)


@app.cls(
    image=nimbus_cuda_image,
    gpu="L40S",
    max_containers=8,
    timeout=900,
    scaledown_window=60,
    block_network=True,  # Air-gapped deterministic verifier & compute sandbox!
)
class NimbusModalGPU:
    @modal.enter()
    def init_core(self) -> None:
        if "/app" not in sys.path:
            sys.path.insert(0, "/app")
        from nimbus_compute import NimbusHPCore

        self.core = NimbusHPCore(Path("/app/libnimbus_hp.so"))
        self.dev = self.core.device_info()
        print(f"[nimbus-modal] Ready on {self.dev['gpu_name']} ({self.dev['compute_capability']})", flush=True)

    @modal.method()
    def run_ecm_shard(self, N_str: str, B1: int, num_curves: int, seed: int) -> Dict[str, object]:
        N = int(N_str)
        res = self.core.ecm_stage1(N, B1=B1, num_curves=num_curves, seed=seed)
        return {
            "found": bool(res["found"]),
            "factor_str": str(res["factor"]) if res["factor"] is not None else "",
            "curves_run": int(res["curves_run"]),
            "elapsed_ms": float(res["elapsed_ms"]),
            "gpu": self.dev["gpu_name"],
        }

    @modal.method()
    def run_pollard_shard(
        self, N_str: str, num_walks: int, max_batches: int, seed: int
    ) -> Dict[str, object]:
        N = int(N_str)
        res = self.core.pollard_brent(
            N, num_walks=num_walks, max_batches_per_walk=max_batches, seed=seed
        )
        return {
            "found": bool(res["found"]),
            "factor_str": str(res["factor"]) if res["factor"] is not None else "",
            "total_steps": int(res["total_steps"]),
            "elapsed_ms": float(res["elapsed_ms"]),
            "gpu": self.dev["gpu_name"],
        }


@app.local_entrypoint()
def main(
    n_hex: str = "",
    mode: str = "ecm",
    b1: int = 100000,
    curves_per_shard: int = 4096,
    shards: int = 4,
    gpu: str = "H100",
):
    """Run a parallel air-gapped 256-bit ECM or Pollard-Brent burst on Modal GPUs."""
    if str(COMPUTE_LOCAL) not in sys.path:
        sys.path.insert(0, str(COMPUTE_LOCAL))
    from nimbus_compute import record_vault_receipt

    if not n_hex:
        # Fresh balanced 160-bit semiprime (80-bit p x 80-bit q = 49 decimal digits — 32 bits past 128b wall!)
        import random

        def _is_p(n: int) -> bool:
            if n < 2:
                return False
            for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
                if n == a:
                    return True
                if n % a == 0:
                    return False
            d, s = n - 1, 0
            while (d & 1) == 0:
                d >>= 1
                s += 1
            for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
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

        rng = random.Random(1602026)
        primes = []
        while len(primes) < 2:
            c = rng.getrandbits(80) | (1 << 79) | (1 << 78) | 1
            if _is_p(c) and c not in primes:
                primes.append(c)
        N = primes[0] * primes[1]
    else:
        N = int(n_hex, 16) if n_hex.startswith("0x") else int(n_hex)

    worker_cls = NimbusModalGPU.with_options(gpu=gpu, max_containers=max(1, int(shards)))
    worker = worker_cls()

    t0 = time.perf_counter()
    print(
        f"[NIMBUS-MODAL] Target N ({N.bit_length()}-bit, {len(str(N))} digits) | "
        f"mode={mode} | B1={b1} | shards={shards}x{curves_per_shard} | gpu={gpu} | block_network=True",
        flush=True,
    )
    if mode == "ecm":
        args = [(str(N), int(b1), int(curves_per_shard), 10000 + i * 7919) for i in range(int(shards))]
        results = list(worker.run_ecm_shard.starmap(args))
    else:
        args = [(str(N), 8192, 32, 20000 + i * 7919) for i in range(int(shards))]
        results = list(worker.run_pollard_shard.starmap(args))

    wall_s = time.perf_counter() - t0
    hits = [r for r in results if r["found"]]
    print(f"[NIMBUS-MODAL] Finished {len(results)} air-gapped GPU shard(s) in {wall_s:.2f}s | Hits: {len(hits)}")
    verified_factor = None
    for r in hits[:3]:
        fac = int(r["factor_str"])
        assert 1 < fac < N and N % fac == 0
        verified_factor = fac
        print(
            f"  FACTOR VERIFIED ({fac.bit_length()}-bit x {(N // fac).bit_length()}-bit): "
            f"{fac} (on {r['gpu']}, kernel {r['elapsed_ms']:.1f} ms)"
        )

    receipt_path, sha = record_vault_receipt(
        challenge_id="challenge_003_modal_airgapped_burst",
        outcome="WIN" if verified_factor is not None else "REPRODUCED_FAILURE",
        metrics={
            "N_bits": N.bit_length(),
            "N_digits": len(str(N)),
            "N_hex": hex(N),
            "mode": mode,
            "B1": int(b1),
            "shards": int(shards),
            "total_curves": int(shards) * int(curves_per_shard),
            "block_network": True,
            "wall_sec": round(wall_s, 2),
            "hits": len(hits),
            "gpus_used": sorted({r["gpu"] for r in results}),
            "shard_kernel_ms": [round(r["elapsed_ms"], 1) for r in results],
            "factor_bits": verified_factor.bit_length() if verified_factor else 0,
        },
        notes="Air-gapped (block_network=True) multi-GPU Modal burst compiling and executing the exact same Project Nimbus 256-bit Montgomery CUDA core.",
    )
    print(f"[VAULT RECEIPT] {receipt_path}")
    print(f"[SHA-256]       {sha}")
