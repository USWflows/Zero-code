# ZERO CODE 2.0 — APEX EVOLUTION
USWflows · Marzz Global, Inc. · Engineering preview

Python 3.10+; no mandatory third-party Python packages. A compatible chat-completions model endpoint is required. Configure ZERO_ENDPOINT, ZERO_MODEL and (if required) ZERO_API_KEY in your environment. The default expects a locally running Ollama-compatible endpoint; no model is bundled. For remote endpoints, selected repository text is transmitted to that provider. Do not use confidential repositories without authorization.

Launch `python gui.py` or use `python evolution.py "Fix calculator" --project ./source --output ./new-output --test python -m unittest discover`.

Docker must be installed and the chosen image pre-pulled for test execution. Default image: python:3.12-slim. Execution has no network, read-only project mount and resource limits. Docker isolation is not an absolute security boundary. Never run untrusted projects on a sensitive machine. No local execution fallback in evolution.py. Legacy genesis.py is retained as a dependency only; do not run its unsafe local execution CLI.

The output directory and sibling .zero-audit directory must not exist. The original project remains untouched. Audit includes report.json and changes.diff. Existing recognized tests and selected config files are protected, but this is not a proof against all test manipulation. Full-file edits remain the model response format; transactions validate and roll back partial write failures. Cancellation is cooperative and cannot interrupt an active model request or test. GUI is not visually tested. The legacy training, visual and benchmark utilities are retained but not integrated into the new engine. No original weights or live model benchmarks are included.

Run `python -m unittest -v` to verify eight local tests. The workflow test uses a fake model and fake runner; it does not establish live inference or Docker functionality. A tests_passed report only means the configured command reported success, not that all requirements are satisfied.
