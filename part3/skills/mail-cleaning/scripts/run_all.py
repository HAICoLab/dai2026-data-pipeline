"""메일함 정리 전체 실행: 문서 준비 → 줄 정리 → 거르기 → 중복 제거 → 확인.

터미널에서:
    python run_all.py                                   # 기본: data/raw/west-desk.jsonl → part3/out
    python run_all.py --input <원본.jsonl> --out-dir <폴더>

코드에서 (에이전트가 도구로 부를 때):
    from run_all import clean_mailbox
    clean_mailbox("data/raw/west-desk.jsonl", "part3/out")   # → 단계별 메일 수와 결과 파일 경로 dict
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from common import DEFAULT_OUT, DEFAULT_RAW

HERE = Path(__file__).resolve().parent


def count(path: Path) -> int:
    with Path(path).open(encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def run(script: str, *args) -> None:
    subprocess.run([sys.executable, str(HERE / script), *map(str, args)], check=True)


def clean_mailbox(input_path, out_dir) -> dict:
    """메일함 JSONL(id, folder, raw)을 정리해 out_dir/dedup.jsonl을 만들고, 단계별 메일 수를 돌려준다."""
    input_path, out_dir = Path(input_path), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    run("s1_parse.py", "--input", input_path, "--out-dir", out_dir)
    run("s2_clean.py", "--input", out_dir / "s1_parsed.jsonl", "--out-dir", out_dir)
    run("s3_quality.py", "--input", out_dir / "s2_cleaned.jsonl", "--out-dir", out_dir)
    run("dedup.py", "--input", out_dir / "emails.jsonl", "--out-dir", out_dir)
    run("check.py", "--raw", input_path, "--out-dir", out_dir)
    return {
        "raw": count(input_path),
        "cleaned": count(out_dir / "s2_cleaned.jsonl"),
        "filtered": count(out_dir / "emails.jsonl"),
        "dedup": count(out_dir / "dedup.jsonl"),
        "output": str(out_dir / "dedup.jsonl"),
        "check": str(out_dir / "check.json"),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=DEFAULT_RAW)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()
    print(json.dumps(clean_mailbox(args.input, args.out_dir), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
