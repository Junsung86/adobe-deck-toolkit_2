---
name: adobe-deck
description: Adobe 브랜드(Presentation style guide Rev 1.7) 16:9 슬라이드를 클릭 단계 애니메이션이 있는 단일 HTML로 만들고, 레이아웃을 검사하고, PDF로 내보낸다. "Adobe 스타일 장표/덱/슬라이드", "Knowledge Hub용 HTML", "장표를 HTML로", "덱 PDF로" 같은 요청에 사용.
---

# Adobe deck (single-file HTML)

결과물은 **오프라인에서도 열리는 단일 .html 파일 1개**다. 폰트·로고·이미지를 base64로 넣고, 클릭/키보드로 단계별 빌드 애니메이션을 재생한다. PPT 크기(1280×720) 고정이며 반응형은 만들지 않는다.

이 폴더 구성:

| 경로 | 내용 |
|---|---|
| `templates/starter.html` | 시작 템플릿. 모든 CSS·JS 엔진 + 예시 4장(표지 · 콘텐츠 · 표+팝업 · 간지) |
| `components/` | 부품 HTML 조각과 `index.json` 목록 |
| `reference/design-system.md` | 디자인 시스템 원문 (브랜드 가이드 기반 규칙) |
| `assets/` | 폰트(Adobe Clean, NanumSquare) · 로고 · `tokens.json` |
| `scripts/deckkit.py` | build / check / pdf |

## 0. 도구 고르기

- **adobe-deck MCP 서버가 연결돼 있으면** 도구를 쓴다: `get_rules` → `list_components` / `get_component` → `new_deck` → (템플릿 편집) → `build_deck` → `check_deck` → 필요 시 `export_pdf`.
- **MCP가 없으면** 같은 기능을 CLI로 실행한다 (이 폴더 기준 경로):
  ```bash
  python3 scripts/deckkit.py build  <template.html> <out.html>
  python3 scripts/deckkit.py check  <out.html> --shots <dir>
  python3 scripts/deckkit.py pdf    <out.html> <out.pdf> --pages 6-9
  ```
  필요 패키지: `fonttools brotli pillow playwright pypdf` + `python3 -m playwright install chromium`.

## 1. 내용 원칙

- **사용자가 준 자료의 사실만 쓴다.** 자료에 없는 수치·표현을 만들어 넣지 않는다. 해석이 들어간 판정(예: 가능/조건부)은 답변에서 해석임을 밝힌다.
- 첨부 HTML·장표를 바꿀 때는 텍스트·숫자·구조를 그대로 두고 Look & Feel과 효과만 바꾼다. 원본은 수정하지 않고 새 파일로 만든다.
- 상대 회사 자료를 검토하는 장표는 공격적으로 보이지 않게 쓴다 ("모순" 대신 "근거 불일치", "오류" 대신 "사실 확인 필요", "누락" 대신 "빠진 관점").
- 한 장은 10초 안에 요지가 읽혀야 한다. 넘치면 레이아웃을 줄이지 말고 내용을 줄인다.

## 2. Look & Feel (요약 — 상세는 reference/design-system.md)

- **캔버스** 1280×720, 바깥 `#1d1d1d`, 슬라이드 흰색.
- **레드 스레드**: x=0, 폭 13.44px, 전체 높이, `#eb1000`. 가리지 않는다 (레드 표지는 예외).
- **좌표**: 콘텐츠 x=64, 폭 1152. 제목 top 30. 본문 `.body` top 150, 높이 510. **하단 55.68px에는 로고·출처·페이지·저작권만.**
- **폰트**: `"Adobe Clean","NanumSquare",Arial,sans-serif`. 제목 42.67px bold. 본문 스케일은 21.33 / 18.67 / 16 / 13.33px (`t21` `t18` `t16` `t13`).
- **색**: 텍스트 검정 `#000`, 보조 `#767676`, 카드 본문 `#1d1d1d`. 레드는 본문 텍스트에 쓰지 않는다 — 스레드, 강조 1–2곳(밑줄, 배지, 판정 칩)만. 연한 강조는 `#fcf1f0` 바탕 + `#fadad7` 테두리(`tint`).
- **도형**: card(흰색+헤어라인+그림자) · panel(`#f5f5f5`) · tint · key(검정 결론 박스). 반경 11.52 / 9.6px.
- **표**: 일반 표는 왼쪽 정렬·배경 없음. 비교 표는 `table.hd`(검정 머리글, 가운데 정렬).
- **제목**: 파이프 양쪽 공백 두 칸 (`핵심  |  하위`). 문장체.
- **금지**: 카드 왼쪽 가장자리 색 띠·레일, 그라데이션, 색 블록 배경, 장식용 이모지. 라벨·팝업이 선이나 다른 영역과 겹치지 않게 배치.
- 한글 줄바꿈 `word-break:keep-all` (템플릿에 적용됨).

