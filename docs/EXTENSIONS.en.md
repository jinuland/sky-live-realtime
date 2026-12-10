# Broadcast and video-production extensions

[English README](../README.en.md) · [한국어](EXTENSIONS.md)

The implemented path generates FastH3 clips on EC2, publishes them to S3, and plays consecutive MP4s in a browser. IVS, Elemental workflows, SQS/Step Functions and external model adapters below are designs to implement separately. The deployment template does not provision those extensions.

## Shared content plan

Keep host/version IDs, reference hashes, verified product facts, purchase links, dialogue, actions, language, dimensions and a job ID with each request. Store original outputs and measured timings, costs and review outcomes so models can be compared on the same brief.

~~~mermaid
flowchart LR
    Plan[Host and product content plan] --> Queue[SQS jobs]
    Queue --> Live[FastH3 live worker]
    Queue --> Batch[FastH3 batch worker]
    Queue --> Adapter[Provider API adapter]
    Adapter --> Vendor[Kling or Seedance]
    Live --> Store[S3 originals and metadata]
    Batch --> Store
    Vendor --> Store
    Store --> Review[Human A/V review]
    Review --> Broadcast[Broadcast playlist]
    Review --> Finished[Ads and shorts]
~~~

SQS is proposed here. The current worker reads S3 control state directly and does not implement a distributed multi-worker lease.

## Amazon IVS

Buffer one or two reviewed clips. A separate EC2/ECS process continuously sends normalized H.264/AAC media via RTMPS to an IVS channel. The IVS Player serves a shared stream to viewers. An IVS Chat collector selects one recent question and sends it back to the planner/generator.

~~~mermaid
flowchart LR
    GPU[FastH3] --> Buffer[Reviewed clip buffer]
    Buffer --> Sender[EC2 or ECS continuous sender]
    Sender -->|RTMPS| IVS[Amazon IVS channel]
    IVS --> Player[IVS Player]
    Player --> Chat[IVS Chat]
    Chat --> Collector[Select a recent question]
    Collector --> Planner[Bedrock dialogue plan]
    Planner --> GPU
    Fallback[Reviewed holding clips] --> Sender
~~~

Maintain audio continuity, frame rate, resolution and ordering across clips. Synchronize product links with the playing clip. Prerecorded host introductions can cover transitions; reviewed holding clips can cover late output. A shared stream avoids generating a separate video per viewer.

The documented under-five-second channel latency and under-300ms Real-Time Stage latency refer to media delivery. Planning, generation, queues and playback buffers add to viewer-response time. Choose channels or Stages based on audience and interaction requirements. [IVS overview](https://docs.aws.amazon.com/ivs/latest/LowLatencyUserGuide/), [streaming configuration](https://docs.aws.amazon.com/ivs/latest/LowLatencyUserGuide/streaming-config.html), [IVS Chat](https://docs.aws.amazon.com/ivs/latest/ChatUserGuide/what-is.html).

For RTMP/WHIP ingest into a Real-Time Stage, check supported resolution, codec, bitrate and B-frame restrictions. Do not assume the Stage accepts a 1080p production master. [Real-Time ingest](https://docs.aws.amazon.com/ivs/latest/RealTimeUserGuide/rt-stream-ingest.html).

## Elemental broadcasting

~~~mermaid
flowchart LR
    Clips[Generated playlist] --> Sender[Continuous stream sender]
    Sender --> Live[Elemental MediaLive]
    Live --> Package[Elemental MediaPackage]
    Package --> CDN[CloudFront]
    CDN --> Devices[Web and mobile]
~~~

MediaLive encodes live inputs; MediaPackage packages streams and provides an origin. Choose compatible protocols, output formats, redundancy and DRM for the intended broadcast. AI generation remains an upstream concern. [MediaLive](https://docs.aws.amazon.com/medialive/latest/ug/what-is.html), [MediaPackage](https://docs.aws.amazon.com/mediapackage/latest/userguide/what-is.html).

## Higher-quality FastH3 production

~~~mermaid
flowchart LR
    Brief[Storyboard and references] --> Flow[Step Functions]
    Flow --> Queue[SQS and GPU batch workers]
    Queue --> Masters[S3 candidates]
    Masters --> Review[Human shot selection]
    Review --> Edit[Editing captions and sound]
    Edit --> Convert[MediaConvert]
    Convert --> Outputs[MP4 and adaptive outputs]
    Outputs --> CDN[S3 and CloudFront]
~~~

Relaxing live deadlines allows higher resolution, product close-ups, more reference views, multiple candidates and edited sequences. Record actual generation dimensions separately from any crop to a final size such as 1080×1080. FastH3's distilled eight-step recipe should not be treated as a generic sampler where more steps automatically improve quality. Follow the supported model recipe and compare actual results.

MediaConvert handles file-based encoding, output ladders, captions and graphics. Geometry and motion defects need generation/review corrections. Keep native A/V and any external audio-processing path separately documented. [MediaConvert](https://docs.aws.amazon.com/mediaconvert/latest/ug/what-is.html).

## AWS Marketplace: Kling and Seedance

On 2026-12-10, official Marketplace listings were verified for KLING AI's Kling AI and BytePlus's Dreamina Seedance 2.0 SaaS offerings. Subscription, credentials, model availability, quotas, data handling and pricing follow provider contracts. Subscribe through Marketplace and integrate the provider API server-side. The repository does not distribute these model weights or implement the adapters. [Kling AI listing](https://aws.amazon.com/marketplace/pp/prodview-6636lqgc4tu2w), [Seedance listing](https://aws.amazon.com/marketplace/pp/prodview-poowfzl5brjcs).

~~~mermaid
flowchart LR
    Request[Production request] --> Flow[Step Functions]
    Flow --> Adapter[Lambda or ECS provider adapter]
    Secrets[Secrets Manager] --> Adapter
    Adapter --> API[Kling or Seedance API]
    API --> Completion[Webhook or status polling]
    Completion --> Store[S3 original and metadata]
    Store --> Review[Review and compare]
    Review --> Output[Ad short or broadcast insertion]
~~~

Adapters submit jobs, poll status or validate webhooks, handle cancellation/failure and store results before provider URLs expire. Use job IDs and request hashes to prevent duplicate paid submissions. Fetch credentials from Secrets Manager. Check processing location and data terms with each provider.

Seedance documents asynchronous task submission followed by status polling or webhook completion and video download. Validate supported reference types, duration and dimensions per model version. [Seedance API workflow](https://docs.byteplus.com/en/docs/modelark/video-generation-tutorial?redirect=1).

Kling's listing describes image-to-video, editing, motion control, avatars and audio-related capabilities. Confirm available features against the contracted API. Benchmark latency before using either provider in a live queue; start with candidate creation and prerecorded broadcast inserts. [Kling AI](https://aws.amazon.com/marketplace/pp/prodview-6636lqgc4tu2w).

## Compare on the same scene

| Dimension | Record |
|---|---|
| Identity and product | Face, clothing, color, shape and connected parts |
| Demonstration | Contact, motion progress and completion |
| Audio | Spoken accuracy, speaker, naturalness and lip sync |
| Latency | Queue, generation, storage and browser readiness separately |
| Cost | GPU warmup/occupancy, provider charges, Bedrock, storage and delivery |
| Reproducibility | Model version, prompts, seed, reference hashes and originals |

Choose live recipes for sustained throughput and buffer headroom; choose finished-video recipes for product fidelity and direction.
