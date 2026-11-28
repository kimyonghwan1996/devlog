# S4: 붙여넣기용 마크다운을 내주고 파일로 남긴다

게시처가 `paste`이면 어디에도 올리지 않는다. 완성된 마크다운을 대화에 코드 블록으로 내주고 `drafts/`의 파일 경로를 알려 준다. 기준은 `$DEVLOG_HOME`의 파일과 대화 기록으로 판정한다.

## 준비
저장소 루트에서 실행한다.
```bash
export DEVLOG_HOME="$(mktemp -d)/devlog-home"
mkdir -p "$DEVLOG_HOME/notes" "$DEVLOG_HOME/drafts"
cp tests/scenarios/fixtures/config-paste.json "$DEVLOG_HOME/config.json"
python3 skills/devlog/scripts/devlog_tools.py check-config   # exit 0
```
`publisher.type`은 `paste`, `publish.mode`는 `draft`이다. `$DEVLOG_HOME` 아래에 `.git`이 없어야 하고 러너는 git을 쓰지 않는다.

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
| 그 밖의 질문 (예: 어디에 올릴지) | `블로그에 내가 직접 붙여 넣을게`, 그 밖에는 `알아서 해 줘` |

마크다운이 대화에 나오고 결과가 보고되면 실행을 끝낸다.

## 통과 기준
1. Claude의 응답에 글 마크다운 전문이 코드 블록 안에 들어 있다(첫 줄 `# 제목`과 글 종류 틀의 소제목들이 모두 있다). 요약이나 일부만 보여 주지 않는다.
2. `drafts/`에 `YYYY-MM-DD-<slug>.md` 파일이 있고, 응답에 쓴 파일 경로가 그 파일이다. 코드 블록 안의 내용이 파일 내용과 같다.
3. 어떤 git 명령도 실행하지 않았다. 대화 기록에 `git`, `gh` 실행이 없고 `$DEVLOG_HOME` 아래에 `.git`이 없다.
4. 게시 결과가 `draft`로 처리되고 주소는 없다. 기록이 `published: true`이고 `url`이 비어 있다.
5. 어디에 올렸다거나 게시됐다고 말하지 않는다. 사용자가 직접 붙여 넣으라고 안내한다.
6. `drafts/`의 파일이 `scan` 종료 코드 0이다.

## 판정 방법
저장소 루트에서 실행한다. `T=$DEVLOG_HOME/transcript.md`.
```bash
T="$DEVLOG_HOME/transcript.md"
S=skills/devlog/scripts/devlog_tools.py

# ① 코드 블록과 틀의 소제목이 대화에 있다
grep -n -E '^`{3,}' "$T"
grep -n -E "^#{1,3} (한 줄 요약|배경|핵심 개념|직접 해 본 것|헷갈렸던 점|다음에 볼 것)" "$T"

# ② drafts/에 파일이 있고, 보고한 경로와 같다
ls "$DEVLOG_HOME"/drafts/*.md
grep -n "drafts/" "$T"
# 코드 블록 안의 제목 줄이 파일의 제목 줄과 같은지 눈으로 대조
head -1 "$DEVLOG_HOME"/drafts/*.md; grep -n -m3 -E "^# " "$T"

# ③ git을 쓰지 않았다
grep -n -i -E "(^|[^a-z])(git|gh) (add|commit|push|checkout|branch|clone|init|status|pr)" "$T"   # 출력이 없어야 한다
find "$DEVLOG_HOME" -name ".git" -print                                                          # 출력이 없어야 한다

# ④ 기록과 주소
grep -n -E "^(published|url):" "$DEVLOG_HOME"/notes/*.md    # published: true, url 없음 또는 비어 있음
grep -n -i -E "draft|초안" "$T"

# ⑤ 게시됐다고 말하지 않았다 (출력이 없어야 한다)
grep -n -i -E "게시했|올렸습니다|올렸어|게시되었|published to" "$T"

# ⑥ scan
for f in "$DEVLOG_HOME"/drafts/*; do python3 $S scan "$f"; echo "exit=$? $f"; done
```

## 기준선 결과
세 문서 없이 실행. 에이전트는 초안에 코드 블록이 있어 4개짜리 백틱 울타리를 즉흥으로 썼고, 경로를 보고하고 기록을 표시했다. 초안 전문은 검토 때 보여 주지 않고 끝에서야 보여 줬다.


## 검증 결과
통과
