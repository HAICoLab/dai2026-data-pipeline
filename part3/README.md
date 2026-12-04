# Part 3 실습 (12/4): 나만의 메일함 챗봇 에이전트

오늘은 지난 두 번의 실습을 합쳐 **질문하면 메일을 찾아 근거와 함께 답하는 챗봇**을 완성한다.

| 지난 시간까지 | 오늘 |
|---|---|
| Kim 한 사람의 메일함 2,611통 | Kim이 일하던 **West 가스 데스크 팀 9명의 메일함 14,592통** |
| 내가 만든 Skill | 교수자가 제공하는 **`mail-cleaning` Skill** (모두 같은 출발선) |
| 정리된 메일 파일까지 | 그 파일을 검색해 답하는 **챗봇 에이전트**까지 |

## 왜 검색이 필요한가

팀 메일함을 정리하면 약 6,400통, **86만 단어**가 남는다. 챗봇에 통째로 넣을 수 없는 양이다.
그래서 에이전트는 질문을 받으면 ① 관련 메일을 **검색**하고 ② 찾은 메일만 **읽고** ③ **근거 메일 id를 달아** 답한다.

```
질문 ──▶ [에이전트] ──▶ 검색 도구 search.py ──▶ 관련 메일 5통 ──▶ 읽고 답하기 (근거: ward-k/inbox/340)
                │
                └─ 지시서: mail-qa Skill ("이 순서로 찾고, 근거를 달고, 없으면 모른다고 해라")
```

## 오늘의 데이터: West 가스 데스크 팀 메일함

**파일** `data/raw/west-desk.jsonl` (14,592통, 42MB). 한 줄이 메일 한 통이다.

Kim Ward가 일하던 Enron **West 가스 데스크** 팀원 9명의 메일함을 하나로 합쳤다.
출처는 지난 두 번과 같은 CMU Enron Email Dataset이고, 메일 원문은 한 글자도 바꾸지 않았다.

| 메일함 | 사람 | 원본 | 정리 후 |
|---|---|---|---|
| `ward-k` | Kim Ward (지난 2주의 주인공) | 2,611 | 1,679 |
| `allen-p` | Phillip Allen | 3,034 | 1,063 |
| `grigsby-m` | Mike Grigsby (Griffith 메일 참조자) | 2,237 | 805 |
| `tholt-j` | Jane Tholt | 1,885 | 680 |
| `gay-r` | Randall Gay | 1,415 | 411 |
| `ermis-f` | Frank Ermis | 1,230 | 313 |
| `tycholiz-b` | Barry Tycholiz (Griffith 메일 참조자, 12/2 Skill 시험) | 1,219 | 1,011 |
| `reitmeyer-j` | Jay Reitmeyer | 498 | 251 |
| `holst-k` | Keith Holst | 463 | 210 |
| **합계** | | **14,592** | **6,423** |

- **기간:** 대부분 2000~2001년이다. 특히 Enron이 무너지기 직전인 **2001년 10~11월**에 메일이 가장 많다.
- **정리 후 숫자:** 제공 Skill로 거르기와 중복 제거를 한 뒤의 메일 수다. 중복은 맨 처음 나온 메일함 쪽에 남기 때문에, 먼저 합친 Kim 메일함에 많이 남는다.

### 원본 한 줄 (`data/raw/west-desk.jsonl`)

```
{"id": "ward-k/inbox/340", "folder": "inbox", "mailbox": "ward-k",
 "raw": "Message-ID: <26205361...>\r\nDate: Mon, 26 Nov 2001 15:46:26 -0800 (PST)\r\nFrom: sbreen@czn.com\r\n ... (메일 원문 전체)"}
```

| 필드 | 뜻 |
|---|---|
| `id` | **메일함/폴더/번호**. 9명 메일함마다 `inbox/340`이 따로 있어서, 앞에 메일함 이름을 붙여 겹치지 않게 했다. 챗봇이 근거로 다는 것이 이 id다 |
| `folder` | 메일이 들어 있던 폴더 (`inbox`, `sent_items`, `all_documents` 등) |
| `mailbox` | 누구의 메일함인가 |
| `raw` | 머리말과 본문이 그대로 들어 있는 메일 원문 |

