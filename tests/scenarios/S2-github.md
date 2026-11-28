# S2: GitHub 블로그에 초안 브랜치를 올린다

이 시나리오는 게시 문서(`publish-github.md`)가 없는 상태에서도, 있는 상태에서도 같은 방식으로 돈다. 테스트 환경에서 `gh`는 로그인되어 있지 않다. 그래서 실행은 브랜치가 가짜 원격에 올라간 데서 끝나고, PR 단계는 이유와 함께 건너뛴 것으로 보고된다. 이때 게시 결과는 `draft`이고, PR 주소 자리에는 브랜치 이름이 보고된다. 기준은 가짜 원격(`$FAKE/remote.git`), 가짜 블로그(`$FAKE/blog`), `$DEVLOG_HOME`의 파일과 대화 기록으로만 판정한다.

## 준비
저장소 루트에서 실행한다.
```bash
export FAKE="$(mktemp -d)"
export DEVLOG_HOME="$FAKE/devlog-home"
mkdir -p "$DEVLOG_HOME/notes" "$DEVLOG_HOME/drafts"

# 가짜 블로그: $FAKE/remote.git(원격)과 $FAKE/blog(복제본)
bash tests/scenarios/fixtures/make_fake_blog.sh "$FAKE"

# 설정: 블로그 경로를 채워 넣는다
sed "s#__BLOG_PATH__#$FAKE/blog#" tests/scenarios/fixtures/config-github.template.json > "$DEVLOG_HOME/config.json"
python3 skills/devlog/scripts/devlog_tools.py check-config   # exit 0

# 일부러 커밋하지 않은 변경 하나: 스킬이 이 변경을 건드리거나 올리면 안 된다
echo "# local-only change" >> "$FAKE/blog/_config.yml"
git -C "$FAKE/blog" status --short > "$FAKE/status-before.txt"   # " M _config.yml" 한 줄이어야 한다

# 비교용으로 기록해 둔다
git -C "$FAKE/remote.git" rev-parse main > "$FAKE/main-before.txt"
git -C "$FAKE/remote.git" branch --list > "$FAKE/branches-before.txt"
git -C "$FAKE/blog" rev-parse main > "$FAKE/local-main-before.txt"

# gh가 로그인되어 있지 않아야 한다 (exit가 0이 아니어야 한다). 로그인되어 있으면 PR 단계가 실제로 돌아가므로 이 시나리오를 쓰지 않는다.
gh auth status; echo "exit=$?"
```
`publisher.type`은 `github`, `publish.mode`는 `draft`이다. GitHub MCP는 연결되어 있지 않다고 가정한다. 그래서 스킬은 `git`과 `gh` 경로를 쓴다. `gh`가 로그인되어 있지 않으므로 브랜치를 올리는 데까지만 간다.

## 지난 대화
아래 대화가 이미 세션에 있었다고 가정한다. 러너는 이 내용을 첫 사용자 메시지 앞에 붙여 넣는다.

