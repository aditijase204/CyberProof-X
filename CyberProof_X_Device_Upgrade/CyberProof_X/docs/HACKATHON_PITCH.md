# CyberProof X | Judge presentation

**Problem statement:** Cyber-fraud complaints are often examined separately. An investigator may receive chat transcripts, payment receipts and emails of varying quality, struggle to reconcile reported loss with documented payments, and overlook links to other complaints. Overzealous matching of one shared website or phrase creates false associations.

**Solution:** An evidence-grounded, privacy-scoped investigation workbench. It keeps original material encrypted locally, distinguishes claimed and supported payments, proposes cross-case associations only when evidence rules are met, and helps analysts review source lines and record decisions.

**30-second pitch:** "A fraudulent-looking message is not the whole incident. And one complaint is not the whole network. CyberProof X turns fragmented evidence into a traceable investigation. It detects discrepancies, finds candidate links across authorized cases, and shows the exact supporting lines. When evidence is missing, the system exposes uncertainty rather than manufacturing confidence."

**Demo:** Orchid case (₹50,000 claimed, ₹25,000 supported); cross-case graph (8 synthetic cases, 4 candidate links, 2 groups), click a weak website-only relationship, click a source-line chip on a candidate pair, record a review; open Resilience arena to demonstrate conservative grouping and lower recall under missing evidence.

**Technical differentiator:** Not just spam classification or graph drawing. The pipeline combines verifiable intake, payment consistency checks, role-aware evidence matching, copied-source suppression, connected components, source attribution, scope separation, and analyst decisions. Each output is interpretable and the fixture tests are reproducible.

**Evaluation:** Complete fixture is 8 fictional cases with 4 known positive pairs. Exact-match baseline (any shared family) has 3 false positives, fusion none; evidence ablation reveals the trade-off. No comparison to a live NEXUS installation or real fraud accuracy. Validate next on a de-identified, independently labelled investigation dataset with reviewers.

**Adoption:** A triage tool for authorized fraud response teams, not a fraud verdict or court-ready system. Next steps: external validation, stronger multilingual NLP, enterprise access controls, secure integration with authorized workflows and consent/compliance review.

## New: Device intelligence
“Existing fraud triage can isolate the payment trail. Our device-intelligence layer can also correlate provider-issued session-device tokens across complaints. I will load six fictional logs. A single recurring device token is associated with flagged initiating events in three complaint cases and three account tokens. The dashboard shows every supporting event and evidence line. Now look at the victim and legitimate devices on the same IP; we deliberately assign no risk simply because they share a network. This protects innocent devices from being falsely implicated. The feature requires authorized platform data and produces investigation leads, not a verdict about a physical device or person.”
