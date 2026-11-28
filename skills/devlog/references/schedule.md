# 예약 실행 등록과 해제

설정의 `schedule`(`cadence`, `day`, `day_of_month`, `time`, `runner`)대로 쌓인 기록 묶기를 주기에 맞춰 돌리게 등록한다. 예약 프롬프트는 어떤 방식에서든 아래 두 문장 그대로다. 이 문구의 "사람이 없는 실행"이 SKILL.md의 자동 실행 규칙을 켜기 때문이다. 예약 작업 이름은 `devlog-digest`이다.

```
devlog 스킬로 쌓인 기록을 묶어서 올려 줘. 사람이 없는 실행이다.
```

## 어떤 방식을 쓰는가

`schedule.runner`로 정한다.

| runner | 하는 일 |
|---|---|
| `claude` | 아래 "claude 방식" |
| `os` | 아래 "os 방식" |
| `manual` 또는 cadence `none` | 등록하지 않는다. 기존 등록이 있으면 지운다 |

파이썬이 없으면 예약을 등록하지 않는다(설정도 `none`, `manual`이다). 예약 실행은 스크립트 없이 돌 수 없기 때문이다.

주기나 방식을 바꿀 때, 그리고 `none`이나 `manual`로 바꿀 때는 먼저 기존 등록을 지우고 새로 등록한다. 지우지 않으면 예전 주기로 계속 돌기 때문이다. 어떤 방식으로 등록했는지는 setup.md가 설정 파일을 쓰기 전에 적어 둔 변경 전 `schedule` 값(확정 때 보여 준 변경 전 표)의 `runner`로 안다. 설정 파일은 이미 새 값으로 바뀌어 있어서 거기서는 알 수 없다. 변경 전 값을 모르면 세 곳을 모두 확인한다: 데스크톱 앱의 예약 작업 목록, launchd(`com.devlog.digest`) 또는 cron(`# devlog-digest`) 또는 schtasks(`devlog-digest`).

`claude` 방식을 해제할 때는 예약 작업을 만든 도구로 `devlog-digest` 작업을 지우거나 끈다. 도구가 없으면 Claude 데스크톱 앱의 예약 작업 화면에서 이 작업을 지우라고 안내하고, 지운 것으로 말하지 않는다. `os` 방식은 아래 해당 운영체제의 해제 순서(예약 항목과 래퍼 삭제)를 따른다.

## claude 방식

이 컴퓨터의 Claude 데스크톱 앱 안에서 도는 로컬 예약 작업으로만 만든다. 클라우드 작업은 사용자 컴퓨터의 `~/.devlog/`를 읽을 수 없어서 쓰지 않는다.

1. 이 세션에 예약 작업을 만드는 도구가 있는지 본다. 있으면 이름 `devlog-digest`, 위 프롬프트, 설정의 주기(`cadence`, `day`, `day_of_month`, `time`)로 만든다. 같은 이름의 작업이 이미 있으면 새로 만들지 않고 그 작업을 고친다.
2. 도구가 없으면 없다고 말하고, Claude 데스크톱 앱의 세션에서 다시 설정하거나 `os`나 `manual`을 고르라고 안내한다(게시처가 노션이면 `os`는 고를 수 없다). 이름만 `runner: claude`로 남기고 등록된 것처럼 말하지 않는다.
3. 만든 뒤 사용자에게 알린다.
   - 실행 시각에 Claude 앱이 열려 있고 컴퓨터가 깨어 있어야 돈다. 데스크톱 앱은 꺼져 있던 동안 놓친 실행 한 번을 다음에 앱을 켤 때 따라잡는다.
   - 작업 화면에서 "지금 실행"을 한 번 눌러 권한 요청이 뜨면 "항상 허용"으로 해 둔다. 그렇게 하지 않으면 사람이 없는 실행이 권한 요청에서 멈춘다.

## os 방식

