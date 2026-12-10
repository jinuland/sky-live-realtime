# 데모 녹화 / Demo recordings

2026-12-10 기존 운영 사이트에서 Playwright 브라우저로 실제 녹화했습니다. 새 CloudFormation 스택 재배포를 녹화한 영상은 아닙니다.

- selling.gif: 뉴턴의 사과 커터 판매·시연, 원본 0–12초.
- switching.gif: 뉴턴→고흐 선택 및 화병 선택, 원본 0–4초와 35–44초. 새 영상 대기 일부 생략.
- chat.gif: 지민 / “고흐님, 해바라기는 같이 들어 있나요?” 전송과 실제 생성 답변. 원본 0–5초와 32–47초.
- live-demo.mp4: 판매 24.534초, 전환 63.400초, 채팅 148.267초의 브라우저 녹화를 순서대로 연결. 구간 내부는 원속도이며 대기 포함. H.264 / 1600×1100 / 15fps / 오디오 없음.

브라우저 화면 녹화는 오디오 트랙을 수집하지 않습니다. 실제 서비스의 생성 영상에는 네이티브 음성 트랙이 있습니다. 화면 하단 자막과 채팅 답변으로 응답 내용을 볼 수 있습니다.

촬영 시 브라우저 페이지 배율을 82%로 조정했고, 배포 제외 대상인 아이찡·김정은의 선택 카드는 촬영 브라우저의 CSS로 숨겼습니다. 호스트와 상품을 실제로 선택하고 실제 질문을 전송했습니다. GIF는 화면 바깥 여백을 자르고 축소했으며 장면 내 재생 속도를 변경하지 않았습니다. 생성 대기 시간을 GIF 길이로 평가하지 마세요.

Recorded from the existing live service, not a newly provisioned stack. The GIFs omit some waiting intervals and crop page margins; playback speed within each segment is unchanged. The MP4 joins the three original browser recordings at normal speed, including waits. Screen recordings are silent; generated source clips in the service contain native audio. Aijing and Kim Jong-un cards were hidden in the capture browser and their assets are excluded from the deployment bundle.
