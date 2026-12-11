# Sky Live Realtime

[한국어](README.md) · **English**

An AI live-shopping demo on AWS. Select a host and product, generate a demonstration with native video and audio using FastH3, and answer one selected viewer question in a subsequent clip.

## Watch the demo

[![Van Gogh explains the product and answers a viewer with audio](docs/media/demo-poster.jpg)](docs/media/live-demo.mp4)

**[▶ Watch/download the MP4 with audio (48 seconds)](docs/media/live-demo.mp4)** — a product presentation followed by a spoken answer to Jimin’s vase-height question.

### Sell and demonstrate a product

![Newton demonstrates an apple cutter](docs/media/selling.gif)

### Change hosts and products

![Switch from Newton to Van Gogh and select a vase](docs/media/switching.gif)

### Answer a viewer's comment

![Van Gogh answers whether sunflowers are included](docs/media/chat.gif)

[MP4 screen recording](docs/media/live-demo.mp4) · [Capture notes](docs/media/README.md)

These are real interactions with the existing service. GIFs omit some waiting intervals. The MP4 is a new continuous screen recording with the original playing clips’ native audio synchronized to their browser playback times. No separate TTS or dubbing was used.

## Features

- Separate viewer and operator pages; public viewer chat and authenticated controls.
- Selectable hosts, products, Korean/English/Japanese broadcast audio, and output resolution.
- Product reference collection and caching; sequential playback with next-clip preloading.
- A selected viewer question is answered by name before returning to the product story.
- Eighteen bundled host portraits/profiles and available voice references, registered on deployment.
- CloudFormation deployment of web/API/storage; GPU startup is a separate command.

[Current architecture](docs/ARCHITECTURE.md) · [Deployment](docs/DEPLOYMENT.md) · [Operations](docs/OPERATIONS.md) · [Hosts and rights](docs/HOSTS.md) · [Validation](docs/VALIDATION.md) · [Extension architectures](docs/EXTENSIONS.en.md)

Existing service: [Viewer](https://live.skycastle4u.com/realtime.html?view=1) · [Controller](https://live.skycastle4u.com/realtime-controller.html). Deploying this repository creates independent resources and URLs.

## Serve AI live hosts on AWS

An EC2 GPU worker keeps FastH3 resident, reads host/product references and broadcast state from private S3, and uses Bedrock to plan spoken responses. It publishes native A/V clips to S3. The browser loads the CloudFront site, polls the API, and preloads the next MP4.

![Current AWS service architecture](docs/architecture/current.en.png)

[SVG](docs/architecture/current.en.svg)

The following paths are extension designs; additional service resources and provider adapters are not included in the current template.

### Amazon IVS broadcast and viewer questions

![Amazon IVS broadcast and viewer questions](docs/architecture/ivs.en.png)

[SVG](docs/architecture/ivs.en.svg)

### Elemental broadcast scheduling and delivery

![Elemental broadcast scheduling and delivery](docs/architecture/elemental.en.png)

[SVG](docs/architecture/elemental.en.svg)

### Higher-quality FastH3 ads and shorts

![Higher-quality FastH3 ads and shorts](docs/architecture/quality.en.png)

[SVG](docs/architecture/quality.en.svg)

### Kling and Seedance through AWS Marketplace

![Kling and Seedance through AWS Marketplace](docs/architecture/marketplace.en.png)

[SVG](docs/architecture/marketplace.en.svg)

IVS transport latency is separate from dialogue planning, generation, and queue latency. Higher-quality production can vary resolution, references, shots, and candidate count. Marketplace integrations use provider APIs and Secrets Manager credentials. See the [extension guide](docs/EXTENSIONS.en.md) for diagrams and official sources.

Uses [official AWS Architecture Icons](https://aws.amazon.com/architecture/icons/). See [diagram sources and generation](docs/architecture/README.md).

## Quick start

Requires Python 3.12, AWS CLI v2, FFmpeg and an AWS profile with deployment permissions.

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
aws sso login --profile my-aws
python scripts/deploy.py --profile my-aws --region us-east-1 --stack sky-live-demo
python scripts/open_controller.py --stack sky-live-demo
~~~

The deployment registers all 18 bundled hosts. Add a product with verified facts, actual reference images and a purchase link in the controller, or follow the [seed instructions](docs/DEPLOYMENT.md).

~~~bash
python scripts/gpu.py start --stack sky-live-demo --region us-west-2 --max-hours 4
python scripts/gpu.py status --stack sky-live-demo --region us-west-2
# Stop after use:
python scripts/gpu.py stop --stack sky-live-demo --region us-west-2
~~~

For complete teardown, run python scripts/destroy.py --stack sky-live-demo --gpu-region us-west-2 --delete-data after reviewing --dry-run. This permanently deletes all retained bucket versions. Omit --delete-data to keep those buckets. See [operations](docs/OPERATIONS.md).

GPU setup includes model downloads and kernel compilation. The default four-hour limit uses both guest shutdown and an independent AWS Scheduler termination. Root disks are deleted on termination. The operator token is stored locally under .runtime with mode 0600 and excluded from Git. Public controls are disabled by default. This implementation has one shared broadcast per stack.

## Performance and validation limits

In the existing B300 eight-GPU service on 2026-12-10, warm product clips at 384×672, 24fps, 362 frames (about 15.084 seconds) took approximately 14–16 seconds to publish; a tested chat response took about 19 seconds. First startup is much slower. Publication and browser playback readiness are separate measurements; this is not a 15-second SLA.

The package passes 117 unit/regression tests plus syntax and media checks. On 2026-12-11 an independent stack was actually deployed, produced native A/V on eight B300 GPUs, and played the preserved clips in a public browser. An optional-object S3 permission issue was found and fixed. See the [deployment validation report](docs/DEPLOYMENT-VALIDATION.en.md) for measurements, teardown and coverage limits. This was an isolated stack in an existing personal account, not a guarantee for every new account.

~~~bash
PYTHONPATH=api:worker:tests python -m unittest discover -s tests -v
python -m compileall -q api worker scripts
node --check web/realtime.js
node --check web/realtime-i18n.js
bash -n worker/bootstrap.sh
bash -n worker/start.sh
python scripts/check_repository.py
~~~

## Models and licenses

Model: [FastVideo/FastH3-OmniRef-NVFP4-QAD](https://huggingface.co/FastVideo/FastH3-OmniRef-NVFP4-QAD), revision f01e6a23ac6066aa9eb622cf94b6259442e70ec2. Runtime: [hao-ai-lab/FastVideo](https://github.com/hao-ai-lab/FastVideo), commit 4d0a10d98914b6f0110454a8dc4ef89662fc3ac0. Weights are downloaded from the upstream provider at GPU startup. A fully locked dependency container is not included.

Source code is [MIT licensed](LICENSE). Model weights, likenesses, voices and product images have their respective rights and upstream terms; see [host-media notes](docs/HOSTS.md). Review actual product geometry, motion, audio and lip sync before commercial publication.
