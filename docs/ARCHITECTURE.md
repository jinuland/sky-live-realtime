# 아키텍처

~~~mermaid
flowchart LR
    Viewer[시청 브라우저] --> CDN[CloudFront]
    Operator[운영 브라우저] --> CDN
    CDN --> Site[S3 정적 웹]
    Viewer --> API[API Gateway HTTP API]
    Operator --> API
    API --> Lambda[Lambda API]
    Lambda --> State[S3 비공개 방송 상태]
    Lambda --> Signed[기간 제한 미디어 URL]
    GPU[B200 또는 B300 FastH3 워커] --> State
    GPU --> Bedrock[Bedrock 대사와 시연 계획]
    GPU --> Model[상주 FastH3 모델]
    Model --> AV[네이티브 영상과 음성 MP4]
    AV --> State
    Viewer --> Signed
~~~

## 웹·API·상태

realtime.html은 시청·공개 채팅 화면입니다. realtime-controller.html은 호스트·상품·언어·해상도를 고르는 운영 화면입니다. 두 화면은 같은 API를 폴링합니다. 현재 클립을 재생하는 동안 다음 클립을 미리 읽습니다. 호스트 전환은 epoch를 바꿔 이전 호스트의 미완료 결과가 새 방송에 끼어들지 않게 처리합니다.

영어·일본어 페이지는 UI 언어를 제공하고, 운영자가 바꾼 방송 언어가 다음 대사·음성 생성에 적용됩니다. 시청 화면의 UI 변경은 방송 전체를 임의로 전환하지 않습니다.

API Gateway는 Lambda를 호출합니다. API는 S3 JSON의 ETag와 조건부 쓰기를 사용해 동시 상품 변경·채팅 입력을 재시도합니다.

| S3 키 | 내용 |
|---|---|
| live-studio/hosts.json | 호스트 프로필, 이미지·음성 참조 |
| live-studio/catalog.json | 상품 사실·구매 링크·사진 수집 상태 |
| live-studio/control.json | 호스트·상품·언어, 방송 활성화, 최근 채팅, 재생 확인 |
| live-studio/runtime.json | 생성 단계·클립 목록·측정 시간·응답 |
| live-studio/prompt-config.json | 대사 모델과 영상 크기 |
| live-studio/requests/ | 생성 프롬프트와 참조 메타데이터 |
| live-studio/clips/ | 생성한 원본 A/V MP4 |
| live-studio/assets/ | 호스트·제품 참조 파일 |
| live-studio/releases/ | GPU 배포용 소스 묶음 |

운영자 기능은 Bearer 토큰의 SHA-256 해시를 비교합니다. 공개 채팅에는 입력 길이·요청 빈도 제한이 있고 API Gateway에도 요청 제한을 둡니다.

## 생성 흐름

워커는 외부 수신 포트 없이 S3에서 명령을 읽고 결과를 기록합니다. SSM으로 접속·점검합니다. 기본 배포는 B300 또는 B200 8장입니다.

1. 호스트의 이미지와 선택적 음성 참조를 읽습니다.
2. 제품 사진의 SHA-256과 크기를 확인하고 로컬 캐시를 재사용합니다.
3. 등록된 제품별 진행안이 있으면 다음 구간을 사용합니다. 일반 상품은 Bedrock에서 짧은 대사·동작을 계획합니다.
4. 최근 채팅 묶음에서 요청 하나를 골라 응답하고, 이후 상품 진행으로 돌아갑니다.
5. FastH3가 영상과 음성을 함께 생성하고 MP4로 저장합니다.
6. 영상·음성 스트림이 있는지 확인하고 S3에 게시합니다.
7. API가 제한 시간의 서명 URL을 제공하고 브라우저는 다음 재생 구간에 넣습니다.

대사 모델의 빈 응답은 재시도하고 유효한 대사를 받지 못하면 짧은 안내 멘트로 이어갑니다. 실패한 사전 생성 Future는 다시 사용하지 않습니다. LLM의 연출 설명이 음성으로 들어가지 않도록 발화문을 검증합니다.

## 제품 사진

Amazon 상세 URL의 메타데이터를 미리 읽거나 다른 HTTPS 상세페이지와 직접 올린 사진을 등록할 수 있습니다. 추가 수집 작업은 실제 사진을 모아 완제품·사용 부위를 선택하고 이미지 모델로 검토합니다. 차단되면 needs-images로 표시하며 직접 사진을 추가해 재시도합니다.

생성 모델은 참조 사진을 사용해도 손·제품 형태를 바꿀 수 있습니다. 사진 수집 성공은 실제 상품 재현 품질의 최종 승인을 뜻하지 않습니다. 공개 판매 전 실제 출력 영상을 검토해야 합니다.

## GPU 수명

웹 배포는 GPU를 만들지 않습니다. scripts/gpu.py start가 별도 리전의 기본 VPC에서 Spot 인스턴스 한 대를 요청합니다. 보안 그룹에는 인바운드 규칙이 없습니다.

GPU 기동 후 4시간 종료가 기본 설정입니다. 게스트 종료와 독립 AWS Scheduler 예약을 사용합니다. Spot 회수·기한 종료 뒤 자동으로 재생성하는 Fleet은 이 배포 도구에 포함하지 않습니다. stop은 인스턴스를 종료하고 방송 상태를 중지합니다. S3·CloudFront·Lambda 등 웹 자원은 유지됩니다.

## 추가 송출·제작 아키텍처

IVS·IVS Chat, Elemental 방송, 고품질 배치, Marketplace Kling·Seedance의 서비스 연결과 구현 범위는 [확장 가이드](EXTENSIONS.md)에 설명합니다.
