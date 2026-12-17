pragma circom 2.1.6;

/*
 * Project Nimbus v1.1 — Front-Run-Proof Zero-Knowledge Proof of Factorization
 * Protocol  : Vault of Radiance (Groth16 over BN254)
 * Signature : Visigoth Horizon Vigil — "Where more failure is one's success."
 *
 * Proves knowledge of non-trivial secret integer factors (p, q) such that:
 *   1. 2 <= p < 2^120  and  2 <= q < 2^120   (rules out trivial 1*N AND BN254 wraparound)
 *   2. p * q === N                           (exact factorization over Z, since p*q < 2^240 < r_BN254)
 *   3. commitment === Poseidon(claimant, p, q, salt)
 *
 * Security property:
 *   - Witness privacy: p, q, salt are private inputs; only [commitment, N, claimant] are public.
 *   - Anti-front-running: `claimant` (160-bit EVM address) is constrained both by Num2Bits(160)
 *     and as input[0] of Poseidon(4), so any mempool attacker swapping `claimant` breaks the
 *     Groth16 pairing equation immediately.
 */

include "circomlib/circuits/bitify.circom";
include "circomlib/circuits/poseidon.circom";

template NimbusFactorWitness(FACTOR_BITS) {
    // Private witness (never revealed on-chain or in public receipts)
    signal input p;
    signal input q;
    signal input salt;

    // Public inputs (checked by on-chain Solidity verifier & Vault of Radiance)
    signal input N;
    signal input claimant;

    // Public output binding witness to claimant without leaking p, q
    signal output commitment;

    // 1. Range checks preventing BN254 scalar field overflow:
    //    For FACTOR_BITS = 120, p * q < 2^240 < r_BN254 (~2^253.6),
    //    so modular multiplication in F_r equals exact integer multiplication in Z.
    component pBits = Num2Bits(FACTOR_BITS);
    pBits.in <== p;

    component qBits = Num2Bits(FACTOR_BITS);
    qBits.in <== q;

    // 2. Non-triviality checks: 2 <= p and 2 <= q.
    //    If p in {0, 1}, then p - 2 wraps to r_BN254 - 2 or r_BN254 - 1 >> 2^120,
    //    making Num2Bits(120) unsatisfiable.
    component pMin2 = Num2Bits(FACTOR_BITS);
    pMin2.in <== p - 2;

    component qMin2 = Num2Bits(FACTOR_BITS);
    qMin2.in <== q - 2;

    // 3. Validate claimant as a 160-bit Ethereum/Base address
    component claimantBits = Num2Bits(160);
    claimantBits.in <== claimant;

    // 4. Exact integer factorization constraint
    p * q === N;

    // 5. Cryptographic claimant-bound witness commitment (anti-front-running)
    component hasher = Poseidon(4);
    hasher.inputs[0] <== claimant;
    hasher.inputs[1] <== p;
    hasher.inputs[2] <== q;
    hasher.inputs[3] <== salt;

    commitment <== hasher.out;
}

// Instantiate for balanced semiprimes up to 240 bits (covers Challenge #1 128b,
// Challenge #1 144b, and Challenge #3 160b balanced semiprime on BN254).
component main {public [N, claimant]} = NimbusFactorWitness(120);
