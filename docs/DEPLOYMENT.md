# 새 AWS 계정에 배포

처음 시작한다면 **[README의 1~8단계](../README.md#배포부터-전체-삭제까지)**를 순서대로 따라가세요. 저장소 받기·인증·상품 등록·GPU 설치 로그·시청·전체 삭제와 완료 판정을 한곳에 정리했습니다. 아래는 세부 설정 참고입니다.

## 사전 준비

- Git, Python 3.12, AWS CLI v2, FFmpeg/ffprobe
- CloudFormation, IAM, S3, CloudFront, Lambda, API Gateway, EC2, SSM, Scheduler 관리 권한
- GPU 리전의 P 계열 Spot 쿼터. 8장 인스턴스는 192 vCPU가 필요합니다.
- 대사 모델과 사진 검토 모델의 Bedrock 사용 권한. 대사 기본값은 global.amazon.nova-2-lite-v1:0이고, 사진 검토는 global.anthropic.claude-sonnet-4-6을 사용합니다.
- GPU 리전의 기본 VPC, 인터넷 연결, 기본 서브넷
- 실제 상품 사진·확인된 정보·HTTPS 구매 링크

## 1. 웹·API 배포

my-aws는 자신의 AWS 프로필로 바꿉니다. 아직 SSO 프로필이 없으면 먼저 aws configure sso --profile my-aws를 실행합니다. SSO가 아닌 인증 프로필은 로그인 명령을 생략할 수 있습니다. STS 계정 확인은 생략하지 않습니다.

~~~bash
git clone https://github.com/jinuland/sky-live-realtime.git
cd sky-live-realtime
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
aws sso login --profile my-aws
aws sts get-caller-identity --profile my-aws --region us-east-1
python scripts/deploy.py --profile my-aws --region us-east-1 --stack sky-live-demo
~~~

CloudFormation은 정적 웹 S3·CloudFront, 비공개 상태 버킷, HTTP API·Lambda, API/GPU IAM 역할을 생성합니다. CloudFront 초기 생성에는 수 분 이상 걸릴 수 있습니다. 기본 호스트가 자동 등록됩니다. 재배포 시 기존 상품·방송 상태는 유지하고 포함 호스트의 같은 ID는 갱신합니다.

배포 기록과 운영자 토큰은 .runtime/sky-live-demo/에 저장됩니다. 전체 삭제가 끝날 때까지 이 폴더를 유지합니다. 기존 데모 주소 대신 이 배포가 출력한 Site·Controller 주소를 사용합니다.

~~~bash
python scripts/open_controller.py --stack sky-live-demo
~~~

스크립트가 토큰을 담은 URL fragment로 운영 화면을 엽니다. 화면은 fragment를 URL에서 지우고 현재 브라우저 localStorage에 보관합니다. 다른 브라우저는 해당 브라우저에서 연결해야 운영할 수 있습니다. 시청 주소는 토큰 없이 공유할 수 있습니다.

## 2. 상품 등록

운영 화면의 ＋ 버튼에서 상품을 추가할 수 있습니다. 처음에는 GPU가 꺼져 있으므로 자동 사진 검토가 대기 상태로 남습니다. 검토와 영상 생성은 GPU 준비 후 진행됩니다.

직접 검토한 사진으로 시작하려면 예제 구성을 실제 제품에 맞게 편집하고 실행합니다.

~~~bash
cp examples/demo.json .runtime/my-demo.json
# .runtime/my-demo.json의 host / product를 편집합니다.
python scripts/seed.py --stack sky-live-demo \
  --config .runtime/my-demo.json \
  --portrait /absolute/path/my-host.jpg \
  --product-images /absolute/path/product-front.jpg /absolute/path/product-use.jpg
~~~

--voice /absolute/path/voice.wav를 추가하면 음색 참조를 등록합니다. seed.py는 예제 호스트를 추가하며 기본 호스트 목록도 유지합니다. 직접 올린 사진은 운영자가 확인한 참조로 등록합니다. affiliateConfirmed는 본인 제휴 링크가 실제 확인됐을 때만 true로 설정하세요.

## 3. GPU 시작

~~~bash
python scripts/gpu.py start --stack sky-live-demo \
  --region us-west-2 --instance-type p6-b300.48xlarge --max-hours 2
~~~

B200을 사용하려면 --instance-type p6-b200.48xlarge로 바꿉니다. Spot 용량 부족·쿼터 부족은 AWS 응답을 확인해야 합니다. 두 GPU 타입의 동일 속도를 보장하지 않습니다.

이 예제는 설치 시간을 포함해 2시간 뒤 종료를 예약하며, 설치 중에도 GPU 비용이 발생합니다. EC2의 running은 모델 준비 완료를 뜻하지 않습니다. 모델·패키지 다운로드와 커널 컴파일 후 sky-live-realtime.service가 시작됩니다. 새 서버의 첫 준비에는 수 분에서 수십 분이 걸릴 수 있습니다. 모델은 고정 리비전이지만 설치 패키지 전체의 lockfile은 아직 없습니다.

대화형 aws ssm start-session은 로컬 Session Manager plugin이 필요합니다. 플러그인 없는 로그 조회 명령은 [README 5단계](../README.md#5-gpu-기동과-설치-상태-확인)에 있습니다.

~~~bash
python scripts/gpu.py status --stack sky-live-demo --region us-west-2
aws ssm start-session --profile my-aws --region us-west-2 --target INSTANCE_ID
# SSM 셸 내부에서
tail -n 30 /opt/sky-gpu/bootstrap.log
tail -n 20 /opt/sky-gpu/model-download.log
journalctl -u sky-live-realtime -n 30 --no-pager
nvidia-smi
~~~

운영 화면에서 상품·호스트를 고르고 방송을 시작합니다.

## 4. 생성 검증

~~~bash
python scripts/verify.py --stack sky-live-demo --timeout 600
~~~

방송 시작 뒤 실행해야 하며, 검사 실행 이후의 새 클립 게시·파일 해시·실제 영상/음성 스트림과 전체 디코딩을 확인합니다. 성공 시 .runtime/sky-live-demo/verified.json, verified-media.json, verified.mp4가 저장됩니다. 서버 게시 시간은 브라우저 canplay까지 걸린 시간과 다릅니다. 시청 화면에서 소리를 켜고 인물·제품 형태·대사·동작·다음 구간 연결을 직접 확인하세요.

## 5. 종료

~~~bash
python scripts/gpu.py stop --stack sky-live-demo --region us-west-2
python scripts/gpu.py status --stack sky-live-demo --region us-west-2
~~~

stop은 종료 요청이며 status는 활성 상태만 보여줍니다. shutting-down이면 기다려 다시 확인하고, []면 해당 스택/리전에 활성 GPU가 없는 상태입니다. 이 명령만으로 웹/API·예약·데이터 전체가 삭제되지는 않습니다. GPU가 끝나도 S3와 웹 비용은 남을 수 있습니다. 전체 제거는 다음 명령을 사용합니다. --delete-data는 모든 버전의 데이터까지 영구 삭제하므로 먼저 필요한 파일을 백업하세요.

~~~bash
python scripts/destroy.py --stack sky-live-demo --gpu-region us-west-2 --dry-run
python scripts/destroy.py --stack sky-live-demo --gpu-region us-west-2 --delete-data
~~~

삭제 순서와 재개 방법은 [운영 문서](OPERATIONS.md)에 있습니다.

## 공개 운영 화면

기본 운영 화면은 토큰이 필요합니다. 공개 조작 데모가 필요하면 Lambda의 PUBLIC_CONTROLLER=1을 명시적으로 설정할 수 있습니다. 이 경우 방문자가 호스트·상품·방송 상태를 바꾸고 GPU 생성 요청을 만들 수 있습니다. 공개 운영을 끝낼 때는 PUBLIC_CONTROLLER를 직접 0으로 되돌려야 합니다. 같은 CloudFormation 템플릿과 코드만 다시 배포해도 수동 변경된 환경 변수가 자동 복구된다고 가정하지 마세요.
