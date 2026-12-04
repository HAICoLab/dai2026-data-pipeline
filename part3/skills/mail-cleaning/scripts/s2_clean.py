"""S2 줄 단위 정리: 본문에서 '이 메일을 쓴 사람이 쓴 글이 아닌 줄'을 걷어낸다.

    python part1/solution/src/s2_clean.py

하는 일 (순서대로)
    1. 면책 문구 블록 삭제
    2. 전달 머리말 삭제 (---- Forwarded by ... ---- 와 그 아래 To/cc/Subject 줄). 전달된 내용은 남긴다.
    3. 답장에 딸려 온 이전 메일 삭제 (-----Original Message----- 이후, Lotus 방식 머리말 이후)
    4. > 로 시작하는 인용 줄 삭제
    5. Lotus 주소를 이름만 남기기 (Kim Ward/HOU/ECT@ECT → Kim Ward), [IMAGE] 삭제
메일 수는 바뀌지 않는다. 본문만 바뀐다.

결정과 이유
    - 답장 인용은 지운다: 같은 글이 여러 메일에 반복되어 검색과 중복 제거를 방해한다.
    - 전달 내용은 남긴다: 전달 메일은 딸려 온 글이 곧 본문이다. 지우면 빈 메일이 된다.
    - 구분선 앞에 쓴 글이 거의 없으면(3단어 미만) 전달로 보고 바로 아래 메일 한 통은 남긴다.
    - C4의 '마침표로 끝나지 않는 줄 삭제' 규칙은 적용하지 않고, 적용했다면 어땠을지만 잰다.
"""

import argparse
import re
import sys
from pathlib import Path

from common import DEFAULT_OUT, count_lines, read_jsonl, save_stats, tidy, update_audit, write_jsonl
from patterns import PATTERNS

sys.stdout.reconfigure(errors="replace")

FWD = "\x00FWD\x00"          # 전달 구분선이 있던 자리 표시
MIN_OWN_WORDS = 3            # 구분선 앞 글이 이보다 짧으면 '전달만 한 메일'로 본다
HEADER_SEARCH = 15           # 머리말이 시작되는지 살펴볼 줄 수
RUN_LIMIT = 80               # To: 부터 Subject: 까지 따라 내려갈 최대 줄 수
# Lotus 방식 답장 머리말에 나오는 줄들
LOTUS_HEAD = re.compile(
    r"^\s*(?:Enron Capital & Trade Resources Corp\.|Enron North America Corp\.|From:\s|Sent by:\s"
    r"|Please respond to\s|\d{2}/\d{2}/\d{4} \d{2}:\d{2}(?::\d{2})? [AP]M)"
)
QUOTE_MARK = re.compile(r"^[ \t]*(?:>[ \t]?)+")
TERMINAL = ('.', '!', '?', '"')   # C4 규칙이 '문장의 끝'으로 인정하는 문자


def header_end(lines: list[str], to_line: int) -> int | None:
    """To: 줄에서 시작해 Subject: 줄 다음 줄 번호를 돌려준다. 머리말이 아니면 None.

    받는 사람이 많으면 To: 가 여러 줄로 이어지므로, 빈 줄이 나올 때까지 따라 내려간다.
    """
    for i in range(to_line + 1, min(to_line + RUN_LIMIT, len(lines))):
        text = lines[i].strip().lstrip(">").strip()
        if text.startswith("Subject:"):
            # Subject: 바로 아래의 Importance: 줄도 머리말이다.
            extra = lines[i + 1].strip().lstrip(">").strip() if i + 1 < len(lines) else ""
            return i + 2 if extra.startswith(("Importance:", "Sensitivity:")) else i + 1
        if not text:
            # 빈 줄 하나 건너 바로 Subject: 가 오는 경우만 머리말로 인정한다.
            next_text = lines[i + 1].strip().lstrip(">").strip() if i + 1 < len(lines) else ""
            if not next_text.startswith("Subject:"):
                return None
    return None


def after_header(lines: list[str], start: int) -> int:
    """start부터 머리말(From/To/cc/Subject 줄)이 끝나는 다음 줄 번호를 돌려준다. 머리말이 없으면 start."""
    for i in range(start, min(start + HEADER_SEARCH, len(lines))):
        text = lines[i].strip().lstrip(">").strip()
        if text.startswith("To:"):
            end = header_end(lines, i)
            if end:
                return end
        if text.startswith("Subject:"):
            return i + 1
    return start


def remove_forward_headers(text: str) -> str:
    text = PATTERNS["forward_header"].sub(FWD, text)
    lines = text.split("\n")
    out, i = [], 0
    while i < len(lines):
        if lines[i].strip() == FWD:
            i = after_header(lines, i + 1)   # 구분선과 머리말을 건너뛴다
        else:
            out.append(lines[i])
            i += 1
    return "\n".join(out)


