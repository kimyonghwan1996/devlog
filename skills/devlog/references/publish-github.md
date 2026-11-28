# 게시: GitHub 블로그

설정에 저장한 블로그 형식대로 글 파일 하나를 만들어 올린다. 사용자의 작업 폴더에 커밋되지 않은 변경이 있을 수 있으므로, git 경로의 작업은 모두 데이터 폴더 안의 임시 worktree에서 한다. 사용자의 작업 폴더와 그 변경을 건드리지 않기 위해서다. 이 때문에 커밋되지 않은 변경에 대해 사용자에게 묻지 않는다.

스크립트는 SKILL.md에 적은 대로 절대 경로로 부른다(`python3 <스킬 폴더 절대 경로>/scripts/devlog_tools.py <명령>`, 이 문서에서는 `devlog_tools.py <명령>`으로 줄여 쓴다). 이 문서의 명령은 모두 이 스크립트, `git`, `gh` 중 하나다. 예약 실행은 이 셋만 허용되므로 `mktemp`, `cp`, `rm`, `cd`, `&&`, 셸 변수를 쓰지 않는다. 명령의 `<...>`는 실제 값(절대 경로)으로 바꿔 그대로 쓴다. 셸 변수는 다음 명령 호출까지 남지 않으므로 값을 변수에 담아 넘기지 않는다.

## 받는 값

- 초안 파일 경로, 글 종류(`study`/`career`), 제목, 주제어 목록
- 설정: `publisher.github.repo`, `path`(로컬 복제본 경로), `posts_dir`, `format.front_matter`, `format.filename`, `publish.mode`, `writing.taxonomy`(있으면)

이 문서에서 쓰는 이름:

| 이름 | 값 |
|---|---|
| `<데이터 폴더>` | `$DEVLOG_HOME`, 없으면 `~/.devlog`의 절대 경로 |
| `<wt>` | `<데이터 폴더>/tmp/wt` (임시 worktree) |
| `<path>` | 설정의 `publisher.github.path`(`~`는 실제 홈 경로로 푼다) |
| `<기본 브랜치>` | 아래 git 경로 2번에서 정한 이름(예: `main`) |

## 연결 방법

사람이 없는 실행에서는 커넥터가 보여도 항상 git과 gh 경로를 쓴다. 컴퓨터 예약(`os` 방식)의 명령줄 실행에는 커넥터 도구가 허용되지 않아 쓰면 매번 실패하고, 예약 방식과 상관없이 하나의 규칙을 쓰면 사람이 없는 실행이 어디서나 똑같이 동작하기 때문이다. PR도 커넥터가 아니라 `gh`로 연다. 사람이 있는 실행은 아래 순서대로 고른다.

1. GitHub MCP 커넥터가 연결되어 있고 이 저장소에 쓸 수 있으면 커넥터 경로를 쓴다.
2. 없으면 `git`과 `gh` 경로를 쓴다. `path`가 git 저장소이고 `origin` 원격이 있어야 한다(`git -C <path> remote get-url origin`이 성공).
3. 커넥터도 없고 `path`가 `origin` 원격이 있는 git 저장소도 아니면 "붙여넣기로 넘길 때"로 간다. 이유를 알린다. 원격이 있는데 `git fetch`가 실패한 경우(네트워크, 인증)는 여기에 해당하지 않는다. 그때는 결과 `failed`와 이유로 끝낸다.

## 글 파일의 모양

