# food_shorts — 병맛 공장 제조과정 쇼츠

과자·아이스크림 같은 제품이 **공장에서 만들어지는 과정**을, 실제 공정 순서는 지키되 이유와 방법은 전부 엉터리인 **병맛 B급 클레이 애니메이션** 쇼츠로 만든다.
첫 편은 **「투게더 만드는 법」**이다(9:16, 한국어, 55초).

- 최종 완성본: `bmat/full/투게더만드는법_본편_v3.mp4`
- 대본: `bmat/full/script_ko.txt`
- 유튜브 제목·설명·태그: `bmat/full/youtube_metadata_ko.txt`

---

## 1. 시리즈 규칙 (모든 제품 공통)

### 대본
- 톤은 유튜브 "안궁금한연구소" 쇼츠 같은 개연성 없는 사슬이다. 진지한 꿀팁처럼 시작한다.
- 엔진: **"~하면 되는데, / 문제는 ~다는 거임. / 이럴 땐 ~하면 되는데,"**를 반복한다.
  - **'문제는'은 한 편에 최대 3번만 쓴다.** 나머지는 대체 표현 없이 그냥 지운다.
- **실제 공정 5~8단계를 순서대로 지나간다.** 공정 이름(배합·살균·숙성·공기 주입·충전·급속 동결·출고)은 진짜이고, 이유와 방법은 병맛이다.
- 장치 하나를 끝까지 끌고 가서 결말에서 콜백한다. 투게더 편에서는 **직원 입김 → 집에서 뚜껑 열 때 나는 '뽁' 소리**다.
- 끝은 "~다고 함."으로 맺는다. 말투는 음슴체(~거임, ~함, ~됨)다.
- 줄거리는 제작자(Claude)가 직접 추천해서 쓴다.

### 화면
- 스타일은 **어설픈 점토 스톱모션**이다. 울퉁불퉁한 찰흙, 골판지·펠트 세트, 뽁뽁이 눈을 쓴다.
- 화면 글자는 **자막만** 넣는다. 제목·STEP 태그·공정 카드는 없다.
- 제품 로고(예: 통에 붙은 '투게더' 라벨)는 화면에 나와도 된다.

### 자막 (하루 쇼츠 한국어 스타일)
| 항목 | 값 |
|---|---|
| 글꼴 | 주아체(Jua) 120 |
| 색 | 흰 글자, 검정 외곽선 3.5, 부드러운 그림자(+6px, blur 4) |
| 위치 | **(540, 1340)에 고정**. 영상 내내 움직이지 않는다 |
| 등장 | 80%→100% 톡 튀어나옴. 소리보다 1프레임 먼저 뜬다 |
| 강조 | 노랑(발견·희망) / 빨강(충격), 글자 크기 138 |
| 분량 | **한 자막 2~3단어**. 0.33초보다 짧게 지나가는 덩어리는 옆 단어와 합친다 |
| 긴 덩어리 | 7글자 이상이면 화면 폭(880px)에 맞게 글자를 줄인다 |
| 마지막 자막 | 영상이 끝날 때까지 사라지지 않는다 |

### 목소리
- **fish.audio "보이스1"**(모델 Fish Audio Drama 3)을 쓰고, 생성한 음성을 **1.1배속**으로 빠르게 한다.
- 대본 전체를 한 번에 생성해서 줄마다 톤을 일정하게 맞춘다.
- 숨 쉬는 틈은 없앤다. 줄 사이 0.06초, 줄 안 쉼은 0.10초로 줄인다.

### 소리
- 해설 + 컷 효과음(Flow 영상에 같이 생성된 소리) ×0.6 + 배경음악 ×0.17 → `loudnorm -14 LUFS`
- 배경음악: **"Run Amok" — Kevin MacLeod (incompetech.com)**, CC BY 4.0
  - 저장소에는 넣지 않았다. incompetech.com에서 받아 `assets/music/RunAmok.mp3`에 둔다.
  - **유튜브 설명란에 출처를 반드시 적는다.**
  - 음악 파일 앞 0.75초는 무음이고 1.6초까지는 작은 도입부라서, `spec.json`의 `bgm_start: 1.6`으로 건너뛰어 영상 첫 프레임부터 음악이 들리게 한다.

---

## 2. 제작 순서

### ① 대본
`bmat/대본_v3_투게더만드는법.md`에 쓴다. 담을 내용은 공정 뼈대 표(실제 → 병맛), 한 줄씩 나눈 해설, 컷별 화면 메모다.
쓴 다음 '문제는'이 3번 이하인지, 콜백이 이어지는지 확인한다.

### ② 컷 이미지 (Google Flow, 무료)
- 화면 메모 하나당 컷 하나로, 투게더 편은 19컷이다. 결과물: `bmat/storyboard_v3/scene-NN.jpeg`
- 프롬프트에 꼭 넣을 문구:
  - `Vertical portrait 9:16 composition` (`aspect_ratio`와 `reference_images`는 비운다. 넣으면 버그가 난다)
  - `Absolutely no text anywhere ... except the '투게더' logo` (안 넣으면 영상에 글자가 박힌다)
  - `All workers have the same plain peach-beige clay skin` (안 넣으면 피부색이 제멋대로 나온다)
- 확인용 시트 만들기: `python bmat/tools/sheet.py <폴더> <out.jpg> <제목>`
- 글자가 박혔거나 피부색·로고가 이상한 컷은 다시 생성한다.

### ③ 10초 미리보기
앞 3컷만 영상으로 만들어 자막·소리·템포를 먼저 확인받는다(`bmat/preview/`).

