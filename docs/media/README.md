# 데모 녹화 / Demo recordings

2026-12-10 기존 운영 사이트에서 Playwright 브라우저로 실제 녹화했습니다. 새 CloudFormation 스택 재배포를 녹화한 영상은 아닙니다.

- selling.gif: 뉴턴의 사과 커터 판매·시연, 원본 0–12초.
- switching.gif: 뉴턴→고흐 선택 및 화병 선택, 원본 0–4초와 35–44초. 새 영상 대기 일부 생략.
- chat.gif: 지민 / “고흐님, 해바라기는 같이 들어 있나요?” 전송과 실제 생성 답변. 원본 0–5초와 32–47초.
- live-demo.mp4: 새 연속 브라우저 화면 녹화 48.134초. 고흐의 상품 소개 → 지민님의 “고흐님, 꽃병 높이는 얼마나 되나요?” 전송 → 높이 약 25cm라는 실제 생성 답변. H.264 / 1600×1100 / 15fps + AAC / 32kHz / 스테레오. 대기를 포함한 원속도 재생.
- demo-poster.jpg: MP4에서 얼굴·손·화병과 댓글이 함께 보이는 40초 지점의 실제 프레임을 선택하고 바깥 여백을 잘랐습니다.

화면 녹화 도구가 오디오를 직접 수집하지 않아, 브라우저의 실제 원본 MP4 주소·재생 위치·재생/정지 시각을 50ms 간격으로 로컬 기록했습니다. 녹화 화면의 시각 기준에 맞춰 해당 원본 클립의 네이티브 음성만 배치하고 AAC로 인코딩했습니다. 별도 TTS·더빙·음성 교체는 없습니다. 원본 URL과 임시 서명은 Git에 넣지 않았습니다. 화면 모서리의 동기화용 시계만 최종 영상에서 가렸습니다. 화면 하단 자막과 채팅 답변으로 응답 내용을 볼 수 있습니다.

촬영 시 브라우저 페이지 배율을 82%로 조정했고, 배포 제외 대상인 아이찡·김정은의 선택 카드는 촬영 브라우저의 CSS로 숨겼습니다. 호스트와 상품을 실제로 선택하고 실제 질문을 전송했습니다. GIF는 화면 바깥 여백을 자르고 축소했으며 장면 내 재생 속도를 변경하지 않았습니다. 생성 대기 시간을 GIF 길이로 평가하지 마세요.

Recorded from the existing live service, not a newly provisioned stack. The GIFs omit some waiting intervals and crop page margins; playback speed within each segment is unchanged. The replacement MP4 is a 48.134-second continuous recording, including waits. Native audio from the actual playing source clips is synchronized using browser playback times sampled every 50ms. No TTS, dubbing or replacement voice was used; temporary source URLs remain untracked. A technical synchronization clock in a blank corner is masked in the final video. Aijing and Kim Jong-un cards were hidden in the capture browser and their assets are excluded from the deployment bundle.

## 음성 검증 / Audio validation

최종 MP4에서 H.264 영상과 AAC 32kHz 스테레오 음성 트랙, 전체 디코딩 성공과 실제 음성 신호를 확인했습니다. 댓글 답변 구간의 ASR에서도 “높이는 약 25cm예요. 제 팔뚝보다 조금 작죠…”가 확인됐습니다. ASR 일치가 모든 발음·립싱크 품질을 보증하지는 않습니다.

The final MP4 contains H.264 video and AAC 32kHz stereo audio and passes a full decode. ASR of the reply confirms the spoken answer about a height of approximately 25cm. ASR does not certify every aspect of pronunciation or lip sync.
