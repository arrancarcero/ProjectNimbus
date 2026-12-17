# Project Nimbus v1.1 — SP1 RISC-V zkVM 256-Bit Factorization Witness

> **Status:** Reference Rust guest blueprint for 256-bit+ moduli (complements the live-verified Groth16 BN254 circuit in [`../nimbus_factor_160.circom`](../nimbus_factor_160.circom)).

## Why Project Nimbus Pairs Groth16 Circom with SP1 RISC-V

| Dimension | Circom + Groth16 BN254 (`zk/nimbus_factor_160.circom`) | SP1 RISC-V zkVM (`zk/sp1_factor_witness/`) |
|---|---|---|
| **Max modulus without BigInt emulation** | Up to **240-bit** balanced semiprimes (`p, q < 2^120`, `p*q < 2^240 < r_BN254`) | **Arbitrary width** (`256-bit`, `512-bit`, `1024-bit` via standard Rust `u64` limbs) |
| **Proving speed (CPU)** | Sub-second (`< 1 s` on 4 vCPUs, ~900 R1CS constraints) | Seconds for STARK + ~10–30 s for Groth16 wrapper (GPU/network prover) |
| **Trusted setup** | Circuit-specific Phase 2 ceremony (or Hermez ptau + per-circuit zkey) | Universal SP1 verifier key (no new circuit ceremony when changing bit-width!) |
| **Hash commitment** | Poseidon(4) (SNARK-friendly, ~300 constraints) | SHA-256 via SP1 precompile (native EVM / Vault ledger hash compatibility) |
| **Anti-front-running** | `claimant` bound inside `Num2Bits(160)` + `Poseidon(4)` | `claimant` bound inside `SHA256` + committed to SP1 public proof journal |
| **Best fit in Nimbus** | Challenges #1–#3 (128b, 144b, 160b, up to 240b) | Future 256-bit+ RSA/semiprime challenges & complex multi-step verifier replays |

## Building & Proving (Requires Rust + Succinct `cargo-prove`)

```bash
# Install SP1 toolchain (Linux / WSL2 / macOS)
curl -L https://sp1up.succinct.xyz | bash
sp1up

# Compile the RISC-V ELF guest
cd zk/sp1_factor_witness/program
cargo prove build
```

Then invoke the compiled ELF from an SP1 host script (`ProverClient::from_env().prove(&pk, &stdin).groth16().run()`) passing `(n_modulus, claimant, PrivateWitness { p, q, salt })` via `SP1Stdin`. The resulting Groth16 proof commits strictly `(n_modulus, claimant, commitment)` to the public journal without leaking `(p, q, salt)`.

---
*Signature — Visigoth Horizon Vigil*
