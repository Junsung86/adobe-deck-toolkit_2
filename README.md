# adobe-deck-toolkit

Adobe 브랜드(Presentation style guide Rev 1.7) 16:9 장표를 **클릭 단계 애니메이션이 있는 단일 HTML**로 만들고, 레이아웃을 검사하고, PDF로 내보내는 도구 모음입니다.
Claude(Claude Code · Claude Desktop)와 GitHub Copilot(VS Code 에이전트 모드 · Copilot CLI)에서 **같은 스킬과 같은 MCP 서버**를 씁니다.

> ⚠️ `assets/fonts`의 Adobe Clean 폰트와 결과 HTML/PDF는 사내 전용입니다. 이 저장소는 **비공개**로 유지하세요.

## 구성

```
adobe-deck-toolkit/
├── .claude/skills/adobe-deck/      스킬 (Claude · Copilot 공용, 폴더만 복사해도 동작)
│   ├── SKILL.md                    제작 규칙과 절차
│   ├── templates/starter.html      시작 템플릿 (CSS·JS 엔진 + 예시 4장)
│   ├── components/                 부품 HTML 조각 + index.json
│   ├── reference/design-system.md  디자인 시스템 원문
│   ├── assets/                     폰트 · 로고 · tokens.json
│   └── scripts/deckkit.py          build / check / pdf
├── mcp-server/server.py            MCP 서버 (stdio) — deckkit를 도구로 노출
├── .mcp.json                       Claude Code · Copilot 공용 MCP 설정
├── .vscode/mcp.json                VS Code 호환 MCP 설정
├── .github/copilot-instructions.md Copilot 저장소 지침
├── requirements.txt
└── install.sh
```

## 설치 (macOS · Linux)

```bash
git clone <이 저장소> && cd adobe-deck-toolkit
./install.sh          # .venv 생성 + 패키지 + Playwright Chromium
```

확인:

```bash
.venv/bin/python .claude/skills/adobe-deck/scripts/deckkit.py build .claude/skills/adobe-deck/templates/starter.html out/starter.html
.venv/bin/python .claude/skills/adobe-deck/scripts/deckkit.py check out/starter.html --shots out/shots
open out/starter.html
```

Windows는 설정 파일의 `.venv/bin/python`을 `.venv\Scripts\python.exe`로 바꿔 주세요.

## 쓰는 곳별 연결

| 도구 | 스킬 | MCP |
|---|---|---|
| **Claude Code** | 저장소를 열면 `.claude/skills` 자동 인식 | `.mcp.json` 자동 인식 (처음 한 번 승인) |
| **VS Code + Copilot (에이전트 모드)** | `.claude/skills` 자동 인식 | `.vscode/mcp.json` → 서버 목록에서 Start |
| **Copilot CLI** | `.claude/skills` 자동 인식 | `.mcp.json` |
| **Claude Desktop · claude.ai** | `.claude/skills/adobe-deck` 폴더를 zip으로 묶어 Claude 설정의 Skills에서 업로드 (메뉴 위치는 앱 버전에 따라 다를 수 있음) | Desktop만: 아래 설정 추가 |

Claude Desktop MCP 설정 (`claude_desktop_config.json`, 경로는 본인 클론 위치로):

```json
{
  "mcpServers": {
    "adobe-deck": {
      "command": "/Users/<me>/adobe-deck-toolkit/.venv/bin/python",
      "args": ["/Users/<me>/adobe-deck-toolkit/mcp-server/server.py"]
    }
  }
}
```

회사 Copilot 계정은 조직의 **MCP 서버 정책**이 꺼져 있으면 MCP를 쓸 수 없습니다(기본값 꺼짐). 그 경우에도 스킬과 CLI는 그대로 동작합니다.

## MCP 도구

| 도구 | 하는 일 |
|---|---|
| `get_rules` / `get_tokens` | 디자인 규칙 · 토큰 |
| `list_components` / `get_component` | 부품 목록 · HTML 조각 |
| `new_deck` | starter 템플릿을 원하는 경로에 복사 |
| `build_deck` | 폰트 서브셋 · 로고 · `__IMG:경로__` 이미지를 넣어 단일 HTML 생성 |
| `check_deck` | 모든 슬라이드를 최종 상태로 열어 하단 침범 · 박스 넘침 · 팝업 넘침 검사, 스크린샷 |
| `export_pdf` | 1280×720 PDF (페이지 선택 가능, 팝업 제외, 텍스트 선택 가능) |

예시 요청: "starter로 새 덱 만들어서 out/aind.html로 빌드하고 검사까지 해줘", "out/aind.html 6–9장만 PDF로", "웹페이지 캡처 3장으로 화면 상태 장표 만들어줘"(→ `web-states` · `icon` 부품).

## 업데이트 방법

- 부품을 추가할 때: `components/`에 HTML 조각 추가 → `components/index.json`에 이름 · 설명 · 사용법 추가 → 필요한 CSS는 `templates/starter.html` head에 추가.
- 규칙을 바꿀 때: `SKILL.md`(요약)와 `reference/design-system.md`(원문)를 함께 수정.
- 커밋 후 팀원은 `git pull`만 하면 스킬과 MCP 도구가 함께 갱신됩니다.

## 출처

- 디자인 시스템: Claude 디자인 시스템 아티팩트 "Adobe Deck Toolkit" (Presentation style guide Rev 1.7, 2026. 1 기반)
- 부품: AIND 파일럿 미팅 자료(2026. 11) 제작 중 만든 팝업 · 탭 · RACI 표 · 요청 답변 표 · 검토용 점수표