컴퓨터의 예약 기능이 작은 실행 파일(래퍼)을 부르고, 래퍼가 `claude -p`로 스킬을 실행한다. 예약 기능은 PATH가 최소라서 `gh`, `git`, `python3`, `node`(npm으로 설치한 `claude`가 필요로 한다)를 못 찾아 게시가 매번 실패한다. 래퍼가 PATH를 채워 주면 예약 항목이 짧아지고 따옴표와 한글 문제도 피한다. 등록하기 전에 래퍼의 전문과 예약 항목을 그대로 보여 주고 사용자의 "응"을 받는다. 동의 없이 만들거나 등록하지 않는다.

게시처가 노션이면 이 방식을 쓰지 않는다. 명령줄 실행에서는 노션 커넥터를 쓸 수 없어 매번 실패하기 때문이다. Claude 예약 작업이나 수동을 쓰게 한다.

### 실행 명령

래퍼는 데이터 폴더로 이동한 뒤 아래 명령을 부른다. `claude`는 전체 경로로 쓴다(`command -v claude`, Windows는 `where claude`).

```
<claude 전체 경로> -p "devlog 스킬로 쌓인 기록을 묶어서 올려 줘. 사람이 없는 실행이다." --allowedTools "Read" "Write" "Edit" "Bash(<파이썬> <스크립트 절대 경로>:*)" "Bash(git:*)" "Bash(gh:*)" --add-dir "<블로그 경로>"
```

- `<파이썬>`은 macOS·Linux `python3`, Windows `python`이다. `<스크립트 절대 경로>`는 스킬 폴더의 `scripts/devlog_tools.py` 절대 경로다. 스킬은 이 모양 그대로(`<파이썬> <스크립트 절대 경로> <명령>`) 스크립트를 부르므로, 이 규칙 하나로 스크립트만 허용된다. 플러그인을 업데이트해 스킬 폴더 경로가 바뀌면 이 목록이 맞지 않게 되므로 다시 등록해야 한다고 알린다.
- `Bash(git:*)`, `Bash(gh:*)`, `--add-dir "<블로그 경로>"`는 `publisher.type`이 `github`일 때만 넣는다. `<블로그 경로>`는 설정의 `publisher.github.path`를 절대 경로로 푼 값이다. worktree를 만들 때 git이 블로그 저장소의 `.git`에 쓰기 때문이다.
- `DEVLOG_HOME`을 쓰는 사용자는 그 폴더도 `--add-dir "<DEVLOG_HOME 경로>"`로 더한다. 실행은 실제 `~/.devlog`에서 시작하므로, 데이터 폴더가 다른 곳이면 그 폴더에 쓸 수 있어야 하기 때문이다.
- 등록 전에 `claude --help`로 `-p`, `--allowedTools`, `--add-dir`의 현재 이름과 쓰는 모양을 확인하고 맞춘다. 권한 확인을 건너뛰는 옵션은 쓰지 않는다. 쓰면 사람이 없는 실행이 무엇이든 할 수 있게 되기 때문이다.

등록 동의를 받기 전에 아래 내용을 그대로 알린다. 허용 범위를 실제보다 좁게 말하지 않는다.

> 예약 실행은 사람 없이 돌기 때문에 허용 목록에 있는 것만 할 수 있습니다. 파일 읽기·쓰기·고치기(Read, Write, Edit)는 폴더로 제한되지 않아, 이 계정이 접근할 수 있는 파일이면 어디든 읽고 쓸 수 있습니다. 명령은 devlog 스크립트와, GitHub 블로그라면 git과 gh만 돌릴 수 있습니다. 그 밖의 명령은 멈춰서 허락을 기다리지 않고 거절됩니다.

### 주기 대응

