# Sky Live Realtime

[한국어](README.md) · **English**

[Deploy through teardown](#deploy-verify-and-completely-remove-the-stack) · [Demo](#watch-the-demo) · [AWS architecture](#serve-ai-live-hosts-on-aws)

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

## Deploy, verify and completely remove the stack

Commands below assume bash/zsh on macOS or Linux, from the same checkout and terminal. If a command fails, resolve it using the troubleshooting section before continuing. Web/API deployment and GPU allocation are separate steps.

### 1. Prerequisites and checkout

- Install Git, Python 3.12, AWS CLI v2 and FFmpeg/ffprobe. Node.js is needed only for development checks.
- The deployment profile needs CloudFormation, IAM/PassRole, S3, CloudFront, Lambda, API Gateway, EC2, SSM, Scheduler and log-management permissions. Organization policies must permit them.
- The GPU region needs an internet-connected default VPC/subnet, **192 spare Spot vCPUs** for the selected P-family type, and actual capacity. One supported instance contains eight GPUs.
- Enable access to the default Bedrock dialogue model global.amazon.nova-2-lite-v1:0. Automatic photo review also uses global.anthropic.claude-sonnet-4-6.
- The initial product catalog and generated-video queue are empty. Supply actual product photos, verified facts and a purchase URL. Eighteen host profiles and reference portraits are installed automatically.

~~~bash
git clone https://github.com/jinuland/sky-live-realtime.git
cd sky-live-realtime
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

python --version
aws --version
ffmpeg -version
ffprobe -version
~~~

### 2. Choose your account and names

Replace my-aws with your AWS profile and choose a unique stack name in that account. Redeploying the same name updates that stack. Web and GPU regions may differ.

~~~bash
export LIVE_AWS_PROFILE="my-aws"
export LIVE_STACK="sky-live-demo"
export LIVE_WEB_REGION="us-east-1"
export LIVE_GPU_REGION="us-west-2"
~~~

Configure SSO once if needed, then sign in. Skip SSO commands for a profile already authenticated by another method, but still check STS identity.

~~~bash
aws configure sso --profile "$LIVE_AWS_PROFILE"
aws sso login --profile "$LIVE_AWS_PROFILE"
aws sts get-caller-identity --profile "$LIVE_AWS_PROFILE" --region "$LIVE_WEB_REGION" \
  --query '{Account:Account,Arn:Arn}' --output json
~~~

Confirm the account before proceeding. Later seed/GPU/destroy commands use the profile and account saved by deployment. In a new terminal, return to this checkout, activate .venv and restore these four variables.

### 3. Deploy web/API and connect the operator

~~~bash
python scripts/deploy.py --profile "$LIVE_AWS_PROFILE" \
  --region "$LIVE_WEB_REGION" --stack "$LIVE_STACK"
python scripts/open_controller.py --stack "$LIVE_STACK"
~~~

Wait for **Installed 18 bundled selectable hosts**, **Site** and **Controller**. Site is the public viewer URL; Controller is the operator page. open_controller.py connects the default browser on this computer. Other browsers/PCs do not automatically become operators. Viewing and public chat do not require operator credentials.

**Keep .runtime/$LIVE_STACK/ until teardown is complete.** deployment.json records ownership, regions and resources; operator-token is a secret. Do not commit this folder or share credential-bearing connection links.

### 4. Register your first product — choose one route

**Direct registration with reviewed photos:** copy the input example, edit its host/product fields and replace the paths below with actual files. Use verified product facts and a real purchase URL. This adds a custom host while retaining the eighteen bundled hosts.

~~~bash
cp examples/demo.json .runtime/demo-input.json
# Edit .runtime/demo-input.json, then set actual file paths.
export LIVE_HOST_PHOTO="/absolute/path/my-host.jpg"
export LIVE_PRODUCT_FRONT="/absolute/path/product-front.jpg"
export LIVE_PRODUCT_USE="/absolute/path/product-use.jpg"

python scripts/seed.py --stack "$LIVE_STACK" \
  --config .runtime/demo-input.json \
  --portrait "$LIVE_HOST_PHOTO" \
  --product-images "$LIVE_PRODUCT_FRONT" "$LIVE_PRODUCT_USE"
~~~

One to three product images are accepted. Add --voice "/absolute/path/voice.wav" for an optional timbre reference. Set affiliateConfirmed=true only for a verified affiliate link of your own.

**Controller registration:** use the ＋ button to supply a name, facts, purchase link and complete-product/use photographs. This route waits for GPU photo review. A pending-photo state before GPU startup is normal: continue to the next step instead of waiting here. If collection is blocked, supplement the images or use the direct seed route above.

### 5. Start the GPU and inspect installation

This allocates **one billable eight-GPU B300 Spot instance** with a two-hour termination deadline, including installation time. Closing a browser does not stop the GPU. Use p6-b200.48xlarge instead for B200; both supported types contain eight GPUs.

~~~bash
python scripts/gpu.py start --stack "$LIVE_STACK" \
  --region "$LIVE_GPU_REGION" --instance-type p6-b300.48xlarge --max-hours 2
python scripts/gpu.py status --stack "$LIVE_STACK" --region "$LIVE_GPU_REGION"
~~~

EC2 running **does not mean the model is ready**. First startup downloads packages/models, builds kernels and warms up. The validated run first published a clip approximately 15 minutes after allocation; your environment may take longer. Do not repeatedly start another worker while installation is in progress.

The following AWS CLI checks do not require the interactive Session Manager plugin. Wait until the managed instance reports Online; repeat the query later if it is empty.

~~~bash
LIVE_INSTANCE_ID=$(python -c 'import json,os,pathlib; print(json.loads((pathlib.Path(".runtime")/os.environ["LIVE_STACK"]/"gpu.json").read_text())["instance"])')
aws ssm describe-instance-information --profile "$LIVE_AWS_PROFILE" \
  --region "$LIVE_GPU_REGION" --filters "Key=InstanceIds,Values=$LIVE_INSTANCE_ID" \
  --query 'InstanceInformationList[].PingStatus' --output text
~~~

After Online, run this inspection. Check bootstrap failures, model-download progress and whether sky-live-realtime is active. The model log/service may not exist during early installation. See [operations](docs/OPERATIONS.md) for temporarily stale GPU-online indicators during long generation calls.

~~~bash
LIVE_LOG_COMMAND_ID=$(aws ssm send-command --profile "$LIVE_AWS_PROFILE" \
  --region "$LIVE_GPU_REGION" --instance-ids "$LIVE_INSTANCE_ID" \
  --document-name AWS-RunShellScript \
  --parameters '{"commands":["systemctl show sky-live-bootstrap sky-live-realtime -p Id -p ActiveState -p SubState -p Result","tail -n 20 /opt/sky-gpu/bootstrap.log","if [ -f /opt/sky-gpu/model-download.log ]; then tail -n 5 /opt/sky-gpu/model-download.log; fi","nvidia-smi --query-gpu=index,name,memory.used --format=csv,noheader"]}' \
  --query 'Command.CommandId' --output text)
aws ssm wait command-executed --profile "$LIVE_AWS_PROFILE" \
  --region "$LIVE_GPU_REGION" --command-id "$LIVE_LOG_COMMAND_ID" --instance-id "$LIVE_INSTANCE_ID"
aws ssm get-command-invocation --profile "$LIVE_AWS_PROFILE" \
  --region "$LIVE_GPU_REGION" --command-id "$LIVE_LOG_COMMAND_ID" --instance-id "$LIVE_INSTANCE_ID" \
  --query '{Status:Status,Output:StandardOutputContent,Errors:StandardErrorContent}' --output json
~~~

### 6. Start the broadcast and verify generation

1. Refresh the controller, select a registered product, host and broadcast language, then start with sound. Pending automatic photo checks run after GPU preparation.
2. Open the printed Site URL in another browser and enable sound. Viewers can chat without operator credentials. One recent question may be selected for a subsequent generated segment; replies are neither immediate nor guaranteed for every question.
3. With broadcasting enabled, run the verifier below. It waits for a new publication, checks the hash and A/V streams, and fully decodes the file. Inspect installation logs first if setup has not finished.

~~~bash
python scripts/verify.py --stack "$LIVE_STACK" --timeout 600
~~~

Success creates .runtime/$LIVE_STACK/verified.json, verified-media.json and verified.mp4. Publication must occur after the verifier starts; existing clips alone do not pass when the GPU is stopped or broadcasting is disabled. Review actual browser playback, product geometry, motion and speech separately.

### 7. Choose pause, compute stop or full teardown

| Goal | Effect |
|---|---|
| Pause broadcasting in the controller | Generation pauses; GPU allocation and charges remain. |
| Stop GPU only | gpu.py stop below; web/API/data and some shutdown safeguards remain. |
| Remove web/API/GPU, keep data | Run destroy.py without --delete-data; retained buckets may still incur charges. |
| **Remove everything** | **Use step 8 with --delete-data**; no separate GPU stop is required. |

For GPU-only termination:

~~~bash
python scripts/gpu.py stop --stack "$LIVE_STACK" --region "$LIVE_GPU_REGION"
python scripts/gpu.py status --stack "$LIVE_STACK" --region "$LIVE_GPU_REGION"
~~~

stop requests termination. If status shows shutting-down, wait and query again. It lists active instance states only; [] means no active worker for this stack in that region. Continue below for complete teardown.

### 8. Delete all data/resources and confirm completion

Back up any needed videos, references and metadata first. Step 6 preserves its verified sample locally. To also save the catalog and other current objects, you may copy the state prefix:

~~~bash
LIVE_STATE_BUCKET=$(python -c 'import json,os,pathlib; print(json.loads((pathlib.Path(".runtime")/os.environ["LIVE_STACK"]/"deployment.json").read_text())["StateBucket"])')
# Optional: current objects, not a backup of every historical version.
aws s3 sync "s3://$LIVE_STATE_BUCKET/live-studio/" ".runtime/$LIVE_STACK/backup/live-studio/" \
  --profile "$LIVE_AWS_PROFILE" --region "$LIVE_WEB_REGION"
~~~

Review the plan, then delete the same stack/region. **--delete-data permanently removes all versions and delete markers from both buckets.** Teardown verifies GPU termination before removing schedules, dedicated roles, disks/groups, the stack, logs and buckets. CloudFront deletion may take several minutes.

~~~bash
python scripts/destroy.py --stack "$LIVE_STACK" --gpu-region "$LIVE_GPU_REGION" \
  --delete-data --dry-run
export LIVE_CLEANUP_STARTED_AT=$(python -c 'import time; print(time.time())')
python scripts/destroy.py --stack "$LIVE_STACK" --gpu-region "$LIVE_GPU_REGION" --delete-data

python - <<'PYCODE'
import json, os
from pathlib import Path
p = Path(".runtime") / os.environ["LIVE_STACK"] / "cleanup.json"
r = json.loads(p.read_text())
print(json.dumps(r, indent=2))
if not (r.get("complete") is True and r.get("dataDeleted") is True
        and r.get("leftovers") == [] and r.get("retainedBuckets") == []
        and r.get("finishedAt", 0) >= float(os.environ["LIVE_CLEANUP_STARTED_AT"])):
    raise SystemExit("Full deletion is not verified. Keep local records and rerun the same destroy command.")
print("Full deletion confirmed")
PYCODE
~~~

The command must exit successfully and the latest cleanup.json must contain complete=true, dataDeleted=true, leftovers=[] and retainedBuckets=[]. Preserve .runtime after a failure and resume with the same destroy command. Repeat --gpu-region for every GPU region attempted. Deleting only the CloudFormation stack in the console leaves retained buckets and is not a substitute for this procedure.

### Troubleshooting

| Symptom | Next check |
|---|---|
| Expired AWS login | Authenticate the same profile and retry. Resolve account/region mismatches with the correct existing record or a distinct stack name. |
| Spot capacity/quota failure | Check regional type support, spare quota and capacity. This script uses Spot and does not automatically fall back to On-Demand. Use destroy to clean web/SG resources if abandoning the attempt. |
| Photo review remains queued | Check GPU and review-model access, or register reviewed photos through seed.py. |
| EC2 is running but no video | Check setup, model loading/warmup and whether the broadcast was started. The verifier's 600 seconds is not the entire GPU installation deadline. |
| Operator connection required | Rerun open_controller.py on this computer; share only the viewer link. |
| Teardown interrupted | Preserve cleanup-plan.json/deployment.json, resolve the error and rerun the same destroy command. |

See [operations](docs/OPERATIONS.md) for more recovery details and the [actual validation report](docs/DEPLOYMENT-VALIDATION.en.md) for tested coverage.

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
