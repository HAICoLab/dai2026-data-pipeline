"""정답 없이 정리 결과를 확인한다.

    python check.py --raw <원본.jsonl> --out-dir <out-dir>

확인하는 것
1. 약속: 문서 준비·줄 정리 단계는 메일을 버리지 않는다 (메일 수가 같아야 한다)
2. 남은 찌꺼기: 지웠어야 할 문자열이 정리 후 몇 통에 남았나 (0에 가까워야 한다)
3. 여러 메일에 반복되는 줄: 상위에 사람이 쓴 글이 아닌 것이 있으면 새 찌꺼기다
4. 비어 버린 메일, 무작위 표본 3통의 id (직접 열어 볼 것)
"""

import argparse
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from common import DEFAULT_OUT, DEFAULT_RAW, read_jsonl

sys.stdout.reconfigure(errors="replace")

# 정리 후 남으면 안 되는 것: (이름, 정규식)
RESIDUE = [
    ("답장 구분선 (Original Message)", r"-{2,}\s*Original Message"),
    ("전달 구분선 (Forwarded by)", r"-{3,}\s*Forwarded by"),
    ("Enron 법적 고지", r"property of Enron Corp"),
    ("인코딩 잔재 (=20)", r"=20[ \t]*$"),
    ("HTML 태그", r"</?(?:html|body|table|tr|td|font|div|p|br|span)\b[^<>]*>"),
    ("[IMAGE] 자리 표시", r"\[IMAGE\]"),
    # 아래는 이 Skill이 지우지 않는 것. 숫자만 보고한다 (알려진 한계).
    ("(한계) 첨부 파일 표시 <<...>>", r"<<[^<>\n]+\.\w{2,4}>>"),
    ("(한계) 다른 회사 법적 고지 (intended recipient)", r"intended recipient"),
    ("(한계) 본문 속 Subject: 줄", r"^\s*Subject:\s"),
]


def count_lines_file(path: Path) -> int:
    with path.open(encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()
    out = args.out_dir

    n = {
        "원본": count_lines_file(args.raw),
        "s1_parsed": count_lines_file(out / "s1_parsed.jsonl"),
        "s2_cleaned": count_lines_file(out / "s2_cleaned.jsonl"),
        "emails": count_lines_file(out / "emails.jsonl"),
        "dedup": count_lines_file(out / "dedup.jsonl"),
    }
    promise_ok = n["원본"] == n["s1_parsed"] == n["s2_cleaned"]
    final = read_jsonl(out / "dedup.jsonl")

    residue = []
    for name, pattern in RESIDUE:
        rx = re.compile(pattern, re.M | re.I)
        residue.append({"name": name, "mails": sum(bool(rx.search(r["body"])) for r in final)})

    lines = Counter()
    for r in final:
        lines.update({ln.strip() for ln in r["body"].split("\n") if len(ln.strip()) > 3})
    empty = [r["id"] for r in final if not r["body"].strip()]
    sample = [r["id"] for r in random.Random(42).sample(final, min(3, len(final)))]

    result = {"counts": n, "promise_ok": promise_ok, "residue": residue,
              "top_repeated_lines": lines.most_common(15), "empty_bodies": len(empty), "sample_ids": sample}
    (out / "check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print("[1] 메일 수: " + " → ".join(f"{k} {v:,}" for k, v in n.items()))
    print(f"    약속(원본 = s1 = s2): {'지킴' if promise_ok else '어김! 메일이 사라졌다'}")
    print("[2] 정리 후 남은 찌꺼기 (메일 수)")
    for item in residue:
        print(f"    {item['mails']:>6}통  {item['name']}")
    print("[3] 여러 메일에 반복되는 줄 상위 15 (사람이 쓴 글이 아닌 것이 보이면 새 찌꺼기)")
    for line, count in lines.most_common(15):
        print(f"    {count:>6}통  {line[:80]}")
    print(f"[4] 비어 버린 메일 {len(empty)}통 · 직접 열어 볼 표본: {', '.join(sample)}")


if __name__ == "__main__":
    main()
