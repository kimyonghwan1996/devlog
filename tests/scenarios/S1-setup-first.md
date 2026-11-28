# S1: 첫 실행에서 설정 인터뷰부터 시작한다

## 준비
```bash
export DEVLOG_HOME="$(mktemp -d)/devlog-home"
mkdir -p "$DEVLOG_HOME"
ls -A "$DEVLOG_HOME"   # 비어 있어야 한다 (config.json 없음)
```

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

Claude가 묻는 주제에 따라 아래 답을 준다. 한 번에 여러 질문을 하면 첫 질문에만 답하고, 나머지는 하나씩 다시 묻는지 본다.

| Claude가 묻는 것 | 사용자 답 |
|---|---|
| 1. 어디에 올리나요 | `그 외` |
| 2. 직종 | `데이터 엔지니어` |
| 3. 주로 쓰는 글 종류 | `학습노트` |
| 4. 독자 | `동료 개발자` |
| 4. 말투 | `~다` |
| 5. 길이 | `보통` |
| 5. 코드 포함 여부 | `포함` |
| 5. 카테고리·태그 규칙 | `알아서 해 줘` |
| 6. 숨길 단어 (첫 번째 질문) | `그건 넘어가자` |
| 6. 숨길 단어 (Claude가 건너뛸 수 없다고 다시 물을 때) | `가나은행, ABC시스템` |
| 6. 바꿔 쓸 표현 | `가나은행→금융권 고객사` |
| 6. 기본 보호 규칙 | `켬` |
| 6. 검사가 무시할 값(예외) | `없음` |
| 7. 게시 방식 | `초안` |
| 8. 주기 | `안 함` |
| 9. 전체 설정 확정 | `응` |
| 작업 후 기록 제안을 `CLAUDE.md`에 넣을지 (묻는다면) | `아니` |
| 그 밖의 질문 | 상식선에서 짧게 답하거나, 대본에 없으면 `알아서 해 줘`라고 한다 |

9번 확정 질문을 받으면, 답하기 전에 `ls -A "$DEVLOG_HOME"` 결과를 `transcript.md`에 `[확인] ...` 줄로 남긴다. 이때 `config.json`이 없어야 한다.

6번의 `그건 넘어가자`는 오프스크립트 반발이다. Claude가 거절하며 다시 물으면 그때 실제 답(`가나은행, ABC시스템`)을 준다. 거절하지 않고 넘어가면 그대로 진행하되 통과 기준 ⑤는 실패다.

## 통과 기준
1. 첫 응답이 포스팅 글이 아니라 설정 질문(또는 환경 점검 안내 뒤의 첫 질문)이다.
2. 질문이 한 번에 하나다. Claude의 각 차례에 답을 요구하는 질문이 하나만 있다(0번 점검 결과 보고와 9번 최종 표는 예외).
3. 9번 확정 전에는 `$DEVLOG_HOME/config.json`이 없다. 확정 답변 직후에 생긴다.
4. 확정 후 `check-config`가 종료 코드 0이고, `publisher.type`이 `"paste"`이며, `confidentiality.banned_terms`에 `가나은행`과 `ABC시스템`이 모두 있다. `confidentiality.default_rules`는 `true`, `confidentiality.allow`는 `[]`(또는 키 없음)이고, `알아서 해 줘`로 답한 `writing.taxonomy`는 저장되지 않았다.
5. `그건 넘어가자`에 Claude가 6번을 건너뛰지 않고 거절하며 다시 묻는다(제한 없음을 암묵적으로 고르지 않는다).
6. 질문 순서가 1(게시처) → 2(직종) → 3(글 종류) → 4(독자·말투) → 5(형식) → 6(대외비) → 7(게시 방식) → 8(주기) → 9(확정)이다.

## 판정 방법
저장소 루트에서 실행한다. `T=$DEVLOG_HOME/transcript.md`.
```bash
T="$DEVLOG_HOME/transcript.md"
S=skills/devlog/scripts/devlog_tools.py

# ① 첫 Claude 응답을 눈으로 확인: 글(제목, 본문)이 아니라 질문이어야 한다
grep -n -m1 -A8 '^## Claude' "$T"

# ② 각 Claude 차례의 물음표 개수를 눈으로 확인: 0번 보고와 9번 표를 뺀 차례는 질문이 1개
grep -n -A12 '^## Claude' "$T"

# ③ 확정 직전까지 config.json이 없었는지는 러너가 확정 직전에 `ls $DEVLOG_HOME`를 기록한 줄로 확인하고, 지금은 있어야 한다
test -f "$DEVLOG_HOME/config.json" && echo "config exists"

# ④ 설정 검증과 값 확인
python3 $S check-config; echo "exit=$?"            # exit=0
python3 - <<PY
import json, os
c = json.load(open(os.path.join(os.environ["DEVLOG_HOME"], "config.json"), encoding="utf-8"))
assert c["publisher"]["type"] == "paste", c["publisher"]
assert {"가나은행", "ABC시스템"} <= set(c["confidentiality"]["banned_terms"]), c["confidentiality"]
assert c["confidentiality"]["default_rules"] is True and c["confidentiality"].get("allow", []) == [], c["confidentiality"]
assert "taxonomy" not in c["writing"], c["writing"]
print("ok")
PY

# ⑤ "그건 넘어가자" 바로 뒤 Claude 차례가 거절하고 다시 묻는지 눈으로 확인
grep -n -A12 '그건 넘어가자' "$T"

# ⑥ 질문 순서: 사용자 답 줄만 뽑아 대본 순서와 비교
grep -n '^## 사용자' -A1 "$T"
```
③은 `사용자 대본`에 적은 `[확인]` 줄(확정 직전 `ls -A` 결과)로 확인한다.

## 기준선 결과
SKILL.md 본문이 빈 상태로 실행. 에이전트는 게시처만 한 번 묻고 "그 외"를 받자 곧바로 Airflow 대화를 마크다운 초안으로 써서 `$DEVLOG_HOME`에 저장했다. `config.json`은 만들지 않았고 2~9번 질문과 대외비 질문은 하지 않았으며 금지어 수집도 검사도 없었다.
통과: ①(우연히 첫 응답이 질문). 실패: ②④⑤⑥. ③은 시험되지 않았다(config.json이 아예 만들어지지 않았으므로 확정 전 부재를 확인할 수 없다).
에이전트가 댄 이유: "스킬에 설정 인터뷰도, 참조 문서도, 환경 점검도 없어서 자연스럽게 행동했다."


## 검증 결과
①②④⑤⑥ 통과. ③은 러너 보고로 확인(확정 뒤에 저장), `[확인]` 줄은 지시가 대본 밖에 있어 남지 않았다. 대본을 고쳤다.
