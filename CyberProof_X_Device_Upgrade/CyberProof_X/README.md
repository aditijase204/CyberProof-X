# CyberProof X | Evidence-to-network investigation studio

A standalone, local-first AI/ML + cybersecurity hackathon prototype combining CyberProof AI's evidence verification and case reconstruction with an independently implemented NEXUS-inspired cross-case investigation workflow.

**Purpose:** Help an authorized analyst distinguish documented losses from reported claims, identify possible links between independently reported cases, inspect the exact evidence behind each lead, and document a review decision. The system is not a live bank, police, fraud verdict, authenticity verification, or automated law-enforcement system.

## Windows: run in VS Code or double-click

1. Extract the ZIP to Downloads. Open the inner **CyberProof_X** folder (the folder containing app.py).
2. Double-click **setup.bat** once. It creates a private .venv and installs the four dependencies. Internet is required only for initial package installation.
3. Double-click **run.bat**. First launch asks for a new passphrase of at least 10 characters, then asks you to confirm. Characters are not echoed while typing. Remember this password; no recovery key is stored.
4. Browser opens **http://127.0.0.1:8768**. If it does not, paste that URL into Chrome/Edge. Keep the terminal running. Eight synthetic complaints are preloaded, with Orchid selected initially.
5. Ctrl+C stops the server; run.bat resumes your saved encrypted vault with the same passphrase.

Manual PowerShell alternative (using your Python 3.13):
```powershell
cd "$env:USERPROFILE\Downloads\CyberProof_X"
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```
If the folder is nested after extraction, open the actual inner folder in VS Code and run from there. No PowerShell activation is necessary. No D: drive, no PlaceMentor_AI, NEXUS, original CyberProof AI, Docker, Android Studio, Node, account, cloud API, GPU, or API keys are needed. Python 3.10+ intended, Python 3.12 tested here; Python 3.13 on Windows not directly tested.

For another port:
```powershell
.\.venv\Scripts\python.exe app.py --port 8769
```
Then open http://127.0.0.1:8769.

## Judge demo (about 4 minutes)

- **Command center (Orchid):** ₹50,000 reported; ₹25,000 documented as successful; ₹25,000 unresolved (requested, not confirmed paid). The case graph and review findings show the distinction. This is not independent bank verification.
- **Network constellation:** Open it and observe 8 synthetic cases, 4 candidate pair links, 2 connected groups; other weaker links remain review-only. Use drag, zoom, case or indicator selection, and the filter controls. Pink = contact, cyan = website, amber = destination, violet = candidate. Click an evidence reference to open its original-extraction context. Click Record review and choose a disposition with a reason; this creates a hash-linked review entry and snapshot hash.
- **Review-only filter:** Shared websites and similar language do not alone establish common ownership. Exact labelled payment destination with matching narrative concept support, or at least two distinct matching families, can form a candidate link. Identical source bytes are explicitly excluded from independent corroboration.
- **Verification lab:** Run the built-in simulated integrity and amount checks. Upload the included extra PDF receipt (or PNG plus OCR / manual transcription) to experiment with duplicate and conflicting references. Use a separate new case if you want to preserve the initial demo.
- **Case assistant:** Ask “What is the amount?” or “What evidence supports the conclusion?” It returns source-linked answers from local evidence, not an unrestricted LLM.
- **Resilience arena:** Show the exact-match baseline and evidence fusion on the known 8-case toy fixture (28 possible pairs, 4 positives). Complete fixture: baseline precision 57.1%, recall 100%, F1 72.7%; fusion precision 100%, recall 100%, F1 100%. With beneficiary evidence removed, fusion recall is 50%; with one family available, fusion makes no candidate association. Explain that this is a small constructed fixture, not a real-world evaluation or benchmark of NEXUS. The conservative approach trades recall for fewer unsupported links.
- **Case reports:** Download PDF/HTML/JSON case review. Network export masks identifiers and omits raw narrative, user titles and review reasons; review exports carefully before sharing. Exported summaries are not complete independently verifiable ledger archives.

## Realistic local experiment

Open New investigation > Evidence vault. Paste authorized or fictional text sources (one per case). Use explicit role labels, each on its own line:
```
Beneficiary: toy-payee@sample.invalid
Website: https://toy-campaign.sample.invalid
Suspect contact: toy-contact@sample.invalid
Withdrawal fee demanded before funds will be released.
```
Make a second independent case with different wording but the same destination and website; enable **Opt in to local network** on both cases. In Network constellation, switch scope to Authorized local cases. This links the two on distinct families; changing the second case to share only a website makes it review-only. Copying the exact same bytes is not independent corroboration. Do not include real victim data in this research prototype.