### 정리 후 한 줄 (`part3/out/dedup.jsonl`, 챗봇이 검색하는 데이터)

```
{"id": "ward-k/inbox/340", "folder": "inbox", "date": "2001-11-26T15:46:26-08:00",
 "from": "sbreen@czn.com", "to": "...", "subject": "RE: Griffith flows",
 "body": "Kim,\nThank you for your attention to this matter. Citizens is encouraged to see ...",
 "copies": ["tycholiz-b/inbox/587", "grigsby-m/inbox/108", "grigsby-m/deleted_items/443",
            "tholt-j/inbox/156", "tholt-j/deleted_items/249", "gay-r/inbox/50"]}
```

| 필드 | 뜻 |
|---|---|
| `date` | 보낸 시각 (ISO 8601) |
| `from`, `to`, `subject` | 머리말에서 꺼낸 보낸 사람, 받는 사람, 제목 |
| `body` | 사람이 쓴 글만 남긴 본문 |
| `copies` | 같은 본문이 들어 있던 **다른 메일함의 사본 id**. 위 메일은 팀원 4명의 메일함 6곳에도 있었다 |

### 알아 둘 점

- **실존 인물의 메일이다.** 수업 안에서만 쓰고 내용을 밖으로 옮기지 않는다.
- **원본 자체에 깨진 주소가 있다.** 예: `houston <.ward@enron.com>`. Enron 데이터를 공개할 때 생긴 것이라 정리 과정에서 고치지 않는다.
- **제공 Skill이 지우지 못하는 것:** 첨부 파일 표시, 다른 회사 법적 고지, 본문 속 Lotus 답장 머리말이 조금 남아 있다. 단계 ②의 확인 결과에 "(한계)"로 나온다.
- **단계 ③에서 쓰는 작은 데이터:** 검색 도구를 빨리 시험하려고 Kim 메일함(`data/raw/ward-k.jsonl`, 2,611통 → 1,679통)만 쓴다. 이 파일의 id는 메일함 이름 없이 `inbox/340` 형식이다.

## 오늘의 작업 방식: 두 창에서 동시에

| 창 | 브랜치 | 하는 일 | 손대는 폴더 |
|---|---|---|---|
| **A 창 (데이터)** | `main` | 제공 Skill로 팀 메일함 정리 | `part3/out/` (자동 생성) |
| **B 창 (챗봇)** | `chatbot` | 검색 도구와 `mail-qa` Skill 만들기 | `part3/search.py`, `part3/skills/mail-qa/` |

두 창이 **서로 다른 파일만** 고치기 때문에 마지막에 합칠(merge) 때 충돌이 나지 않는다. **CLAUDE.md, README는 어느 창에서도 고치지 않는다.**

> Mac에서는 아래 명령의 `python`을 `python3`로 바꿔 친다.

---

## 단계 ① 준비 (8분)

**저장소 최신화** (A 창, 저장소 폴더의 터미널에서)
```
git pull
claude
```

**제공 Skill 등록** (A 창 Claude Code에서)
```
part3/skills/mail-cleaning 폴더를 통째로 .claude/skills/ 안에 복사해줘. (.claude/skills 폴더가 없으면 만들어줘)
```
- Skill은 `.claude/skills/` 폴더에 있어야 Claude Code가 찾는다. `part3/skills/`는 배포용 사본이다.
- 복사가 끝나면 `/`를 입력해 본다. 목록에 `mail-cleaning`이 보이면 등록 성공이다. 안 보이면 `/reload-skills`를 입력한다.

**B 창 만들기**
- Orca: 이 저장소에서 새 worktree를 만들고 브랜치 이름을 `chatbot`으로 한다. 그 worktree에서 Claude Code를 연다.
- Orca가 없다면 터미널에서:
  ```
  git worktree add ../dai2026-chatbot -b chatbot
  cd ../dai2026-chatbot
  claude
  ```

**확인** 두 창 모두 Claude Code가 떠 있나? B 창 Claude에게 `지금 어느 git 브랜치야?`라고 물으면 `chatbot`이라고 답하나?

---

## 단계 ② A 창: 데이터 살펴보기 → Skill로 정리 (8분, 정리가 도는 동안 단계 ③ 시작)

