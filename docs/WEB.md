# Research Console v0.8.1
Local Python HTTP, vanilla HTML/CSS/JS, SQLite shared with desktop. No CDN, polling, frontend build, Node runtime or external PyPI runtime dependencies. One analysis at a time, up to eight concurrent request threads. No mining endpoints.

Run later from checkout: `python -m obelisco web --workspace . --port 8765`. Open http://127.0.0.1:8765 and stop with Ctrl+C. Assets packaged in wheel. Import UTF-8 JSON/CSV or use checkout examples. Uploaded digest is of UTF-8 text sent, not necessarily original bytes. Reports in results/history.sqlite3.

GET /api/status, /api/history, /api/history/{id}; POST /api/run accepts task, mode (none/example/upload), content (null or text). Loopback bind, exact Host, POST Origin, per-process token, CSP, bounded input and threads, explicit static routes. No public deployment or reverse proxy. Local processes can access loopback; this is not a multi-user security boundary. No periodic requests. Low resource usage is a design objective, not measured. Browser rendering and real hardware validation pending.

## v0.9.3
Centro de recompensas uses existing /api/run and local history, exact decimal display and no mining/payment endpoints. Manual imports only; see REWARDS_CENTER.md.
