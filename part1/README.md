# Part 1·2 실습 (12/2): 메일함 정리 → 코드 → Skill

오늘 전임자 Kim의 메일함 2,611통을 **챗봇이 읽을 수 있는 메일**로 만든다. 같은 일을 세 번, 점점 단단하게 한다.

| 구분 | 방법 | 남는 것 |
|---|---|---|
| 1막 단계 ①~③ | Claude에게 **말로 시킨다** | 결과 파일 (한 번 쓰고 끝) |
| 2막 단계 ④ | 그 작업을 **코드로 굳힌다** | 코드로 부를 수 있는 도구 `clean_mailbox()` |
| 3막 단계 ⑤ | 도구를 **Skill로 등록한다** | 새 메일함을 주면 Claude가 알아서 꺼내 쓰는 도구 |
| 단계 ⑥ | 쓸모 있는 메일 **골라내기** | 메일별 점수 |

**왜 이렇게 하나?** 12/4(Part 3)에는 **에이전트**를 만든다. 에이전트는 질문을 받으면 스스로 도구를 골라 부른다(tool-calling).
오늘 만드는 `clean_mailbox()`와 Skill이 바로 그 에이전트가 쓸 도구다.

코드는 Claude Code가 쓴다. 여러분의 일은 **진단**(문제를 숫자로 찾기), **지시**(구체적으로 시키기), **검증**(메일을 열어 확인하기)이다.

## 시작

```
git pull
python check_env.py
claude
```

단계마다 순서는 같다. **요청문 붙여 넣기 → 숫자와 메일 확인 → 질문에 답하기.**

**따라잡기란?** 내 결과가 안 나오거나 시간이 부족하면, 기다리지 말고 각 단계 끝에 적힌 **따라잡기 명령**을 Claude Code에 입력한다.
교수자가 미리 만들어 둔 정답 결과 파일이 내 폴더(`part1/out`)로 복사되고, 그 파일로 다음 단계를 바로 이어서 할 수 있다.

> Claude Code 안에서 `!`로 시작하면 터미널 명령이 바로 실행된다. 예: `! python part1/solution/compare.py s2`

---

# 1막. 말로 시키기

## 단계 ① 진단: 무엇이 더러운가? (7분)

**목표** 아무것도 고치지 않고, "사람이 쓴 글이 아닌 것"의 후보를 숫자로 찾는다.

```
data/raw/ward-k.jsonl 은 전임자의 메일함(2,611통)이야. 아무것도 고치지 말고 진단만 해줘.
part1/src/profile.py 를 만들어서 실행해줘. 메일마다 본문(첫 빈 줄 다음부터)을 보고,
1) 여러 메일에 반복해서 나오는 줄 상위 20개를 "그 줄이 들어 있는 메일 수"로 세서 보여줘. (한 메일 안에서 여러 번 나와도 1번)
2) 본문이 완전히 똑같은 메일을 하나로 치면 몇 통이 남는지 알려줘.
메일 원문은 한 번에 3통 넘게 출력하지 마.
```

**확인** 1등 줄은 무엇이고 몇 통에 나오나? 본문이 서로 다른 메일은 몇 통인가?
**질문** 사람이 직접 쓴 문장이 수백 통에 똑같이 나올 수 있을까?

## 진단 결과: 이 여섯 가지를 전처리한다

지난 시간 진단 페이지에서 찾은 "사람이 쓴 글이 아닌 것"이다. 실제 메일에서 그대로 가져온 예시를 보고,
**무엇을 왜 지우는지** 확인한 다음 단계 ②로 간다. (숫자는 2,611통 중 그 문자열이 들어 있는 메일 수)