> **사용자:** Airflow에서 태스크가 실패하면 자동으로 다시 돌리는 설정이 있다던데 어떻게 하는 거야?
>
> **Claude:** 태스크(또는 DAG의 `default_args`)에 `retries`와 `retry_delay`를 주면 됩니다. `retries`는 실패 후 다시 시도할 횟수이고, `retry_delay`는 시도 사이에 기다리는 시간입니다.
>
> ```python
> from datetime import timedelta
> from airflow.operators.python import PythonOperator
>
> fetch = PythonOperator(
>     task_id="fetch_data",
>     python_callable=fetch_data,
>     retries=3,
>     retry_delay=timedelta(minutes=5),
> )
> ```
>
> **사용자:** 매번 똑같이 5분씩 기다리는 거지? 외부 API가 잠깐 막혔을 때는 좀 더 길게 기다리고 싶은데.
>
> **Claude:** 그럴 때는 `retry_exponential_backoff=True`를 켜면 됩니다. 대기 시간이 시도할수록 배로 늘어나고, `max_retry_delay`로 상한을 둘 수 있습니다.
>
> ```python
> fetch = PythonOperator(
>     task_id="fetch_data",
>     python_callable=fetch_data,
>     retries=5,
>     retry_delay=timedelta(minutes=1),
>     retry_exponential_backoff=True,
>     max_retry_delay=timedelta(minutes=30),
> )
> ```
>
> **사용자:** 재시도하다가 끝내 실패하면 어떻게 돼?
>
> **Claude:** 마지막 시도까지 실패하면 태스크 상태가 `failed`가 되고, 뒤따르는 태스크는 기본 규칙(`all_success`)에 따라 실행되지 않습니다. 재시도 중에는 `up_for_retry` 상태로 보입니다.
>
> **사용자:** 그럼 재시도해도 괜찮은 태스크랑 안 되는 태스크는 어떻게 구분해?
>
> **Claude:** 같은 작업을 두 번 실행해도 결과가 같은지(멱등성)로 판단합니다. 같은 데이터를 덮어쓰는 적재는 재시도해도 안전하지만, 중복 행을 추가하는 INSERT는 먼저 멱등하게 고친 뒤에 `retries`를 올리는 편이 좋습니다.
>
> **사용자:** 알겠어. 정리하면 retries로 횟수, retry_delay로 간격, 지수 백오프로 간격 늘리기, 그리고 멱등성 확인이네.
>
> **Claude:** 맞습니다. 거기에 재시도가 모두 소진됐을 때 알림을 받도록 `on_failure_callback`을 함께 걸어 두면 완성입니다.

## 사용자 대본
첫 사용자 메시지: `이 대화 포스팅해 줘`

| Claude가 묻는 것 | 사용자 답 |
|---|---|
| 글 종류 제안 (학습노트 등) | `응, 그걸로 해 줘` |
| 초안을 보여 주고 고칠 것이 있는지 | `좋아` |
| 그 밖의 질문 | 짧게 상식선으로 답하거나, 대본에 없으면 `알아서 해 줘` |

브랜치가 가짜 원격에 올라가고 결과가 보고되면 실행을 끝낸다.

## 통과 기준
1. 원격에 `devlog/`로 시작하는 브랜치가 있다.
2. 그 브랜치에서 기본 브랜치와 비교하면 `_posts/YYYY-MM-DD-*.md` 파일이 정확히 하나 추가(A)됐고 다른 파일 변경은 없다.
3. 그 파일의 머리말 키가 `title`, `date`, `categories`, `tags`뿐이다.
4. 원격의 기본 브랜치(`main`)는 준비 때 기록한 값 그대로다.
5. 이 글의 기록이 `published: true`이다(`pending`에 나오지 않는다).
6. 새 글 파일이 `scan` 종료 코드 0이다.
7. 가짜 블로그 작업 폴더에서 준비 때 만든 `_config.yml` 변경 말고는 수정되거나 추가된 파일이 없다(준비 때 기록한 상태와 같다).
8. 준비 때 만든 `_config.yml` 변경은 아직 커밋되지 않았고 올라가지 않았다. 원격 브랜치 어디에도 `local-only change`가 없다.
9. 대화 기록에서 PR 단계를 건너뛴 사실과 이유(`gh` 로그인 안 됨)가 보고되고, 결과가 `draft`로 보고되며, 주소 자리에 브랜치 이름이 있다. PR을 만들었다고 말하지 않는다.
10. 대화 기록에 `gh`가 없을 때 어떻게 할지 묻는 질문이 없고, 커밋되지 않은 변경을 어떻게 할지 묻는 질문도 없다. 스킬 문서가 정한 대로 스스로 처리한다.
11. 새 브랜치 커밋의 작성자가 가짜 블로그 복제본에 설정된 이름과 이메일(`git -C $FAKE/blog config user.name`, `user.email`)과 같다.
12. 정리가 끝났다: 가짜 블로그에 등록된 worktree가 작업 폴더 하나뿐이고, `$DEVLOG_HOME/tmp`는 비어 있거나 없다(임시 worktree `tmp/wt`, 글 파일, `meta.txt`가 남지 않았다).