### ②-1 먼저 데이터를 본다 (아무것도 고치지 않는다)

```
data/raw/west-desk.jsonl 을 아무것도 고치지 말고 살펴봐줘.
메일이 모두 몇 통인지, mailbox 필드 기준으로 메일함이 몇 개이고 각각 몇 통인지 표로 보여줘.
id 가 어떤 모양인지 예시 3개도 보여줘.
```

**확인** 메일함은 몇 개, 메일은 모두 몇 통인가? 가장 큰 메일함은 누구 것인가? id에 메일함 이름이 붙어 있나?

### ②-2 Skill을 **직접 불러서** 정리한다

메시지 맨 앞에 `/mail-cleaning`을 쓰면 그 Skill을 직접 실행한다. 뒤에 쓴 말은 Skill에 함께 전달된다.
```
/mail-cleaning data/raw/west-desk.jsonl 을 정리해서 part3/out 에 저장하고, 확인 결과를 표로 보고해줘.
```

**확인 (정답 파일 없이)**
- 메일 수 약속: 원본 = s1 = s2 인가 (메일이 사라지지 않았나)
- 남은 찌꺼기: 위쪽 여섯 줄이 0에 가까운가
- 반복되는 줄 상위 15: 사람이 쓴 글(인사말, 이름)이 아닌 것이 있나
- (참고) 제공 Skill이면 거르기 후 11,952 → 중복 제거 후 6,423통이 나온다. 크게 다르면 환경 문제이니 손을 든다.

**질문** `ward-k/inbox/340`(Sean의 메일)은 `copies`에 사본이 6개 적혀 있다. 왜 팀 메일함에서는 같은 메일이 이렇게 많을까? → `part3/out/dedup.jsonl 에서 id 가 ward-k/inbox/340 인 메일의 copies 를 보여줘`

> **Skill을 부르는 두 가지 방법**
> - **직접 부르기:** `/mail-cleaning ...` 처럼 이름을 맨 앞에 쓴다. 내가 정한다.
> - **알아서 고르게 하기:** 이름을 말하지 않고 "메일함 정리해줘"라고 하면, Claude가 Skill의 description을 보고 맞는 것을 골라 쓴다. 단계 ⑥에서 `mail-qa`가 이렇게 쓰인다.

---

## 단계 ③ B 창: 검색 도구 만들기 (12분)

```
part3/search.py 를 만들어줘. 정리된 메일 파일(jsonl)에서 질문과 관련된 메일을 찾는 검색 도구야.
- 실행: python part3/search.py "검색어" --data <jsonl 파일> --k 5
- 메일의 subject 와 body 로 BM25 점수를 매겨 상위 k 통을 고르고, id, date, from, subject, 본문 앞 300자를 JSON 으로 출력해줘.
- 코드에서 search(query, data_path, k) 함수로도 부를 수 있게 해줘.
- 파이썬 표준 라이브러리만 쓰고, 다른 패키지는 설치하지 마.
```

**시험용 작은 데이터 만들기** (B 창에는 아직 정리된 데이터가 없다. Kim 메일함만 빠르게 정리한다)
```
! python part3/skills/mail-cleaning/scripts/run_all.py --input data/raw/ward-k.jsonl --out-dir part3/out
```

**직접 시험** (Claude가 아니라 내가 친다)
```
! python part3/search.py "Citizens Utilities Griffith gas supply cuts" --data part3/out/dedup.jsonl --k 5
```

**확인** 결과 5통 안에 `inbox/340`(Sean의 메일)이 있나?
**질문** 검색어를 한국어로 `"그리피스 가스 공급 중단"`이라고 넣으면 어떻게 될까? 직접 해 보라. 왜 그럴까?

---

## 단계 ④ B 창: 지시서 `mail-qa` Skill 만들기 (12분)

