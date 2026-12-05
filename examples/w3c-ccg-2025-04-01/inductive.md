# W3C Credentials Community Group — Identity in AT Protocol (2025-04-01, Inductive)

## Summary

The weekly community call reviewed active Verifiable Credentials 2.0 standardization milestones and examined AT Protocol's decentralized identity architecture (`did:web`, `did:plc`, and domain handles). Key takeaways cover concrete decentralization steps for the PLC directory, leaving space for `did:plc` in the upcoming W3C DID charter without forcing premature lock-in, and open technical questions on `did:webvh` interoperability and long-term funding.

## Discussion

### 1. Active standardization ballots and working calls

Seven Verifiable Credentials 2.0 specifications are open for global standardization voting through mid-April and require member participation. As those specifications finish, incubated community items—including VC barcodes for physical IDs and Verifiable Issuers and Verifiers—are queued for transition to the working group via the weekly promotion call, alongside ongoing security review, post-quantum signatures, and unlinkability work on Data Integrity.

### 2. Core design requirements for social-scale decentralized identity

Supporting tens to hundreds of millions of accounts with seamless provider migration requires putting a persistent DID in the authority slot of content URIs (`at://`) while keeping human-readable usernames separate as bidirectionally verified domain handles (via DNS TXT or HTTPS `.well-known`).

Any candidate DID method for this workload must satisfy four constraints: **fast permissionless resolution without heavy blockchain nodes, marginal cost of at most pennies per user per year, key rotation without mandatory upfront wallets, and strict identifier permanence** (no redirects or merges). `did:plc` currently serves roughly 30 million accounts under these rules; IDN handle support remains deferred until a rendering security policy audit is completed, and manual redactions of abusive/bogus directory payloads are logged publicly with rationale.

### 3. Addressing single-directory centralization in `did:plc`

Although the PLC directory holds no private keys and cannot forge handles or hosting locations, operating a single directory still creates censorship, rollback, timestamp-race, and rate-limiting risks.

Two concrete mitigations are planned for 2025: ==spinning out PLC directory ownership and operation into an independent legal entity (likely outside the United States) on a path toward a foundation or consortium, and layering modern transparency logs over the live operation stream==. Transparency logs provide verifiable tamper evidence without breaking existing client verification. Parallel roadmap items include app-agnostic Personal Data Server account management, dynamic-client OAuth rollout, bringing suitable protocol layers to the IETF, and evaluating UCANs, FedCM, and optional DNSSEC.

### 4. W3C DID standardization timing

The upcoming W3C DID working group charter excludes blockchain-based methods and aims to standardize a lightweight decentralized method alongside `did:key` and `did:web`. Standardizing `did:plc` immediately is premature: 30 million live accounts require strict backwards compatibility, whereas potential hardening changes (such as longer identifiers against collision attacks) may warrant a future v2.

The agreed approach is to **keep the W3C DID charter open to adopting `did:plc` or a v2 in roughly a year** once both sides are ready, rather than rushing a four-month freeze. No proprietary IP claim blocks open standardization or independent operation.

### 5. `did:webvh` interoperability gap

`did:webvh` (currently v0.6) shares goals with `did:plc` around portability and verifiable history, but embeds a mutable domain inside the DID. Mutable identifiers complicate indexing and aggregation when URIs treat the DID as an invariant key.

Two paths remain open: wait to see whether `did:webvh` v1.0 cleanly separates invariant roots from mutable hosts, or expose a directory-level translation layer from `did:plc` to `did:webvh` on demand. Formal W3C standardization of any method would provide a strong adoption signal even where trade-offs exist.

### 6. Cost structure, sustainability, and multi-operator models

Unlike DNS-backed handles, the PLC directory lacks a built-in funding mechanism. **Raw cloud compute costs are under $1,000/month** (potentially ~$100/month on leaner hosting at thousands to tens of thousands of reads per second), ==but security engineering and 24/7 on-call operations dominate actual cost==.

A stakeholder-subsidized consortium model (comparable to Let's Encrypt) appears plausible given low infrastructure costs, though long-term viability remains unproven. Multi-directory operation would keep submissions permissionless (similar to open DNS resolvers), while proposals for lightweight witness nodes face unresolved privacy and surveillance concerns that require further design review.

## Next steps

**Standards ballot:** Ensure eligible members vote on the seven Verifiable Credentials 2.0 specifications (members, by mid-April 2025).

**Incubation and security calls:** Run the weekly work-item promotion call (VC barcodes, Verifiable Issuers and Verifiers) and Data Integrity security/post-quantum review call (working group contributors, April 2 and April 4, 2025).

**DID charter drafting:** Keep charter scope flexible enough to incorporate `did:plc` (or v2) and transparency-log-backed methods in roughly 12 months (charter drafting team, upcoming charter cycle).

**Directory decentralization and protocol outreach:** Execute the PLC legal spin-out, deploy transparency logs, ship app-agnostic PDS account management, and initiate IETF engagement for applicable protocol layers (protocol engineering team, 2025).

**Slides distribution:** Post the presentation deck link to the community mailing list (presenter/chairs, TBD).

**To confirm:** Legal jurisdiction and funding structure for the spun-out PLC entity; whether `did:webvh` v1.0 or a translation layer can resolve identifier-mutability friction; witness-node privacy and surveillance trade-offs (further discussion scheduled at next week's IIW).
