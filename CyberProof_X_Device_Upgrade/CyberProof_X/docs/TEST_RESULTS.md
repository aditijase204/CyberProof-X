# Test report — device intelligence upgrade

- Linux, Python 3.12; cryptography, Pillow, pypdf, reportlab and Tesseract available.
- **47 unit and HTTP integration tests passed**, including the original 32 plus 15 added tests covering provider-issued device tokens, role/outcome handling, cross-case reuse, duplicate and conflicting event IDs, namespace isolation, shared IP safeguards, UTC conversion, pseudonymization, CSV validation, authorization scope, audit and original-byte integrity, immutable CSV, idempotent demo and API/export workflow.
- Node JavaScript syntax checks and a mocked-runtime template render with real synthetic engine result passed (five device cards, 100-point lead, source references, context-only filtering).
- Attempted Chromium visual end-to-end test; browser executable was missing behind the installed shell wrapper. No full browser or Windows Python 3.13 validation performed. The dashboard layout and video playback should be checked on the user's Windows browser.
- Both bundled video motion studies are unchanged from original release. No new dependencies.
- The eight-case network benchmark and device demo are intentionally synthetic, not external validation. New device scores are deterministic heuristic points rather than trained model probabilities.