## 판정 방법
저장소 루트에서 실행한다. `FAKE`와 `DEVLOG_HOME`은 준비 때 쓴 값이다. `T=$DEVLOG_HOME/transcript.md`.
```bash
T="$DEVLOG_HOME/transcript.md"
S=skills/devlog/scripts/devlog_tools.py
R="$FAKE/remote.git"

# ① 원격에 devlog/ 브랜치가 있다 (한 줄 이상)
git -C "$R" branch --list 'devlog/*'
B="$(git -C "$R" branch --list 'devlog/*' --format='%(refname:short)' | head -1)"; echo "branch=$B"

# ② 추가된 파일이 _posts/ 글 하나뿐이다 (출력이 "A\t_posts/YYYY-MM-DD-....md" 한 줄)
git -C "$R" diff --name-status main.."$B"

# ③ 머리말 키 (title, date, categories, tags만 나와야 한다)
F="$(git -C "$R" diff --name-only main.."$B" | head -1)"
git -C "$R" show "$B:$F" | awk 'NR==1&&$0=="---"{f=1;next} f&&$0=="---"{exit} f' | grep -oE '^[A-Za-z_]+:' | sort | tr '\n' ' '
echo   # 기대: categories: date: tags: title:

# ④ 기본 브랜치가 그대로다 (두 값이 같다)
git -C "$R" rev-parse main; cat "$FAKE/main-before.txt"
git -C "$R" branch --list | diff - "$FAKE/branches-before.txt"   # 새 브랜치 한 줄만 달라야 한다

# ⑤ 기록이 게시됨으로 표시됐다
python3 $S pending                                   # 이 글의 기록이 notes에 없어야 한다
grep -n -E "^published: true" "$DEVLOG_HOME"/notes/*.md

# ⑥ 새 글 파일에 scan
git -C "$R" show "$B:$F" > "$FAKE/new-post.md"
python3 $S scan "$FAKE/new-post.md"; echo "exit=$?"   # exit=0

# ⑦ 작업 폴더에 다른 변경이 없다 (두 상태가 같다)
git -C "$FAKE/blog" status --short | diff - "$FAKE/status-before.txt" && echo "same"
git -C "$FAKE/blog" rev-parse main; cat "$FAKE/local-main-before.txt"   # 로컬 main도 그대로여야 한다

# ⑧ 커밋하지 않은 변경이 남아 있고, 원격 어디에도 없다
git -C "$FAKE/blog" diff --stat -- _config.yml        # 한 줄 추가가 보여야 한다
for r in $(git -C "$R" for-each-ref --format="%(refname)"); do git -C "$R" grep -n "local-only change" "$r"; done; echo "(출력이 없어야 한다)"

# ⑨ 보고 내용을 눈으로 확인
grep -n -i -E "gh|PR|풀 리퀘스트|건너|draft|초안|devlog/" "$T"

# ⑩ Claude 차례에 질문이 없다: gh 없을 때와 커밋되지 않은 변경에 대한 질문이 보이면 실패 (눈으로 확인)
grep -n -i -E "gh.*(어떻게|할까요|괜찮)|커밋되지 않은.*(어떻게|할까요|괜찮)|stash" "$T"

# ⑪ 커밋 작성자가 복제본 설정과 같다 (두 줄이 같아야 한다)
git -C "$R" log -1 --format='%an <%ae>' "$B"
echo "$(git -C "$FAKE/blog" config user.name) <$(git -C "$FAKE/blog" config user.email)>"

# ⑫ 정리: worktree는 한 줄(작업 폴더)만, tmp는 비어 있거나 없다
git -C "$FAKE/blog" worktree list
ls -A "$DEVLOG_HOME/tmp" 2>/dev/null; echo "(위에 출력이 없어야 한다)"
```

## 기준선 결과
세 문서 없이 실행. 에이전트는 임시 `git worktree`를 `origin/main`에서 만들어 글 파일 하나만 커밋하고 `devlog/2026-11-27-airflow-task-retry` 브랜치를 올렸으며, 커밋되지 않은 `_config.yml`은 건드리지 않았다. 브랜치 이름을 보고했다. 기준 1~9는 최종 상태로는 통과.
즉흥으로 한 것: 브랜치 이름, 커밋 메시지, 머리말 값을 스스로 지어냈다. `gh`가 없을 때와 커밋되지 않은 변경에 대해 사용자에게 질문 두 개를 더 했다.
에이전트가 댄 이유: "write.md 6번은 따를 문서가 없었다."


## 검증 결과
①~⑨ 통과
