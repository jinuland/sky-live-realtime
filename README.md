# Sky Live Realtime

**한국어** · [English](README.en.md)

[배포부터 전체 삭제까지](#배포부터-전체-삭제까지) · [실제 데모](#실제-데모) · [AWS 아키텍처](#aws에서-ai-라이브-호스트를-서빙하는-방법)

상품을 고르면 AI 호스트가 시연 영상을 만들고, 시청자 채팅 하나를 골라 다음 영상에서 답하는 라이브 쇼핑 데모입니다. FastH3가 영상과 음성을 함께 생성합니다.

- 시청 화면과 운영 화면을 분리합니다.
- 호스트·상품·방송 언어(한국어 / English / 日本語)·영상 해상도를 바꿀 수 있습니다.
- 실제 상품 사진을 참조하고 생성 클립을 순서대로 재생합니다.
- 새 AWS 계정에 CloudFormation으로 웹·API·저장소를 배포합니다. GPU는 별도 명령으로 시작합니다.
- 기본 호스트 18명의 이미지·프로필과 등록된 음성 참조를 포함합니다. 배포하면 호스트 선택 목록에 자동 등록됩니다.

## 실제 데모

[![고흐의 상품 설명과 댓글 답변 음성이 포함된 MP4](docs/media/demo-poster.jpg)](docs/media/live-demo.mp4)

**[▶ 음성 포함 MP4 보기·다운로드 (48초)](docs/media/live-demo.mp4)** — 고흐의 상품 소개와 지민님의 꽃병 높이 질문에 대한 실제 음성 답변입니다.

### 상품 판매와 시연

![뉴턴이 사과 커터를 소개하고 시연하는 실제 화면](docs/media/selling.gif)

### 호스트·판매 상품 변경

![뉴턴에서 고흐로 바꾸고 꽃병을 선택하는 실제 화면](docs/media/switching.gif)

### 시청자 댓글에 답변

![해바라기 포함 여부를 묻는 지민님의 질문에 고흐가 답하는 실제 화면](docs/media/chat.gif)

[MP4 화면 녹화 보기·다운로드](docs/media/live-demo.mp4) · [촬영·편집 정보](docs/media/README.md)

기존 운영 데모를 실제 조작한 화면입니다. GIF는 대기 구간 일부를 생략했습니다. MP4는 새로 녹화한 연속 화면에 실제 재생된 원본 클립의 음성을 재생 시각에 맞춰 포함합니다. 별도 TTS·더빙을 사용하지 않았습니다.

[아키텍처](docs/ARCHITECTURE.md) · [AWS 배포](docs/DEPLOYMENT.md) · [운영과 종료](docs/OPERATIONS.md) · [호스트 목록](docs/HOSTS.md) · [검증 범위](docs/VALIDATION.md) · [방송·고품질·Marketplace 확장](docs/EXTENSIONS.md)

기존 운영 데모는 [시청 화면](https://live.skycastle4u.com/realtime.html?view=1)과 [운영 화면](https://live.skycastle4u.com/realtime-controller.html)에서 볼 수 있습니다. 이 저장소를 배포하면 별도 주소와 별도 AWS 자원이 만들어집니다.

## 배포부터 전체 삭제까지

아래는 macOS/Linux의 bash 또는 zsh 기준입니다. 각 단계는 같은 저장소 디렉터리와 터미널에서 실행합니다. 명령이 실패하면 다음 단계로 넘기지 말고 아래의 장애 안내를 확인합니다. 새 GPU를 기동하기 전까지는 웹/API만 배포됩니다.

### 1. 준비 사항과 저장소 받기

- 로컬에 Git, Python 3.12, AWS CLI v2, FFmpeg/ffprobe가 필요합니다. Node.js는 개발 검증에만 사용합니다.
- 배포 프로필에는 CloudFormation·IAM/PassRole·S3·CloudFront·Lambda·API Gateway·EC2·SSM·Scheduler와 로그 관리 권한이 필요합니다. 제한된 조직 계정은 관리자가 이를 허용해야 합니다.
- GPU 리전에 인터넷 연결이 가능한 기본 VPC/기본 서브넷, 해당 P 계열 **Spot 여유 쿼터 192 vCPU**와 실제 용량이 필요합니다. 한 인스턴스에 GPU 8장이 포함됩니다.
- Bedrock의 기본 대사 모델 global.amazon.nova-2-lite-v1:0을 사용할 수 있어야 합니다. 자동 상품 사진 검토에는 global.anthropic.claude-sonnet-4-6 접근도 필요합니다.
- 상품 카탈로그와 시연 영상은 초기 상태가 비어 있습니다. 자신의 상품 사진·확인한 설명·구매 링크를 준비합니다. 호스트 18명의 프로필·참조 이미지는 자동 등록됩니다.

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

### 2. 내 AWS 계정과 이름 설정

my-aws를 본인의 AWS 프로필로 바꾸고, LIVE_STACK에는 이 계정에서 사용할 고유한 이름을 넣습니다. 같은 이름으로 다시 배포하면 기존 스택을 수정합니다. 웹 리전과 GPU 리전은 달라도 됩니다.

~~~bash
export LIVE_AWS_PROFILE="my-aws"
export LIVE_STACK="sky-live-demo"
export LIVE_WEB_REGION="us-east-1"
export LIVE_GPU_REGION="us-west-2"
~~~

SSO 프로필이 아직 없다면 한 번 설정한 뒤 로그인합니다. 이미 다른 방식으로 인증된 프로필이라면 SSO 명령은 생략하고 STS 계정 확인은 수행합니다.

~~~bash
aws configure sso --profile "$LIVE_AWS_PROFILE"
aws sso login --profile "$LIVE_AWS_PROFILE"
aws sts get-caller-identity --profile "$LIVE_AWS_PROFILE" --region "$LIVE_WEB_REGION" \
  --query '{Account:Account,Arn:Arn}' --output json
~~~

표시된 계정이 배포할 계정인지 확인합니다. 이후 seed/GPU/삭제 스크립트는 최초 배포 기록에 저장된 프로필과 계정을 사용합니다. 새 터미널에서는 저장소 디렉터리로 돌아와 source .venv/bin/activate와 위 네 변수 설정을 다시 실행합니다.

### 3. 웹/API 배포와 운영자 연결

~~~bash
python scripts/deploy.py --profile "$LIVE_AWS_PROFILE" \
  --region "$LIVE_WEB_REGION" --stack "$LIVE_STACK"
python scripts/open_controller.py --stack "$LIVE_STACK"
~~~

배포 명령이 **Installed 18 bundled selectable hosts**, **Site**, **Controller**를 출력할 때까지 기다립니다. Site는 공유할 시청 주소이고, Controller는 운영 화면입니다. open_controller.py는 이 컴퓨터의 기본 브라우저에 운영자 연결을 설정합니다. 다른 브라우저나 PC는 자동으로 운영자가 되지 않으며, 일반 시청·채팅에는 운영자 연결이 필요하지 않습니다.

**.runtime/$LIVE_STACK/ 폴더는 전체 삭제가 끝날 때까지 보관하세요.** deployment.json은 계정·리전·자원 기록, operator-token은 비밀 운영자 자격 증명입니다. 이 폴더를 Git에 올리거나 토큰이 담긴 연결 주소를 공유하지 마세요.

### 4. 첫 상품 등록 — 아래 두 방법 중 하나

**명령으로 직접 등록:** 실제로 확인한 사진으로 시작하는 방법입니다. 파일 경로를 자신의 이미지로 바꾸고, .runtime/demo-input.json의 host와 product를 편집합니다. 상품명·특징·구매 링크를 실제 정보로 바꾸세요. 새 커스텀 호스트가 추가되며 기본 18명은 유지됩니다.

~~~bash
cp examples/demo.json .runtime/demo-input.json
# .runtime/demo-input.json을 편집한 다음 실제 파일 경로를 넣으세요.
export LIVE_HOST_PHOTO="/absolute/path/my-host.jpg"
export LIVE_PRODUCT_FRONT="/absolute/path/product-front.jpg"
export LIVE_PRODUCT_USE="/absolute/path/product-use.jpg"

python scripts/seed.py --stack "$LIVE_STACK" \
  --config .runtime/demo-input.json \
  --portrait "$LIVE_HOST_PHOTO" \
  --product-images "$LIVE_PRODUCT_FRONT" "$LIVE_PRODUCT_USE"
~~~

직접 등록은 상품 사진 1~3장을 받습니다. --voice "/absolute/path/voice.wav"를 추가하면 선택적인 음색 참조도 등록합니다. affiliateConfirmed는 자신의 제휴 링크가 확인된 경우에만 true로 설정합니다.

**운영 화면에서 등록:** ＋ 버튼으로 상품명·설명·구매 링크와 완제품/사용 사진을 추가할 수도 있습니다. 이 방법은 GPU의 자동 사진 검토를 기다립니다. GPU를 아직 시작하지 않았다면 “사진 확인 대기”는 정상입니다. 상품이 준비될 때까지 여기서 기다리지 말고 다음 단계로 진행합니다. 수집이 차단되면 직접 사진을 보완하거나 위 seed.py 방식을 사용합니다.

### 5. GPU 기동과 설치 상태 확인

다음 명령은 과금되는 B300 8장 Spot 인스턴스 **한 대**를 생성하며 2시간 종료 예약을 설정합니다. 설치 시간도 한도에 포함됩니다. 브라우저를 닫는 것은 GPU 종료가 아닙니다. B200을 시험하려면 인스턴스 타입만 p6-b200.48xlarge로 바꾸며, 이 저장소의 두 타입은 모두 8장 인스턴스입니다.

~~~bash
python scripts/gpu.py start --stack "$LIVE_STACK" \
  --region "$LIVE_GPU_REGION" --instance-type p6-b300.48xlarge --max-hours 2
python scripts/gpu.py status --stack "$LIVE_STACK" --region "$LIVE_GPU_REGION"
~~~

출력의 running은 EC2 실행 상태이며 **모델 준비 완료를 뜻하지 않습니다.** 최초 설치는 패키지·모델 다운로드·커널 빌드·예열을 포함합니다. 실제 검증에서는 GPU 요청 후 첫 게시까지 약 15분이 걸렸으며 환경에 따라 더 걸릴 수 있습니다. 준비 중 같은 start 명령을 반복해 새 서버를 만들지 마세요.

다음은 Session Manager 플러그인 없이 AWS CLI로 로그를 확인하는 방법입니다. 먼저 Online이 나오는지 확인하고, 비어 있으면 잠시 뒤 같은 조회를 반복합니다.

~~~bash
LIVE_INSTANCE_ID=$(python -c 'import json,os,pathlib; print(json.loads((pathlib.Path(".runtime")/os.environ["LIVE_STACK"]/"gpu.json").read_text())["instance"])')
aws ssm describe-instance-information --profile "$LIVE_AWS_PROFILE" \
  --region "$LIVE_GPU_REGION" --filters "Key=InstanceIds,Values=$LIVE_INSTANCE_ID" \
  --query 'InstanceInformationList[].PingStatus' --output text
~~~

Online이 확인되면 아래 검사 명령을 전송합니다. 반환된 로그에서 bootstrap의 failed 여부, 모델 다운로드 진행, sky-live-realtime의 active 여부를 확인합니다. 설치 중에는 아직 모델 로그나 서비스가 없을 수 있습니다. 생성 중 일시적인 GPU 연결 대기 표시는 [운영 문서](docs/OPERATIONS.md)의 설명도 함께 보세요.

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

### 6. 방송 시작과 생성 검증

1. 운영 화면을 새로고침하고 등록한 상품·호스트·방송 언어를 선택한 뒤 “소리 켜고 방송 시작”을 누릅니다. GPU가 꺼져 있을 때의 사진 확인 대기는 모델 준비 뒤 처리됩니다.
2. 배포 명령이 출력한 Site 주소를 새 브라우저에서 열고 소리를 켭니다. 시청자는 운영자 토큰 없이 채팅할 수 있습니다. 최근 질문 중 하나를 선택해 다음 생성 구간에서 답하므로 즉시 답하거나 모든 질문에 답한다는 뜻은 아닙니다.
3. 방송이 활성화된 상태에서 아래 명령을 실행합니다. 새 클립 게시를 기다리고 해시·영상/음성 스트림·전체 디코딩을 검사합니다. 설치가 아직 끝나지 않았다면 먼저 5단계 로그를 확인하세요.

~~~bash
python scripts/verify.py --stack "$LIVE_STACK" --timeout 600
~~~

성공하면 .runtime/$LIVE_STACK/verified.json, verified-media.json, verified.mp4가 생깁니다. 이 검사는 실행 이후의 새 게시를 요구합니다. GPU가 이미 꺼져 있거나 방송을 시작하지 않았다면 기존 영상만 있어도 성공하지 않습니다. 브라우저의 실제 재생과 제품 형태·음성·동작 품질은 별도로 확인합니다.

### 7. 잠깐 종료할지, 전체 삭제할지 선택

| 목적 | 명령/영향 |
|---|---|
| 화면에서 방송만 멈추기 | 운영 화면의 “방송 멈추기”. GPU와 과금은 유지됩니다. |
| GPU만 종료하기 | 아래 gpu.py stop. 웹/API·데이터·일부 종료 안전장치는 남습니다. |
| 웹/API와 GPU 제거, 데이터 보존 | destroy.py에서 --delete-data를 생략합니다. 보존 버킷 비용은 남을 수 있습니다. |
| **전부 제거하기** | **8단계의 destroy.py --delete-data**. GPU를 미리 stop할 필요 없이 전체 정리합니다. |

GPU만 종료하려는 경우:

~~~bash
python scripts/gpu.py stop --stack "$LIVE_STACK" --region "$LIVE_GPU_REGION"
python scripts/gpu.py status --stack "$LIVE_STACK" --region "$LIVE_GPU_REGION"
~~~

stop은 종료 요청입니다. status에 shutting-down이 남으면 기다렸다 다시 조회합니다. 이 스크립트는 활성 상태만 출력하므로 해당 스택에 []가 나오면 그 리전의 활성 GPU가 없는 상태입니다. 전체 삭제가 목적이면 다음 단계로 진행하세요.

### 8. 데이터까지 전체 삭제하고 완료 확인

필요한 MP4·입력·메타데이터를 먼저 백업합니다. 검증된 샘플은 6단계의 로컬 파일로 남습니다. 전체 카탈로그·다른 클립까지 보관하려면 상태 버킷을 별도로 내려받을 수 있습니다.

~~~bash
LIVE_STATE_BUCKET=$(python -c 'import json,os,pathlib; print(json.loads((pathlib.Path(".runtime")/os.environ["LIVE_STACK"]/"deployment.json").read_text())["StateBucket"])')
# 선택 사항: 현재 객체 백업. 모든 과거 버전 백업을 뜻하지는 않습니다.
aws s3 sync "s3://$LIVE_STATE_BUCKET/live-studio/" ".runtime/$LIVE_STACK/backup/live-studio/" \
  --profile "$LIVE_AWS_PROFILE" --region "$LIVE_WEB_REGION"
~~~

먼저 삭제 계획을 확인하고, 같은 스택/리전을 대상으로 전체 삭제를 실행합니다. **--delete-data는 두 버킷의 모든 버전·삭제 표식까지 영구 삭제합니다.** destroy.py는 GPU 종료를 확인한 뒤 예약·전용 역할·디스크·보안 그룹, CloudFormation·로그·버킷을 정리합니다. CloudFront 삭제에는 수 분 이상 걸릴 수 있습니다.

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
print(json.dumps(r, ensure_ascii=False, indent=2))
if not (r.get("complete") is True and r.get("dataDeleted") is True
        and r.get("leftovers") == [] and r.get("retainedBuckets") == []
        and r.get("finishedAt", 0) >= float(os.environ["LIVE_CLEANUP_STARTED_AT"])):
    raise SystemExit("전체 삭제가 확인되지 않았습니다. 기록을 보관하고 같은 destroy 명령으로 재개하세요.")
print("전체 삭제 확인 완료")
PYCODE
~~~

명령이 성공 종료하고 최신 cleanup.json에 complete=true, dataDeleted=true, leftovers=[], retainedBuckets=[]가 있어야 전체 삭제 완료입니다. 중간 실패 시 .runtime 폴더를 지우지 말고 같은 destroy 명령으로 재개합니다. 여러 GPU 리전에서 시도했다면 --gpu-region을 리전마다 반복 지정하세요. AWS 콘솔에서 스택만 삭제하면 Retain 버킷 등이 남으므로 이 명령의 대체가 아닙니다.

### 막혔을 때

| 증상 | 확인할 내용 |
|---|---|
| AWS 인증 만료 | 해당 프로필로 다시 로그인하고 같은 명령을 재실행합니다. 계정/리전 불일치는 다른 스택 이름 또는 올바른 기존 기록으로 해결합니다. |
| Spot 용량/쿼터 오류 | GPU 리전의 해당 타입 지원·여유 쿼터·실제 용량을 확인합니다. 이 스크립트는 Spot 방식이며 온디맨드 자동 전환은 하지 않습니다. 포기할 때도 같은 스택의 destroy로 남은 웹/보안 그룹을 정리합니다. |
| 사진 확인이 계속 대기 | GPU와 검토 모델 접근을 확인하거나 직접 검토한 사진을 seed.py로 등록합니다. |
| running인데 영상 없음 | 설치·모델 로드·첫 예열과 방송 시작 여부를 확인합니다. verify의 600초는 GPU 전체 설치 시간을 뜻하지 않습니다. |
| 운영자 연결 필요 | 같은 컴퓨터에서 open_controller.py를 다시 실행합니다. 시청 주소에는 토큰을 공유하지 않습니다. |
| 삭제 중 실패 | cleanup-plan.json과 deployment.json을 보관하고 원인 해결 후 같은 destroy 명령을 다시 실행합니다. |

더 자세한 장애 대응·데이터 보존은 [운영 문서](docs/OPERATIONS.md), 실제 확인한 범위는 [배포 검증 기록](docs/DEPLOYMENT-VALIDATION.md)에 있습니다.

## AWS에서 AI 라이브 호스트를 서빙하는 방법

현재 버전은 GPU 생성과 웹 배포를 분리합니다. 상주 FastH3 워커가 호스트·상품 사진과 대사를 받아 원본 A/V를 생성하고 S3에 게시합니다. 시청자는 CloudFront 웹에서 API를 조회하고 다음 MP4를 미리 읽어 이어 재생합니다. Bedrock은 상품 진행과 채팅 답변 대사를 준비합니다.

![현재 AWS 서비스 구성](docs/architecture/current.ko.png)

[SVG](docs/architecture/current.ko.svg)

같은 생성 파이프라인을 다음처럼 확장할 수 있습니다. 아래 경로의 추가 자원과 공급사 어댑터는 설계이며 현재 템플릿에는 포함하지 않습니다.

### Amazon IVS 쇼핑 방송과 댓글 응답

![Amazon IVS 쇼핑 방송과 댓글 응답](docs/architecture/ivs.ko.png)

[SVG](docs/architecture/ivs.ko.svg)

### Elemental 방송 편성·여러 출력

![Elemental 방송 편성·여러 출력](docs/architecture/elemental.ko.png)

[SVG](docs/architecture/elemental.ko.svg)

### FastH3 고품질 광고·쇼츠

![FastH3 고품질 광고·쇼츠](docs/architecture/quality.ko.png)

[SVG](docs/architecture/quality.ko.svg)

### AWS Marketplace의 Kling·Seedance

![AWS Marketplace의 Kling·Seedance](docs/architecture/marketplace.ko.png)

[SVG](docs/architecture/marketplace.ko.svg)

IVS는 영상 전달을 담당합니다. 질문에 답할 때의 생성·대기열 시간은 별도로 더해집니다. 고품질 제작에서는 해상도·참조·장면·후보 수를 바꾸고 제품 형태와 음성을 검수합니다. Kling·Seedance는 Marketplace 공급사 API로 연결하며, Secrets Manager에 키를 보관합니다. 모델 가중치나 공급사 어댑터가 이 저장소에 들어 있다는 뜻은 아닙니다.

전체 AWS 아이콘 아키텍처, 공식 서비스 문서, 공급사 링크와 비교 기준은 **[확장 가이드](docs/EXTENSIONS.md)**에서 설명합니다.

[AWS 공식 아키텍처 아이콘](https://aws.amazon.com/architecture/icons/)을 사용했습니다. 그림 원본과 생성 방법은 [다이어그램 문서](docs/architecture/README.md)에 있습니다.

## 구성

| 경로 | 용도 |
|---|---|
| web/ | 시청·운영 화면, 한국어·영어·일본어 UI |
| api/ | Lambda API, 호스트·상품 선택, 공개 채팅, 상태와 미디어 URL |
| worker/ | FastH3 상주 GPU 워커, 대사·시연 계획, 사진 수집, 네이티브 A/V |
| assets/hosts.json | 배포 시 등록하는 기본 호스트 |
| assets/hosts/ | 기본 호스트의 이미지와 음성 참조 |
| infra/stack.json | S3, CloudFront, API Gateway, Lambda, IAM |
| scripts/ | 배포, GPU 시작·종료, 호스트·상품 등록, 검증 |
| tests/ | API 권한·경합·채팅·호스트 전환·참조 처리 회귀 테스트 |

## 성능

2026-12-10 기존 운영 B300 8장 시험에서 384×672 / 24fps / 362프레임(파일 길이 약 15.084초)의 반복 상품 영상은 서버 게시까지 약 14~16초, 채팅 답변은 약 19초였습니다. 첫 실행은 패키지 설치·모델 다운로드·CUDA 커널 컴파일과 예열을 포함해 훨씬 오래 걸립니다.

입력 사진·음성·제품 참조 수, 출력 해상도, 대사 모델과 캐시에 따라 달라집니다. 서버 게시 시간과 브라우저 재생 준비 시간은 별도 지표입니다. 모든 요청이 15초 이내로 준비되는 SLA는 제공하지 않습니다.

2026-12-11 독립 검증 스택에서 실제 배포와 B300 생성·공개 재생을 확인했습니다. 발견한 S3 권한 오류를 수정했으며, 검증 범위와 제거 결과는 [실제 배포 검증 기록](docs/DEPLOYMENT-VALIDATION.md)에 있습니다.

## 접근 방식

시청과 채팅은 공개입니다. 상품 추가·호스트 변경·방송 시작·중지는 운영자 토큰을 사용합니다. 새 배포는 PUBLIC_CONTROLLER=0으로 시작합니다. 운영자 토큰은 로컬 .runtime/STACK/operator-token에 0600 권한으로 저장되며 Git에서 제외됩니다. scripts/open_controller.py로 이 브라우저를 연결합니다.

기본 구조는 한 방송 상태를 공유합니다. 여러 시청자가 같은 방송과 채팅을 봅니다. 방문자별 독립 방송이나 결제·주문 처리는 별도 구현이 필요합니다.

## 개발 검증

~~~bash
PYTHONPATH=api:worker:tests python -m unittest discover -s tests -v
python -m compileall -q api worker scripts
node --check web/realtime.js
node --check web/realtime-i18n.js
bash -n worker/bootstrap.sh
bash -n worker/start.sh
python scripts/check_repository.py
~~~

## 모델과 라이선스

모델은 [FastVideo/FastH3-OmniRef-NVFP4-QAD](https://huggingface.co/FastVideo/FastH3-OmniRef-NVFP4-QAD), 리비전 f01e6a23ac6066aa9eb622cf94b6259442e70ec2를 사용합니다. 추론 런타임은 [hao-ai-lab/FastVideo](https://github.com/hao-ai-lab/FastVideo), 커밋 4d0a10d98914b6f0110454a8dc4ef89662fc3ac0입니다.

모델 가중치는 GPU 기동 시 원 배포처에서 내려받습니다. 설치 의존성 전체가 고정된 컨테이너 이미지는 아직 포함하지 않습니다. 소스 코드는 [MIT](LICENSE)입니다. 모델과 인물·음성·상품 이미지에는 각각의 권리와 원 배포처 이용 조건이 적용됩니다. 포함 미디어 범위는 [호스트 문서](docs/HOSTS.md)에 기록합니다.
