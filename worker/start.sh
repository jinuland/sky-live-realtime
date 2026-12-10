#!/bin/bash
set -euo pipefail
export VIRTUAL_ENV=/opt/sky-gpu/fastvideo-env
export HOME=/root HF_HOME=/opt/sky-gpu/hf LIVE_ROOT=/opt/sky-gpu PYTHONUNBUFFERED=1
export CUDA_HOME=/usr/local/cuda
for d in /usr/local/cuda-13*; do if [ -x "$d/bin/nvcc" ]; then export CUDA_HOME="$d"; break; fi; done
export PATH="$VIRTUAL_ENV/bin:/opt/sky-gpu/uv-env/bin:$CUDA_HOME/bin:$PATH"
export LD_LIBRARY_PATH="$CUDA_HOME/lib64:${LD_LIBRARY_PATH:-}"
export PYTORCH_KERNEL_CACHE_PATH=/opt/sky-gpu/kernel-cache CUDA_CACHE_PATH=/opt/sky-gpu/cuda-cache
export TORCHINDUCTOR_CACHE_DIR=/opt/sky-gpu/inductor-cache NCCL_NVLS_ENABLE=0
mkdir -p "$PYTORCH_KERNEL_CACHE_PATH" "$CUDA_CACHE_PATH" "$TORCHINDUCTOR_CACHE_DIR"
# journald applies the host's log retention policy.
exec "$VIRTUAL_ENV/bin/python" /opt/sky-gpu/worker.py
