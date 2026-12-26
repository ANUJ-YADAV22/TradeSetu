# Verification
- React/Vite production build: passed. The build emits a non-blocking large chunk warning due to React/chart dependencies.
- Python API workflow tests: 4 passed (temporary SQLite database).
- Headless browser smoke test: passed. Verified overview, search results, saving and deduplication, PDF sample upload, campaign preview and approval, simulated outreach, history, buyer review, reports, integration settings and demo/live switching.
- Dashboard charts inspected after rendering; summary PDF and sample PDF visually inspected.
- No real emails sent. Live providers not tested using actual credentials; setup is documented in README.
