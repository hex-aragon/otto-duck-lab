# 유튜브 롱폼 자동 편집기

대본(`episodes.py`)에서 1080p 영상 · 자막 · 챕터 · 썸네일 · 설명란까지 만든다. 오또봇(`otto`) · 에어밴드(`airband`) · 오리 다리(`duck`) 3편.

## 쓰는 법

작업 폴더는 `C:\Users\Robert\Videos\헥스랩_유튜브` (영상 원본은 저장소에 올리지 않는다).

| 넣을 것 | 위치와 이름 |
|---|---|
| 내 목소리 | `내목소리/otto/01.m4a` (장면 번호, wav · mp3도 됨) |
| 찍은 영상 · 사진 | `내촬영/otto/12.mp4`, 8초부터 쓰려면 `12@8.mp4` |
| 썸네일 사진 | `내촬영/otto/thumb1.jpg` |
| 배경음악 | `내목소리/bgm.mp3` (없으면 직접 합성한 박자) |

```bash
cd tools/youtube
python3 build.py otto            # 초안: 빨간 표시 = 꼭 찍어 넣을 자리
python3 build.py otto --final    # 완성본: 빠진 촬영 · 목소리가 있으면 목록만 알려 주고 멈춤
python3 build.py otto --clean    # 자막을 안 박은 영상 (캡컷에서 자막.srt와 같이 쓰기)
python3 build.py otto --only 12  # 한 장면만 시험
python3 prompter.py              # 원테이크 녹음용 따라 읽기 화면 만들기
~/.cache/hexlab-yt/venv/bin/python take.py otto 녹음.m4a   # 원테이크를 줄별로 잘라 내목소리/otto/에 넣기
python3 guide.py                 # 촬영 · 녹음 · 업로드 가이드 페이지 다시 만들기
```

결과는 `완성/otto/`: 초안.mp4 또는 완성본.mp4, 자막.srt, 썸네일1 · 2.jpg, 업로드정보.txt, 녹음대본.txt.

- 장면 길이는 목소리 길이에 자동으로 맞는다. 목소리가 없으면 글자 수로 어림한다.
- 자막 시간은 장면 안에서 글자 수 비율로 나눈 값이라 조금 어긋날 수 있다. 장면을 짧게 녹음할수록 정확하다.
- `fast=True` 장면(프린터 · 조립 · 5분 시험)은 긴 촬영본 전체를 빨리 감아 넣는다.
- 내 쇼츠는 `소재/쇼츠/유튜브ID.mp4`, 블로그 사진은 `소재/블로그/`에서 읽는다 (작업 폴더 안, 저장소에는 없음).
- 작게 녹음된 현장음(`live=True`)은 자동으로 키운다.
- 춤 영상의 가요 소리는 저작권 때문에 넣지 않는다.
- `take.py`는 말소리를 내 컴퓨터에서 글자로 바꿔 대본과 맞춘다. 같은 줄을 다시 읽었으면 마지막 것을 쓴다. 준비: `python3 -m venv ~/.cache/hexlab-yt/venv && ~/.cache/hexlab-yt/venv/bin/pip install faster-whisper pillow`
- 필요한 것: ffmpeg, 크롬(Playwright의 chromium 또는 `CHROME=경로`), Python Pillow. 글꼴 Pretendard(OFL)는 처음 한 번 내려받는다.
