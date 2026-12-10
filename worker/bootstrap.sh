#!/bin/bash
set -euo pipefail
cd /opt/sky-gpu
exec >> bootstrap.log 2>&1
source /etc/sky-live-runtime.env
export STATE_BUCKET STATE_REGION NUM_GPUS
export DEBIAN_FRONTEND=noninteractive HF_HOME=/opt/sky-gpu/hf HF_HUB_DISABLE_XET=1
apt-get update -qq
apt-get install -y -qq python3.12-venv ffmpeg git build-essential libsndfile1
python3.12 -m venv uv-env
uv-env/bin/pip install uv huggingface_hub
mkdir -p models suite-results
uv-env/bin/python download_model.py > model-download.log 2>&1 &
download_pid=$!
UV=/opt/sky-gpu/uv-env/bin/uv
$UV venv --python python3.12 --seed /opt/sky-gpu/fastvideo-env
export VIRTUAL_ENV=/opt/sky-gpu/fastvideo-env
export PATH="$VIRTUAL_ENV/bin:/opt/sky-gpu/uv-env/bin:$PATH"
if [ ! -d FastVideo/.git ]; then git clone https://github.com/hao-ai-lab/FastVideo.git; fi
cd FastVideo
git checkout 4d0a10d98914b6f0110454a8dc4ef89662fc3ac0
UV_TORCH_BACKEND=cu130 $UV pip install --python "$VIRTUAL_ENV/bin/python" -e .
$UV pip install --python "$VIRTUAL_ENV/bin/python" scikit-build-core cmake ninja pybind11 packaging soundfile boto3 pillow
export CUDA_HOME=/usr/local/cuda
for d in /usr/local/cuda-13*; do if [ -x "$d/bin/nvcc" ]; then export CUDA_HOME="$d"; break; fi; done
export PATH="$VIRTUAL_ENV/bin:/opt/sky-gpu/uv-env/bin:$CUDA_HOME/bin:$PATH"
export LD_LIBRARY_PATH="$CUDA_HOME/lib64:${LD_LIBRARY_PATH:-}"
cd fastvideo-kernel
./build.sh
wait "$download_pid"
cat > /etc/systemd/system/sky-live-realtime.service <<'UNIT'
[Unit]
Description=FastH3 live shopping worker
After=network-online.target
Wants=network-online.target
[Service]
Type=simple
EnvironmentFile=/etc/sky-live-runtime.env
WorkingDirectory=/opt/sky-gpu
ExecStart=/bin/bash /opt/sky-gpu/start.sh
Restart=on-failure
RestartSec=15
TimeoutStopSec=90
LimitCORE=0
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now sky-live-realtime
