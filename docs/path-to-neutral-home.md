# Path to a neutral home

Research read on 17 December 2026 from public pages of AAIF, FINOS, the Community Specification repository, OpenTelemetry and others. Process details change and several were not found; confirm with each foundation's staff before acting. Items marked **not found** were looked for and not located.

## Recommendation

1. **Primary: the Agentic AI Foundation (AAIF, Linux Foundation), proposed as a Sandbox project that contains the specification, a conformance suite and the reference implementation.** It has working groups for exactly this territory, a published proposal process, and membership is not required to propose.
2. **Engage before proposing.** Join the Attestation & Evidence working group and the Observability & Traceability working group, present the strawman, and find Technical Committee supporters (the process needs at least four TC acknowledgments before a vote).
3. **Secondary: FINOS**, as a financial-services profile or a co-sponsor, only if a FINOS member sponsors it (only members may propose projects). Do not dual-submit the core.
4. **Take only telemetry-level proposals to OpenTelemetry** (for example additions to the GenAI evaluation event). OpenTelemetry is the right place for field conventions and the wrong place for evidence storage or attestation semantics.
5. **Keep Every Eval Ever as a partner**, not a parent: contribute upstream where gaps are small, interoperate for the rest.

## Why AAIF first

What the AAIF pages show (as of the read):

- **A neutral Linux Foundation home** with a Governing Board, a Technical Committee and 250+ member organizations per its submission page (AWS, Anthropic, Google, Microsoft and OpenAI named there). Hosted projects include MCP, A2A, AGENTS.md, goose, Agent Skills, agentgateway, Open Responses and others. Open Responses is described as an open specification, so specification-led projects are not unknown there.
- **An Attestation & Evidence working group**, approved by the Technical Committee in December 2026, charter still in draft. Its mission is making attestations about agents and the records agents leave openly verifiable by auditors and deployers. **Constraint:** it says it produces guidance, not specifications, and recommendations to a hosted project go through that project's own process. That is the opening for a hosted project. It meets weekly and has a public mailing list.
- **An Observability & Traceability working group** (charter approved May 2026) focused on an agent behaviour trace model, coordinating with the OpenTelemetry GenAI group, and stating it is "not a new standards body". It declares **evaluation methodology, benchmarks and scoring out of scope** and expects only metadata hooks. **Implication:** test and evaluation *results* have no obvious home in AAIF today. That gap is the pitch, and ALF's choice to record results and define no methodology matches the line this group has drawn.
- **No evaluation working group exists**; the Observability charter lists "evaluation conventions" as a possible future focus group.

### AAIF project proposal process (from `aaif/project-proposals` and the Technical Committee's process document, v0.3 effective 28 August 2026)

1. Open an issue with the project-proposal form: name, description, origin, mission alignment, adoption evidence, licence, repository, issue tracker, governance and maintainers, public channels.
2. Technical Committee smoke test, then a Q&A window on the issue; at least four TC acknowledgments before a vote (a TC supporter is sought if short; none found means rejection); one extension of five business days; any TC member may ask for a live presentation (about ten minutes plus questions).
3. TC vote (seven days) on admission and initial stage.
4. Governing Board vote, which also confirms AAIF will carry build and test costs.
5. Linux Foundation legal paperwork: contribution agreement, technical charter, transfer of trademarks and assets; signature within a week of approval; licence scan.
6. Technical onboarding within four weeks. No public announcement before all gates pass. A rejected proposal may reapply after three months.

**Sandbox criteria** (lifecycle policy, updated October 2026): OSI-approved permissive licence (or an open specification, per the proposal process); a working implementation; at least one actively committing maintainer; a one to two page thesis on users and what would justify Growth; the standard asset and charter requirements; TC absolute majority plus Board approval. Sandbox gets standard infrastructure only, has a six-month checkpoint, and must apply for Growth within twelve months or face an Emeritus discussion. **Growth** needs a TC sponsor, a growth plan, documented production use at two or more unaffiliated organizations, and committers from two or more organizations over six months.

**Licences stated by the Observability group's charter:** code Apache-2.0 or MIT; documentation and specifications CC-BY-4.0. This repository is currently GPL-3.0; relicensing to the host's terms is expected when the project moves.

