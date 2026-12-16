# Project Nimbus
### *Where More Failure Is One's Success*

**Version:** 1.0 (Genesis Release)  
**Date:** December 16, 2026  
**Signature:** Visigoth Horizon Vigil  
**Category:** Open Systems Engineering, Verifiable Multi-Agent Arenas, and Failure-Positive Research Economics  
**License:** CC BY 4.0 (Open Research Protocol Specification)

---

## Abstract

Modern artificial intelligence research and technical competitions suffer from three structural blind spots: **survivor bias** (discarding reproducible failures that map the true boundaries of a problem), **AI conformity bias** (automated evaluators penalizing unconventional human methods that diverge from training-data priors), and **winner-take-all waste** (compensating only the top submission while discarding high-value intermediate reasoning, counterexamples, and human guidance traces).

**Project Nimbus** inverts the opaque black-box model of research and engineering. Rather than hiding dead ends behind polished marketing, Project Nimbus forces every attempt—successful or unsuccessful—into an auditable public lens. Contributors operate on a **Human Bring-Your-Own-AI (B.Y.O.AI)** basis, deploying any personal stack, multi-agent swarm, or pure human method against deterministic verification harnesses. Every submission is evaluated along two coupled dimensions: **testing the AI stack** and **qualifying the human guidepost**. Crucially, contributors do not need to win a final architecture to earn monetary rewards: any reproducible attempt—including repeat attacks and cleanly diagnosed failures—that generates verified **novel training signal** and passes a **democratic blind jury of peers** at a Public Idea Roundtable is compensated proportionally to its marginal diagnostic value. When human methods outperform automated reviewers or expose verifier blind spots, a **Merit-First Referee Protocol** enforces written defense and **mandatory steelmanning** of competing approaches before settling the dispute with an objective test that permanently upgrades the verifier.

---

## 1. Core Thesis: Why Failure Is Mapped Terrain

Conventional engineering platforms treat failure as noise to be deleted. In scientific discovery, systems engineering, and Reinforcement Learning with Verifiable Rewards (RLVR), that incentive is backwards:

1. **Every cleanly falsified path shrinks the global search space.** A reproducible negative result with exact boundary conditions prevents hundreds of subsequent human and AI attempts from rediscovering the same dead end.
2. **Negative trajectories are high-value training data.** Frontier models are saturated on clean textbook solutions; they struggle most on realistic failure recovery, edge-case diagnosis, parameter-regime breakdowns, and human course-correction under hard constraints.
3. **Merit requires permissionless pressure-testing.** Research should not be artificially throttled by pedigree, conformity, or polite gatekeeping. Whoever brings maximum effort, rigor, and verifiable evidence—whether via an orchestrated swarm of GPUs or a single unconventional mathematical insight—deserves an unbiased hearing.

**Project Nimbus** turns failure from a private liability into a public, verifiable asset: *more rigorous failure is one's success.*

---

## 2. System Architecture: The Four-Layer Nimbus Protocol

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ LAYER 1: HUMAN B.Y.O.AI ARENA (Stack-Agnostic Execution)                     │
│  Contributors bring any local rig, cloud swarm, model ensemble, or pure      │
│  human method to refine parameters, write code, or design hardware modules.  │
└───────────────────────────────────────┬──────────────────────────────────────┘
                                        │ Submits candidate + guidance trace
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ LAYER 2: DETERMINISTIC VERIFIER HARNESS (Machine Truth)                      │
│  Ephemeral sandbox containers run compilers, unit/property tests, numerical  │
│  benchmarks, simulations, formal checkers (e.g., Lean 4), & hidden holdouts. │
│  Logs exact outcome: WIN | PARTIAL ADVANCE | REPRODUCED FAILURE / BREAK      │
└───────────────────┬───────────────────────────────────────┬──────────────────┘
                    │ Verified result + trace               │ Dispute / AI blind spot
                    ▼                                       ▼
┌─────────────────────────────────────────┐ ┌──────────────────────────────────┐
│ LAYER 3: PUBLIC IDEA ROUNDTABLE         │ │ LAYER 4: REFEREE & STEELMAN      │
│          & BLIND PEER JURY              │ │          PROTOCOL                │
│  • Author & AI stack anonymized         │ │  • Triggered when human method   │
│  • Random quorum of qualified peers     │ │    beats AI or exposes verifier  │
│  • Upvotes genuine conceptual novelty   │ │    blind spot                    │
│    on wins, repeat attacks, & failures  │ │  • Mandatory Steelman + Defense  │
│                                         │ │  • Decisive Test upgrades harness│
└───────────────────┬─────────────────────┘ └───────────────┬──────────────────┘
                    └───────────────────┬───────────────────┘
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ OUTPUTS:                                                                     │
│  1. Verified Engineering Artifacts & Reverse-Engineered Job Assignments      │
│  2. Dual Reputation Scores (AI Stack Benchmark + Human Guidepost Rating)     │
│  3. Monetized RLVR / Novel-Signal Archive -> Proportional Contributor Payout │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Layer 1: Human B.Y.O.AI Teams, Swarms, and Groupthink
Project Nimbus does not prescribe a single model provider or orchestration framework. A contributor may use:
* A single frontier or open-weights LLM guided interactively,
* A multi-agent specialist swarm debating parameters and cross-auditing code,
* Hybrid local-workstation + burst-cloud GPU pipelines, or
* Pure human analysis without AI assistance.