| cadence | macOS(launchd) | Linux(cron) | Windows(schtasks) |
|---|---|---|---|
| `daily` | `Hour`, `Minute`만 | `분 시 * * *` | `/SC DAILY /ST HH:MM` |
| `weekly` | 위에 `Weekday` 추가 | `분 시 * * 요일` | `/SC WEEKLY /D 요일 /ST HH:MM` |
| `monthly` | 위에 `Day` 추가 | `분 시 일 * *` | `/SC MONTHLY /D 일 /ST HH:MM` |

요일 이름은 설정값(`mon`~`sun`)을 각 예약 기능의 표기로 바꾼다.

| 설정 | launchd `Weekday` | cron 요일 | schtasks `/D` |
|---|---|---|---|
| `sun` | 0 | 0 | SUN |
| `mon` | 1 | 1 | MON |
| `tue` | 2 | 2 | TUE |
| `wed` | 3 | 3 | WED |
| `thu` | 4 | 4 | THU |
| `fri` | 5 | 5 | FRI |
| `sat` | 6 | 6 | SAT |

`time`은 `HH:MM`이고 시와 분으로 나눠 쓴다. `monthly`에서 `day_of_month`가 29~31이면 그 날이 없는 달이 있다. cron과 launchd는 그 달에 실행하지 않고 건너뛴다. schtasks는 마지막 날로 옮겨 주지 않는 설정이 많아 마찬가지로 건너뛰는 달이 있다. 그런 날을 고르면 사용자에게 알리고, 매달 돌게 하려면 28일 이하를 권한다. 건너뛴 달은 스킬을 부를 때 밀린 실행으로 묻는다.

### macOS와 Linux 래퍼

`~/.devlog/devlog-digest.sh`를 만들고 `chmod 700`을 준다. PATH 줄은 등록할 때 사용자의 현재 셸에서 `command -v claude python3 git gh node`로 찾은 각 실행 파일의 폴더(중복 제거)에 `/usr/bin:/bin`을 더해 만든다. 못 찾은 것은 건너뛴다.

```sh
#!/bin/sh
export PATH="/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin"
cd "$HOME/.devlog" || exit 1
/usr/local/bin/claude -p "devlog 스킬로 쌓인 기록을 묶어서 올려 줘. 사람이 없는 실행이다." --allowedTools "Read" "Write" "Edit" "Bash(python3 /Users/USERNAME/.claude/skills/devlog/scripts/devlog_tools.py:*)" "Bash(git:*)" "Bash(gh:*)" --add-dir "/Users/USERNAME/blog/honggildong.github.io" >> "$HOME/.devlog/digest.log" 2>&1
```

위는 모양을 보이는 예이고, 경로는 찾은 값으로 바꾼다(게시처가 GitHub이 아니면 `git`, `gh`, `--add-dir` 부분을 뺀다). `DEVLOG_HOME`을 쓰는 사용자는 `export DEVLOG_HOME=...` 줄을 PATH 줄 아래에 넣고 위의 `--add-dir`도 더한다. 래퍼와 로그는 `DEVLOG_HOME`과 상관없이 항상 실제 `~/.devlog`에 둔다. 로그는 `~/.devlog/digest.log`에 이어 쓴다.

### macOS

`~/Library/LaunchAgents/com.devlog.digest.plist`를 만든다(주간, 금요일 18:00 예시. `weekly`가 아니면 `Weekday`를 빼거나 `Day`로 바꾼다). 실행 대상은 래퍼 하나다.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.devlog.digest</string>
  <key>ProgramArguments</key>
  <array>
    <string>/Users/USERNAME/.devlog/devlog-digest.sh</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Weekday</key><integer>5</integer>
    <key>Hour</key><integer>18</integer>
    <key>Minute</key><integer>0</integer>
  </dict>
