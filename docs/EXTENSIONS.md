# 방송 송출과 고품질 제작으로 확장

[한국어 README](../README.md) · [English](EXTENSIONS.en.md)

현재 실행 경로는 EC2 GPU에서 FastH3 클립을 생성하고 S3에 게시한 뒤 브라우저가 이어 재생하는 방식입니다. 아래 IVS·Elemental·Kling·Seedance 경로는 추가로 연결할 수 있는 설계입니다. 현재 배포 템플릿은 웹·API·S3·IAM을 생성하며, 확장 서비스 자원과 공급사 API 어댑터는 별도 구현 대상입니다.

## 하나의 콘텐츠 계획을 여러 경로로 사용하기

호스트 ID와 버전, 참조 파일 해시, 상품 사실·구매 링크, 대사·시연 동작, 언어, 출력 크기, 작업 ID를 생성 요청에 보관합니다. 제공 모델이 달라져도 최종 MP4와 입력·시간·비용·검수 결과를 공통 형식으로 남기면 비교와 재사용이 가능합니다.

~~~mermaid
flowchart LR
    Plan[호스트와 상품 기반 콘텐츠 계획] --> Queue[SQS 작업 큐]
    Queue --> Live[FastH3 실시간 워커]
    Queue --> Batch[FastH3 고품질 배치]
    Queue --> Provider[공급사 API 어댑터]
    Provider --> Kling[Kling AI]
    Provider --> Seedance[Seedance]
    Live --> Store[S3 결과와 메타데이터]
    Batch --> Store
    Kling --> Store
    Seedance --> Store
    Store --> Review[실제 영상과 대사 검수]
    Review --> Broadcast[방송 재생 큐]
    Review --> VOD[광고와 쇼츠 완성본]
~~~

이 그림의 SQS와 공통 공급사 어댑터는 확장 설계입니다. 현재 워커는 S3의 선택 상태를 직접 읽으며, 동시 워커의 작업 임대를 제공하지 않습니다.

## Amazon IVS 쇼핑 방송

생성 영상 1~2개를 미리 확보한 재생 큐를 두고, 별도의 송출 프로세스가 H.264 영상과 AAC 음성을 일정한 규격으로 연속 전송합니다. FFmpeg 또는 방송 소프트웨어가 IVS 채널로 RTMPS를 보냅니다. 시청자는 IVS Player로 같은 방송을 보며, IVS Chat의 WebSocket으로 메시지를 주고받습니다.

~~~mermaid
flowchart LR
    GPU[FastH3 생성] --> Buffer[검수된 클립과 재생 버퍼]
    Buffer --> Sender[EC2 또는 ECS 송출 프로세스]
    Sender -->|RTMPS| IVS[Amazon IVS 채널]
    IVS --> Player[IVS Player와 시청자]
    Player --> Chat[Amazon IVS Chat]
    Chat --> Collector[채팅 수집과 요청 선택]
    Collector --> Planner[Bedrock 대사와 시연 계획]
    Planner --> GPU
    Buffer --> Holding[대기 영상과 이전 검수 영상]
    Holding --> Sender
~~~

송출 프로세스는 상품·호스트 전환 시 오디오 시계, 프레임률, 해상도, 영상 순서를 유지해야 합니다. 영상이 늦으면 이전 검수 영상이나 대기 구간으로 연결하고, 타임라인과 상품 구매 링크도 재생 중인 콘텐츠에 맞춰 갱신합니다. 호스트별 소개 영상을 미리 만들어 두면 전환 대기를 흡수할 수 있습니다.

채팅 수집기는 IVS Chat에 연결되는 EC2/ECS 프로세스나 별도 메시지 수집 계층으로 구현합니다. 최근 질문을 모으고 하나를 선택해 응답 작업을 큐에 넣습니다. 답변에는 실제 시청자의 표시 이름과 질문의 출처를 자연스럽게 포함하고, 다음 시연으로 이어집니다.