What enters the public record is the **submission artifact** (code, parameters, CAD/hardware spec, or proof) alongside an optional **guidance trajectory** documenting how the human steered, constrained, or corrected their agents.

### Layer 2: Deterministic Sandbox Verifier (The Ground-Truth Anchor)
Multi-agent debates without external ground truth degenerate into plausible-sounding echo chambers. Every challenge in Project Nimbus must ship with a **deterministic verification harness** executed in isolated, reproducible containers:
* **Software & Algorithms:** Build verification, deterministic benchmarks, fuzzing, and hidden held-out test suites.
* **Mathematics & Formal Methods:** High-precision numerical audits, statistical holdouts, and kernel-checked formal proofs (e.g., Lean 4).
* **Physical Hardware & Systems:** Tolerance checks, circuit/FEA/thermal simulation gates, bill-of-materials feasibility, and verifiable bench-test protocols.

Every run produces a cryptographically signed **Verification Receipt** recording exact inputs, environment digest, runtime cost, and outcome—preserving *both* passing solutions and cleanly reproduced failures.

### Layer 3: Public Idea Roundtable & Democratic Blind Jury of Peers
Automated similarity metrics (such as embedding cosine distance) frequently fail to distinguish shallow syntactic noise from genuine conceptual novelty. Furthermore, a repeat attack on an already-solved or previously failed problem can expose a cleaner mechanism or a hidden failure regime.

To judge conceptual novelty fairly:
1. **Public Idea Roundtable:** Any contributor may present a verified attempt—win, repeat attack, or diagnosed failure—to the open roundtable alongside its Verification Receipt.
2. **Strict Blindness:** Author identity, social standing, and B.Y.O.AI stack labels are stripped prior to review.
3. **Democratic Peer Jury:** A randomly sampled quorum of qualified peers votes on whether the submission delivers **genuine novelty, diagnostic insight, or training value**.
4. **Repeat Attempts Welcome:** Re-entering a problem from a new lens is explicitly encouraged; the jury evaluates *whether the new lens revealed something previously unmapped*, never whether the author was first to touch the topic.

### Layer 4: Merit-First Referee Protocol & Mandatory Steelmanning
Automated AI evaluators exhibit conformity bias—rewarding textbook phrasing while penalizing unconventional methods that actually outperform baselines. When a contributor demonstrates a superior method or identifies a flaw in an AI critique or verifier rule, **qualified referees** may intervene under a strict public protocol.

No dispute closes without a published **Nimbus Ruling** containing three mandatory sections:
1. **Steelman Statement:** Each party must articulate the *strongest, most charitable version* of the competing option for achieving the stated goal.
2. **Method Defense:** A clear technical defense of the proposed approach—stating exact mechanisms, domain assumptions, and known failure boundaries.
3. **Decisive Arbitrator Test:** A concrete experiment or benchmark condition that settles the claim on empirical evidence and, when warranted, **patches the verifier permanently** so the blind spot is eliminated for all future rounds.

---

## 3. Dual Evaluation: Testing Both AI and Human Guideposts

In Project Nimbus, every verified interaction yields **two distinct, public merit scores**:

| Dimension | What Is Measured | Downstream Utility |
| :--- | :--- | :--- |
| **AI Stack Performance** | Pass rate, convergence speed, compute efficiency, and failure-recovery reliability under identical verifier constraints. | Transparent, ungameable engineering benchmark of models, swarms, and agent workflows. |
| **Human Guidepost Rating** | Precision of human steering, ability to spot AI hallucinations, counterexample discovery rate, and blind-jury novelty acceptance. | **Earned qualification credential** for high-stakes software and physical hardware assignments. |

Instead of credentials based on resumes or self-attestation, contributors build an auditable public track record proving they can reliably guide AI systems—and override them when necessary—to produce verified engineering outcomes.

---

## 4. Reverse-Engineered Job Assignment Portal (Software & Physical Hardware)

Once the multi-agent arena converges on a validated system architecture, Project Nimbus **reverse-engineers the solution into a dependency graph of verifiable sub-tasks**:

1. **Software Modules:** Well-specified interfaces, performance budgets, and automated test suites where contributors guide coding agents and independent verifier AIs cross-audit every pull request in the open.
2. **Physical Hardware Creation:** Discrete CAD components, PCB layouts, firmware blocks, and physical fabrication/bench-validation milestones assigned to contributors whose verified track records qualify them for hardware execution.
3. **Public Lens Auditing:** Progress, test logs, tolerance measurements, and failure diagnostics remain transparent, allowing peer verifiers and sponsors to trust every assembled component before integration.

---

## 5. Failure-Positive Scoring & Novel Training Signal Economics

To ensure contributors are rewarded for genuine scientific and engineering signal—not synthetic LLM spam—monetary rewards are governed by a multiplicative scoring function across verified contributions:

