#!/usr/bin/env python3
"""adobe-deck MCP server (stdio).

Tools
  get_rules         design rules (Presentation style guide based) + how to build a deck
  get_tokens        color / type tokens (tokens.json)
  list_components   component catalog (name -> one-line description)
  get_component     HTML snippet + usage notes for one component
  new_deck          copy the starter template to a path, ready to edit
  build_deck        template.html -> single self-contained HTML (fonts subset, logos, images embedded)
  check_deck        open every slide at its final build step; report overflow / footer overlap; screenshots
  export_pdf        print the deck to a 1280x720 PDF (optionally selected pages)

Works with the MCP Python SDK v1 (FastMCP) and v2 (MCPServer).
"""
from __future__ import annotations

import json
import shutil
from concurrent.futures import ThreadPoolExecutor
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / ".claude" / "skills" / "adobe-deck"
sys.path.insert(0, str(SKILL / "scripts"))
import deckkit  # noqa: E402

try:  # MCP SDK v2
    from mcp.server import MCPServer as _Server
except ImportError:  # MCP SDK v1
    from mcp.server.fastmcp import FastMCP as _Server

mcp = _Server(
    "adobe-deck",
    instructions=(
        "Adobe 스타일 16:9 단일 HTML 덱 도구. 순서: get_rules → (필요 시 list_components/get_component) → "
        "new_deck → 템플릿 편집 → build_deck → check_deck(문제 0건까지 수정 반복) → 필요 시 export_pdf. "
        "내용은 사용자가 준 자료의 사실만 쓴다."
    ),
)


def _in_thread(fn, *args):
    """Playwright sync API must not run inside the server's asyncio loop (SDK v1 runs sync tools there)."""
    with ThreadPoolExecutor(max_workers=1) as ex:
        return ex.submit(fn, *args).result()


def _components() -> dict:
    return json.loads((SKILL / "components" / "index.json").read_text(encoding="utf-8"))


@mcp.tool()
def get_rules() -> str:
    """Adobe 덱 디자인 규칙과 제작 절차 (SKILL.md + design-system.md)."""
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    ds = (SKILL / "reference" / "design-system.md").read_text(encoding="utf-8")
    return skill + "\n\n---\n# 디자인 시스템 원문\n\n" + ds


@mcp.tool()
def get_tokens() -> str:
    """색 · 타이포 토큰 (tokens.json 원문)."""
    return (SKILL / "assets" / "tokens.json").read_text(encoding="utf-8")


@mcp.tool()
def list_components() -> dict:
    """사용할 수 있는 부품 목록 (이름 → 설명)."""
    return {k: v["desc"] for k, v in _components().items()}


@mcp.tool()
def get_component(name: str) -> str:
    """부품 하나의 HTML 조각과 사용법. CSS·JS는 starter 템플릿에 이미 들어 있다."""
    comps = _components()
    if name not in comps:
        return f"없는 부품: {name}. 가능한 이름: {', '.join(comps)}"
    c = comps[name]
    html = (SKILL / "components" / c["file"]).read_text(encoding="utf-8")
    return f"# {name}\n{c['desc']}\n\n사용법: {c.get('notes', '')}\n\n```html\n{html}\n```"


@mcp.tool()
def new_deck(path: str, title: str = "Adobe deck") -> dict:
    """starter 템플릿(표지 · 콘텐츠 · 표+팝업 · 간지 4장)을 path에 복사한다. 이 파일을 고쳐서 덱을 만든다."""
    dst = Path(path).expanduser().resolve()
    if dst.exists():
        return {"error": f"이미 있는 파일: {dst}"}
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(SKILL / "templates" / "starter.html", dst)
    dst.write_text(dst.read_text(encoding="utf-8").replace("<title>Adobe deck starter</title>", f"<title>{title}</title>"), encoding="utf-8")
    return {"template": str(dst)}


@mcp.tool()
def build_deck(template: str, output: str) -> dict:
    """템플릿을 단일 HTML로 빌드한다. 폰트 서브셋 · 로고 · __IMG:경로__ 이미지를 base64로 넣는다."""
    return deckkit.build(str(Path(template).expanduser()), str(Path(output).expanduser()))


@mcp.tool()
def check_deck(deck: str, screenshots_dir: str | None = None) -> dict:
    """빌드된 덱의 모든 슬라이드를 최종 상태로 열어 하단 침범 · 박스 넘침 · 팝업 넘침을 보고한다.
    screenshots_dir를 주면 슬라이드별 PNG를 저장한다 (직접 열어 확인할 것)."""
    return _in_thread(deckkit.check, str(Path(deck).expanduser()), screenshots_dir and str(Path(screenshots_dir).expanduser()))


@mcp.tool()
def export_pdf(deck: str, output: str, pages: str | None = None) -> dict:
    """빌드된 덱을 1280x720 PDF로 저장한다. pages 예: "6-9" 또는 "1,3,5-7". 팝업은 포함되지 않는다."""
    return _in_thread(deckkit.export_pdf, str(Path(deck).expanduser()), str(Path(output).expanduser()), pages)


if __name__ == "__main__":
    mcp.run()
