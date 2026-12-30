# StegVerse AI seat — standing local service

Stood up 2026-11-15 (coordinator session, principal's direction).

- **Service:** `stegverse-seat.service` (systemd, Restart=always, MemoryMax=4G)
- **Endpoint:** `http://127.0.0.1:8791` — localhost only. `/health`, `/v1/models`, `/v1/chat/completions`
- **Model:** alias `stegverse-seat` = Qwen2.5-Omni-3B-Q4_K_M.gguf (2,104,932,384 B, SHA-256 `f08c5521bb08f95f679b8978625863f71677e368ccc872e8debad7789794ec95`), served by llama.cpp b7950 from `~/workspace/hello-cycle/bin/`. Flags are the HELLO__CYCLE-proven set (ctx 4096, threads 2), minus the per-run API key: a standing service carries no static credential — access control is the localhost binding; governed access is the caller's layer above this endpoint.
- **Resident cost:** ~3.5 GB RSS under load inside the ~6 GB cell.
- **Recovery:** unit + `install.sh` live here (home persists across VM replacements; /etc does not). A watchdog hook (`stegverse-seat-watchdog`, 5-min poll) reinstalls from `install.sh` if the unit is missing, restarts the service if down, and wakes the coordinator only when it had to act. All three paths verified live on 2026-11-15: SIGKILL restart (~12 s), manual reinstall from a unit-less state, and the watchdog's own live-fire reinstall.
- **Logs:** `logs/server.log` in this directory.
- **Grade:** serving layer only — the seat as a standing endpoint. Governed consumption (caller → manifest → SKAP segment against this endpoint) is the next layer (queue item Q1); node-grade specimens S-1/S-4 run against this service.
