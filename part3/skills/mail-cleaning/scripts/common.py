"""여러 단계에서 같이 쓰는 작은 도구들."""

import json
import re
from pathlib import Path

# 이 파일 위치(.claude/skills/mail-cleaning/scripts/ 또는 part3/skills/mail-cleaning/scripts/)에서 저장소 루트를 찾는다.
# 그래서 Claude Code를 어느 폴더에서 실행해도 같은 곳을 읽고 쓴다.
REPO = Path(__file__).resolve().parents[4]
DEFAULT_RAW = REPO / "data/raw/west-desk.jsonl"
DEFAULT_OUT = REPO / "part3/out"


def read_jsonl(path: Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, records: list[dict]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open("w", encoding="utf-8", newline="\n") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def save_stats(out_dir: Path, name: str, stats: dict) -> None:
    """리포트에 쓸 숫자를 JSON으로 저장한다."""
    path = Path(out_dir) / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")


def update_audit(out_dir: Path, title: str, lines: list[str]) -> None:
    """audit_log.md에서 같은 제목의 구역을 새 내용으로 바꾼다. 없으면 덧붙인다.

    스크립트를 여러 번 다시 실행해도 기록이 중복되지 않게 하기 위해서다.
    """
    path = Path(out_dir) / "audit_log.md"
    text = path.read_text(encoding="utf-8") if path.exists() else "# 처리 기록 (audit log)\n"
    section = f"## {title}\n" + "\n".join(lines) + "\n"
    pattern = re.compile(rf"^## {re.escape(title)}\n.*?(?=^## |\Z)", re.M | re.S)
    if pattern.search(text):
        text = pattern.sub(lambda _: section + "\n", text)
    else:
        text = text.rstrip("\n") + "\n\n" + section
    path.write_text(text.rstrip("\n") + "\n", encoding="utf-8")


def count_lines(text: str) -> int:
    """빈 줄을 뺀 줄 수."""
    return sum(1 for line in text.split("\n") if line.strip())


def tidy(text: str) -> str:
    """줄 끝 공백을 지우고, 빈 줄이 3개 이상 이어지면 1개로 줄인다."""
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", text).strip()
