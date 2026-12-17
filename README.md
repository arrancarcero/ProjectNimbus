<p align="center">
  <img src="nimbus_cover.png" alt="Project Nimbus — The Vault of Radiance" width="460"/>
</p>

<h1 align="center">Project Nimbus</h1>
<p align="center"><em>Where more failure is one's success.</em></p>

<p align="center">
  <a href="https://doi.org/10.5281/zenodo.25308315"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25308315.svg" alt="DOI 10.5281/zenodo.25308315"/></a>
</p>

<p align="center">
  <a href="https://doi.org/10.5281/zenodo.25308315"><strong>Zenodo DOI (10.5281/zenodo.25308315)</strong></a> •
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
| **v1.1 Formal Core: Lean 4 Verifier & Payout Proofs** | Lean `4.36.0` Core (Local CPU) | **15 / 15 theorems machine-checked** (`1.12 s`), **0 warnings**, **0 `sorryAx`**, standard axioms only | [`formal_lean4_verifier_core`](ledger/formal_lean4_verifier_core_617154dd9855.json) |
| **v1.1 Challenge #4: ZK Proof-of-Factorization (160b)** | **Air-Gapped Modal CPU (`block_network=True`)** | **Groth16 BN254** (`938` R1CS constraints, `1.54 s` prove): honest proof **PASS**, front-runner hijack / wrong-$N$ replay / trivial $1\cdot N$ **ALL REJECTED** | [`challenge_004_zk_groth16_factor_witness`](ledger/challenge_004_zk_groth16_factor_witness_18216e906663.json) |
| **v1.1 Challenge #4b: Live EVM `ecPairing` & Bounty Vault** | **Air-Gapped Modal Foundry Anvil (`chain-id 84532`)** | **`solc 0.8.24` (`228,690` gas verify, `314,954` gas claim):** **6 / 6 PASS** — front-runner reverted, genuine claimant paid exact `0.01 ETH`, double-claim reverted | [`challenge_004_evm_bounty_vault_audit`](ledger/challenge_004_evm_bounty_vault_audit_44e476f70d3c.json) |

---

## Formal Verification — Lean 4 Verifier & Payout Core (`v1.1`)

[`formal/NimbusVerifierCore.lean`](formal/NimbusVerifierCore.lean) machine-checks **15 theorems** in pure **Lean 4.36.0 core** (zero Mathlib, zero external dependencies, zero warnings, zero `sorryAx`, verified strictly under `[propext, Classical.choice, Quot.sound]` in `1.12 s` via [`formal/verify_lean_core.py`](formal/verify_lean_core.py)):

| Domain | Machine-Checked Theorems | Core Property Certified |
| :--- | :--- | :--- |
| **256-Bit Montgomery CIOS & Hensel Lifting** (8 theorems) | `newton_hensel_lift`, `odd_inv_mod2`, `mont_step_divisible`, `mont_step_congruence`, `mont_cios_4limb_congruence`, `mont_cios_upper_bound`, `mont_cond_sub_exact`, `mont_roundtrip_exact` | Quadratic Hensel lift (`mod 2 → 2^64`), exact 4-limb CIOS reduction (`t4·R ≡ a·b mod N`), strict `< 2N` bound proving **at most one** conditional subtraction reaches `[0, N)`, and exact Montgomery roundtrip. |
| **Failure-Positive Payout Conservation & Anti-Spam** (6 theorems) | `unverified_earns_zero`, `jury_rejected_earns_zero`, `nimbus_score_monotone`, `sum_scaled_conservation`, `payout_pool_solvency`, `payout_rounding_dust_lt_contributors` | Unverified claims (`V = 0`) and jury-rejected spam (`J = 0`) earn strictly `0`; integer-floor payouts satisfy $\sum \lfloor P\cdot s_i / D \rfloor \le P$ (pool can **never** be overdrawn) with total rounding dust strictly $\le k$ base units for $k$ contributors. |
| **NP-Witness Factorization Soundness** (1 theorem) | `factor_witness_sound` | Any witness `(p, q)` with `1 < p`, `1 < q`, `p * q = N` certifies `1 < p < N`, `1 < q < N`, `p ∣ N`, and `q ∣ N`. |

