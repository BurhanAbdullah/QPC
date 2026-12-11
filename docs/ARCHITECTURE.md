# QPC MVP Architecture

CLI / Python SDK -> Circuit IR -> QAI analyzer -> resource estimator -> execution planner -> backend registry -> CPU state-vector MVP -> QVE numerical checks -> QBench metadata and reports.

Future backends (stabilizer, MPS, CUDA, ROCm, Metal, distributed) must be capability-checked. Optional encryption protects local artifacts at rest; it is not DRM and does not hide algorithms from users.
