"""Part 1에서 쓰는 정규식 모음.

데이터에 적용하기 전에 반드시 테스트한다.
    python part1/tests/test_regex.py --patterns part1/solution/src/patterns.py
"""

import re

# HTML 태그로 인정할 이름들. 아무 <...>나 지우면 <kim.ward@enron.com> 같은 주소도 지워진다.
TAG_NAMES = (
    "html|head|body|title|meta|link|style|script|table|tbody|thead|tr|td|th|div|span|p|br|hr|"
    "font|b|i|u|a|img|center|strong|em|ul|ol|li|h[1-6]|blockquote|pre|form|input|select|option|map|area|nobr"
)

PATTERNS = {
    # <b>, </td>, <IMG src="...">, <!-- 주석 --> 처럼 알려진 HTML 태그만 잡는다.
    "html_tag": re.compile(rf"<!--.*?-->|<!DOCTYPE[^<>]*>|</?(?:{TAG_NAMES})(?:\s[^<>]*)?/?>", re.I | re.S),

    # Outlook의 답장·전달 구분선: -----Original Message-----
    "quote_separator": re.compile(r"^[ \t>]*-{2,}[ \t]*Original Message[ \t]*-{2,}[ \t]*$", re.M | re.I),

    # Lotus Notes의 전달 구분선: ---- Forwarded by 이름 on 날짜 ---- (두 줄로 접히기도 한다)
    "forward_header": re.compile(r"^[ \t>]*-{3,}[ \t]*Forwarded by [^\n]*?(?:\n[^\n]*?)?-{3,}[ \t]*$", re.M),

    # Enron 메일 끝에 자동으로 붙는 면책 문구. 별표 줄에서 시작해 별표 줄로 끝난다.
    "disclaimer": re.compile(
        r"^\*{20,}[ \t]*\nThis e-mail is the property of Enron Corp\..*?^\*{20,}[ \t]*$", re.M | re.S
    ),

    # Lotus Notes 주소: Kim Ward/HOU/ECT@ECT, Jeff Dasovich/NA/Enron@Enron, Kim Ward/HOU/ECT
    "lotus_address": re.compile(
        r"(?:[A-Z][\w.'-]*[ ]){0,3}[A-Z][\w.'-]*"            # 이름 (대문자로 시작하는 단어 1~4개)
        r"(?:(?:/[A-Za-z_]+){1,4}@[A-Za-z_]+"                # /부서/회사@도메인
        r"|(?:/[A-Z][A-Za-z_]*){2,4}(?![\w@/]))"             # 또는 @ 없이 /부서/회사
    ),

    # 이메일 주소 (개인정보 가리기용)
    "email": re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+(?![\w-])"),

    # 미국 전화번호 10자리: (713) 853-7041, 713-853-7041, 713.853.7041, 713/853-7041
    "phone": re.compile(r"(?<![\d-])(?:\(\d{3}\)[ ]?|\d{3}[-. /])\d{3}[-. ]\d{4}(?!\d)"),
}