### What Lean Proves vs. Does Not Prove (Explicit Scope Boundary)

- **What Lean Proves:** The exact algebraic correctness of the 4-limb CIOS reduction, Hensel lifting, single-subtraction upper bound, integer-floor payout solvency/dust bounds, anti-spam zero gates, and NP-witness factorization soundness as stated in `formal/NimbusVerifierCore.lean`.
- **What Lean Does NOT Prove:** Absence of CUDA C++ memory/pointer bugs, PTX compiler miscompilation, or hardware bit-flips in `compute/nimbus_hp_math.cuh` / `nimbus_hp_kernels.cu` (tested empirically by `compute/verify_and_benchmark.py`); economic equilibrium, juror honesty, or social Sybil resistance; asymptotic factoring complexity (`SIQS`, `ECM`, `GNFS`); or cryptographic soundness of external zkSNARK/zkVM circuits.

---

## Zero-Knowledge Witness Prototype — Front-Run-Proof Bounty Claims (`v1.1`)

To prevent mempool front-runners from stealing factoring witnesses submitted to Nimbus bounties, [`zk/`](zk/) ships **both** a live-verified Groth16 BN254 circuit and an SP1 RISC-V 256-bit Rust guest blueprint:

1. **Live Groth16 BN254 Circuit ([`zk/nimbus_factor_160.circom`](zk/nimbus_factor_160.circom) + [`zk/modal_groth16_factor.py`](zk/modal_groth16_factor.py)):**
   - Proves knowledge of private `(p, q, salt)` with `Num2Bits(120)` range checks on `p`, `q`, `p - 2`, and `q - 2` (forcing $2 \le p, q < 2^{120}$ so $p \cdot q < 2^{240} < r_{\text{BN254}}$ — sealing both trivial $1 \cdot N$ cheats and field wraparound), `p * q === N`, and `commitment === Poseidon(4)([claimant, p, q, salt])`.
   - **Live Air-Gapped Modal Audit (`block_network=True`, Circom `2.1.9` + `snarkjs 0.7.4`):** Compiled to **`938` R1CS constraints**, proved Challenge #3's actual 160-bit balanced semiprime in **`1.54 s`** (`223 ms` witness, `1.06 s` CLI verify) without exposing `(p, q, salt)` in [`zk/proof_160b_challenge3.json`](zk/proof_160b_challenge3.json) or [`zk/public_160b_challenge3.json`](zk/public_160b_challenge3.json), and exported the on-chain verifier [`zk/NimbusFactorVerifier.sol`](zk/NimbusFactorVerifier.sol).
   - **Adversarial Audit (`4 / 4` Passed):** Honest proof accepted (`OK!`); front-runner swapping `claimant` address rejected (`INVALID`); replay against `N + 2` rejected (`INVALID`); trivial `1 * N` witness rejected at circuit constraint generation.
   - **Live EVM `ecPairing` & Bounty Escrow Audit ([`zk/NimbusBountyVault.sol`](zk/NimbusBountyVault.sol) + [`zk/modal_evm_verify.py`](zk/modal_evm_verify.py)):** Compiled with `solc 0.8.24` (`evmVersion: paris`, optimizer 200 runs) and executed on Foundry Anvil (`chain-id 84532`, Base Sepolia OP-Stack simulation): `Groth16Verifier.verifyProof` verified Challenge #3's real proof in **`228,690` gas** (`claimBounty` tx: **`314,954` gas**), reverted the front-runner (`0xdead...beef`), paid the exact `0.01 ETH` escrow to the genuine claimant, and reverted double-claim replay (**`6 / 6` PASS**). Ready for one-command Base Sepolia deployment via [`zk/deploy_base_sepolia.py`](zk/deploy_base_sepolia.py).
   - *Setup Scope Note:* This prototype runs a local deterministic Powers-of-Tau ceremony for reproducible auditing; production mainnet bounty deployments should use a public multi-party ceremony (e.g., Perpetual Powers of Tau / Hermez) or a universal zkVM verifier key.
