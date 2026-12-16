<p align="center">
  <img src="nimbus_cover.png" alt="Project Nimbus — The Vault of Radiance" width="460"/>
</p>

<h1 align="center">Project Nimbus</h1>
<p align="center"><em>Where more failure is one's success.</em></p>

<p align="center">
  <a href="https://doi.org/10.5281/zenodo.25308316"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25308316.svg" alt="DOI 10.5281/zenodo.25308316"/></a>
</p>

<p align="center">
  <a href="https://doi.org/10.5281/zenodo.25308316"><strong>Zenodo DOI (10.5281/zenodo.25308316)</strong></a> •
  <a href="https://manifold.xyz/@arrancarcero7/contract/131289328/1"><strong>On-Chain Genesis Mint (#1)</strong></a> •
  <a href="WHITEPAPER.md"><strong>White Paper (MD)</strong></a> •
  <a href="WHITEPAPER.pdf"><strong>White Paper (PDF)</strong></a> •
  <a href="https://gateway.pinata.cloud/ipfs/Qme1GC35QE9sipiUPBWgNjYrLFX28PRoq2JkrEJKnkiwpZ"><strong>IPFS Genesis Bundle</strong></a>
</p>

---

## Overview

**Project Nimbus** is an open systems-engineering protocol and verifiable local + cloud-burst research compute engine designed to eliminate **survivor bias**, **AI conformity bias**, and **winner-take-all waste** in technical research:

1. **Human B.Y.O.AI Execution:** Contributors bring any personal stack—local RTX workstations, multi-agent swarms, frontier/open models, or pure human analysis.
2. **Deterministic Sandbox Verifier:** Isolated, air-gapped (`block_network=True`) containers log exact **Verification Receipts** (`SHA-256`) for *both* wins and cleanly reproduced failures.
3. **Public Idea Roundtable & Blind Democratic Peer Jury:** Author and AI stack labels are stripped so qualified peers vote purely on conceptual novelty and diagnostic training signal—explicitly welcoming repeat attacks and falsified attempts.
4. **Merit-First Referee Protocol & Mandatory Steelmanning:** When a human method beats automated evaluators or exposes a verifier blind spot, both sides publish a written **steelman** + **defense** + **decisive arbitrator test** that permanently upgrades the harness.

Read the full specification in **[WHITEPAPER.md](WHITEPAPER.md)** or **[WHITEPAPER.pdf](WHITEPAPER.pdf)**.

---

## Verified Compute Core — Breaking the 128-Bit Wall

Project Nimbus ships a portable, strict-IEEE (**no `--use_fast_math`**) **256-Bit Integer & 106-Bit Double-Double CUDA Compute Core** ([`compute/nimbus_hp_math.cuh`](compute/nimbus_hp_math.cuh), [`compute/nimbus_hp_kernels.cu`](compute/nimbus_hp_kernels.cu)) that compiles identically for **Blackwell RTX 5080 (`sm_120`)** locally and **air-gapped Modal datacenter GPUs (`A100 sm_80 / L40S sm_89 / H100 sm_90`)**.

### Genesis Verified Benchmarks (All Receipts Signed in [`ledger/`](ledger/))

| Benchmark / Challenge | Hardware | Verified Result | Vault Receipt |
| :--- | :--- | :--- | :--- |
| **256-Bit Montgomery CIOS** | RTX 5080 (`sm_120`) | **2,048 / 2,048 exact** (`64b–254b`), **15.90B mul/s** (`8.2 ms`) | [`nimbus_core_256_106_verify`](ledger/nimbus_core_256_106_verify_d7f82ebf2b50.json) |
| **256-Bit Binary GCD & 12-Base MR** | RTX 5080 (`sm_120`) | **2,048 / 2,048 GCD exact**; **24 / 24 MR exact** (`3.96 ms`, incl. $M_{127}$ & 250b primes) | [`nimbus_core_256_106_verify`](ledger/nimbus_core_256_106_verify_d7f82ebf2b50.json) |
| **Challenge #1: 128-Bit Balanced Semiprime (39d)** | RTX 5080 + Ryzen 7900X | **256b GPU Mont-ECM: `144.3 ms`**; **SIQS+1LP: `25.9 s`**; GPU Pollard-Brent mapped exact $O(N^{1/4})$ cliff (`9.13B` steps) | [`challenge_001_128bit_wall`](ledger/challenge_001_128bit_wall_659bad37eec1.json) |
| **Challenge #1: 144-Bit Balanced Semiprime (44d)** | RTX 5080 (`sm_120`) | **256b GPU Mont-ECM: `67.8 ms`** (`4,096` Suyama curves, $B_1=25\text{k}$) | [`challenge_001_128bit_wall`](ledger/challenge_001_128bit_wall_659bad37eec1.json) |
| **Challenge #2: 106-Bit Oscillatory Phase Sum** | RTX 5080 (`sm_120`) | At $t = 10^{12}$ vs. 50-digit `mpmath`: **`3.43e-15`** err vs. `3.79e-04` FP64 (**110.5 billion×** gain) | [`challenge_002_dd106_zero_audit`](ledger/challenge_002_dd106_zero_audit_0b40c465d5ce.json) |
| **Challenge #2: Disjoint $t = 10^{10}$ Zero Blocks** | RTX 5080 (`sm_120`) | Pre-registered `overlap == 0` blocks ($39{,}894$ terms): **40 zeros** (`RvM = 40.466`), GUE `std = 0.34–0.40` in `~570 ms` | [`challenge_002_dd106_zero_audit`](ledger/challenge_002_dd106_zero_audit_0b40c465d5ce.json) |
| **Challenge #3: 160-Bit Balanced Semiprime (49d)** | **4× Air-Gapped Modal H100 (`sm_90`)** | **4 / 4 shards hit**, recovering both 80-bit prime factors in **`454.2 ms` kernel time** (`6.14 s` wall, `block_network=True`) | [`challenge_003_modal_airgapped_burst`](ledger/challenge_003_modal_airgapped_burst_b36360e8968f.json) |

---

## Cryptographic Provenance & On-Chain Genesis

| Artifact | Location / Identifier | `SHA-256` Digest |
| :--- | :--- | :--- |
| **Zenodo Citable DOI** | [`10.5281/zenodo.25308316`](https://doi.org/10.5281/zenodo.25308316) | `b7a2913d2638e7c293a35e0edea5392206cbf2c2bcf280da02d8c473415070f2` (`v1.0.0` zip) |
| **On-Chain Genesis Mint (#1)** | `https://manifold.xyz/@arrancarcero7/contract/131289328/1` | [`genesis_mint_onchain`](ledger/genesis_mint_onchain_6e7d86609512.json) |
| **Token Metadata URI** | `ipfs://QmUFYc7pY28dgvg5fPPHvJmTvkuJ1tjGnL1BruLb7yrnsG` | [`mint_metadata_pinned.json`](mint_metadata_pinned.json) |
| **Genesis Bundle Folder** | `ipfs://Qme1GC35QE9sipiUPBWgNjYrLFX28PRoq2JkrEJKnkiwpZ` | [`SHA256SUMS.txt`](SHA256SUMS.txt) |
| **White Paper (UTF-8 LF)** | [`WHITEPAPER.md`](WHITEPAPER.md) | `691aa467fb24222a12f7c7f4cf2fc7d95d3051b4aeb75ecef950126aced5e6ae` |
| **White Paper (PDF)** | `ipfs://QmQhxW5ZNaJbeAFtB2P971BerPUibkNGJqtPvb3TzbnLdr` | `2a510494579085f64e6f33e0d376b1ffb67b3015ff42db8f98fb2a9b992c02e1` |
| **Banknote Cover Engraving** | `ipfs://QmVUsCCdq2vCSHitdskHXNcJvbM3Yg9ayXRS6U3pAxxKRS` | `c662cada19a861508c2f47e7cc1e4a0ee5c063b81ee4e173abd15bc30fe56520` |
| **Standalone Seal Medallion** | [`nimbus_logo.png`](nimbus_logo.png) | `dc433d54edcddcd6bef6732ba4cb02bab2d6d7ba2e0eb70f510e5a903ce48203` |

---

## Quickstart & Reproduction

### Local GPU Build (Windows RTX 5080 / CUDA 13.2)
```powershell
compute\build_sm120.cmd
python compute\verify_and_benchmark.py
python challenges\challenge_001_128bit_wall.py
python challenges\challenge_002_dd106_zero_audit.py
```

### Air-Gapped Multi-GPU Cloud Burst (Modal)
```powershell
pip install modal
modal setup
modal run compute\modal_hp_burst.py --b1 100000 --curves-per-shard 4096 --shards 4 --gpu H100
```

---

## Repository Layout

```text
ProjectNimbus/
├── WHITEPAPER.md / WHITEPAPER.pdf       # Genesis White Paper v1.0
├── nimbus_cover.png / nimbus_logo.png   # Banknote cover & standalone seal medallion
├── nimbus_ascii_mark.txt                # Pure 7-bit ASCII sigil mark
├── mint_metadata_pinned.json            # Finalized ERC-721 / IPFS metadata
├── pin_to_ipfs.py                       # Pinata IPFS pinning & metadata finalizer
├── compute/
│   ├── nimbus_hp_math.cuh               # Portable 256-bit Mont CIOS + 106-bit DD header
│   ├── nimbus_hp_kernels.cu             # WDDM-safe CUDA kernels (Mont, GCD, MR, Brent, ECM, DD106)
│   ├── nimbus_compute.py                # Unified Python wrapper + Vault receipt logger
│   ├── modal_hp_burst.py                # Air-gapped multi-GPU Modal burst engine
│   └── verify_and_benchmark.py          # Exactness & throughput audit suite
├── challenges/
│   ├── challenge_001_128bit_wall.py     # Balanced 64b–144b factoring gauntlet (GPU ECM/Brent + SIQS+1LP)
│   └── challenge_002_dd106_zero_audit.py# Pre-registered 106-bit high-altitude Riemann-Siegel zero audit
└── ledger/                              # Append-only SHA-256 Vault of Radiance receipts
```

---

## Citation

```bibtex
@software{arrancarcero_2026_project_nimbus,
  author       = {Arran (arrancarcero)},
  title        = {{Project Nimbus (v1.0): Where More Failure Is One's Success — Open Systems-Engineering Protocol, 256-Bit/106-Bit GPU Compute Core, and Vault of Radiance Ledger}},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  version      = {1.0.0},
  doi          = {10.5281/zenodo.25308316},
  url          = {https://doi.org/10.5281/zenodo.25308316}
}
```

---

<details>
<summary><strong>Signature — Visigoth Horizon Vigil</strong></summary>

```text
                     /\
            /\      /  \      /\
           /  \____/ /\ \____/  \
      ____/        \/  \/        \____
      \      .====.      .====.      /
       \    //  /\\      //\  \\    /
        \  //  /  \\    //  \  \\  /
    _____\/ \  \   \\  //   /  / \/_____
    \        \  \___\\//___/  /        /
     \        \______  ______/        /
     /        /    //  \\    \        \
    /_____/\ /    // /\ \\    \ /\_____\
        /  \\ \  // /  \ \\  / //  \
       /    \\ \//  \__/  \\/ //    \
      /      '===    ||    ==='      \
      \____          ||          ____/
           \  /\____ \/ ____/\  /
            \/      \  /      \/
                     \/

          P R O J E C T   N I M B U S
           VISIGOTH HORIZON VIGIL
     "Where more failure is one's success."
```

*At the broken wall where old empires dim, we keep the watch and map the dark;*  
*every shattered path is a lantern left for the next mind crossing the rim.*

</details>
