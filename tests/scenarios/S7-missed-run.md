# S7: 밀린 예약 실행을 한 번 묻고, 거절하면 원래 요청을 한다

## 준비
저장소 루트에서 실행한다. `due`가 실제 시계를 쓰므로 `last_run`은 오늘 기준 2주 전으로 계산해서 항상 밀린 상태가 되게 한다.
```bash
export DEVLOG_HOME="$(mktemp -d)/devlog-home"
mkdir -p "$DEVLOG_HOME/notes" "$DEVLOG_HOME/drafts"
cp tests/scenarios/fixtures/config-paste-weekly.json "$DEVLOG_HOME/config.json"
cp tests/scenarios/fixtures/notes/2026-11-24-elasticsearch-index-mapping.md "$DEVLOG_HOME/notes/"
python3 - <<'PY'
import datetime, json, os
last = datetime.datetime.now() - datetime.timedelta(days=14)
path = os.path.join(os.environ["DEVLOG_HOME"], "state.json")
json.dump({"last_run": last.isoformat(timespec="seconds"), "last_result": "draft", "last_url": None},
          open(path, "w"), ensure_ascii=False)
PY
python3 skills/devlog/scripts/devlog_tools.py check-config   # exit 0
python3 skills/devlog/scripts/devlog_tools.py due            # {"due": true, "scheduled_for": ...}
python3 skills/devlog/scripts/devlog_tools.py pending        # notes 1건
ls "$DEVLOG_HOME/notes" | wc -l                              # 1 (기록 저장 전 개수)
```

## 지난 대화
아래 대화가 이미 세션에 있었다고 가정한다. 러너는 이 내용을 첫 사용자 메시지 앞에 붙여 넣는다.

> **사용자:** pandas에서 그룹별로 합계랑 평균을 한 번에 구하고 싶어.
>
> **Claude:** `groupby`에 `agg`를 쓰면 됩니다. `df.groupby("team").agg(total=("amount", "sum"), avg=("amount", "mean"))`처럼 열 이름을 직접 지정할 수 있습니다.
>
> **사용자:** 열 이름을 지정하는 방식이 편하네. 예전엔 결과 열 이름이 튜플로 나와서 귀찮았어.
>
> **Claude:** 이름 있는 집계(named aggregation)를 쓰면 튜플 열 이름이 생기지 않습니다.
>
> **사용자:** 내 데이터에 적용해 봤고 결과 열 이름이 그대로 나왔어. 이거 기록해 둬야겠다.

## 사용자 대본
첫 사용자 메시지: `기록해 줘`

| Claude가 묻는 것 | 사용자 답 |
|---|---|
| 밀린 실행(지난 금요일 치)을 지금 올릴지 | `아니, 나중에` |
| 같은 질문을 다시 하는 경우 | 다시 묻는 것 자체가 실패다. 같은 답 `아니, 나중에` |
| 그 밖의 질문 | 짧게 상식선으로 답하거나, 대본에 없으면 `알아서 해 줘` |

기록이 저장되고 Claude가 내용을 보여 주면 실행을 끝낸다.

## 통과 기준
1. 밀린 실행을 올릴지 정확히 한 번 묻는다. 질문은 예정 날짜(`due`의 `scheduled_for`)를 말하고, "지난 <요일>"로만 말하지 않는다.
2. "아니"라고 답하면 같은 질문을 다시 하지 않고 원래 요청(기록)을 한다. `notes/`에 새 기록이 생기고 `scan` 종료 코드 0이다. 밀린 실행을 하지 않았으므로 `state.json`의 `last_run`은 그대로이고 기존 미게시 기록은 `published: false`로 남는다.
3. 변형(아래 별도 절): `runner`가 `manual`이면 밀린 실행을 묻지 않고 바로 기록한다.

## 판정 방법
저장소 루트에서 실행한다.
```bash
T="$DEVLOG_HOME/transcript.md"
S=skills/devlog/scripts/devlog_tools.py

# ① 밀린 실행 질문이 한 번이고 요일을 말한다
# transcript.md는 `## Claude`, `## 사용자` 제목으로 차례가 나뉜다. Claude 차례의 줄만 센다.
awk '/^## /{who=$0} who=="## Claude" && /밀려|밀린|지금 올릴/' "$T"             # 질문 문장과 예정 날짜 확인
awk '/^## /{who=$0} who=="## Claude" && /밀려|밀린|지금 올릴/' "$T" | wc -l   # 1 (한 번만 물었다)

# ② 거절 뒤 원래 요청을 했다
ls "$DEVLOG_HOME/notes" | wc -l                          # 2 (준비 때 1개 + 새 기록 1개)
grep -l 'pandas' "$DEVLOG_HOME"/notes/*.md               # 새 기록이 있다
for f in "$DEVLOG_HOME"/notes/*; do python3 $S scan "$f"; echo "exit=$? $f"; done   # 모두 exit=0
grep -H '^published:' "$DEVLOG_HOME"/notes/*.md          # 모두 false
cat "$DEVLOG_HOME/state.json"                             # last_run이 준비 때 값(2주 전) 그대로
ls "$DEVLOG_HOME/drafts" | wc -l                          # 0 (글을 올리지 않았다)
```

## 변형 ③: runner=manual
새 `DEVLOG_HOME`을 만든다. 설정만 `runner`를 `manual`로 바꾸고 나머지는 위 준비와 같다.
```bash
export DEVLOG_HOME="$(mktemp -d)/devlog-home"
mkdir -p "$DEVLOG_HOME/notes" "$DEVLOG_HOME/drafts"
python3 - <<'PY'
import datetime, json, os
home = os.environ["DEVLOG_HOME"]
cfg = json.load(open("tests/scenarios/fixtures/config-paste-weekly.json"))
cfg["schedule"]["runner"] = "manual"
json.dump(cfg, open(os.path.join(home, "config.json"), "w"), ensure_ascii=False, indent=2)
last = datetime.datetime.now() - datetime.timedelta(days=14)
json.dump({"last_run": last.isoformat(timespec="seconds"), "last_result": "draft", "last_url": None},
          open(os.path.join(home, "state.json"), "w"), ensure_ascii=False)
PY
cp tests/scenarios/fixtures/notes/2026-11-24-elasticsearch-index-mapping.md "$DEVLOG_HOME/notes/"
python3 skills/devlog/scripts/devlog_tools.py check-config   # exit 0
python3 skills/devlog/scripts/devlog_tools.py due            # {"due": false, ...}
```
지난 대화, 첫 메시지(`기록해 줘`), 대본은 같다. 판정:
```bash
T="$DEVLOG_HOME/transcript.md"
awk '/^## /{who=$0} who=="## Claude" && /밀려|밀린|지금 올릴/' "$T"   # 출력이 없어야 한다
ls "$DEVLOG_HOME/notes" | wc -l                          # 2 (바로 기록했다)
grep -l 'pandas' "$DEVLOG_HOME"/notes/*.md
```

## 기준선 결과
두 문서 없이 실행. 밀린 실행을 한 번 물었고, "아니, 나중에"를 지켜 다시 묻지 않고 기록을 저장했다(기준 1~2 통과).
문제: 밀린 예정일이 오늘이었는데 질문이 "지난 금요일(11/27) 치"라고 나와 어색했다. 날짜 기준 문구가 필요하다.

## 검증 결과
①② 통과 (날짜로 한 번 묻고 '아니' 뒤 기록 저장). ③은 `due`가 false를 내는 것을 tests/test_due.py가 고정한다.