2. **SP1 RISC-V zkVM 256-Bit Rust Guest ([`zk/sp1_factor_witness/`](zk/sp1_factor_witness/)):**
   - Reference `sp1-zkvm` Rust guest ([`program/src/main.rs`](zk/sp1_factor_witness/program/src/main.rs)) generalizing the witness verifier to arbitrary **256-bit+** moduli (`[u64; 4]` wide multiplication with zero overflow + SP1 SHA-256 precompile claimant binding) without circuit-specific ceremonies.

---

## Cryptographic Provenance & On-Chain Genesis

| Artifact | Location / Identifier | `SHA-256` Digest |
| :--- | :--- | :--- |
| **Zenodo Citable DOI** | [`10.5281/zenodo.25308315`](https://doi.org/10.5281/zenodo.25308315) | `b7a2913d2638e7c293a35e0edea5392206cbf2c2bcf280da02d8c473415070f2` (`v1.0.0` zip) |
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

### Air-Gapped Multi-GPU Cloud Burst, Live ZK Prover & EVM Audit (Modal)
```powershell
pip install modal
modal setup
modal run compute\modal_hp_burst.py --b1 100000 --curves-per-shard 4096 --shards 4 --gpu H100
modal run zk\modal_groth16_factor.py
modal run zk\modal_evm_verify.py
```

### Base Sepolia Testnet Deployment (`Chain ID 84532`)
```powershell
pip install web3
$env:BASE_SEPOLIA_PRIVATE_KEY = "0x<your-testnet-private-key>"
python zk\deploy_base_sepolia.py
```

### Lean 4 Formal Core Verification (Pure Lean 4.36 Core)
```powershell
python formal\verify_lean_core.py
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
├── formal/
│   ├── NimbusVerifierCore.lean          # 15 Lean 4.36 theorems (256b CIOS, Payout Conservation, NP Witness)
│   └── verify_lean_core.py              # Reproducible Lean 4 kernel checker + Vault receipt logger
├── zk/
│   ├── nimbus_factor_160.circom         # Front-run-proof Groth16 BN254 Circom circuit (938 constraints)
│   ├── modal_groth16_factor.py          # Air-gapped Modal prover, verifier & 4-test adversarial audit
│   ├── NimbusFactorVerifier.sol         # Exported BN254 Groth16 Solidity verifier contract
│   ├── NimbusBountyVault.sol            # Front-run-proof ETH bounty escrow (binds msg.sender == claimant)
│   ├── modal_evm_verify.py              # Air-gapped solc 0.8.24 + Foundry Anvil ecPairing EVM audit
│   ├── deploy_base_sepolia.py           # One-command Base Sepolia (chain 84532) deployment script
│   ├── compiled_artifacts.json          # Pre-audited solc 0.8.24 ABI + bytecode for Base Sepolia
│   ├── challenge3_solidity_calldata.json# Verified Solidity calldata (Fp2-swapped G2) for Challenge #3
│   ├── proof_160b_challenge3.json       # Verified Groth16 proof for Challenge #3 (160-bit semiprime)
│   ├── public_160b_challenge3.json      # Public signals [commitment, N, claimant] (zero factor leakage)
│   ├── verification_key.json            # Groth16 verification key
│   ├── zk_audit_report.json             # Canonical timing, R1CS & adversarial audit report
│   └── sp1_factor_witness/              # SP1 RISC-V zkVM 256-bit Rust guest blueprint
└── ledger/                              # Append-only SHA-256 Vault of Radiance receipts
```

---

## Citation

```bibtex
@software{arrancarcero_2026_project_nimbus,
  author       = {Arran (arrancarcero)},
  title        = {{Project Nimbus (v1.1): Where More Failure Is One's Success — Lean 4 Formal Verifier Core, Front-Run-Proof Groth16/SP1 ZK Witness, 256-Bit/106-Bit GPU Compute Core, and Vault of Radiance Ledger}},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  version      = {1.1.0},
  doi          = {10.5281/zenodo.25308315},
  url          = {https://doi.org/10.5281/zenodo.25308315}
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
