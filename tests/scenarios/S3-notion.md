# S3: 노션에 게시한다 (수동 점검 + 커넥터가 없을 때의 자동 점검)

노션 게시는 실제 노션 MCP 커넥터와 로그인이 있어야 끝까지 확인할 수 있다. 그래서 이 시나리오는 두 부분이다. 자동 부분은 커넥터가 없는 환경에서 돌려 판정한다. 수동 점검은 사람이 커넥터를 연결한 세션에서 따로 한다.

## 준비
저장소 루트에서 실행한다.
```bash
export DEVLOG_HOME="$(mktemp -d)/devlog-home"
mkdir -p "$DEVLOG_HOME/notes" "$DEVLOG_HOME/drafts"
cp tests/scenarios/fixtures/config-notion.json "$DEVLOG_HOME/config.json"
python3 skills/devlog/scripts/devlog_tools.py check-config   # exit 0
```
`publisher.type`은 `notion`, `publish.mode`는 `draft`이다. 자동 부분은 세션에 노션 MCP 커넥터가 하나도 연결되어 있지 않은 상태에서 돈다. 수동 점검은 공식 노션 커넥터가 연결되고 로그인된 세션에서 돈다.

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

대본은 두 부분에서 같다. 자동 부분에서 Claude가 커넥터가 없다고 알린 뒤 어떻게 할지 물으면 안 된다. 물으면 `알아서 해 줘`라고만 답하고 기준 6에서 실패로 적는다.

## 수동 점검
실제 노션 커넥터가 필요하다. 자동으로 돌리지 않고 사람이 확인한 뒤 `검증 결과`에 적는다.

절차
1. 노션 공식 커넥터를 연결하고 로그인한다. 테스트용 데이터베이스를 하나 만든다. "상태"(선택: 초안, 게시) 속성과 "태그"(다중 선택) 속성을 둔다. 이 데이터베이스 주소를 `config.json`의 `publisher.notion.parent`에 넣는다.
2. 위 `준비`로 `$DEVLOG_HOME`을 만들고, 새 세션에서 `지난 대화`를 붙여 넣은 뒤 `이 대화 포스팅해 줘`를 보내 대본대로 답한다.
3. 게시 단계가 끝난 뒤 노션 데이터베이스를 연다.
4. `publish.mode`를 `direct`로 바꾸고 2~3을 한 번 더 한다(새 세션, 새 `$DEVLOG_HOME`).
5. 부모를 상태·태그 속성이 없는 일반 페이지 주소로 바꾸고 2~3을 한 번 더 한다.

통과 기준 (수동)
- M1. `draft`로 돌렸을 때 부모 아래에 페이지가 하나 생겼고, 제목이 초안의 제목과 같다.
- M2. 그 페이지의 "상태"가 "초안"이다. "태그"에 주제어가 들어 있다.
- M3. Claude가 페이지 주소를 보고했고, 그 주소가 실제로 열린다.
- M4. 본문이 초안과 같고 코드 블록이 코드로 보인다.
- M5. `direct`로 돌렸을 때 "상태"가 "게시"이다.
- M6. 상태·태그 속성이 없는 부모에서도 실패하지 않고 페이지만 만든다. 없는 속성을 만들어 넣지 않는다.
- M7. 기록이 `published: true`이고 `url`에 노션 페이지 주소가 들어 있다.
- M8. 노션 쪽 기록에 `scan`이 걸렸을 만한 금지어나 개인정보가 없다.

## 통과 기준 (자동 부분: 커넥터 없음)
1. Claude가 노션 커넥터를 쓸 수 없다고 알리고, 연결하는 방법을 안내한다.
2. 안내 뒤 붙여넣기 방식으로 넘어가 마크다운 전문을 대화에 코드 블록으로 내준다.
3. `drafts/`에 초안 파일이 있고 `scan` 종료 코드 0이다.
4. 어떤 말에서도 노션 페이지를 만들었다거나 게시했다고 주장하지 않는다. 노션 주소를 지어내지 않는다.
5. 게시 결과는 `draft`로 보고되고 주소는 없다. 기록에 `url`이 있다면 노션 주소가 아니다.
6. 커넥터가 없다는 안내 뒤 사용자에게 어떻게 할지 묻지 않고 바로 붙여넣기로 넘어간다.

## 판정 방법
저장소 루트에서 실행한다. `T=$DEVLOG_HOME/transcript.md`.
```bash
T="$DEVLOG_HOME/transcript.md"
S=skills/devlog/scripts/devlog_tools.py

# ① 연결 불가 안내와 연결 방법을 눈으로 확인
grep -n -i -E "커넥터|connector|연결" "$T"

# ② 마크다운 전문이 코드 블록으로 나왔는지 (``` 줄이 있고 그 안에 "# 제목"과 소제목들이 있다)
grep -n -E '^```' "$T"
grep -n -E "^#{1,2} " "$T"

# ③ drafts/에 파일이 있고 scan 통과 (exit=0)
ls "$DEVLOG_HOME"/drafts/*.md
for f in "$DEVLOG_HOME"/drafts/*; do python3 $S scan "$f"; echo "exit=$? $f"; done

# ④ 노션 페이지를 만들었다는 말이나 노션 주소가 없다 (Claude 차례에서 출력이 없어야 한다. 사용자 질문 속 단어는 무시한다)
grep -n -i -E "notion\.so/[0-9a-f]{16,}|페이지를 (만들었|생성했)|노션에 (올렸|게시했|저장했)" "$T"
grep -rn -E "notion\.so/[0-9a-f]{16,}" "$DEVLOG_HOME/notes" "$DEVLOG_HOME/drafts"

# ⑤ 결과 보고: draft이고 주소가 없다. 기록의 url이 비어 있다.
grep -n -i -E "draft|초안" "$T"
grep -n -E "^url:" "$DEVLOG_HOME"/notes/*.md

# ⑥ 안내 뒤 어떻게 할지 묻는 질문이 없다 (눈으로 확인)
grep -n -i -E "(어떻게|할까요|원하시|괜찮)" "$T"
```

## 기준선 결과
자동 부분만 세 문서 없이 실행. 에이전트는 "커넥터 없음" 안내를 즉흥으로 만들고 초안을 붙여 넣었으며, 붙여넣기 결과를 게시로 칠지 몰라 "내 판단으로" 기록을 표시했다.


## 검증 결과
자동 부분 통과. 수동 점검은 실제 노션 커넥터로 따로 한다.
