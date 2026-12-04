"""S3 문서 단위 필터: 메일마다 품질 신호를 계산하고, 남길 메일과 버릴 메일을 정한다.

    python part1/solution/src/s3_quality.py

하는 일
    1. 메일마다 품질 신호(단어 수, 평균 단어 길이, 알파벳 단어 비율 등)를 계산해 표로 만든다.
    2. 웹 문서용 기준(Gopher)을 그대로 쓰면 몇 통이 탈락하는지 잰다. (재기만 하고 적용하지 않는다)
    3. 메일용 기준으로 남길 메일을 정한다.

결정과 이유
    - Gopher의 '50단어 이상' 규칙은 쓰지 않는다. 업무 메일은 원래 짧다.
      "Dan Hyvl - we sent them a draft two/three weeks ago." 는 11단어지만 인수인계에 필요한 정보다.
    - 대신 사실상 내용이 없는 메일(5단어 미만), 글이 아닌 메일, 숫자표, 광고·알림 메일만 버린다.
"""

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

from common import DEFAULT_OUT, read_jsonl, update_audit, write_jsonl

sys.stdout.reconfigure(errors="replace")

# Gopher 논문의 불용어 8개. 이 중 2개 이상 들어 있어야 '영어 문장'으로 본다.
GOPHER_STOPWORDS = {"the", "be", "to", "of", "and", "that", "have", "with"}
TERMINAL = (".", "!", "?", '"')

# 메일용 기준
MIN_WORDS = 5                 # 이보다 짧으면 내용이 없다고 본다
MAX_MEAN_WORD_LEN = 10        # 평균 단어 길이가 이보다 길면 글이 아니다 (인코딩 덩어리, 긴 URL 목록)
MIN_ALPHA_WORD_RATIO = 0.6    # 알파벳이 들어간 단어가 이보다 적으면 숫자표다
MAX_DIGIT_RATIO = 0.3         # 글자 중 숫자 비율이 이보다 높으면 숫자표다
# 광고·알림을 보내는 주소에 흔한 단어 (S0 진단의 '보낸 사람 상위'를 보고 정했다)
BULK_SENDER = re.compile(
    r"announcement|no\.address|noreply|no-reply|administrator|deals|news|lists?\.|reply|offers?|promo"
    r"|alert|weather|travelocity|milespree|update|customer|member|unsubscribe|vacations", re.I
)


def signals(record: dict) -> dict:
    """메일 한 통의 품질 신호를 계산한다."""
    text = record["body"]
    words = text.split()
    n = len(words)
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    chars = [c for c in text if not c.isspace()]
    bare = {w.lower().strip(".,;:!?\"'()") for w in words}
    return {
        "id": record["id"],
        "n_words": n,
        "mean_word_len": round(sum(map(len, words)) / n, 2) if n else 0.0,
        # Gopher의 기호 비율: 단어 수 대비 '#'과 말줄임표의 수
        "symbol_ratio": round((text.count("#") + text.count("...") + text.count("…")) / n, 3) if n else 0.0,
        "alpha_word_ratio": round(sum(any(c.isalpha() for c in w) for w in words) / n, 3) if n else 0.0,
        "n_stopwords": len(GOPHER_STOPWORDS & bare),
        # FineWeb의 신호: 문장부호로 끝나는 줄의 비율
        "punct_line_ratio": round(sum(l.endswith(TERMINAL) for l in lines) / len(lines), 3) if lines else 0.0,
        "digit_ratio": round(sum(c.isdigit() for c in chars) / len(chars), 3) if chars else 0.0,
        "bulk_sender": bool(BULK_SENDER.search(record["from"])),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=DEFAULT_OUT / "s2_cleaned.jsonl")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    records = read_jsonl(args.input)
    df = pd.DataFrame([signals(r) for r in records])

    # 1. 웹 문서용 기준(Gopher)을 그대로 쓴다면? 규칙마다 탈락하는 메일 수를 센다.
    gopher_fail = pd.DataFrame({
        "50단어 미만": df["n_words"] < 50,
        "10만 단어 초과": df["n_words"] > 100_000,
        "평균 단어 길이가 3~10 밖": ~df["mean_word_len"].between(3, 10),
        "기호 비율 0.1 초과": df["symbol_ratio"] > 0.1,
        "알파벳 단어 80% 미만": df["alpha_word_ratio"] < 0.8,
        "불용어 2개 미만": df["n_stopwords"] < 2,
    })
    df["gopher_pass"] = ~gopher_fail.any(axis=1)

    # 2. 메일용 기준. 위에서부터 차례로 확인해 처음 걸린 이유를 적는다.
    df["reason"] = ""
    rules = [
        ("too_short", df["n_words"] < MIN_WORDS),
        ("not_text", df["mean_word_len"] > MAX_MEAN_WORD_LEN),
        ("mostly_numbers", (df["alpha_word_ratio"] < MIN_ALPHA_WORD_RATIO) | (df["digit_ratio"] > MAX_DIGIT_RATIO)),
        ("bulk_sender", df["bulk_sender"]),
    ]
    for reason, mask in rules:
        df.loc[mask & (df["reason"] == ""), "reason"] = reason
    df["keep"] = df["reason"] == ""

    df.to_csv(args.out_dir / "quality_signals.csv", index=False, encoding="utf-8", lineterminator="\n")
    keep_ids = set(df.loc[df["keep"], "id"])
    kept = [r for r in records if r["id"] in keep_ids]
    write_jsonl(args.out_dir / "emails.jsonl", kept)

    n = len(df)
    reasons = df.loc[~df["keep"], "reason"].value_counts()
    log = [f"- 입력 {n:,}통 → 출력 {len(kept):,}통 (제거 {n - len(kept):,}통)"]
    log += [f"  - {reason}: {count:,}통" for reason, count in reasons.items()]
    log += [f"- 실험(적용 안 함): Gopher 기준을 그대로 썼다면 {int((~df['gopher_pass']).sum()):,}통"
            f"({(~df['gopher_pass']).mean():.0%})이 탈락했을 것이다."]
    log += [f"  - {name}: {int(mask.sum()):,}통" for name, mask in gopher_fail.items()]
    update_audit(args.out_dir, "S3 문서 단위 필터", log)
    print("S3 완료")
    print("\n".join(log))


if __name__ == "__main__":
    main()