</dict>
</plist>
```

`/Users/USERNAME`은 `$HOME`의 실제 값으로 바꾼 전체 경로로 고친다(`~`는 plist에서 풀리지 않는다). 파일을 쓴 뒤 `plutil -lint ~/Library/LaunchAgents/com.devlog.digest.plist`가 `OK`를 내는지 확인하고 나서 등록한다.

- 등록: `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.devlog.digest.plist`. 이 명령이 안 되는 오래된 macOS에서는 `launchctl load ~/Library/LaunchAgents/com.devlog.digest.plist`.
- 해제: `launchctl bootout gui/$(id -u)/com.devlog.digest`(대체: `launchctl unload <plist 경로>`). 등록된 적이 없어서 나는 오류는 무시한다. 그 뒤 plist와 `~/.devlog/devlog-digest.sh`를 지운다.
- 다시 등록할 때는 해제를 먼저 하고 새로 쓴다.
- 확인: `launchctl print gui/$(id -u)/com.devlog.digest`가 항목을 보여 주면 등록된 것이다.

### Linux

crontab에서 `# devlog-digest` 표시가 붙은 줄을 하나만 둔다. 다른 줄은 건드리지 않는다. 항목은 래퍼를 부르는 한 줄이다. 예(금요일 18:00): `0 18 * * 5 /home/<사용자>/.devlog/devlog-digest.sh # devlog-digest`. 아래 순서를 그대로 따른다. 중간에 하나라도 안 맞으면 멈추고 아무것도 등록하지 않는다.

1. 백업 경로를 정한다. `~/.devlog/crontab.bak`이 아직 없으면 그 파일이고, 이미 있으면 `~/.devlog/crontab.bak.<YYYYMMDD-HHMMSS>`이다. 처음 백업을 덮어쓰지 않기 위해서다. 이후 명령의 `<백업>`은 이 경로를 실제 값으로 바꿔 쓴다(셸 변수는 다음 명령까지 남지 않는다). 현재 표를 읽어 백업한다: `LC_ALL=C crontab -l > <백업> 2> "$HOME/.devlog/crontab.err"`. 로캘에 따라 오류 문구가 달라지지 않게 `LC_ALL=C`를 붙인다. 종료 코드가 0이 아닐 때는 `crontab.err`에 "no crontab"이 있을 때만 "표가 없다"로 보고 빈 표로 진행한다. 다른 이유면 멈춘다. 그대로 이어 가면 기존 표가 지워질 수 있다.
2. 임시 파일에 새 표를 만든다: 백업에서 `# devlog-digest`가 든 줄을 모두 뺀 내용(`grep -v '# devlog-digest' <백업> > "$HOME/.devlog/crontab.new"`, 줄이 모두 빠져 `grep`이 1을 내도 괜찮다)에 위 한 줄을 덧붙인다. 래퍼를 만들고 `chmod 700` 해 둔다.
3. 줄 수를 확인한다: `crontab.new`의 줄 수 = 백업의 줄 수 − 뺀 줄 수 + 1. 안 맞으면 멈춘다.
4. 넣는다: `crontab "$HOME/.devlog/crontab.new"`.
5. 확인한다: `LC_ALL=C crontab -l | grep -c '# devlog-digest'`가 `1`이어야 한다.

해제는 같은 순서에서 2번에 줄을 덧붙이지 않고, 3번은 "백업 − 뺀 줄 수", 5번은 `0`이 나와야 한다. 그 뒤 `~/.devlog/devlog-digest.sh`를 지운다. 백업(`crontab.bak`과 날짜가 붙은 것들)은 지우지 않아서 사용자가 `crontab ~/.devlog/crontab.bak`으로 되돌릴 수 있다.

### Windows

래퍼 `%USERPROFILE%\.devlog\devlog-digest.cmd`를 UTF-8(BOM 없음)로 저장한다. `chcp 65001`로 코드 페이지를 맞춰 한글 프롬프트가 깨지지 않게 한다.

