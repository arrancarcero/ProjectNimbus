//! Project Nimbus v1.1 — SP1 RISC-V zkVM 256-Bit Factorization Witness Guest
//!
//! Proves knowledge of non-trivial secret 256-bit factors `(p, q)` such that:
//!   1. `p > 1` and `q > 1`
//!   2. `p * q == N` with **zero overflow** above 256 bits (`high_256 == [0; 4]`)
//!   3. `commitment == SHA256("NIMBUS_FACTOR_V1" || claimant || p || q || salt)`
//!
//! Why SP1 complements the Groth16 Circom BN254 circuit (`zk/nimbus_factor_160.circom`):
//!   - Circom BN254 has a ~253.6-bit scalar field, so single-field multiplication tops out
//!     at ~240-bit moduli without multi-limb BigInt circuits.
//!   - This SP1 RISC-V guest natively verifies arbitrary 256-bit (and easily 512/1024-bit)
//!     factorizations using exact schoolbook `u128` limb multiplication, while using SP1's
//!     hardware-accelerated SHA-256 precompile for claimant commitment binding.
//!   - SP1 wraps the STARK execution proof into a ~260-byte Groth16 SNARK for on-chain
//!     bounty verification (~270k gas on Ethereum / Base).
//!
//! Signature — Visigoth Horizon Vigil ("Where more failure is one's success.")

#![no_main]
sp1_zkvm::entrypoint!(main);

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

/// Little-endian 4-limb unsigned 256-bit integer (matching `nimbus_hp_math.cuh`).
type U256 = [u64; 4];

#[derive(Serialize, Deserialize)]
struct PrivateWitness {
    p: U256,
    q: U256,
    salt: [u8; 32],
}

#[derive(Serialize, Deserialize)]
struct PublicClaim {
    n_modulus: U256,
    claimant: [u8; 20],
    commitment: [u8; 32],
}

/// Returns true iff `x > 1`.
fn is_gt_one(x: &U256) -> bool {
    x[1] != 0 || x[2] != 0 || x[3] != 0 || x[0] > 1
}

/// Exact 256x256 -> 512-bit unsigned schoolbook multiplication (little-endian 64-bit limbs).
fn mul_256_wide(a: &U256, b: &U256) -> [u64; 8] {
    let mut out = [0u64; 8];
    for i in 0..4 {
        let mut carry: u128 = 0;
        for j in 0..4 {
            let prod = (a[i] as u128) * (b[j] as u128) + (out[i + j] as u128) + carry;
            out[i + j] = prod as u64;
            carry = prod >> 64;
        }
        out[i + 4] = carry as u64;
    }
    out
}

fn u256_to_le_bytes(x: &U256) -> [u8; 32] {
    let mut out = [0u8; 32];
    for i in 0..4 {
        out[i * 8..(i + 1) * 8].copy_from_slice(&x[i].to_le_bytes());
    }
    out
}

pub fn main() {
    // 1. Read public modulus N and claimant EVM address
    let n_modulus: U256 = sp1_zkvm::io::read();
    let claimant: [u8; 20] = sp1_zkvm::io::read();

    // 2. Read private witness (p, q, salt) — never committed to public output!
    let witness: PrivateWitness = sp1_zkvm::io::read();

    // 3. Enforce non-trivial factors (reject 0 * N and 1 * N)
    assert!(is_gt_one(&witness.p), "factor p must be > 1");
    assert!(is_gt_one(&witness.q), "factor q must be > 1");

    // 4. Enforce exact integer product p * q == N with zero upper-256-bit overflow
    let prod = mul_256_wide(&witness.p, &witness.q);
    assert_eq!(prod[4], 0, "product overflowed 256 bits (limb 4)");
    assert_eq!(prod[5], 0, "product overflowed 256 bits (limb 5)");
    assert_eq!(prod[6], 0, "product overflowed 256 bits (limb 6)");
    assert_eq!(prod[7], 0, "product overflowed 256 bits (limb 7)");
    assert_eq!(
        [prod[0], prod[1], prod[2], prod[3]],
        n_modulus,
        "p * q != N"
    );

    // 5. Compute front-run-proof claimant commitment (invokes SP1 SHA-256 precompile)
    let mut hasher = Sha256::new();
    hasher.update(b"NIMBUS_FACTOR_V1");
    hasher.update(claimant);
    hasher.update(u256_to_le_bytes(&witness.p));
    hasher.update(u256_to_le_bytes(&witness.q));
    hasher.update(witness.salt);
    let commitment: [u8; 32] = hasher.finalize().into();

    // 6. Commit ONLY public claim (N, claimant, commitment) into the zkVM proof journal
    let claim = PublicClaim {
        n_modulus,
        claimant,
        commitment,
    };
    sp1_zkvm::io::commit(&claim);
}
