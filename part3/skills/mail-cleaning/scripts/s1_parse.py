"""S1 문서 준비: 메일 원문을 머리말과 본문으로 나누고, 본문을 읽을 수 있는 글로 되돌린다.

    python part1/solution/src/s1_parse.py

하는 일
    1. 머리말에서 날짜, 보낸 사람, 받는 사람, 제목을 꺼낸다.
    2. 줄바꿈을 통일한다 (\\r\\n → \\n).
    3. 머리말에 quoted-printable이라고 적힌 메일은 표준 디코더로 되돌린다 (=20, =09, 줄 끝의 =).
    4. HTML 메일은 태그를 지우고 &nbsp; 같은 기호를 글자로 바꾼다.
메일은 한 통도 버리지 않는다.

결정과 이유
    - =20 같은 잔재를 정규식으로 지우지 않는다. '=====' 같은 구분선이나 HTML 속성(hspace=20)까지
      망가뜨리기 때문이다. 메일 머리말(Content-Transfer-Encoding)을 믿고 디코더에 맡긴다.
    - HTML 태그는 알려진 태그 이름만 지운다. <kim.ward@enron.com>은 태그가 아니다.
"""

import argparse
import html
import re
import sys
from email import message_from_string
from email.header import decode_header, make_header
from email.utils import parsedate_to_datetime
from pathlib import Path

from common import DEFAULT_OUT, DEFAULT_RAW, read_jsonl, save_stats, tidy, update_audit, write_jsonl
from patterns import PATTERNS

sys.stdout.reconfigure(errors="replace")

BLOCK_END = re.compile(r"<br\s*/?>|</(?:p|div|tr|table|h[1-6]|li)>", re.I)
HIDDEN = re.compile(r"<(style|script|head)\b.*?</\1>", re.I | re.S)
NAIVE_QP = re.compile(r"=20$|=\n|=09", re.M)   # 실험용: 정규식으로 지웠다면?


def one_line(value) -> str:
    return " ".join(str(value or "").split())


def decode_subject(value) -> str:
    """=?ANSI_X3.4-1968?Q?RE:_Fw:...?= 처럼 인코딩된 제목을 되돌린다."""
    try:
        return one_line(make_header(decode_header(str(value or ""))))
    except Exception:
        return one_line(value)


def to_iso(value) -> str:
    try:
        return parsedate_to_datetime(value).isoformat()
    except Exception:
        return ""


def get_body(msg) -> tuple[str, bool]:
    """본문과 'quoted-printable을 디코드했는지'를 돌려준다."""
    part = msg
    if msg.is_multipart():  # 이 메일함에는 없지만, 다른 메일함을 위해 남겨 둔다
        part = next((p for p in msg.walk() if p.get_content_type() == "text/plain"), msg.get_payload(0))
    encoding = str(part.get("Content-Transfer-Encoding", "")).lower()
    if encoding not in ("quoted-printable", "base64"):
        return str(part.get_payload()), False
    data = part.get_payload(decode=True)
    try:
        return data.decode(part.get_content_charset() or "ascii"), True
    except (LookupError, UnicodeDecodeError):
        return data.decode("cp1252", errors="replace"), True


def strip_html(text: str) -> tuple[str, int]:
    """HTML 태그를 지운다. 지운 태그 수도 돌려준다."""
    n_tags = len(PATTERNS["html_tag"].findall(text))
    if n_tags == 0:
        return text, 0
    text = HIDDEN.sub(" ", text)            # 화면에 보이지 않는 style, script 내용
    text = BLOCK_END.sub("\n", text)        # 줄이 바뀌는 태그는 줄바꿈으로
    text = PATTERNS["html_tag"].sub(" ", text)
    text = html.unescape(text).replace("\xa0", " ")   # &nbsp; &amp; 등
    return text, n_tags


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=DEFAULT_RAW)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    raw_records = read_jsonl(args.input)
    out = []
    stats = {"n_in": len(raw_records), "qp_mails": 0, "html_mails": 0, "html_tags": 0,
             "encoded_subjects": 0, "no_date": 0, "naive_qp_wrong_mails": 0, "naive_qp_wrong_hits": 0}
    for record in raw_records:
        msg = message_from_string(record["raw"])
        body, was_qp = get_body(msg)
        body = body.replace("\r\n", "\n").replace("\r", "\n")
        if was_qp:
            stats["qp_mails"] += 1
        else:
            # 실험: quoted-printable이 아닌 메일에 정규식을 썼다면 몇 군데가 잘못 지워졌을까?
            wrong = len(NAIVE_QP.findall(body))
            stats["naive_qp_wrong_hits"] += wrong
            stats["naive_qp_wrong_mails"] += wrong > 0
        body, n_tags = strip_html(body)
        stats["html_tags"] += n_tags
        stats["html_mails"] += n_tags > 0
        stats["encoded_subjects"] += "=?" in str(msg.get("Subject", ""))
        date = to_iso(msg.get("Date"))
        stats["no_date"] += date == ""
        out.append({
            "id": record["id"],
            "folder": record["folder"],
            "date": date,
            "from": one_line(msg.get("From")),
            "to": one_line(msg.get("To")),
            "subject": decode_subject(msg.get("Subject")),
            "body": tidy(body),
        })

    stats["n_out"] = len(out)
    write_jsonl(args.out_dir / "s1_parsed.jsonl", out)
    save_stats(args.out_dir, "s1_stats", stats)
    update_audit(args.out_dir, "S1 문서 준비", [
        f"- 입력 {stats['n_in']:,}통 → 출력 {stats['n_out']:,}통 (제거 0통: 이 단계는 메일을 버리지 않는다)",
        f"- quoted-printable 디코드: {stats['qp_mails']:,}통 (머리말에 그렇게 적힌 메일만)",
        f"- HTML 태그 제거: {stats['html_mails']:,}통에서 태그 {stats['html_tags']:,}개",
        f"- 인코딩된 제목 복원: {stats['encoded_subjects']:,}통, 날짜를 읽지 못한 메일: {stats['no_date']:,}통",
        f"- 참고: 정규식 `=20$|=\\n|=09`로 지웠다면 quoted-printable이 아닌 메일 "
        f"{stats['naive_qp_wrong_mails']:,}통에서 {stats['naive_qp_wrong_hits']:,}군데를 잘못 지웠을 것이다.",
    ])
    print(f"S1 완료: {stats['n_in']:,}통 → {stats['n_out']:,}통")
    print(f"  quoted-printable 디코드 {stats['qp_mails']}통, HTML 정리 {stats['html_mails']}통(태그 {stats['html_tags']:,}개)")
    print(f"  정규식으로 했다면 잘못 지웠을 곳: {stats['naive_qp_wrong_mails']}통 {stats['naive_qp_wrong_hits']}군데")


if __name__ == "__main__":
    main()
