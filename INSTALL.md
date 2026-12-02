# 실습 환경 설치 가이드 (Mac / Windows)

실습에 필요한 것은 네 가지다. 이미 있는 것은 건너뛴다.

| 필요한 것 | 확인 명령 | 이렇게 나오면 OK |
|---|---|---|
| Claude Code | `claude --version` | `2.x.x (Claude Code)` 같은 버전 번호 |
| Git | `git --version` | `git version 2.x.x` |
| Python 3.9 이상 | Mac: `python3 --version` / Windows: `python --version` | `Python 3.9` 이상 |
| 실습 저장소 | `python check_env.py` (저장소 폴더 안에서) | 모든 항목 통과 |

> **계정 안내**: Claude Code는 Claude **Pro 이상의 유료 요금제**(또는 Team·Enterprise 등) 계정으로 로그인해야 쓸 수 있다. 무료 요금제로는 쓸 수 없다. 계정 문제는 교수자 안내를 따른다.

명령은 **터미널**(Mac) 또는 **PowerShell**(Windows)에 한 줄씩 복사해 붙여 넣고 Enter를 누른다.

---

## Mac

### 1. 터미널 열기
`Cmd + Space` → "터미널" 입력 → Enter

### 2. Claude Code 설치
```bash
curl -fsSL https://claude.ai/install.sh | bash
```
- 설치 중에는 진행 표시가 없다. 끝날 때까지 기다린다.
- 끝나면 **터미널 창을 닫고 새로 연 다음** 확인한다.
```bash
claude --version
```
- `command not found: claude`가 나오면 아래 두 줄을 실행하고 다시 확인한다.
```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

### 3. Git 확인
```bash
git --version
```
- 설치가 안 되어 있으면 "명령어 라인 개발자 도구를 설치하겠습니까?" 창이 뜬다. **설치**를 누르고 끝날 때까지 기다린다(몇 분 걸림).
- 창이 안 뜨면: `xcode-select --install`

### 4. Python 확인
```bash
python3 --version
```
- 3.9보다 낮거나 없으면 https://www.python.org/downloads/ 에서 macOS 설치 파일을 받아 설치한다.

> **Mac에서는 `python` 대신 `python3`를 쓴다.** 실습 안내에 `python ...`이라고 되어 있으면 `python3 ...`로 바꿔 친다. (예: `! python3 part1/src/run_all.py ...`)

### 5. 저장소 받기 → 패키지 설치 → 확인
```bash
cd ~/Desktop
git clone https://github.com/HAICoLab/dai2026-data-pipeline.git
cd dai2026-data-pipeline
python3 -m pip install -r requirements.txt
python3 check_env.py
```
- `externally-managed-environment` 오류가 나면 가상 환경을 만들어 설치한다.
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
  (이 경우 터미널을 새로 열 때마다 저장소 폴더에서 `source .venv/bin/activate`를 먼저 실행한다.)

### 6. Claude Code 처음 실행 (로그인)
```bash
claude
```
- 브라우저가 열리면 Claude 계정으로 로그인한다.
- "이 폴더를 신뢰하는가?"라고 물으면 **Yes**.
- 나갈 때는 `/exit`.

---

## Windows

### 1. PowerShell 열기
시작 버튼 → "PowerShell" 입력 → **Windows PowerShell** 클릭
- 화면 왼쪽에 `PS C:\Users\이름>`처럼 **PS**가 보이면 맞게 연 것이다.

### 2. Git for Windows 설치 (Claude Code보다 먼저)
- https://git-scm.com/downloads/win 에서 설치 파일을 받아 실행하고, 모든 옵션을 **기본값 그대로** 두고 Next를 누른다.
- Claude Code가 명령을 실행할 때 Git과 함께 설치되는 Git Bash를 쓴다.
- 설치 후 **PowerShell을 닫고 새로 연 다음** 확인:
```powershell
git --version
```

### 3. Claude Code 설치
```powershell
irm https://claude.ai/install.ps1 | iex
```
- 관리자 권한은 필요 없다. 진행 표시 없이 설치된다.
- 끝나면 **PowerShell을 닫고 새로 연 다음** 확인한다.
```powershell
claude --version
```
- `'claude' 용어가 ... 인식되지 않습니다`가 나오면 아래 명령을 실행하고, PowerShell을 다시 열어 확인한다.
```powershell
[Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$env:USERPROFILE\.local\bin", "User")
```
- `'irm'은(는) ... 아닙니다`가 나오면 PowerShell이 아니라 명령 프롬프트(CMD)를 연 것이다. 1번부터 다시 한다.

### 4. Python 설치
```powershell
python --version
```
- 3.9 이상이 나오면 다음 단계로.
- 없거나, Microsoft Store 창이 열리면: https://www.python.org/downloads/ 에서 Windows 설치 파일을 받아 실행한다.
  - **첫 화면 아래의 "Add python.exe to PATH"를 반드시 체크**하고 Install Now.
  - 설치 후 PowerShell을 다시 열고 `python --version`으로 확인.

### 5. 저장소 받기 → 패키지 설치 → 확인
```powershell
cd ~\Desktop
git clone https://github.com/HAICoLab/dai2026-data-pipeline.git
cd dai2026-data-pipeline
python -m pip install -r requirements.txt
python check_env.py
```

### 6. Claude Code 처음 실행 (로그인)
```powershell
claude
```
- 브라우저가 열리면 Claude 계정으로 로그인한다.
- "이 폴더를 신뢰하는가?"라고 물으면 **Yes**.
- 나갈 때는 `/exit`.

---

## 자주 막히는 곳

| 증상 | 해결 |
|---|---|
| 설치했는데 `claude`를 못 찾음 | 터미널/PowerShell을 **새로 열었는지** 확인 → 그래도 안 되면 각 OS 2·3번의 PATH 명령 |
| `claude doctor`로 상태를 보고 싶다 | `claude doctor` 실행. 설치 상태와 문제점, 고치는 방법을 보여 준다 |
| Mac에서 `python: command not found` | `python3`로 친다 |
| Windows에서 `python`을 치면 Microsoft Store가 열림 | python.org에서 설치하고 "Add python.exe to PATH" 체크 |
| `git clone`이 안 됨 | 인터넷 연결 확인, 저장소 주소 오타 확인 |
| `check_env.py`가 "실행 위치"에서 실패 | `cd dai2026-data-pipeline`으로 저장소 폴더 안에 들어갔는지 확인 |
| 로그인했는데 사용할 수 없다고 나옴 | 무료 요금제 계정일 가능성. 교수자에게 문의 |
| 그 밖의 설치 오류 | 오류 메시지를 그대로 교수자에게 보여 준다. 공식 문서: https://code.claude.com/docs/en/setup |

## 이미 저장소를 받아 둔 사람

새 실습 자료를 받으려면 저장소 폴더에서:
```
git pull
```
