# Copilot instructions

- Adobe 스타일 장표·덱·HTML 슬라이드 요청은 `.claude/skills/adobe-deck/SKILL.md`를 따른다 (Copilot은 이 스킬을 자동으로 인식한다).
- `adobe-deck` MCP 서버가 켜져 있으면 그 도구(`new_deck` → `build_deck` → `check_deck` → `export_pdf`)를 쓰고, 없으면 `.venv/bin/python .claude/skills/adobe-deck/scripts/deckkit.py`로 같은 작업을 한다.
- 장표 내용은 사용자가 준 자료의 사실만 쓴다.
- 웹페이지 캡처 · UI 화면 상태 장표는 `web-states` 부품(아이콘은 `icon`)을 쓴다.
- `assets/fonts`의 Adobe Clean 폰트는 사내 전용이다. 저장소와 결과물을 외부에 공개하지 않는다.