| | 무엇 | 메일 수 | 처리 |
|---|---|---|---|
| 1 | 답장에 딸려 온 이전 메일 (`-----Original Message-----`) | 837통 | 구분선부터 아래를 **지운다** |
| 2 | 전달 머리말 (`Forwarded by`) | 267통 | 머리말 줄만 지우고 **전달된 내용은 남긴다** |
| 3 | 회사 법적 고지 (`property of Enron Corp`) | 103통 | 별표 줄부터 끝까지 **지운다** |
| 4 | 인코딩 잔재 (`=20`, 줄 끝의 `=`) | 77통 / 133통 | 지우지 않고 **풀어서** 원래 글자로 되돌린다 |
| 5 | HTML 태그 (`<P>`, `<DIV>`, `&nbsp;`) | 28통 (태그 2,754개) | 태그를 **벗기고** 글자만 남긴다 |
| 6 | 첨부 파일 표시 (`<<파일이름.xls>>`) | 193통 | 표시 줄을 **지운다** |

### 1. 답장에 딸려 온 이전 메일: `inbox/340`
```
Kim,
Thank you for your attention to this matter.  Citizens is encouraged to see    ← Sean이 쓴 글: 남긴다
that steps are being taken and will continue to monitor the situation. ...
-----Original Message-----                                                    ← 여기부터 지운다
From: Ward, Kim S (Houston) [mailto:Kim.Ward@enron.com]
Sent: Wednesday, November 21, 2001 12:22 PM
Subject: Griffith flows
Sean,
Attached is our response to your request for a description of the steps ...
```
- **왜?** 아래 부분은 Kim이 11/21에 보낸 메일이고, 그 메일은 메일함에 따로 있다. 남겨 두면 챗봇이 같은 글을 여러 번 찾아온다.

### 2. 전달 머리말: `akzo_nobel___filtrol/11`
```
Kim
Can you handle this and start working with these guys?                       ← Chris가 쓴 글
C
---------------------- Forwarded by Chris H Foster/HOU/ECT on 01/01/2001      ← 머리말: 지운다
09:45 AM ---------------------------
From:  "Paxton, AM (Arnold)" <Arnold.M.Paxton@akzo-nobel.com>
To: "'Chris.H.Foster@enron.com'" <Chris.H.Foster@enron.com>
Subject: 2001 natural gas forecast
Chris,
I need a forecast from you for natural gas prices for 2001by month as you      ← 전달된 내용: 남긴다
normaly do for me. Can you get this to me by friday 12/22/00?
```
- **왜 내용은 남기나?** 전달된 쪽에 진짜 정보(고객의 요청)가 있다. Arnold의 메일은 Chris에게 간 것이라, Kim의 메일함에는 이렇게 전달된 형태로만 들어 있다. 답장(1번)과 달리 지우면 정보가 사라진다.

### 3. 회사 법적 고지: `inbox/340` 맨 끝
```
**********************************************************************         ← 여기부터 끝까지 지운다
This e-mail is the property of Enron Corp. and/or its relevant affiliate and may
contain confidential and privileged material for the sole use of the intended
recipient (s). Any review, use, distribution or disclosure by others is strictly ...
**********************************************************************
```
- **왜?** 회사가 모든 메일에 자동으로 붙인 문구다. 남겨 두면 "Enron 메일의 내용이 뭐야?"라는 질문에 챗봇이 이 문구를 답으로 내놓는다.

### 4. 인코딩 잔재: `all_documents/295`
```
By now you have probably seen Rick Causey=01,s announcement of the iBuyit=
=20
initiative.  iBuyit is Enron=01,s new procurement and payment tool and is n=
ow=20
live for those who previously requested IT hardware from IT Central.
```
- `n=` + `ow` → 원래는 **now**. 줄 끝의 `=`는 "다음 줄과 이어진다", `=20`은 "공백"이라는 표시다. 메일을 보낼 때 쓰는 인코딩(quoted-printable)이 풀리지 않은 채 남았다.
- **왜 지우지 않고 푸나?** 지우면 `n`과 `ow`가 따로 떨어진 이상한 단어가 남는다. 정해진 규칙대로 **풀면** 원래 문장이 돌아온다. 그래서 정규식으로 직접 지우지 말고 파이썬 표준 라이브러리로 푼다.