## 3. 만들기

1. `new_deck`(또는 `templates/starter.html` 복사)로 시작한다. head의 CSS와 끝의 nav·script는 건드리지 않는다.
2. 슬라이드는 `<section class="slide">` 단위. 부품은 `components/`에서 가져온다 (`list_components`로 목록 확인).
3. 애니메이션: 요소에 `data-step`(클릭 번호, 슬라이드마다 1부터)과 `data-delay`(ms), 클래스 `b2` + `rise|left|grow`. 기본 순서는 왼쪽→오른쪽 흐름 → 설명 한 줄씩 → 표 한 번에 → 결론 박스 마지막. 한 단계 재생은 2–3초 이내.
4. 팝업은 `popbtn[data-pop=id]` + 같은 section 안의 `.pop#id`. 탭이 필요하면 `tabb`/`tabp`.
5. 이미지는 `src="__IMG:상대경로__"` (템플릿 파일 기준). 로고는 `__LOGO__`(흰 배경) / `__LOGOW__`(검정·레드 배경).
6. `build_deck`으로 단일 HTML을 만든다. 결과는 보통 150–500KB.

### 웹페이지 · UI 화면 상태 장표

자료가 웹페이지 캡처나 화면 상태(처음 화면 → 클릭 후 → 창 축소 등)이면 `web-states` 부품(슬라이드 통째)을 쓰고 글자·이미지만 바꾼다. 기능 카드 아이콘은 `icon` 부품에서 고른다.

- 제목이 2줄이면 `.sub`를 top 126, `.body`를 top 180 / height 480으로 내린다 (부품에 적용됨).
- 캡처는 **브라우저 창 안쪽만** 잘라(주소창·OS 바 제외) 약 4:3 PNG로 템플릿 옆 `images/`에 두고 `__IMG:images/a.png__`로 넣는다.
- 기본은 3열(폭 352, 간격 48). 상태가 2개면 열 폭 552 · left 0 / 600으로 바꾼다. 4개 이상이면 장을 나눈다.
- 클릭 단계: A=1, 화살표+B=2, 화살표+C=3, 기능 카드=4. 체크 설명은 각 단계 안에서 delay로 차례로.

## 4. 검사 후 전달

- `check_deck`(스크린샷 폴더 지정)을 실행하고 **문제 0건이 될 때까지** 고친다. 모든 슬라이드(1장 포함)를 마지막 클릭 단계 상태로 검사한다. 검사 항목: 하단 영역 침범(`footer-overlap`), 오른쪽 끝(`right-edge`), 고정 높이 박스 넘침(`box-overflow`), 팝업·탭 넘침(`popup-overflow`).
- 스크린샷을 직접 열어 겹침, 단어 중간 줄바꿈, 숨겨져야 할 요소가 처음부터 보이지 않는지 확인한다.
- 문구를 늘렸다가 표가 아래 박스와 겹치면 글자 크기를 줄이지 말고 문장을 줄인다.
- PDF가 필요하면 `export_pdf` (모든 슬라이드를 최종 상태로 인쇄, 팝업 제외, 텍스트 선택 가능).
- 전달 시 알릴 것: 조작키(클릭 · → 다음 / ← 이전 / Home 처음 / End 끝 / F 전체화면, `#번호`로 특정 슬라이드 열기), 바꾼 해석 한 줄, **Adobe Clean 폰트가 들어 있으니 사내에서만 공유**.