**Not found:** AAIF's position on the licence for a specification-only project; its DCO or CLA policy; membership fees and the rights of each tier; board and TC member names (pages rendered empty); typical lead times beyond the timers above; the full text of the proposal form. These need a conversation with AAIF staff (`support@aaif.io` is listed as the contact; there is also an AAIF Discord).

## FINOS as a possible second venue

- **Stages:** Forming (optional, members only), Labs (default for new software), Incubating, Graduated, Archived. A 2026 update aligns the lifecycle with the CNCF model.
- **Who may propose:** only FINOS members may propose new software projects, standards projects or special interest groups. Non-members can have a member sponsor them as a maintainer. Membership fees are in the Participation Agreement, which was not read.
- **How:** an issue from the template in the `finos/community` repository (software project, open standard or specification project, or special interest group), then socialization on `community@finos.org` and the TOC list. Software is approved by the Technical Oversight Committee; **standards projects are approved by the Governing Board**.
- **IP:** software under Apache-2.0 with a NOTICE file; DCO by default. **Standards projects use the Community Specification License 1.0** (a Joint Development Foundation text; the LF's own CSL page returned 404) and every participant signs the Community Specification Contributor License Agreement. Contributors can file a patent exclusion notice within 45 days of a contribution. Software inside a standards project must be Apache-2.0 unless the Board agrees otherwise. FINOS maintains a standards-project blueprint repository derived from the Community Specification template.
- **Labs requirements:** a clear financial-services use case, an automated build and release pipeline, and OpenSSF Open Source Project Security Baseline level 1.
- **AI work already there:** an AI Governance Framework, a "governance as code" pipeline that ends in "observe and prove", Open EAGO (a specification for multi-agent governance and orchestration), a Common Controls for AI Services effort, and a new AI evaluation section (3 November 2026). Agent security and evaluation working groups: **not confirmed**.
- **Fit:** strongest for a financial-services profile of ALF (evidence for regulated deployments). Weaker as the home of the generic standard, because of the financial-services framing and the membership requirement.

## Other venues

| Venue | Fit | Notes |
|---|---|---|
| OpenTelemetry (CNCF) | Right for telemetry conventions only | GenAI semantic conventions now live in their own repository (v0.1.0, all areas Development) and a GenAI SIG meets weekly in public. A proposal process page was **not found**. The AAIF Observability charter names this group as the upstream route. |
| LF Decentralized Trust | Weak | Focus on ledgers, identity, interoperability, cryptography. Would only matter for identity and credential questions (OQ-5). |
| OpenSSF | Reviewer and ally, not a host | AI/ML Security working group and the Baseline; process for hosting a project **not found**. |
| IETF | Possible later, for the receipts binding | SCITT (RFC 9942, RFC 9943) already covers transparent statements. An ALF profile could be written as a SCITT use case. |

## Steps, in order

1. **Settle with Konsenso counsel:** the IP position of any code from the private prototype; willingness to transfer the project name, trademarks and repository; who the initial maintainers are (the Sandbox criteria need at least one actively committing maintainer, and Growth needs people from a second organization).
2. **Build M0 and M1** (see `reference-implementation.md`): enough working software for a credible Sandbox proposal.
3. **Run the strawman past people before filing:** the AAIF working groups, the Every Eval Ever maintainers (their open issues on agentic trajectories and multi-agent runs overlap), and two or three prospective users (an auditor, a bank, an agent vendor). Record what changes.
4. **Find a second organization** willing to be named as an adopter or committer. This is the longest lead item and is required for Growth.
5. **File the AAIF proposal** (about two pages: thesis, adopters, governance, maintainers).
6. **In parallel, at low cost:** open an OpenTelemetry GenAI discussion about evaluation-event gaps (OQ-11), and a conversation with Every Eval Ever about timestamp format, checksum scope and judge metadata.

## What this note cannot tell you

Whether AAIF's Technical Committee will see an evidence format as in scope, how long a decision takes in practice, and what AAIF requires for a specification's licence and patent policy. The people who can answer those are the working group chairs and AAIF staff, and the first conversation should be with them, before any proposal.
