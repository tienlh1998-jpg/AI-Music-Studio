# AI Engine Design (Planned for Phases 4 & 8)

## 1. Local AI Stem Separation (Phase 4)

- **Adapter Architecture:** `ai_engine/separation/` will define a common `StemSeparatorAdapter` interface so models (Demucs, BS-RoFormer, Mel-Band RoFormer) are swappable without changing UI or project code.
- **Model-Dependent Stems:** Each adapter explicitly declares its supported stems (e.g., 4-stem `vocals/drums/bass/other` vs 6-stem adding `guitar/piano` vs 2-stem `vocals/instrumental`).
- **CPU-First Reliability:** The current development workstation has no NVIDIA GPU (Intel Core i5-13400, 32 GB RAM, Intel UHD 730). CPU inference with chunked/low-memory processing is a first-class requirement; CUDA acceleration will activate automatically when available.
- **Model Manager (`ai_engine/models/`):**
  - Explicit user-approved downloads only (no hidden large downloads during setup).
  - SHA-256 checksum verification before loading weights.
  - Separate license tracking for model source code vs model weights.

## 2. AI Audio Engineer & MCP (Phase 8)

- **Provider-Independent LLM Abstraction:** Supports optional local Ollama or opt-in cloud APIs (`allow_cloud_ai` defaults to `False`).
- **Grounded in Measurements:** The agent must rely on actual measured audio analysis and tool outputs; it must never fabricate LUFS/BPM/key values or claim to have listened to audio unless an audio-capable model was invoked.
- **Structured Workflow:** `Analyze → Propose → Preview → Approve → Apply → Verify → Undo`.
- **Safety:** No arbitrary shell or ReaScript execution; all mutating actions require explicit human approval.
