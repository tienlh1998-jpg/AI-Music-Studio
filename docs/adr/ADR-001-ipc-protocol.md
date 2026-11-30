# ADR-001: Local Atomic File-Based IPC for REAPER Bridge MVP

- **Status:** Accepted (Phase 0)
- **Context:** REAPER's built-in Lua ReaScript runtime does not ship with LuaSocket or native HTTP server libraries on Windows. Installing third-party native DLLs inside REAPER adds fragile OS/ABI dependencies and security surface.
- **Decision:** For Phase 2 (REAPER Bridge MVP), implement a persistent Lua ReaScript using `reaper.defer()` that polls a local user-owned IPC directory (`requests/`, `responses/`). Both Python and Lua perform atomic writes (write to `.tmp`, then rename to `.json`).
- **Consequences:**
  - Zero third-party Lua binaries required inside REAPER.
  - Strictly local-only by default (no open TCP ports, no Windows Firewall prompts).
  - Audio payloads remain on disk as file paths; JSON envelopes stay tiny (<10 KB).
  - Latency (~15–33 ms per `reaper.defer` cycle) is well within interactive post-production needs. A local loopback socket transport can be added behind `ReaperBridgeClient` in a future phase if sub-millisecond streaming is ever needed.
