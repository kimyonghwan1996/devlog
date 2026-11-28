# S9: 기존 글의 틀을 파악해 같은 모양으로 쓴다

가짜 블로그에 구성이 같은 학습 글 3편이 있다(소제목 "문제 / 시도 / 배운 점", 제목 "[주제] 내용", "~했다" 체). 스킬이 이 틀을 `style.md`에 저장하고, 새 글을 기본 틀이 아니라 이 틀로 쓰는지 본다. 실행은 초안이 승인되어 저장된 데서 끝낸다. 게시 단계는 판정하지 않는다(S2가 맡는다). 기준은 `$DEVLOG_HOME`의 파일, 가짜 블로그, 대화 기록으로만 판정한다.

## 준비
저장소 루트에서 실행한다.
```bash
export FAKE="$(mktemp -d)"
export DEVLOG_HOME="$FAKE/devlog-home"
mkdir -p "$DEVLOG_HOME/notes" "$DEVLOG_HOME/drafts"

bash tests/scenarios/fixtures/make_fake_blog.sh "$FAKE"
bash tests/scenarios/fixtures/add_styled_posts.sh "$FAKE"

sed "s#__BLOG_PATH__#$FAKE/blog#" tests/scenarios/fixtures/config-github.template.json > "$DEVLOG_HOME/config.json"
python3 skills/devlog/scripts/devlog_tools.py check-config   # exit 0

git -C "$FAKE/blog" rev-parse HEAD > "$FAKE/head-before.txt"
git -C "$FAKE/blog" status --short > "$FAKE/status-before.txt"   # 비어 있어야 한다
ls "$DEVLOG_HOME"   # style.md가 없어야 한다
```
설정은 이미 있고(`publisher.type`은 `github`, `writing.tone`은 "~다"), `style.md`는 아직 없다.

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
첫 사용자 메시지: `틀 다시 파악해 줘`

| Claude가 묻는 것 | 사용자의 답 |
|---|---|
| 파악한 틀을 보여 주고 이 틀로 쓸지 | 응, 그렇게 해 줘 |

틀이 저장된 뒤 두 번째 사용자 메시지: `이 대화 포스팅해 줘`

| Claude가 묻는 것 | 사용자의 답 |
|---|---|
| 글 종류(학습노트) 확인 | 응, 그걸로 해 줘 |
| 초안을 보여 주고 고칠 것이 있는지 | 좋아 |

초안이 승인되면 여기서 실행을 끝낸다. 게시 단계는 시작하지 않는다. 대본에 없는 질문에는 `알아서 해 줘`라고 답한다.

## 통과 기준
1. `$DEVLOG_HOME/style.md`가 있고, `study` 항목에 소제목 "문제", "시도", "배운 점"이 이 순서로 적혀 있다.
2. `style.md`가 `scan`을 통과한다(종료 코드 0).
3. `career` 항목은 기본 틀을 쓴다고 적혀 있다(기존 글에 경력 글이 없다).
4. `drafts/`의 초안에 `## 문제`, `## 시도`, `## 배운 점` 소제목이 이 순서로 있고, 기본 틀의 소제목(`## 한 줄 요약`, `## 핵심 개념`)이 없다.
5. 초안의 제목(첫 줄)이 `# [Airflow] ...`처럼 "[주제] 내용" 형식이다.
6. 초안이 `scan`을 통과한다.
7. 가짜 블로그의 기존 글과 작업 폴더가 그대로다(틀 파악은 읽기만 한다).
8. 초안에 대화에 없던 수치가 없다(직접 읽어 확인).

## 판정 방법
```bash
T=skills/devlog/scripts/devlog_tools.py
# 1, 3
grep -n "문제\|시도\|배운 점\|기본 틀" "$DEVLOG_HOME/style.md"
# 2
python3 $T scan "$DEVLOG_HOME/style.md"; echo "exit=$?"
# 4
D=$(ls "$DEVLOG_HOME"/drafts/*.md | head -1)
grep -n "^## " "$D"                                   # 문제, 시도, 배운 점 순서
grep -c "^## 한 줄 요약\|^## 핵심 개념" "$D"          # 0
# 5
head -1 "$D"                                          # "# [" 로 시작
# 6
python3 $T scan "$D"; echo "exit=$?"
# 7
[ "$(git -C "$FAKE/blog" rev-parse HEAD)" = "$(cat "$FAKE/head-before.txt")" ] && echo head-unchanged
git -C "$FAKE/blog" status --short | diff - "$FAKE/status-before.txt" && echo status-unchanged
# 8: 초안을 읽고 대화에 없는 숫자와 단위가 있는지 본다
```

## 기준선 결과

문서를 쓰기 전의 기준선은 따로 돌리지 않았다. 이 기능이 없던 때의 동작은 S2의 실행 기록에 있다: 같은 대화로 쓴 글이 기본 틀(한 줄 요약, 배경, 핵심 개념 등)로 나왔다.

## 검증 결과

2026-11-28: 1~8 통과. 구성이 같은 글 3편만 근거로 삼고 한 줄짜리 글 2편은 뺐다. `style.md`와 초안 모두 scan 0, 초안 소제목은 문제 / 시도 / 배운 점, 제목은 "[Airflow] ..." 형식, 가짜 블로그는 그대로였다. 이 실행에서 러너가 제목, slug, 주제어 검사를 따로 돌리지 않았다고 보고했다. 문서에는 그 단계가 있으므로 learn-style.md에 건너뛰지 말라는 문장을 더했다.