### 5. HTML 태그: `deleted_items/269`, `inbox/165`
```
Forget the bulls and bears. So far today, the blahs are in charge.
<P>
The Big 3 indexes have been in the red most of the morning, but all by less than 1% ...
<P>
```
```
<html><DIV>&nbsp;</DIV></html>
```
- **왜?** 웹 페이지 형식으로 보낸 메일이라 화면 꾸밈용 표시가 글 사이에 섞여 있다. 태그를 벗기면 글만 남는다. `&nbsp;`는 공백이다.

### 6. 첨부 파일 표시: `palo_alto/20`
```
Kim,
Here is the data you requested.
Monica
 <<Gas DA Load.xls>>                                                           ← 지운다
 - Gas DA Load.xls                                                             ← 지운다
```
- **왜?** 첨부 파일 자체는 데이터에 없고 이름만 남았다. 파일 이름만으로는 내용을 알 수 없다.

> **머리말은?** 메일 맨 위의 `Message-ID:`, `X-Folder:` 같은 머리말 20여 줄은 지우는 게 아니라 날짜·보낸 사람·받는 사람·제목만 꺼내서 따로 저장한다. 단계 ②에서 함께 한다.

## 단계 ② 정리: 정규식으로 지우고, 도구로 풀기 (17분)

**목표** `part1/out/s2_cleaned.jsonl`: 메일마다 날짜·보낸 사람·받는 사람·제목·본문으로 나누고, 본문에는 사람이 쓴 글만 남긴다.

진단 결과의 여섯 가지는 두 가지 방법으로 처리한다.

| 진단 결과 | 방법 | 이유 |
|---|---|---|
| 1 답장 구분선 · 2 전달 머리말 · 3 법적 고지 · 6 첨부 표시 | **정규식**으로 찾아서 지운다 | 모양이 정해진 글자 패턴이다. 우리가 직접 규칙을 만든다 |
| 4 인코딩 잔재 · 5 HTML 태그 | **표준 도구**(파이썬 `email`, `html`)로 푼다 | 이미 정해진 규격이 있다. 정규식으로 `=20`을 지우면 38통 209군데를 망가뜨린다 |

### ②-1 정규식 만들고 테스트하기 (8분)

```
진단 결과 1·2·3·6번(답장 구분선, 전달 머리말, 법적 고지, 첨부 표시)을 잡는 정규식을 part1/src/patterns.py 에 만들어줘.
- PATTERNS 딕셔너리에 quote_separator, forward_header, disclaimer, attachment 네 개를 넣고,
  패턴마다 무엇을 잡는지 한 줄 주석을 달아줘.
- python part1/tests/test_regex.py 를 실행해서 실패가 0이 될 때까지 고쳐줘. 테스트 파일은 고치지 마.
- 마지막에 네 패턴을 하나씩 보여주고, 각 부분이 무슨 뜻인지 설명해줘.
```

**확인** 내가 직접 테스트를 돌린다.
```
! python part1/tests/test_regex.py
```
- `실패 0`이면 통과. `건너뜀`(email, phone 등 오늘 안 만드는 규칙)은 괜찮다.
- 테스트 사례는 `part1/tests/regex_cases.json`에 있다. 실제 메일에서 가져온 문자열과 **잡으면 안 되는 문자열**이 함께 들어 있다.

**질문** 테스트에 `"This was forwarded by Kim yesterday."`는 잡으면 안 된다고 되어 있다. 이 테스트가 없었다면 무슨 일이 생겼을까?

### ②-2 메일함에 적용하기 (9분)

```
data/raw/ward-k.jsonl 을 정리하는 part1/src/clean.py 를 만들어서 실행해줘. 결과는 part1/out/s2_cleaned.jsonl. 원본은 고치지 마.
- 필드: id, folder, date, from, to, subject, body
- 머리말은 파이썬 email 모듈로 읽고, quoted-printable 과 HTML 은 표준 라이브러리로 풀어줘. (진단 결과 4·5번)
  이렇게 나누고 풀기만 한 중간 결과(body 정리 전)도 part1/out/s1_parsed.jsonl 로 저장해줘.
- body 정리는 part1/src/patterns.py 의 PATTERNS 를 불러와서 해줘. (진단 결과 1·2·3·6번)
  quote_separator 가 나오면 그 줄부터 아래를 모두 지우고,
  forward_header 는 그 줄과 바로 아래 From/To/cc/Subject 줄만 지우고 전달된 내용은 남기고,
  disclaimer 와 attachment 는 잡힌 부분만 지워줘.
- 규칙별로 몇 통에서 몇 군데를 지웠는지, 전체 줄 수가 얼마나 줄었는지 알려줘.
```