### ④ 컷 영상 (Google Flow, Omni 1.2 Flash 720p, 초당 3크레딧)
- `first_frame`에 컷 이미지를 넣고, 해설 길이에 맞춰 3~5초로 만든다. 투게더 편은 16컷 55초, 약 165크레딧이 들었다.
- 프롬프트 앞부분: `Clumsy amateur claymation stop-motion animation, choppy 12 frames per second ... set exactly as in the first frame.`
- 프롬프트 뒤에는 `Action / Camera / Sound` 순서로 쓰고, `No music. No speech, no voices.`로 끝낸다.
- 다 받으면 컷마다 처음·중간·끝 프레임을 뽑아 글자가 박히거나 망가진 컷이 없는지 본다.

### ⑤ 해설 (fish.audio)
```bash
cd bmat/voice
python fish_full.py ../full/audio/lines.txt take/t                     # 보이스1로 전체 생성 → t1.mp3, t2.mp3
cd ../..
python bmat/tools/fish_narr.py bmat/voice/take/t1.mp3 bmat/full/audio --tempo 1.1
#  → narration.wav, timing.json(줄·단어 시각), align_check.txt
```
- 동작: faster-whisper로 단어 시각을 뽑아 대본 글자에 맞추고, 줄 경계를 두 줄 사이 가장 조용한 곳에서 자른 뒤 숨을 뺀다.
- 테이크 2개 중 '글자 일치' 비율이 높은 쪽을 쓴다.
- fish.audio 로그인은 `bmat/voice/.fish_profile`(크롬 프로필)에 저장돼 있다. **로그인 쿠키라서 저장소에 올리지 않는다.**
- 목소리 비교: `python bmat/voice/fish_samples.py <문장.txt> <출력폴더>`로 계정에 저장된 남성 목소리 6개를 한 문장씩 생성한다.

### ⑥ 자막
```bash
python bmat/tools/make_subs.py bmat/full/audio
```
| 파일 | 내용 |
|---|---|
| `lines.txt` | 해설 한 줄씩 |
| `phrases.txt` | 줄마다 `/`로 자막 덩어리 나누기(최대 3단어, 어기면 오류) |
| `emphasis.json` | `[[줄번호, "단어", "y" 또는 "r"], ...]` |
→ 결과물은 `subs.ass`다.

### ⑦ 조립
```bash
python bmat/tools/build_preview.py bmat/full/spec.json "bmat/full/투게더만드는법_본편_v3.mp4"
```
- `spec.json`의 `cuts[].end`는 컷이 끝나는 시각이다. 다음 컷의 첫 해설 줄 시작 −0.03초로 잡는다.
- 각 컷은 그 길이에 맞게 속도를 바꾼다(setpts). `tpad`로 끝 프레임이 모자라지 않게 한다.
- 컷 영상 원본은 `C:\Users\tmd39\flow-mcp-out\TG_v3_preview`, `TG_v3_full`에 있다(저장소 밖).

### ⑧ 검사 (보고 전에 반드시)
- 자막 덩어리마다 한 프레임씩 뽑아 시트로 보고, 위치·단어 수·잘림을 확인한다.
- `blackdetect`, `freezedetect`, `silencedetect`, `ebur128`로 검은 화면·멈춘 화면·소리 끊김이 없는지, 음량이 -14 LUFS인지 본다.
- 프레임 수가 길이×30과 맞는지 본다.

### ⑨ 전달
```bash
python tools/send_mail_factory.py "bmat/full/투게더만드는법_본편_v3.mp4" bmat/full/youtube_metadata_ko.txt "[공장쇼츠] 투게더 만드는 법 — 완성본 v3"
```
- 네이버 SMTP(앱 비밀번호)로 '내게쓰기'를 보낸다. 브라우저 로그인이 필요 없다.
  - 앱 비밀번호는 `60SEC_YOUTUBE_AUTO_SHORT/.env`의 `NAVER_SMTP_USER`·`NAVER_SMTP_PASS`에 있다. 그 프로젝트의 send_mail.py를 그대로 불러 써서 화면에 출력되지 않는다.
- SMTP 첨부 한도가 24MB라서, 넘으면 메일용 압축 사본(`*_mail.mp4`, 약 3Mbps)을 자동으로 만들어 첨부한다. 원본은 폴더와 GitHub에 있다.
- 본문 순서: [제목] [설명] [태그] [업로드 설정] [대본]
- 업로드 설정: 비공개 / 아동용 아님 / AI 사용 예
- `tools/naver_self.py`(브라우저 방식, 원본 크기 첨부 가능)는 예비용이다. 네이버 로그인이 유지된 크롬이 있어야 한다.

---

## 3. 폴더

```
assets/fonts/Jua-Regular.ttf     자막 글꼴 (OFL)
bmat/                            병맛 점토판 (현재 방식)
  대본_v3_투게더만드는법.md        대본·공정표·컷 메모
  storyboard_v3/                 투게더 19컷 이미지 + 시트
  storyboards/, style_samples/   스타일 비교 시안(PS1·싸구려 CGI·점토·장난감)
  preview/                       10초 미리보기 설정·자막
  full/                          본편: spec.json, audio/(대본·자막·타이밍), 메타데이터, 완성본 v2
  voice/                         fish.audio 자동화(fish_full·fish_samples·fish_do), 목소리 샘플, 테이크
    edge_bak/                    예전 edge-tts판 대본·자막(참고용)
  tools/                         build_preview · make_subs · fish_narr · tts_build(edge-tts) · sheet · subs_strip · overlay_v3(안 씀)
style_samples/, worker_samples/, tools/, out/   초기 카툰 3D 시안(폐기된 방향)
```

## 4. 저장소에 없는 것
- `.fish_profile` 등 로그인 정보
- 레퍼런스로 내려받은 남의 영상과 그 캡처
- 중간 wav·mkv·빌드 폴더
- 미리보기와 v1 영상
- 배경음악 mp3
