# Space Sonification Sandbox

High-performance interactive 3D solar system simulator with real-time audio sonification.

## Quick Start

### 1. Create Environment
```bash
conda env create -f environment.yml
conda activate space-sonification
```

### 2. Install Taichi (GPU acceleration)
```bash
pip install taichi>=1.7.0
python -m taichi test  # Verify installation
```

### 3. Run Stage 0 Benchmarks
```bash
# Profile Proof of Concept performance
python benchmarks/profile_poc.py

# Test Taichi feasibility
python benchmarks/test_taichi.py
```

## Project Structure

```
space-sonification/
├── src/
│   ├── core/           # Taichi kernels (physics, rendering)
│   ├── ui/             # ImGui layouts
│   ├── audio/          # OSC mapping engine
│   └── data/           # Astronomical data loaders
├── assets/
│   ├── shaders/        # GLSL/Taichi shaders
│   ├── textures/       # Planet surface maps
│   └── presets/        # Scenario JSON files
├── tests/
│   ├── unit/           # Physics kernel tests
│   ├── integration/    # End-to-end scenarios
│   └── performance/    # Benchmark suite
├── benchmarks/         # Stage 0 performance tests
├── poc_matplotlib/     # Original proof-of-concept
└── docs/               # Documentation
```

## Development Status

- [x] **Stage 0**: Architecture & Research (IN PROGRESS)
  - [x] Project structure created
  - [x] Environment configuration
  - [ ] POC benchmarking
  - [ ] Taichi feasibility testing
  - [ ] Architecture documentation

- [ ] **Stage 1**: Core Rendering Foundation
- [ ] **Stage 2**: Physics Engine Integration
- [ ] **Stage 3**: Advanced Visualization
- [ ] **Stage 4**: Sonification Engine
- [ ] **Stage 5**: Features & Polish

## Requirements

- **Python**: 3.11 (Taichi incompatible with 3.14+)
- **GPU**: NVIDIA (CUDA), AMD (ROCm), Intel (OpenGL), or Apple Silicon (Metal)
- **RAM**: 4GB+ recommended
- **VRAM**: 2GB+ for large simulations

## Performance Targets

- 60 FPS with 100 bodies
- 30 FPS with 1000 bodies
- <16ms frame time budget
- <5ms OSC latency

## Documentation

See `SPACE_SONIFICATION_ROADMAP.md` for complete development plan.

## License

MIT License - Open for educational and creative use
