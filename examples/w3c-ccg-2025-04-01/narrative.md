# W3C Credentials Community Group — Identity in AT Protocol (2025-04-01, Narrative)

## Summary

Harrison Tang chaired the weekly W3C CCG teleconference (based on the public automated transcript). After brief announcements from Manu Sporny on the Verifiable Credentials 2.0 vote and upcoming work-item calls, Bryan Newbold (Bluesky) presented AT Protocol's identity architecture (`did:web`, `did:plc`, domain handles, and decentralization roadmap), followed by an extended Q&A on W3C DID method standardization, interoperability with `did:webvh`, operating economics, and witness/federation models.

## Discussion

### 1. Community announcements and upcoming calls

Manu Sporny reported that seven Verifiable Credentials 2.0 specifications are currently open for global W3C standardization voting until mid-April, urging W3C members to vote. He also flagged two follow-up calls: the Wednesday CCG work-item promotion call (11:00 AM Eastern / 8:00 AM PT, covering VC barcodes for physical IDs and Verifiable Issuers and Verifiers with David Chadwick) and Friday's Data Integrity call (covering W3C security review, post-quantum signatures, and BBS unlinkability).

### 2. AT Protocol identity architecture and design constraints

Bryan Newbold framed Bluesky's architecture around "protocols over platforms" and **credible exit**—every layer (client app, moderation service, Personal Data Server) must be independently swappable without breaking social-graph links. To enable seamless account migration, AT Protocol puts a persistent account DID in the authority slot of `at://` URIs and resolves hosting locations dynamically.

Because the network targets tens to hundreds of millions of users, Newbold outlined four strict criteria for DID methods: fast permissionless resolution without heavy blockchain nodes, marginal cost of at most pennies per user per year (a $1/DID cost would be unaffordable), flexible key rotation without requiring wallets upfront, and strict permanence (no DID redirects or merges). AT Protocol currently supports `did:web` and its own method `did:plc` (now backing roughly **30 million accounts**).

For human-readable names, AT Protocol uses domain hostnames as handles, bidirectionally verified via DNS TXT or HTTPS `.well-known` plus the DID document's `alsoKnownAs` field. Newbold noted that internationalized domain names (IDNs) are not yet supported pending a security policy audit, and acknowledged past handle/directory incidents (such as an early `aws.com` handle issue, homograph impersonations like `googie.blog`, and bogus Base64 data stuffed into PLC operations). Every manual redaction from the live directory is publicly logged with justification.

### 3. `did:plc` threat model and decentralization roadmap

Newbold addressed criticism of the single PLC directory. Because the directory holds no private keys, it cannot forge hosting locations or handles, but it can still delete or revert operations, censor updates, manipulate recovery timestamps during key races (Aaron noted in chat that only racing updates from the DID's own keys can be reordered), or abuse rate limits.

To reduce centralization, Bluesky plans two concrete steps this year: ==spinning out PLC directory ownership and operation into a separate legal entity—likely outside the United States—as a path toward an independent foundation or consortium, and adding modern transparency logs on top of the operation stream==. Aaron suggested publishing the audit log directly as an AT Protocol repository. Newbold also previewed app-agnostic PDS account management, an upcoming OAuth rollout with dynamic client registration, taking parts of AT Protocol to the IETF this year, and exploratory interest in UCANs, FedCM, and DNSSEC (hesitant to mandate DNSSEC due to user friction).

### 4. Standardizing `did:plc` in the W3C DID charter

Manu Sporny asked whether `did:plc` should enter the upcoming W3C DID working group charter (which intentionally excludes blockchain methods due to member hostility) alongside `did:key` and `did:web`, or whether changes are needed first.

Newbold replied that the timing feels awkward: Bluesky is committed to backwards compatibility for 30 million live accounts and cannot easily cut a new spec within four months, though some tweaks (such as longer identifiers to raise collision resistance) might justify a future "PLC 2." Sporny clarified there is no urgent four-month deadline—the goal is simply to **keep space open in the charter for `did:plc` or a v2 in roughly a year**. Newbold confirmed Bluesky holds no IP claim over `did:plc`, would welcome credible independent operators, and noted that transparency logs can be layered on without altering client verification.

### 5. Convergence with `did:webvh`

Dmitri Zagidulin asked whether AT Protocol could support `did:webvh` (Web Verified History) and where the gap lies. Newbold praised `did:webvh` as close in spirit—a hybrid of `did:plc` and `did:web`—but flagged a structural clash: `did:webvh` embeds a mutable domain inside the DID, whereas AT Protocol's `at://` URIs assume an unchanging identifier to keep indexing and aggregation simple.

Juan Caballero noted that `did:webvh` is still at v0.6 (pre-v1.0) and suggested that because `did:plc` already provides an invariant root while PDS resolution supplies the current host, a PLC directory could potentially emit a `did:webvh` translation on demand. Newbold agreed convergence ideas are worth exploring and noted that if W3C standardizes a method, that would be a strong signal to support it—even with trade-offs.

### 6. Sustainability, operating cost, and federation trade-offs

Ted Thibodeau (TallTed) linked AT Protocol's "loose coupling" to breaking ad-driven platform lock-in and asked how identity infrastructure pays for itself. Newbold contrasted handles (funded via DNS) with PLC, which has no built-in revenue stream. Responding to Harrison Tang's question on actual cost, Newbold estimated **raw cloud compute for PLC is under $1,000/month** (and could run on a ~$100/month instance even at thousands to tens of thousands of read requests per second), ==while the real dominant cost is security engineering and 24/7 on-call staffing==. He compared potential long-term funding to Let's Encrypt—cheap enough to be subsidized by ecosystem stakeholders—while staying candidly skeptical of how few internet systems sustain that model.

In the final exchange, Juan Caballero asked whether a multi-directory future (4-5 directories) would require permissioned federation and mentioned upcoming IIW discussions on lightweight witness nodes. Joe Andrieu warned in chat: "witness architecture = surveillance architecture. Be careful what you wish for." Newbold clarified that submissions would remain permissionless—closer to open DNS resolvers where few operators earn de facto trust—while acknowledging nobody has a complete multi-operator proposal yet.

## Next steps

**W3C VC 2.0 vote:** W3C members to submit votes on the seven Verifiable Credentials 2.0 specifications before the mid-April deadline (W3C members, mid-April 2025).

**CCG promotion and Data Integrity calls:** Hold the CCG work-item promotion call (VC barcodes, Verifiable Issuers and Verifiers) and Friday Data Integrity call (Manu Sporny, David Chadwick, CCG contributors, April 2 and April 4, 2025).

**Slides distribution:** Share the presentation deck link on the CCG mailing list as requested (Bryan Newbold, link posted in chat during call; mailing list follow-up TBD).

**W3C DID charter scoping:** Draft the upcoming DID working group charter to leave room for `did:plc` (or a future v2) and transparency-log-backed methods in roughly a year (Manu Sporny and DID charter participants, upcoming charter cycle).

**PLC decentralization & IETF engagement:** Advance PLC legal spin-out, transparency log implementation, app-agnostic PDS account management, and initial IETF submissions for applicable AT Protocol components (Bluesky engineering team, 2025).

**To confirm:** Whether `did:webvh` v1.0 can align with invariant-ID constraints or use a directory-level translation layer; exact legal jurisdiction and funding model for the spun-out PLC entity; multi-operator/witness design (to be discussed further at IIW, next week).