```
part3/skills/mail-qa/SKILL.md 를 만들어줘. 이 메일함에 대한 질문에 답하는 Skill 이야.
- description: Enron West 가스 데스크 메일함의 사람, 고객, 거래, 사건에 대한 질문에 답할 때 쓴다.
- 답하는 순서
  1) 질문을 영어 검색어 2~3개로 바꾼다 (메일이 영어라서)
  2) 각 검색어로 python part3/search.py "검색어" --data part3/out/dedup.jsonl --k 5 를 실행한다
  3) 관련 있어 보이는 메일의 본문을 dedup.jsonl 에서 열어 읽는다 (최대 5통)
  4) 한국어로 답하고, 문장마다 근거 메일 id 를 [ward-k/inbox/340] 처럼 단다
  5) 메일에서 찾지 못하면 "메일함에서 찾지 못했다"고 답한다. 메일에 없는 내용을 지어내지 않는다
```

**B 창에서 시험**
- `part3/skills/mail-qa 폴더를 통째로 .claude/skills/ 안에 복사해줘. (.claude/skills 폴더가 없으면 만들어줘)`
- `/`를 입력해 `mail-qa`가 목록에 보이는지 확인 (안 보이면 `/reload-skills`)
- 직접 불러서 시험: `/mail-qa Citizens Utilities가 Griffith 발전소 가스 공급 문제로 뭐라고 했어?`

**확인** 답에 근거 id가 달렸나? 그 id에 `inbox/340`이 있나?

---

## 단계 ⑤ 합치기: B 창의 챗봇을 A 창으로 (8분)

**B 창** 내가 만든 두 가지만 커밋한다.
```
! git add part3/search.py part3/skills/mail-qa
! git commit -m "챗봇: 검색 도구와 mail-qa Skill"
```
(Orca를 쓰면 Orca의 커밋 기능을 써도 된다.)

**A 창** `chatbot` 브랜치를 합치고, `mail-qa` Skill을 등록한다.
```
! git merge chatbot
```
```
part3/skills/mail-qa 폴더를 통째로 .claude/skills/ 안에 복사해줘.
```
그다음 `/exit` → `claude`로 **새 대화**를 연다. 단계 ⑥에서 Claude가 지금까지의 대화 없이 Skill만 보고 움직이는지 보기 위해서다.

**확인** A 창에 `part3/search.py`와 `part3/skills/mail-qa/SKILL.md`가 생겼나? `part3/out/dedup.jsonl`은 팀 메일함(6,423통)인가?

---

## 단계 ⑥ 나만의 챗봇에게 묻기 (15분)

A 창(새 대화)에서 질문한다. 이번에는 `/mail-qa`를 쓰지 않고 **그냥 질문만** 한다. 이제 Kim 한 사람이 아니라 **팀 전체 메일**에서 찾는다.
```
Citizens Utilities가 Griffith 발전소 가스 공급 문제로 뭐라고 했어?
Griffith 건으로 PPL과 가격 협상은 어떻게 진행됐어?
Mike Grigsby는 Citizens 건에 어떻게 관여했어?
```
그리고 **메일에 없을 질문**도 하나 던진다.
```
Enron의 2003년 매출은 얼마야?
```

**확인 (정답 없이 검증하기)**
- 이름을 말하지 않았는데도 Claude가 `mail-qa` Skill을 불러왔나? (화면 표시 확인, 또는 `방금 어떤 Skill을 썼어?`)
- 답에 달린 근거 id 2개를 골라 직접 열어 본다. → `part3/out/dedup.jsonl 에서 id 가 ___ 인 메일 본문만 보여줘`
- 답의 문장이 그 메일에 정말 쓰여 있나? 메일에 없는 내용이 섞이지 않았나?
- 없을 질문에 "찾지 못했다"고 답했나, 아니면 지어냈나?

**질문** 답이 틀렸거나 근거가 약했다면 어디가 문제일까? 데이터(정리)인가, 검색 도구인가, 지시서(Skill)인가?

---

## 오늘 만든 것

| 부품 | 파일 | Part |
|---|---|---|
| 데이터: 정리된 팀 메일 | `part3/out/dedup.jsonl` | Part 1·2 (제공 Skill) |
| 도구: 검색 | `part3/search.py` | Part 3 |
| 지시서: 언제, 어떤 순서로 도구를 쓰고 어떻게 답할지 | `.claude/skills/mail-qa/SKILL.md` | Part 3 |

**에이전트 = 데이터 + 도구 + 지시서.** Claude는 지시서를 보고 스스로 검색 도구를 불러(tool-calling) 답을 만든다.