**확인**
- 메일 수가 2,611통 그대로인가?
- `inbox/340`: 본문에 Sean이 쓴 5줄만 남았나? → `part1/out/s2_cleaned.jsonl 에서 id 가 inbox/340 인 메일만 보여줘`
- `akzo_nobel___filtrol/11`: 전달 머리말은 사라지고 Arnold의 요청은 남았나?
- 정답과 비교: `! python part1/solution/compare.py s2`

**질문** 규칙별로 지운 수 가운데 가장 많은 것은? 지우면 안 되는데 지워진 줄이 있다면 어떤 경우일까?
**따라잡기** (정답 결과 받고 단계 ③으로) `! python part1/solution/catch_up.py s2`

---

## 단계 ③ 거르기 + 중복 제거 (10분)

**목표** `part1/out/emails.jsonl` (쓸모없는 메일을 버림) → `part1/out/dedup.jsonl` (똑같은 메일은 하나만)

```
part1/src/filter.py 를 만들어서 part1/out/s2_cleaned.jsonl 에서 다음 메일을 버리고 part1/out/emails.jsonl 로 저장해줘.
- 본문이 5단어 미만인 메일
- 숫자가 대부분이고 글자가 거의 없는 메일
- 뉴스레터처럼 자동으로 대량 발송된 메일 (보낸 사람 주소로 판단하고, 고른 주소를 보여줘)
메일마다 판정한 결과는 part1/out/quality_signals.csv 로 저장해줘. 열: id, 판단에 쓴 숫자들, keep(True/False), reason(버린 이유)
버린 이유별로 몇 통인지 알려줘.
그다음 part1/src/dedup.py 를 만들어서 emails.jsonl 에서 본문이 똑같은 메일(공백·대소문자 무시)은 하나만 남겨
part1/out/dedup.jsonl 로 저장해줘. 남은 메일 수와, 같은 메일이 겹쳐 있던 폴더의 예 3개를 보여줘.
```

**확인** 거르고 나서 몇 통? 중복을 지우고 나서 몇 통? → `! python part1/solution/compare.py s3`
**질문** 같은 메일이 `sent_items`와 `_sent_mail`에 둘 다 있다. 어느 쪽을 남겨야 할까?
**따라잡기** (정답 결과 받기) `! python part1/solution/catch_up.py s3` 를 입력한 뒤, 요청문의 "그다음" 부분(중복 제거)만 시킨다.

---

# 2막. 코드로 굳히기

## 단계 ④ 도구로 만들기: 코드로 부를 수 있게 (13분)

**목표** 프롬프트 없이 **코드로 부를 수 있는 도구** `clean_mailbox(input_path, out_dir)`. 12/4에는 에이전트가 이 도구를 부른다.

```
지금까지 part1/src 에 만든 스크립트를 다시 쓸 수 있는 도구로 정리해줘.
- profile.py, clean.py, filter.py, dedup.py 가 각각 --input 과 --out-dir 를 받게 고쳐줘. 경로를 코드 안에 박아 두지 마.
- part1/src/run_all.py 안에 clean_mailbox(input_path, out_dir) 함수를 만들어서 네 단계를 차례로 돌리고,
  단계별 메일 수와 최종 결과 파일 경로를 dict 로 반환하게 해줘.
- 터미널에서 python part1/src/run_all.py --input ... --out-dir ... 로 실행하면 그 dict 를 JSON 으로 출력하게 해줘.
- 실행 방법을 part1/src/README.md 에 적어줘.
코드만 고치고 실행은 하지 마. 실행은 내가 할게.
```