IVS가 문서에 설명하는 5초 미만 채널 지연과 300ms 미만 Real-Time Stage 지연은 미디어 전달 구간의 수치입니다. 시청자의 질문이 화면에 반영되는 시간에는 대사 준비·모델 생성·대기열·송출·재생 버퍼 지연이 더해집니다. 저지연 상호작용과 대규모 동시 시청에 맞춰 채널/Stage를 선택해야 합니다. [IVS 개요](https://docs.aws.amazon.com/ivs/latest/LowLatencyUserGuide/), [IVS 송출 설정](https://docs.aws.amazon.com/ivs/latest/LowLatencyUserGuide/streaming-config.html), [IVS Chat](https://docs.aws.amazon.com/ivs/latest/ChatUserGuide/what-is.html)

IVS Real-Time에 RTMP 또는 WHIP로 전송할 때는 지원 해상도·코덱·비트레이트·B-frame 조건을 확인합니다. Stage에 직접 1080p 마스터를 보내는 구성을 가정하지 않습니다. [IVS Real-Time 입력 규격](https://docs.aws.amazon.com/ivs/latest/RealTimeUserGuide/rt-stream-ingest.html)

## Elemental 기반 방송과 편성

더 복잡한 편성·다양한 출력·방송 운영이 필요하면 생성 큐의 출력을 MediaLive 입력으로 보내 인코딩하고, MediaPackage에서 패키징·원본 스트림 제공을 담당하고, CloudFront로 전달하는 구성을 검토할 수 있습니다.

~~~mermaid
flowchart LR
    Queue[생성 클립과 편성 큐] --> Encoder[연속 스트림 송출]
    Encoder --> Live[Elemental MediaLive]
    Live --> Package[Elemental MediaPackage]
    Package --> CDN[CloudFront]
    CDN --> Devices[웹과 모바일 재생]
~~~

MediaLive는 라이브 입력을 출력 형식으로 인코딩하며 MediaPackage는 스트림 패키징과 전달 원본을 제공합니다. 정확한 입력 프로토콜과 출력 패키지, 이중화, DRM 요구에 따라 채널 구성을 선택합니다. AI 생성 시간은 이 서비스들 앞의 생성 큐에서 관리합니다. [MediaLive](https://docs.aws.amazon.com/medialive/latest/ug/what-is.html), [MediaPackage](https://docs.aws.amazon.com/mediapackage/latest/userguide/what-is.html)

## FastH3 고품질 영상 제작

라이브 시간 제한을 풀면 같은 호스트·상품 자료로 여러 후보를 생성하고, 실제 제품 형태와 시연이 가장 잘 나온 컷을 골라 완성본을 만들 수 있습니다.

~~~mermaid
flowchart LR
    Request[콘티와 장면별 참조] --> Flow[Step Functions 작업 흐름]
    Flow --> Jobs[SQS와 GPU 배치 워커]
    Jobs --> Masters[S3 원본과 후보 영상]
    Masters --> Review[사람 검수와 컷 선택]
    Review --> Edit[편집과 자막 및 효과음]
    Edit --> Convert[Elemental MediaConvert]
    Convert --> Outputs[MP4와 화질별 스트리밍 파일]
    Outputs --> CDN[S3와 CloudFront]
~~~

고품질 실험은 출력 해상도, 제품 참조 사진, 얼굴/제품 클로즈업, 장면 구성, 후보 수를 조정합니다. 1080 정사각형 같은 출력은 모델의 정렬 크기로 생성한 뒤 가장자리를 잘라 맞출 수 있으며, 실제 생성 크기와 최종 파일 크기를 함께 기록합니다.

FastH3의 8단계 학생 모델에는 정해진 추론 방식이 있습니다. 단계 수만 늘려 품질이 향상된다고 가정하기보다, 모델이 지원하는 레시피·참조 구성과 결과를 비교합니다. 음성을 영상과 함께 생성하는 경로와 외부 음성 후처리 경로도 각각 기록해야 합니다.

MediaConvert는 파일 기반 인코딩·화질별 출력·자막·그래픽 등 배포용 처리를 담당합니다. 실제 제품 형태와 손동작의 수정은 생성·검수 단계에서 해결합니다. [MediaConvert](https://docs.aws.amazon.com/mediaconvert/latest/ug/what-is.html)

## AWS Marketplace의 Kling·Seedance

2026-12-10 공식 AWS Marketplace에서 KLING AI의 Kling AI와 BytePlus의 Dreamina Seedance 2.0 SaaS 상품을 확인했습니다. 계약·사용량·제공 모델·입력 형식과 API 자격 증명은 공급사 조건에 맞춰 연결해야 합니다. Marketplace 구독은 공급사 API 이용 경로이며, 이 저장소에 해당 모델 가중치가 포함되는 방식은 아닙니다. [Kling AI 상품](https://aws.amazon.com/marketplace/pp/prodview-6636lqgc4tu2w), [Seedance 상품](https://aws.amazon.com/marketplace/pp/prodview-poowfzl5brjcs)

~~~mermaid
flowchart LR
    User[제작 요청] --> Flow[Step Functions]
    Flow --> Submit[Lambda 또는 ECS 공급사 어댑터]
    Secret[Secrets Manager] --> Submit
    Submit --> Vendor[Kling 또는 Seedance API]
    Vendor --> Status[Webhook 또는 상태 조회]
    Status --> Results[S3 원본과 메타데이터]
    Results --> Review[검수와 모델 비교]
    Review --> Output[쇼츠와 광고 또는 방송 삽입]
~~~

어댑터는 작업 제출, 상태 조회/webhook, 실패·취소 처리, 결과 저장을 맡습니다. 작업 ID와 요청 해시로 중복 유료 요청을 제어하고, 키는 Secrets Manager에서 서버가 읽습니다. 공급사 결과 URL의 만료 전에 S3로 보관하며, 공급사의 처리 리전과 데이터 조건도 계약에 맞춰 확인합니다.

Seedance 공식 API는 비동기 작업 ID를 받은 뒤 상태를 조회하거나 webhook으로 완료를 확인하고 MP4를 내려받는 흐름을 제공합니다. 모델 버전별로 참조 이미지·영상·음성, 출력 크기와 길이가 다르므로 어댑터에서 기능 지원 여부를 검증합니다. [Seedance API 흐름](https://docs.byteplus.com/en/docs/modelark/video-generation-tutorial?redirect=1)

Kling의 Marketplace 설명에는 이미지→영상, 영상 편집, 모션 제어, 아바타와 원본 오디오 생성 등의 기능이 소개돼 있습니다. 실제 사용 가능한 모델·기능은 구독한 공급사 API 문서와 계약에서 확인합니다. 두 모델의 지연을 검증하기 전에는 실시간 큐에 직접 연결하지 않고, 후보 제작·광고·방송 삽입용으로 시험합니다. [Kling AI](https://aws.amazon.com/marketplace/pp/prodview-6636lqgc4tu2w)

## 비교 실험과 비용

같은 호스트·상품·장면·대사를 고정하고 모델별 결과를 보관합니다.

| 항목 | 기록 |
|---|---|
| 외형 | 얼굴·의상·제품 색과 연결 구조 |
| 시연 | 손·발·제품 접촉, 동작의 진행과 완료 |
| 음성 | 대사 정확도·자연스러움·화자·입 모양 |
| 지연 | 대기, 공급사 생성, 파일 저장, 실제 재생 준비 |
| 비용 | GPU 점유와 예열, 공급사 사용량, Bedrock, 저장·전송 |
| 재현성 | 모델 버전, 프롬프트, 시드, 입력 파일 해시, 출력 원본 |

지속 방송에는 생성 속도와 버퍼 여유를, 완성 광고에는 제품 재현과 연출을 우선해 레시피를 선택합니다. 배포할 서비스와 공급사 구독은 실제 필요한 경로에 맞춰 추가합니다.
