"""중복 제거: 본문이 같은 메일은 한 통만 남긴다.

    python dedup.py --input <out-dir>/emails.jsonl --out-dir <out-dir>

팀 메일함을 합치면 같은 메일이 보낸 사람의 '보낸 편지함'과 받은 사람의 '받은 편지함'에 모두 들어 있다.
공백과 대소문자만 다른 본문은 같은 메일로 본다. 처음 나온 한 통을 남기고,
나머지 사본의 id는 `copies` 필드에 적어 둔다 (챗봇이 근거를 댈 때 함께 보여 줄 수 있다).
"""

import argparse
import hashlib
import sys
from pathlib import Path

from common import DEFAULT_OUT, read_jsonl, update_audit, write_jsonl

sys.stdout.reconfigure(errors="replace")


def body_key(body: str) -> str:
    return hashlib.md5(" ".join(body.split()).lower().encode("utf-8")).hexdigest()


def dedup(records: list[dict]) -> tuple[list[dict], dict]:
    groups: dict[str, list[dict]] = {}
    for record in records:
        groups.setdefault(body_key(record["body"]), []).append(record)
    kept = []
    for group in groups.values():
        first = dict(group[0])
        first["copies"] = [r["id"] for r in group[1:]]
        kept.append(first)
    mailbox = lambda r: r["id"].split("/")[0]
    stats = {
        "input": len(records),
        "output": len(kept),
        "removed": len(records) - len(kept),
        "groups_with_copies": sum(len(g) > 1 for g in groups.values()),
        "cross_mailbox_groups": sum(len({mailbox(r) for r in g}) > 1 for g in groups.values()),
    }
    return kept, stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=DEFAULT_OUT / "emails.jsonl")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    kept, stats = dedup(read_jsonl(args.input))
    write_jsonl(args.out_dir / "dedup.jsonl", kept)
    update_audit(args.out_dir, "중복 제거", [
        f"- 입력 {stats['input']:,}통 → 출력 {stats['output']:,}통 (사본 {stats['removed']:,}통 제거)",
        f"- 사본이 있던 메일 {stats['groups_with_copies']:,}건, 그중 서로 다른 메일함에 걸친 것 {stats['cross_mailbox_groups']:,}건",
    ])
    print(f"중복 제거: {stats['input']:,}통 → {stats['output']:,}통 "
          f"(서로 다른 메일함에 걸친 사본 {stats['cross_mailbox_groups']:,}건)")


if __name__ == "__main__":
    main()