**직접 실행** (Claude가 아니라 내가 친다)
```
! python part1/src/run_all.py --input data/raw/ward-k.jsonl --out-dir part1/out/rerun
```

- 에러가 나면 에러 메시지를 그대로 Claude에게 붙여 넣고 "고쳐줘". 이것도 바이브 코딩이다.

**확인**
- 단계별 메일 수가 단계 ②·③에서 나온 숫자와 같은가?
- 마지막에 단계별 메일 수와 결과 파일 경로가 JSON으로 출력되었나?

**질문** 말로 시킨 결과와 코드로 실행한 결과는 무엇이 다른가? 이 함수를 사람 대신 **에이전트**가 부른다면, 에이전트는 무엇을 알아야 할까? (힌트: 함수 이름, 넣을 값, 돌려받는 값)
**따라잡기** (앞 단계를 따라잡기로 넘어와 `part1/src`에 내 코드가 없을 때) 위 요청문 앞에 `part1/src 에 아직 코드가 없어. CLAUDE.md 의 파일 약속과 이 README 의 단계 ②·③ 요청문대로 새로 만들어서` 를 붙여 시킨다.

---

# 3막. Skill로 등록하기

## 단계 ⑤ Skill 만들고, 새 메일함에 써 보기 (14분)

**목표** `.claude/skills/mail-cleaning/`: 메일함을 주면 Claude가 알아서 꺼내 쓰는 도구.

```
part1/src 의 파이프라인을 Skill 로 등록해줘.
- 위치: .claude/skills/mail-cleaning/
- SKILL.md 에 쓸 것: 언제 쓰는지(description), 실행 순서, 단계마다 확인할 숫자, 알려진 한계
- scripts/ 에 part1/src 의 파이썬 파일을 복사하고, SKILL.md 에서는 ${CLAUDE_SKILL_DIR}/scripts/run_all.py 로 부르게 해줘.
```

**새 대화에서 시험하기.** `/exit`로 나간 뒤 `claude`를 다시 실행한다. 새 대화는 지금까지 한 일을 전혀 모른다. Skill 이름은 말하지 말고 이렇게만 시킨다.
```
data/raw/tycholiz-b.jsonl 은 Kim 의 동료 Barry 의 메일함이야. 정리해서 part1/out/barry 에 저장해줘.
그리고 원본과 정리 후 파일에서 'Griffith'가 들어 있는 메일 수와 등장 횟수를 비교해줘.
```

**확인**
- Claude가 `mail-cleaning` Skill을 쓴다고 말했나?
- Barry의 메일함 1,219통은 몇 통이 되었나?
- Griffith는 원본에서 몇 통이었고, 정리 후 몇 통이 남았나?

**질문**
- Skill을 안 쓰고 처음부터 다시 짰다면 왜일까? (힌트: SKILL.md 맨 위 `description`)
- Barry의 메일함에서 Griffith가 거의 다 사라진 이유는? 메일을 열어 보라.

---

## 단계 ⑥ 골라내기: 쓸모 있는 메일에 점수 매기기 (7분)

**목표** `part1/out/scores_sample.csv`: 메일 5통에 "후임자에게 얼마나 쓸모 있나" 점수를 매기고 내 판단과 비교한다.

```
part1/out/dedup.jsonl 에서 메일 5통을 무작위로 골라줘(seed 42).
API 를 호출하는 코드를 짜지 말고, 네가 직접 읽고 Kim 의 후임자가 업무를 이어받는 데 얼마나 쓸모 있는지 0~3점으로 매겨줘.
0: 잡담·광고·내용 없음 / 1: 일정·확인·감사 같은 짧은 연락 / 2: 거래·가격·공급·정산 같은 업무 내용 / 3: 결정·약속·문제의 원인과 대책
id, 점수, 이유 한 줄을 part1/out/scores_sample.csv 로 저장하고 표로 보여줘.
```

**확인** 1통을 골라 직접 읽고, **내 점수를 먼저** 정한 뒤 Claude의 점수와 비교한다.
**질문** 1,679통 전부, 아니 수십억 개의 웹 문서에 이걸 하려면 어떻게 해야 할까?
