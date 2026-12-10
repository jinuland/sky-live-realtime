# AWS 아이콘 아키텍처 / AWS icon architectures

현재 구현과 확장 설계를 분리한 한글·영문 다이어그램입니다. PNG는 GitHub에서 바로 보이고, SVG는 확대와 수정에 사용할 수 있습니다.

| 그림 | 한국어 | English | 범위 |
|---|---|---|---|
| 현재 서비스 | [PNG](current.ko.png) · [SVG](current.ko.svg) | [PNG](current.en.png) · [SVG](current.en.svg) | 현재 코드에 구현 |
| 콘텐츠 경로 | [PNG](content-paths.ko.png) · [SVG](content-paths.ko.svg) | [PNG](content-paths.en.png) · [SVG](content-paths.en.svg) | 확장 설계 |
| IVS·댓글 | [PNG](ivs.ko.png) · [SVG](ivs.ko.svg) | [PNG](ivs.en.png) · [SVG](ivs.en.svg) | 확장 설계 |
| Elemental 방송 | [PNG](elemental.ko.png) · [SVG](elemental.ko.svg) | [PNG](elemental.en.png) · [SVG](elemental.en.svg) | 확장 설계 |
| 고품질 제작 | [PNG](quality.ko.png) · [SVG](quality.ko.svg) | [PNG](quality.en.png) · [SVG](quality.en.svg) | 확장 설계 |
| Marketplace | [PNG](marketplace.ko.png) · [SVG](marketplace.ko.svg) | [PNG](marketplace.en.png) · [SVG](marketplace.en.svg) | 확장 설계 |

## 아이콘 출처와 권리

[AWS Architecture Icons 공식 페이지](https://aws.amazon.com/architecture/icons/)에서 제공하는 2026-07-31 Icon package의 서비스 아이콘을 사용했습니다. [패키지 원본](https://d1.awsstatic.com/onedam/marketing-channels/website/public/shared/architecture-icon-release/Icon-package_07312026.5846e92413caa21490223536cc97f1269e44fa92.zip). 사용한 15개 SVG와 원본 패키지 경로는 icons/와 icons/manifest.json에 포함합니다.

AWS 서비스 아이콘은 AWS 소유 자산이며 이 저장소의 MIT 코드 라이선스로 재라이선스하지 않습니다. AWS가 허용하는 아키텍처 설명 용도로 사용합니다. 회색·파란색 일반 아이콘은 이 저장소에서 그린 브라우저·사람·편집·외부 API 구성 요소이며 AWS 서비스 로고를 의미하지 않습니다. 특히 Kling·Seedance는 외부 SaaS 공급사로 그렸습니다.

## 수정과 생성

scripts/render_architecture.py의 서비스 노드·연결선·한영 문구를 수정한 다음 실행합니다. SVG에는 필요한 AWS 아이콘을 내장하므로 외부 리소스 요청 없이 열 수 있습니다.

~~~bash
python scripts/render_architecture.py
~~~

PNG는 생성된 output/architecture/preview.html을 로컬 HTTP 서버로 열고, 각 section을 브라우저에서 캡처한 파일입니다. SVG와 PNG를 함께 갱신하세요. 기본 SVG 크기는 1560px이며 현재 구현에는 녹색, 확장 설계에는 주황색 표식을 넣었습니다. 확장 그림을 실제 배포 완료로 해석하지 마세요.

These diagrams use the official AWS icon package linked above. AWS icons retain AWS ownership and are not relicensed under this repository's MIT license. Generic icons are application, human or external-provider components. Edit scripts/render_architecture.py to regenerate self-contained SVGs; browser screenshots provide matching PNG previews. Green labels identify the implemented architecture; orange labels identify proposed extensions.