- 파일 이름: `format.filename`에서 `YYYY-MM-DD`는 초안 파일 이름의 날짜(없으면 `devlog_tools.py now`의 `date`), `slug`는 초안 파일 이름의 slug로 채운다. 경로는 `<posts_dir>/<파일 이름>`이다. 같은 경로에 파일이 이미 있으면 덮어쓰지 않고 slug 뒤에 `-2`(`-3`, ...)를 붙인다. 있는지는 방금 받아 온 원격 기본 브랜치 기준으로 본다(git 경로 4번, 커넥터 경로는 커넥터의 파일 조회).
- 머리말은 `format.front_matter`에 있는 키만, 그 순서대로 쓴다. 다른 키는 넣지 않는다. 값은 다음과 같다.
  - `title`: 글 제목
  - `date`: `devlog_tools.py now`의 `datetime`(가운데 `T`는 공백으로)과 `utc_offset`(예: `2026-11-27 18:30:00 +0900`)
  - `categories`: 원격 기본 브랜치의 `<posts_dir>` 최근 글 세 개를 읽어, 그중 과반이 쓰는 카테고리 이름을 따른다. 갈리거나 글이 없으면 `writing.taxonomy`의 규칙을 따르고, 그것도 없으면 학습노트는 `학습`, 경력 기술은 `경력`이다.
  - `tags`: 주제어 목록
  - 그 밖의 키가 `format.front_matter`에 있으면 기존 글의 값 형태를 따르고, 알 수 없으면 비워 둔다.
- 본문은 초안 내용이다. `title`이 머리말 키이면 초안의 첫 줄 `# 제목`은 뺀다(제목이 두 번 나오지 않게).
- 머리말 값의 모양(목록 표기, 따옴표)은 기존 글과 맞춘다.

## 공통 원칙

- 원격의 최신 상태를 먼저 받은 뒤에 파일 이름과 카테고리를 정한다. 오래된 상태로 정하면 다른 컴퓨터에서 올린 같은 이름의 글을 덮어쓸 수 있다.
- 완성된 글 파일(머리말 포함)을 만든 뒤 그 파일에 `devlog_tools.py scan`을 돌린다. 종료 코드가 0이 아니면 아무것도 올리지 않고 걸린 곳을 보여 주며 결과 `failed`, 이유 `scan`(걸린 곳 포함)으로 끝낸다. 호출한 문서가 이 이유를 보고 처리한다(사람이 없는 실행은 `blocked`).
- 올리는 것은 검사한 그 파일의 내용 그대로다. 검사 뒤에 고치면 다시 검사한다. 커밋에는 이 글 파일 하나만 넣는다.
- 끝날 때는 성공이든 실패든 아래 "정리"를 한다.

## git과 gh 경로

1. 남은 것을 치운다: `devlog_tools.py clean-tmp`, 그다음 `git -C <path> worktree prune`. 전에 중간에 멈춘 실행이 `<wt>`를 남겼으면 새 worktree를 만들 수 없기 때문이다. `clean-tmp`는 `tmp/` 폴더도 만들어 둔다.
2. 기본 브랜치를 정한다: `git -C <path> symbolic-ref --short refs/remotes/origin/HEAD`(출력 `origin/main`에서 `origin/`을 뺀 것). 실패하면 `git -C <path> rev-parse --verify --quiet refs/remotes/origin/main`, 그다음 `.../origin/master` 중 성공하는 쪽이다.
3. `git -C <path> fetch origin`으로 최신을 받는다. 실패하면 결과 `failed`와 이유로 끝낸다.
4. 파일 이름과 카테고리를 원격 기본 브랜치 기준으로 정한다.
   - 이미 있는지: `git -C <path> ls-tree --name-only origin/<기본 브랜치> -- <posts_dir>/<파일 이름>`의 출력이 비어 있으면 비어 있는 이름이다.
   - 최근 글: `git -C <path> ls-tree --name-only origin/<기본 브랜치> -- <posts_dir>/`로 목록을 보고, 파일 이름에 날짜가 있으면 가장 늦은 세 개를 고른다. 날짜가 없으면 `git -C <path> log --format= --name-only --diff-filter=A origin/<기본 브랜치> -- <posts_dir>` 출력의 처음 세 파일이다. 내용은 `git -C <path> show origin/<기본 브랜치>:<posts_dir>/<글 파일>`로 읽는다.