def find_quote_starts(lines: list[str]) -> list[tuple[int, int]]:
    """이전 메일이 시작되는 곳을 찾는다. (시작 줄 번호, 머리말을 찾기 시작할 줄 번호)의 목록."""
    starts = []
    last_separator = -100
    for i, line in enumerate(lines):
        if PATTERNS["quote_separator"].fullmatch(line):
            starts.append((i, i + 1))
            last_separator = i
            continue
        # Lotus 방식: 구분선 없이 '보낸 사람 / 날짜 / To: / cc: / Subject:' 가 이어진다.
        if line.startswith("To:") and i - last_separator > 6:
            if header_end(lines, i):
                start = i
                while start > 0 and i - start < 4 and lines[start - 1].strip():
                    start -= 1                      # To: 바로 위의 이름·날짜 줄
                moved = True
                while moved:                        # 그 위에 떨어져 있는 회사명·From 줄
                    moved = False
                    for k in range(max(0, start - 3), start):
                        if LOTUS_HEAD.match(lines[k]):
                            start, moved = k, True
                            break
                starts.append((start, start))
                last_separator = i
    return starts


def cut_quotes(text: str) -> tuple[str, bool]:
    """답장에 딸려 온 이전 메일을 잘라낸다. '전달만 한 메일'이었는지도 돌려준다."""
    lines = text.split("\n")
    starts = find_quote_starts(lines)
    if not starts:
        return text, False
    first, header_from = starts[0]
    own = lines[:first]
    if len(" ".join(own).split()) >= MIN_OWN_WORDS:
        return "\n".join(own), False
    # 직접 쓴 글이 거의 없다 → 전달로 보고 바로 아래 메일 한 통을 남긴다.
    end = starts[1][0] if len(starts) > 1 else len(lines)
    block = lines[after_header(lines, header_from):end]
    block = [QUOTE_MARK.sub("", line) for line in block]   # 남기는 글 앞의 > 표시는 떼어 낸다
    return "\n".join(own + block), True


def clean(body: str, removed: dict) -> tuple[str, bool]:
    def step(name: str, new_text: str, old_text: str) -> str:
        removed[name] = removed.get(name, 0) + count_lines(old_text) - count_lines(new_text)
        return new_text

    text = step("면책 문구", PATTERNS["disclaimer"].sub("", body), body)
    text = step("전달 머리말", remove_forward_headers(text), text)
    cut, forward_only = cut_quotes(text)
    text = step("답장 인용", cut, text)
    no_gt = "\n".join(line for line in text.split("\n") if not line.lstrip().startswith(">"))
    text = step("> 인용 줄", no_gt, text)
    text = PATTERNS["lotus_address"].sub(lambda m: m.group(0).split("/")[0], text)
    text = step("[IMAGE]", text.replace("[IMAGE]", ""), text)
    return tidy(text), forward_only


def terminal_punctuation_experiment(bodies: list[str]) -> dict:
    """C4 규칙(마침표·물음표·느낌표·따옴표로 끝나지 않는 줄 삭제)을 적용했다면?"""
    total = kept = emptied = nonempty = 0
    for body in bodies:
        lines = [line.strip() for line in body.split("\n") if line.strip()]
        if not lines:
            continue
        nonempty += 1
        good = [line for line in lines if line.endswith(TERMINAL)]
        total += len(lines)
        kept += len(good)
        emptied += not good
    return {"lines": total, "lines_removed": total - kept, "mails": nonempty, "mails_emptied": emptied}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=DEFAULT_OUT / "s1_parsed.jsonl")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    records = read_jsonl(args.input)
    removed, forward_only, lotus_hits = {}, 0, 0
    lines_before = sum(count_lines(r["body"]) for r in records)
    out = []
    for record in records:
        lotus_hits += len(PATTERNS["lotus_address"].findall(record["body"]))
        body, was_forward = clean(record["body"], removed)
        forward_only += was_forward
        out.append({**record, "body": body})
    lines_after = sum(count_lines(r["body"]) for r in out)
    emptied = sum(1 for before, after in zip(records, out) if before["body"].strip() and not after["body"].strip())
    experiment = terminal_punctuation_experiment([r["body"] for r in out])

    stats = {"n_in": len(records), "n_out": len(out), "lines_before": lines_before, "lines_after": lines_after,
             "removed_by_rule": removed, "forward_only_mails": forward_only, "emptied_mails": emptied,
             "terminal_punctuation": experiment}
    write_jsonl(args.out_dir / "s2_cleaned.jsonl", out)
    save_stats(args.out_dir, "s2_stats", stats)

    pct = lambda a, b: f"{a / b:.0%}" if b else "-"
    log = [f"- 입력 {len(records):,}통 → 출력 {len(out):,}통 (메일은 버리지 않고 본문만 정리)",
           f"- 줄 수(빈 줄 제외): {lines_before:,} → {lines_after:,} ({pct(lines_before - lines_after, lines_before)} 제거)"]
    log += [f"  - {name}: {count:,}줄" for name, count in removed.items()]
    log += [f"- 전달만 한 메일로 보고 아래 메일 한 통을 남긴 경우: {forward_only:,}통",
            f"- 정리 후 본문이 비게 된 메일: {emptied:,}통",
            f"- 실험(적용 안 함): C4 종결부호 규칙을 썼다면 남은 줄의 "
            f"{pct(experiment['lines_removed'], experiment['lines'])}가 더 지워지고, "
            f"메일 {experiment['mails_emptied']:,}통({pct(experiment['mails_emptied'], experiment['mails'])})이 통째로 비었을 것이다."]
    update_audit(args.out_dir, "S2 줄 단위 정리", log)
    print("S2 완료")
    print("\n".join(log))


if __name__ == "__main__":
    main()
