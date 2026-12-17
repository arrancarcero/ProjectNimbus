// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title Project Nimbus v1.1 — Front-Run-Proof ZK Factorization Bounty Vault
/// @notice Wraps the BN254 Groth16 verifier (`zk/NimbusFactorVerifier.sol`) so contributors
///         can claim factoring bounties on Base Sepolia / EVM without exposing secret
///         factors (p, q) or getting front-run in the public mempool.
/// @dev    On-chain enforcement binds `pubSignals[2] == uint256(uint160(msg.sender))`.
///         If a mempool attacker copies the proof calldata and submits from another address,
///         `msg.sender` changes, breaking the Groth16 pairing verification immediately.
///
///         Signature — Visigoth Horizon Vigil ("Where more failure is one's success.")
interface IGroth16FactorVerifier {
    function verifyProof(
        uint256[2] calldata _pA,
        uint256[2][2] calldata _pB,
        uint256[2] calldata _pC,
        uint256[3] calldata _pubSignals
    ) external view returns (bool);
}

contract NimbusBountyVault {
    /// @notice Upper bound on supported moduli for the 120-bit-factor BN254 circuit (2^240).
    uint256 public constant MAX_MODULUS = 1 << 240;

    IGroth16FactorVerifier public immutable verifier;
    uint256 public nextBountyId;

    struct Bounty {
        address sponsor;
        uint256 modulusN;
        uint256 rewardWei;
        bool claimed;
        address winner;
        uint256 commitment;
    }

    mapping(uint256 => Bounty) public bounties;
    mapping(uint256 => bool) public usedCommitments;

    event BountyCreated(
        uint256 indexed bountyId,
        address indexed sponsor,
        uint256 modulusN,
        uint256 rewardWei
    );

    event BountyClaimed(
        uint256 indexed bountyId,
        uint256 modulusN,
        address indexed claimant,
        uint256 commitment,
        uint256 rewardWei
    );

    error ZeroVerifierAddress();
    error InvalidModulus();
    error ZeroBountyReward();
    error BountyNotFound();
    error BountyAlreadyClaimed();
    error CommitmentAlreadyUsed();
    error InvalidZKProof();
    error PayoutTransferFailed();

    constructor(address _verifier) {
        if (_verifier == address(0)) revert ZeroVerifierAddress();
        verifier = IGroth16FactorVerifier(_verifier);
    }

    /// @notice Post a new ETH bounty for factoring `modulusN` (< 2^240).
    function createBounty(uint256 modulusN) external payable returns (uint256 bountyId) {
        if (modulusN < 4 || modulusN >= MAX_MODULUS) revert InvalidModulus();
        if (msg.value == 0) revert ZeroBountyReward();

        bountyId = nextBountyId++;
        bounties[bountyId] = Bounty({
            sponsor: msg.sender,
            modulusN: modulusN,
            rewardWei: msg.value,
            claimed: false,
            winner: address(0),
            commitment: 0
        });

        emit BountyCreated(bountyId, msg.sender, modulusN, msg.value);
    }

    /// @notice Claim an open bounty using a Groth16 BN254 proof bound to `msg.sender`.
    /// @dev    `pubSignals` order matches `zk/nimbus_factor_160.circom`:
    ///         [0] = Poseidon(claimant, p, q, salt) commitment
    ///         [1] = public challenge modulus N
    ///         [2] = uint160(msg.sender) claimant address
    function claimBounty(
        uint256 bountyId,
        uint256[2] calldata pA,
        uint256[2][2] calldata pB,
        uint256[2] calldata pC,
        uint256 commitment
    ) external {
        Bounty storage b = bounties[bountyId];
        if (b.sponsor == address(0)) revert BountyNotFound();
        if (b.claimed) revert BountyAlreadyClaimed();
        if (usedCommitments[commitment]) revert CommitmentAlreadyUsed();

        uint256[3] memory pubSignals = [
            commitment,
            b.modulusN,
            uint256(uint160(msg.sender))
        ];

        bool ok = verifier.verifyProof(pA, pB, pC, pubSignals);
        if (!ok) revert InvalidZKProof();

        // Checks-Effects-Interactions
        b.claimed = true;
        b.winner = msg.sender;
        b.commitment = commitment;
        usedCommitments[commitment] = true;

        uint256 payout = b.rewardWei;
        emit BountyClaimed(bountyId, b.modulusN, msg.sender, commitment, payout);

        (bool sent, ) = payable(msg.sender).call{value: payout}("");
        if (!sent) revert PayoutTransferFailed();
    }

    /// @notice View helper to verify a proof for any `(claimant, modulusN, commitment)` tuple.
    function verifyWitnessForAddress(
        address claimant,
        uint256 modulusN,
        uint256 commitment,
        uint256[2] calldata pA,
        uint256[2][2] calldata pB,
        uint256[2] calldata pC
    ) external view returns (bool) {
        uint256[3] memory pubSignals = [
            commitment,
            modulusN,
            uint256(uint160(claimant))
        ];
        return verifier.verifyProof(pA, pB, pC, pubSignals);
    }
}
