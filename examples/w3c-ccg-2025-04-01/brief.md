# W3C CCG Call — Identity in AT Protocol (2025-04-01, Brief)

## Key points

1. Seven Verifiable Credentials 2.0 specs are open for W3C member voting until mid-April 2025.
2. AT Protocol uses persistent DIDs (`did:web`, `did:plc` across ~30M accounts) in `at://` URIs plus bidirectionally verified domain handles to enable seamless account migration.
3. Any candidate DID method must stay under pennies per user per year, resolve without heavy blockchain nodes, support key rotation, and keep identifiers strictly permanent.
4. To decentralize `did:plc` in 2025, Bluesky plans to spin the directory into a separate legal entity (likely outside the US) and add verifiable transparency logs without breaking existing clients.
5. Immediate W3C standardization of `did:plc` is premature given 30M live accounts; the upcoming DID charter will leave space for `did:plc` or a v2 in about a year.
6. `did:webvh` (v0.6) clashes with AT Protocol's invariant-URI assumption due to mutable domains, though v1.0 changes or directory-side translation could bridge the gap.
7. PLC compute costs under $1,000/month (~$100/month optimized), but security and 24/7 on-call staffing dominate real operating expenses; long-term funding remains open.
8. Witness-node designs for multi-operator auditing drew surveillance warnings and need further review.

## Next steps

1. Vote on the seven Verifiable Credentials 2.0 specs — W3C members (mid-April 2025)
2. Hold CCG promotion call (VC barcodes, issuers/verifiers) and Data Integrity security call — Manu Sporny & CCG contributors (April 2 & 4, 2025)
3. Share presentation deck link on the CCG mailing list — Bryan Newbold (TBD)
4. Leave space in the W3C DID charter for `did:plc` (or v2) and transparency-log methods — Manu Sporny & charter team (upcoming charter cycle)
5. Advance PLC legal spin-out, transparency logs, app-agnostic PDS onboarding, and IETF outreach — Bluesky team (2025)
6. Review witness-node privacy trade-offs and `did:webvh` convergence — community participants (IIW, next week)