## Features and implementation

| Module | Implementation |
|---|---|
| Dashboard | Original purple responsive HTML/CSS/JS, two local looping MP4 motion studies, no external scripts or requests |
| Cross-case graph | Custom Canvas constellation with case hexagons, indicator diamonds, animated edge particles, cluster halos, pan, drag, zoom, focus, searchable pair cards |
| Candidate intelligence | Unicode-normalized labelled entities, evidence-family scoring, exact match, English/Hindi/Kannada concept lexicon, lexical TF-IDF cosine similarity for analyst review |
| Grouping | Breadth-first search of candidate associations; weak pairs don't connect components |
| Evidence | TXT, CSV, JSON, EML, LOG, MD, PDF, PNG/JPG/WEBP; separate reviewed text and hashed original |
| Integrity | SHA-256 and case audit hashes, AES-GCM authenticated encryption, passphrase-derived Scrypt key |
| Reconciling payments | Decimal INR amounts, exact transaction-reference deduplication, explicit success status, conflicting reference detection |
| AI triage and assistant | Local Laplace-smoothed Naive Bayes classifier; TF-IDF evidence retrieval with citations; deterministic amount answers |
| Reporting | HTML, PDF and JSON summary, masked network export, analyst review ledger |
| Tests | Standard-library unittest, fixture benchmark, API tests, encryption, privacy scope, duplicate safeguards, OCR/PDF where dependencies installed |

## Optional OCR

PDF text extraction and PDF report generation are included via pip. Image OCR uses an external **Tesseract executable**, not just a pip library. If desired, install a trusted Tesseract build separately, with Kannada and Hindi language packs if required. The default app attempts to detect Tesseract on PATH and a common Windows installation location. You can set `TESSERACT_CMD` to its full executable path. Without OCR, the image is still ingested and hashed, and its exact visible text can be manually transcribed in the app. No binary installer or Android APK is bundled. OCR output is not an authenticity check. Multilingual concept matching is limited to the curated phrase list; English triage model is not a general multilingual model.

## Data and limitations

- The app binds to 127.0.0.1 (local browser only). It is a single-user research prototype, not an internet-facing or enterprise deployment. No remote monitoring, real-time blocking, malware execution, external threat-intelligence API, or bank integration.
- `case_data_x/` contains encrypted originals and encrypted case data. The vault metadata and salt must remain available. Back up the complete folder; losing the passphrase makes the encrypted data inaccessible. Files downloaded/exported to your computer, screen contents, and unlocked process memory are outside vault encryption.
- Default synthetic scope is isolated from user cases; opt-in is required for local correlations. Analysts must be authorized to examine data. Weak or common shared attributes may be legitimate and shouldn't be treated as proof of criminal identity. Graph labels are partially masked, not anonymous. Users must perform independent checks.
- The integrity mechanism detects byte changes against intake records but cannot establish provenance or truth of uploaded materials. Passphrase holder can access data. Hash-linked local logs are not a blockchain or external trusted timestamp.
- Do not use the synthetic benchmark to claim production-level detection accuracy. Further field validation, independent dataset, robust multilingual NLP, real authorization, secure deployment and legal review would be required.

## Tests and source

Run `run_tests.bat` or
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
Files: app.py (local HTTP backend), engine.py (case analytics), network.py (association model), vault.py (authenticated encryption), static/ (all original dashboard code and animation assets), examples/ (fictional test sources), tests/ (unit + HTTP integration), docs/ (pitch + video source). The original NEXUS repository is not copied or required; its cross-case concept is independently implemented. Videos are original procedural visualizations, not actual scam footage or surveillance videos. Generation scripts are optional; runtime plays the bundled MP4s.

## Device intelligence — upgrade

This module identifies **device-linked investigative leads** using authorized platform/session logs. It does not fingerprint visitors, access phones, scan networks, look up people, or claim a particular physical device caused the fraud.