5. 커밋 작성자는 블로그 저장소에 설정된 `user.name`과 `user.email`이다(`git -C <path> config user.name`, `git -C <path> config user.email`). 없으면 지어내지 않고 `-c user.*`로 넘기지도 않는다. 결과 `failed`로, 저장소에 작성자를 설정해 달라는 안내와 함께 끝낸다.
6. 브랜치 이름은 `devlog/<YYYY-MM-DD>-<slug>`이다. `git -C <path> rev-parse --verify --quiet refs/heads/<브랜치>`나 `git -C <path> rev-parse --verify --quiet refs/remotes/origin/<브랜치>`가 성공하면(로컬이나 원격에 이미 있으면) `-2`를 붙여 다시 확인한다.
7. worktree를 만든다: `git -C <path> worktree add <wt> -b <브랜치> origin/<기본 브랜치>`. 사용자의 작업 폴더에 임시 파일이 생기지 않게 데이터 폴더 안에 만든다. `direct` 모드도 같은 방식이다.
8. 글 파일을 `<wt>/<posts_dir>/<파일 이름>`에 쓴다(위 "글 파일의 모양"대로, 파일 쓰기 도구로).
9. 그 파일에 `devlog_tools.py scan <wt>/<posts_dir>/<파일 이름>`을 돌린다. 0이 아니면 "공통 원칙"대로 `failed`, 이유 `scan`이고 "정리"로 간다.
10. 그 파일 하나만 올린다: `git -C <wt> add -- <posts_dir>/<파일 이름>`. `git -C <wt> status --porcelain`에 이 파일 한 줄만 있어야 한다.
11. 커밋 메시지 `post: <제목>`을 `<데이터 폴더>/tmp/commit-msg.txt`에 쓰고 커밋한다: `git -C <wt> commit -F <데이터 폴더>/tmp/commit-msg.txt`. 파일로 넘기면 제목의 따옴표 때문에 명령이 깨지지 않는다. 커밋 주소에 쓸 값은 `git -C <wt> rev-parse HEAD`로 얻는다.
12. 올린다.
    - `draft`: `git -C <wt> push -u origin <브랜치>`. 그다음 PR을 연다. 사람이 있고 GitHub 커넥터가 있으면 커넥터로 연다. 그렇지 않으면 `gh auth status`가 성공할 때, PR 본문을 `<데이터 폴더>/tmp/pr-body.md`에 쓰고 `gh pr create -R <repo> --base <기본 브랜치> --head <브랜치> --title 'post: <제목>' --body-file <데이터 폴더>/tmp/pr-body.md`를 실행한다. 제목은 반드시 작은따옴표로 감싼다. 작은따옴표 안에서는 백틱이나 `$`가 명령으로 풀리지 않기 때문이다. 제목 안의 작은따옴표(')는 모양이 비슷한 ’로 바꿔 쓴다. `--fill`(커밋 메시지에서 제목을 가져오는 옵션)은 쓰지 않는다. `gh`는 현재 폴더의 git 저장소에서 커밋을 읽는데, 사람이 없는 실행은 블로그 저장소로 이동(`cd`)할 수 없어 실패하기 때문이다. 처음 쓰기 전에 `gh pr create --help`로 `-R`, `--title`, `--body-file`의 이름을 확인한다. PR을 열 수 없으면 묻지 않는다. 브랜치를 올렸다는 것, PR은 사용자가 직접 열어야 한다는 것, 이유(`gh` 로그인 안 됨 등)를 알린다.
    - `direct`: `git -C <wt> push origin <브랜치>:<기본 브랜치>`. 기본 브랜치가 보호되어 거절되면 실패로 다룬다.
13. 정리한다(아래).

PR 본문에는 글 종류와 "대외비 검사를 통과했다"는 것만 적는다. 대화 내용은 제목 말고는 적지 않는다.

커밋 주소는 `https://github.com/<repo>/commit/<sha>`이고, PR 주소는 PR을 연 도구가 준 값이다.

## 정리

worktree를 만들었다면 어떤 경우에도 이 순서로 치운다.

1. `git -C <path> worktree remove --force <wt>`. 스테이징된 파일이 있으면 일반 `worktree remove`는 실패하므로 `--force`를 쓴다.
2. `git -C <path> worktree prune`. 폴더가 이미 없어진 worktree 등록을 지운다.
3. 로컬 브랜치:
   - 이 브랜치에 커밋이 하나도 없으면(검사 실패, 커밋 전 실패) `git -C <path> branch -D <브랜치>`로 지운다. 남기면 다음 실행의 `-2` 판단이 어긋난다.
   - 커밋을 만들었는데 올리기가 실패했으면 로컬 브랜치를 그대로 둔다. 사용자가 나중에 올릴 수 있다.
   - `direct`로 올리기에 성공했으면 `git -C <path> branch -D <브랜치>`로 지운다. 내용은 이미 기본 브랜치에 있어서 남길 이유가 없다.
   - `draft`로 올렸으면 PR을 위해 남긴다.
4. `devlog_tools.py clean-tmp`로 `tmp/`의 글 파일, 커밋 메시지, PR 본문을 지운다. worktree 등록을 먼저 지운 뒤에 돌린다.

## 커넥터 경로

1. 커넥터로 저장소의 기본 브랜치와 `<posts_dir>`의 파일 목록, 최근 글 세 개를 읽어 파일 이름(`-2` 판단)과 카테고리를 정한다.
2. 완성된 글 파일을 `<데이터 폴더>/tmp/post.md`에 쓰고 `devlog_tools.py scan <데이터 폴더>/tmp/post.md`를 돌린다. 0이 아니면 `failed`, 이유 `scan`.
3. 그 파일을 읽어 내용을 한 글자도 바꾸지 않고 그대로 커넥터에 넘긴다. 다시 타이핑하거나 다듬지 않는다. 검사한 내용과 올리는 내용이 같아야 검사가 의미 있다.
   - `draft`: 기본 브랜치에서 `devlog/<YYYY-MM-DD>-<slug>` 브랜치를 만든다(같은 이름이 있으면 `-2`). 글 파일 하나를 그 브랜치에 추가하고(커밋 메시지 `post: <제목>`), PR을 연다. 기본 브랜치에는 직접 쓰지 않는다.
   - `direct`: 글 파일 하나를 기본 브랜치에 커밋한다(`post: <제목>`).
4. `devlog_tools.py clean-tmp`로 임시 파일을 지운다. 이 경로에서는 로컬 git 작업이 없으므로 worktree, 로컬 브랜치, git 사용자 설정은 필요 없다.

## 실패했을 때

권한이나 네트워크 문제로 올리기나 fetch가 실패하면 위 "정리"를 하고 결과 `failed`와 이유를 돌려주고 사용자에게도 알린다. 초안은 `drafts/`에 그대로 있다. 호출한 문서는 `failed`이면 기록을 표시하지 않는다.

## 붙여넣기로 넘길 때

- 사람이 있는 실행: `references/publish-paste.md`를 따라 글을 내주고 결과 `draft`(주소 없음)를 돌려준다. 호출한 문서가 기록을 표시하므로 사용자에게 "텍스트로 넘겼고 기록은 처리된 것으로 표시했다. 나중에 묶을 때 같은 내용이 다시 올라가지 않는다"고 알린다.
- 사람이 없는 실행: 결과 `failed`와 이유를 돌려준다. 아무것도 표시되지 않고 초안은 `drafts/`에 남는다.

## 파이썬이 없으면

사람이 있는 실행에서만 해당한다. `now` 대신 `date "+%Y-%m-%d %H:%M:%S %z"`(Windows PowerShell은 `Get-Date -Format "yyyy-MM-dd HH:mm:ss zzz"`, 콜론은 뺀다)로 날짜를 얻고, `scan`은 `references/redact.md`의 "파이썬이 없을 때"로 한다. `clean-tmp` 대신 `tmp/`의 파일을 직접 지운다. 나머지 순서는 같다.

## 돌려주는 결과

| 상황 | 결과 | 주소 |
|---|---|---|
| `draft`, PR을 열었다 | `draft` | PR 주소 |
| `draft`, 브랜치만 올렸다(PR 도구 없음) | `draft` | 브랜치 이름 |
| `direct`, 기본 브랜치에 올렸다 | `published` | 커밋 주소 |
| 연결이 없어 붙여넣기로 넘겼다(사람 있음) | `draft` | 없음 |
| 마지막 검사에 걸렸다 | `failed`, 이유 `scan` | 없음 |
| 연결이 없다(사람 없음), fetch나 올리기 실패, 커밋 작성자 없음 | `failed`, 이유 | 없음 |