```bat
@echo off
chcp 65001 >nul
cd /d "%USERPROFILE%\.devlog" || exit /b 1
call "C:\Users\<사용자>\AppData\Roaming\npm\claude.cmd" -p "devlog 스킬로 쌓인 기록을 묶어서 올려 줘. 사람이 없는 실행이다." --allowedTools "Read" "Write" "Edit" "Bash(python C:\Users\<사용자>\.claude\skills\devlog\scripts\devlog_tools.py:*)" "Bash(git:*)" "Bash(gh:*)" --add-dir "C:\Users\<사용자>\blog\honggildong.github.io" >> "%USERPROFILE%\.devlog\digest.log" 2>&1
```

경로는 `where claude`로 찾은 값과 실제 스킬 폴더, 블로그 경로로 바꾼다(게시처가 GitHub이 아니면 `git`, `gh`, `--add-dir` 부분을 뺀다). 작업 스케줄러는 사용자 환경변수(PATH 포함)로 래퍼를 돌리므로 PATH 줄은 따로 넣지 않는다. 등록할 때 `schtasks`의 인수는 cmd와 PowerShell에서 같지만, 환경변수 풀이와 따옴표 처리가 달라서 `/TR` 쓰는 법이 다르다. 먼저 실제 홈 경로를 알아낸다(cmd는 `echo %USERPROFILE%`, PowerShell은 `$env:USERPROFILE`). 그 값을 직접 넣어서 쓰고 `%USERPROFILE%`을 그대로 `/TR`에 넣지 않는다. `/TR`는 261자까지라서 래퍼를 쓴다.

래퍼 경로에 공백이 없을 때(cmd, PowerShell 모두):

```
schtasks /Create /TN devlog-digest /SC WEEKLY /D FRI /ST 18:00 /TR "C:\Users\hong\.devlog\devlog-digest.cmd"
```

경로에 공백이 있을 때(사용자 이름에 공백이 있는 경우). 저장되는 명령에 경로를 감싼 따옴표가 들어 있어야 하므로 한 겹을 더 씌운다. cmd:

```
schtasks /Create /TN devlog-digest /SC WEEKLY /D FRI /ST 18:00 /TR "\"C:\Users\Hong Gildong\.devlog\devlog-digest.cmd\""
```

PowerShell:

```
schtasks /Create /TN devlog-digest /SC WEEKLY /D FRI /ST 18:00 /TR '"C:\Users\Hong Gildong\.devlog\devlog-digest.cmd"'
```

주기가 매일이면 `/SC DAILY`(`/D` 없음), 매월이면 `/SC MONTHLY /D <일>`이다.

- 같은 이름이 있으면 먼저 지운다.
- 확인: `schtasks /Query /TN devlog-digest /V /FO LIST`에서 "Task To Run"(실행할 작업)이 래퍼 경로 전체이고 공백이 있으면 따옴표로 감싸여 저장됐는지, 다음 실행 시각이 맞는지 본다. 아니면 지우고 다시 등록한다.
- 해제: `schtasks /Delete /TN devlog-digest /F` 뒤 `devlog-digest.cmd`를 지운다.

## 등록에 실패했을 때

설정은 그대로 두고 `runner`를 바꾸지 않는다. 실패한 이유를 알리고, 대신 사람이 직접 "쌓인 기록 묶어서 올려 줘"라고 부르면 묶는다고 안내한다.

## 밀린 실행

스킬을 부를 때 SKILL.md가 `due`를 돌려 `true`가 나오면 묻는다.

- 질문은 `scheduled_for`의 날짜로 말한다: "11월 27일(금) 예정이던 묶음이 아직 안 올라갔는데 지금 올릴까요?" "지난 금요일"처럼 요일만 쓰지 않는다. 예정이 오늘일 수도 있어서 "지난"이 틀리기 때문이다.
- 한 세션에서 한 번만 묻는다.
- "아니"면 다시 묻지 않고 사용자의 원래 요청을 한다.
- "응"이면 `references/digest.md`를 사람이 있는 실행으로 진행한다.
