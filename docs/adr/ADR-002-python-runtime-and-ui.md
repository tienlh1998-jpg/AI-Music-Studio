# ADR-002: Python 3.12 Runtime and PySide6 Desktop UI Stack

- **Status:** Accepted (Phase 0)
- **Context:** The initial specification targeted Python 3.11 subject to compatibility. Environment inspection of the Windows 11 x64 workstation revealed Python 3.12.10 installed (with no Python 3.11 interpreter present).
- **Decision:** Target `>=3.11,<3.13` in `pyproject.toml` and pin Phase 1 dependencies verified on Python 3.12.10: `PySide6==6.12.0`, `pydantic==2.14.4`, `psutil==7.2.2`, `soundfile==0.14.0`, `numpy==2.5.5`, `pytest==9.2.0`, `pytest-qt==4.5.0`.
- **Consequences:**
  - Works out-of-the-box on the current machine without modifying system-wide Python installations.
  - All Phase 1 packages install cleanly via prebuilt Windows x64 wheels.
  - Note for Phase 4 (AI Stem Separation): PyTorch and ONNX Runtime wheel compatibility with Python 3.12 (CPU-only and CUDA) will be verified before pinning Phase 4 dependencies.
