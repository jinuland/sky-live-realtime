# Sky Live Realtime

**한국어** · [English](README.en.md)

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

## 빠른 시작

Python 3.12, AWS CLI v2, FFmpeg, 배포 권한이 있는 AWS 프로필이 필요합니다.

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
aws sso login --profile my-aws

python scripts/deploy.py --profile my-aws --region us-east-1 --stack sky-live-demo
python scripts/open_controller.py --stack sky-live-demo
~~~

웹 배포가 끝나면 18명 호스트를 선택할 수 있습니다. 먼저 운영 화면에서 상품 이름·확인된 설명·실제 상품 사진·구매 링크를 추가하거나, [배포 문서](docs/DEPLOYMENT.md)의 명령으로 예제 상품을 등록하세요.

~~~bash
python scripts/gpu.py start --stack sky-live-demo --region us-west-2 --max-hours 4
python scripts/gpu.py status --stack sky-live-demo --region us-west-2
~~~

GPU 설치와 예열이 끝나면 운영 화면에서 상품과 호스트를 고르고 방송을 시작합니다. 작업이 끝나면 아래 명령으로 GPU를 종료합니다.

~~~bash
python scripts/gpu.py stop --stack sky-live-demo --region us-west-2
~~~

전체 검증 자원을 데이터까지 삭제하려면 python scripts/destroy.py --stack sky-live-demo --gpu-region us-west-2 --delete-data를 사용합니다. 먼저 --dry-run으로 계획을 확인하세요. [전체 제거와 데이터 보존](docs/OPERATIONS.md)을 설명합니다.

max-hours는 게스트 종료와 AWS Scheduler 종료 예약에 함께 적용됩니다. 기본값은 4시간입니다. 인스턴스 종료 후 루트 디스크도 삭제됩니다. 다시 시작하면 실행 환경을 새로 설치합니다.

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
