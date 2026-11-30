# ADR-003: CPU-First, GPU-Optional, Offline-First AI & Audio Engine Strategy

- **Status:** Accepted (Phase 2.1)
- **Context:** Hardware inspection of the target Windows 11 x64 workstation confirmed an Intel Core i5-13400 (10 physical cores / 16 logical threads), 32 GB RAM, Intel UHD Graphics 730 (integrated), and **no NVIDIA CUDA GPU**. Many independent producers using Suno AI / Udio also work on Windows laptops or desktops without discrete NVIDIA GPUs.
- **Decision:** Adopt a **CPU-First, GPU-Optional, Offline-First** architecture for Phases 3–8:
  1. **Audio DSP & Analysis (Phases 3, 5, 7):** Use NumPy, SciPy, SoundFile, `pyloudnorm`, and externally installed FFmpeg on CPU with zero GPU requirement.
  2. **AI Stem Separation & Restoration (Phases 4, 5):**
     - Support **PyTorch CPU** and **ONNX Runtime CPU Execution Provider** as first-class backends.
     - Evaluate **Intel OpenVINO** optionally during Phase 4 benchmarking only if it delivers verified speedup and numerical equivalence on Intel CPUs.
     - Treat **Intel iGPU acceleration** (e.g., OpenVINO GPU / DirectML) as **unverified/unsupported** until actually benchmarked and validated for output quality and stability — never claim support without measurement.
     - Automatically enable **NVIDIA CUDA** only when a compatible CUDA GPU and PyTorch/ORT CUDA runtime are present and verified.
  3. **Resource Governance & Responsiveness:**
     - Configurable CPU thread limits (`OMP_NUM_THREADS`, `torch.set_num_threads`) so the PySide6 UI and REAPER DAW remain responsive during inference.
     - Chunked / overlap-add audio processing to bound RAM usage on long tracks.
     - Memory-aware model selection (warn or block models whose estimated footprint exceeds available RAM/VRAM).
     - All heavy processing runs inside `JobManager` background workers with live progress reporting and cooperative cancellation (`CancellationToken`).
  4. **Offline-First Privacy:** Core audio analysis, stem separation, restoration, mixing, and mastering run locally without paid cloud APIs; `allow_cloud_ai` remains `False` by default.
- **Consequences:**
  - Every AI and DSP feature is guaranteed to run on CPU-only Windows x64 workstations.
  - CPU inference will be slower than CUDA; accurate time estimates, chunked progress updates, and cancellation are mandatory UX requirements.