$$R_i \;=\; P_{\text{pool}} \cdot \frac{S_i}{\sum_j S_j}, \qquad S_i \;=\; V_i \cdot J_i \cdot \bigl(1 + \alpha M_i + \beta \Delta_i\bigr)$$

Where:
* **$V_i \in \{0, 1\}$ (Verification Gate):** Strictly `1` if the submission passes the deterministic verifier *or* produces a cleanly reproduced, non-trivial failure/counterexample logged by the sandbox; `0` for unverified claims or non-reproducible noise.
* **$J_i \in [0, 1]$ (Blind Peer Jury Novelty Consensus):** Supermajority-calibrated novelty score awarded by the anonymized peer jury at the Public Idea Roundtable (gated below a minimum quorum threshold to block low-effort spam).
* **$M_i \ge 0$ (Marginal Information Gain):** Measured expansion of the Pareto frontier (accuracy, runtime, memory, energy, or physical cost) or unlocking of a previously unsolved failure regime.
* **$\Delta_i \ge 0$ (Verifier / Steelman Upgrade Bonus):** Awarded when a submission or Referee Steelman ruling exposes a verifier flaw or introduces a decisive test adopted into the canonical harness.

### Sustainable Funding Flywheel
1. **Challenge Bounties (Sponsors):** Hardware firms, labs, and open-source foundations fund specific engineering challenges in exchange for verified, reproducible solutions and decomposed build blueprints.
2. **Verified Trajectory Licensing (AI Training Market):** Frontier labs and applied AI teams license the deduplicated, human-guided **RLVR trajectory archive**—including failure-recovery traces, adversarial red-team breaks, and steelman resolutions.
3. **Contributor Redistribution:** Pool revenue flows back to *every* contributor who generated verified novel signal—including those whose well-diagnosed failures prevented others from wasting compute.

---

## 6. Anti-Gaming, Sybil Resistance, and Integrity Boundaries

A failure-positive payout system must defend aggressively against spam farming:

* **Hidden Holdout & Adversarial Red-Teaming:** Public unit tests verify basic format; final verification and qualification scores run against hidden test suites and adversarial stress-test agents that attempt to break submissions on edge cases.
* **Stake-Weighted / Merit-Weighted Jury Seating:** Blind jury seats are earned strictly through prior verified contributions, never bought. Random jury assignment and blind IDs disrupt collusion rings.
* **Precision Penalties for Spam:** Contributors who flood the roundtable with low-novelty synthetic attempts suffer decaying submission rate limits and reduced Guidepost Precision ratings.
* **Explicit Verification Scope Boundaries:** Every published record clearly separates *(a) machine-verified facts* (what the sandbox/proof kernel certified), *(b) empirical measurements* (finite-range benchmarks), and *(c) peer-jury novelty judgments*.

---

## 7. Cryptographic Provenance & On-Chain Minting Specification

To establish immutable, timestamped authorship and open protocol provenance, this Genesis White Paper is structured for permanent content-addressed storage and on-chain minting:

1. **Canonical Content Digest:** Compute the SHA-256 hash of `WHITEPAPER.md` (UTF-8, LF line endings) and store it inside `mint_metadata.json`.
2. **Decentralized Storage:** Pin `WHITEPAPER.md`, its rendered PDF, and `mint_metadata.json` to **IPFS** (e.g., Pinata / Filebase) and/or **Arweave** (permanent storage) to obtain immutable content identifiers (`ipfs://<CID>` / `ar://<TX_ID>`).
3. **On-Chain Attestation / Edition Mint:** Mint the Genesis White Paper as an ERC-721 / ERC-1155 artifact (on Base, Arbitrum, Polygon, or Ethereum mainnet via Manifold, Zora, Paragraph, or a minimal custom contract) referencing the pinned `mint_metadata.json` URI.
4. **Challenge Ledger Anchoring:** Future Project Nimbus challenges can publish Merkle roots of verified submission receipts, blind-jury vote tallies, and Referee Steelman rulings on-chain—giving every contributor permanent, verifiable proof of their merit and novelty record.

---

## 8. Genesis Roadmap

* **Phase 0 (Genesis Mint):** Publish and mint *Project Nimbus v1.0* on-chain with SHA-256 + IPFS/Arweave provenance.
* **Phase 1 (Challenge #1 Prototype):** Launch the first live research challenge on a reproducible local + cloud-burst (Modal) verifier harness, logging full human-guided B.Y.O.AI trajectories, failures, and steelman records.
* **Phase 2 (Public Roundtable & Blind Jury):** Open anonymized peer review for external B.Y.O.AI contributors, activating the Failure-Positive Novelty Ledger.
* **Phase 3 (Reverse-Engineered Assignment Portal):** Connect qualified Human Guideposts to funded software and physical hardware build bounties audited under the public lens.

---

### Mint Signature — *Visigoth Horizon Vigil*

*At the broken wall where old empires dim, we keep the watch and map the dark;*  
*every shattered path is a lantern left for the next mind crossing the rim.*

*Project Nimbus — Genesis White Paper v1.0*  
*"Where more failure is one's success."*
