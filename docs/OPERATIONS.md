# 운영

## 생성이 멈췄을 때

1. scripts/gpu.py status로 실제 EC2 상태를 확인합니다.
2. SSM으로 bootstrap.log, model-download.log, journalctl -u sky-live-realtime을 확인합니다.
3. API의 phase, online, error, seq, 마지막 게시 시각을 확인합니다.
4. thinking이 계속되면 Bedrock 모델 권한·쿼터·대사 응답을 확인합니다.
5. generating이 길면 GPU 사용률과 JIT 컴파일 프로세스를 확인합니다. 새 서버의 커널 컴파일은 반복 생성 시간과 구분합니다.

현재 워커는 긴 생성 호출 중 상태를 갱신하지 않으므로 첫 예열이 25초 이상이면 API가 일시적으로 online=false를 표시할 수 있습니다. 실제 EC2 상태와 서비스 로그를 함께 확인해야 합니다.

## 방송과 서버 종료

운영 화면의 방송 멈추기는 생성 루프를 대기 상태로 전환합니다. GPU 인스턴스를 종료하려면 scripts/gpu.py stop을 실행합니다.

기본 GPU 요청은 Spot 한 대이며 자동 재생성 Fleet을 생성하지 않습니다. max-hours 이후 게스트와 Scheduler가 종료를 요청합니다. 종료 예약 설치에 실패하면 인스턴스도 종료 요청합니다.

수동 종료 후 남은 sky-live-stop-INSTANCE_ID Scheduler/IAM 역할은 다음 순서로 제거합니다.

~~~bash
aws ec2 describe-instances --profile my-aws --region us-west-2 \
  --instance-ids INSTANCE_ID --query 'Reservations[].Instances[].State.Name'
# terminated를 확인한 후
aws scheduler delete-schedule --profile my-aws --region us-west-2 \
  --name sky-live-stop-INSTANCE_ID
aws iam delete-role-policy --profile my-aws \
  --role-name sky-live-stop-INSTANCE_ID --policy-name stop-one
aws iam delete-role --profile my-aws --role-name sky-live-stop-INSTANCE_ID
~~~

예약이 이미 실행됐다면 ActionAfterCompletion=DELETE로 예약이 삭제됩니다. IAM 역할은 별도로 삭제합니다. 보안 그룹은 다음 GPU 시작에 재사용합니다.

## 데이터와 전체 제거

상태 버킷은 비공개이며 생성 클립은 7일 후 만료됩니다. 카탈로그·호스트·미디어 참조·요청 기록은 보존됩니다. 호스트 portrait와 제품 썸네일은 사이트에 공개 표시됩니다. 음성 참조·생성 MP4는 비공개 버킷에 저장되고 MP4는 기간 제한 서명 URL로 읽습니다.

두 버킷은 DeletionPolicy=Retain으로 스택 삭제 후에도 내용이 남습니다. 전체 제거 시 GPU 종료와 데이터 백업 후 스택을 삭제하고, 보존 버킷의 버전과 삭제 표식까지 정리해야 합니다.

## 성능과 비용 측정

- renderSeconds는 모델 호출부터 MP4 저장까지입니다.
- readySeconds는 대사 준비·생성·업로드·게시를 포함합니다.
- 브라우저 준비에는 폴링·다운로드·디코딩 지연이 추가됩니다.
- 편당 GPU 비용은 실제 시간당 요금 × GPU 점유 시간 / 3600입니다.
- 설치·예열·유휴 시간, Bedrock, S3, CDN, 네트워크는 별도 비용입니다.

새 패키지의 새 계정 실측과 기존 운영 환경 실측을 구분해 기록하세요.

## 생성 설정과 방송 범위

live-studio/prompt-config.json의 model은 Bedrock 모델 ID, mode와 videoPreset은 프리셋, width와 height는 생성 크기입니다. 화면에서 모드를 고르면 이 설정을 갱신합니다.

기본 프리셋은 256×448, 288×512, 320×576, 384×672, 448×768입니다. 모두 362프레임/24fps를 사용합니다. 큰 참조 사진과 많은 참조 수는 지연을 늘릴 수 있습니다.

한 스택에는 워커 한 대를 둡니다. 워커 두 대가 같은 상태를 읽으면 중복 생성이 생길 수 있습니다. 여러 방송을 독립 운영하려면 스택·버킷·GPU를 분리하거나 작업 큐의 분산 잠금을 추가해야 합니다.
