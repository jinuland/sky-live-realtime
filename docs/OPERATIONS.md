# 운영

처음 배포부터 제거까지는 [README의 전체 절차](../README.md#배포부터-전체-삭제까지)를 사용합니다. 이 문서는 장애 대응·데이터 보존·재개 시 참고합니다.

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

scripts/gpu.py stop은 방송과 인스턴스 종료를 요청합니다. 전체 제거는 아래 destroy.py를 사용하면 실제 EC2 종료를 기다린 뒤 해당 인스턴스의 종료 예약·전용 IAM 역할·보안 그룹을 정리합니다. 종료 확인 전에는 안전장치를 제거하지 않습니다.

## 데이터와 전체 제거

상태 버킷은 비공개이며 생성 클립은 7일 후 만료됩니다. 카탈로그·호스트·미디어 참조·요청 기록은 보존됩니다. 호스트 portrait와 제품 썸네일은 사이트에 공개 표시됩니다. 음성 참조·생성 MP4는 비공개 버킷에 저장되고 MP4는 기간 제한 서명 URL로 읽습니다.

두 버킷은 DeletionPolicy=Retain으로 스택 삭제 후에도 내용이 남습니다. destroy.py는 배포 기록의 계정과 실제 STS 계정, CloudFormation의 물리 리소스를 대조하고 해당 스택의 자원만 정리합니다. 먼저 제거 계획을 검토하세요.

~~~bash
python scripts/destroy.py --stack sky-live-demo --gpu-region us-west-2 --dry-run
# GPU와 웹/API 스택 제거, 데이터 버킷은 보존
python scripts/destroy.py --stack sky-live-demo --gpu-region us-west-2
# 데이터까지 완전히 제거할 때: 모든 S3 버전·삭제 표식도 영구 삭제
python scripts/destroy.py --stack sky-live-demo --gpu-region us-west-2 --delete-data
~~~

--delete-data는 복구할 수 없으므로 필요한 출력과 입력을 먼저 백업하세요. 여러 GPU 리전을 사용했다면 --gpu-region을 반복 지정합니다. 실제 종료 → 예약·임시 권한·디스크·보안 그룹 정리 → 스택 제거 → 선택한 데이터 제거 순서로 수행하며, Lambda가 만든 로그 그룹도 제거합니다.

정리 계획은 .runtime/STACK/cleanup-plan.json, 최종 잔존 자원 확인 결과는 cleanup.json에 저장합니다. 중간 실패 시 기록을 유지하므로 같은 명령으로 재개할 수 있습니다. complete=true와 leftovers=[]를 확인하세요. 데이터 보존 모드에서는 retainedBuckets에 남겨 둔 버킷이 명시됩니다.

## 성능과 비용 측정

- renderSeconds는 모델 호출부터 MP4 저장까지입니다.
- readySeconds는 대사 준비·생성·MP4 업로드까지 측정한 워커 기록입니다. 상태 JSON 최종 게시와 API 폴링은 별도입니다.
- 브라우저 준비에는 폴링·다운로드·디코딩 지연이 추가됩니다.
- 편당 GPU 비용은 실제 시간당 요금 × GPU 점유 시간 / 3600입니다.
- 설치·예열·유휴 시간, Bedrock, S3, CDN, 네트워크는 별도 비용입니다.

새 패키지의 새 계정 실측과 기존 운영 환경 실측을 구분해 기록하세요.

## 생성 설정과 방송 범위

live-studio/prompt-config.json의 model은 Bedrock 모델 ID, mode와 videoPreset은 프리셋, width와 height는 생성 크기입니다. 화면에서 모드를 고르면 이 설정을 갱신합니다.

기본 프리셋은 256×448, 288×512, 320×576, 384×672, 448×768입니다. 모두 362프레임/24fps를 사용합니다. 큰 참조 사진과 많은 참조 수는 지연을 늘릴 수 있습니다.

한 스택에는 워커 한 대를 둡니다. 워커 두 대가 같은 상태를 읽으면 중복 생성이 생길 수 있습니다. 여러 방송을 독립 운영하려면 스택·버킷·GPU를 분리하거나 작업 큐의 분산 잠금을 추가해야 합니다.