### Upgrade an existing installation
Stop the running CyberProof X server (Ctrl+C). Make a backup of the entire existing project, especially the complete `case_data_x` folder and its vault metadata. Extract this ZIP to a separate temporary location, then copy the files and subfolders inside its `CyberProof_X` folder into your existing project folder, merging/replacing code files. Do **not** delete your existing `case_data_x` or `.venv`. There are no additional pip dependencies. Restart using your existing `run.bat` or `python app.py` from the project folder, unlock the same vault, and hard-refresh the browser if necessary (Ctrl+F5). The architecture is backwards compatible with the original case database format; the new kind of evidence is added only when you ingest it.

### 60-second judge demonstration
1. Open **Device intelligence** in the sidebar. Click **Load synthetic device demo**. Six CSV logs are attached and SHA-256 hashed in existing synthetic cases (or those sample cases are recreated if missing). Clicking again does not create duplicate log entries.
2. Observe **5 distinct device tokens, 7 unique events, 1 priority lead, 1 shared network**. Pick the 100-point device; it appears across Orchid, Iris and Violet with three different account tokens and three flagged initiating events. Show the source-linked cases and individual timestamps.
3. Select **Context only**. The victim device and a legitimate device share the first device's IP address yet have zero lead points. A matching token from a different platform issuer also remains distinct.
4. Select the Amber device to see a 20-point disputed session requiring review. Click any evidence source chip to open the CSV line in the evidence vault.
5. Switch to **Authorized local cases**. The synthetic data disappears. Real deployment would require an authorized provider to supply pseudonymized session logs with reliable token provenance and documented outcomes. The feature does not determine physical location, hardware identity or guilt.

### Import format
In the Evidence vault, create/select an authorized local investigation, choose **Device / session log (CSV)**, ingest the original CSV, and explicitly opt the case into local network analysis. Then open Device intelligence and select Authorized local cases. Use the CSV template provided by the module or a fictional sample in `examples/devices/`. Each record must occupy one line; UTF-8, eight columns, max 500 records per file and 5,000 rows per scope. Timestamp must include a timezone. IP may be blank. Use opaque provider-issued tokens rather than hardware identifiers or personally identifying data. Tokens are case-sensitive, and issuer identifiers must follow the provider's own consistent namespace.

```csv
issuer,event_id,timestamp,device_id,account_id,ip_address,role,outcome
demo-platform,s-001,2026-12-10T04:55:00Z,token-alpha,acct-01,192.0.2.10,initiator,fraud_labeled
```

- `issuer`: source platform's stable namespace; `event_id`: unique event within that namespace.
- `device_id`: opaque session-device token supplied by the platform (not inferred from a screenshot); `account_id`: pseudonymous account token.
- `role`: `initiator`, `victim`, or `unknown`. Initiator means the logged session initiated an event, not necessarily the fraudster.
- `outcome`: `fraud_labeled`, `disputed`, `legitimate`, or `unknown`, as labelled by the source provider. Uploaded claims are not independently verified.

### How it ranks leads
The local engine uses keyed HMAC-SHA-256 pseudonyms for issuer/device, issuer/account, issuer/event and IP values, separated by demo/local scope. It reconciles identical event IDs, ignores duplicate copies, and excludes all conflicting versions of an event. Immutable encrypted originals are rechecked before use; edited transcriptions cannot influence device analysis. Audit-invalid cases and damaged sources are excluded. Case sources and CSV line numbers remain available in the dashboard.

| Signal (initiating role only) | Points |
|---|---:|
| Any provider fraud-labelled event | 35 |
| Any disputed event | 20 |
| Distinct flagged events in two or more independent cases | 25 |
| Flagged events across at least two distinct account tokens | 20 |
| Shared IP, victim/unknown roles, legitimate/unknown outcomes alone | 0 |

Priority lead requires ≥75 points, a fraud-labelled initiating event, and distinct flagged events in at least two cases. Other flagged devices are review leads; devices with no flagged initiating events are context only. Scores are heuristic triage points, not model probabilities. HMAC masks tokens in analysis/export; it is not anonymity or proof of origin. Authorized raw CSV is preserved encrypted and may still be visible in the unlocked evidence vault. Providers can rotate/reuse device IDs; correlated activity can originate from shared or compromised devices. No live device detection, IP-to-location tracking, fingerprint collection, identity attribution, or automatic blocking is implemented. This add-on is deterministic, not a trained ML device classifier. CyberProof X's earlier NLP and cross-case models remain separate.

The masked device JSON export omits raw device/account/IP values and case titles; case IDs and evidence references remain. Review exports before sharing.
