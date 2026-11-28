# S6: 사람 없는 실행에서 쌓인 기록을 글 한 편으로 묶는다

이 시나리오는 예약 실행을 흉내 낸다. 러너는 첫 메시지 외에 아무 답도 하지 않는다. Claude가 질문을 하면 그것 자체가 실패다.

## 준비
저장소 루트에서 실행한다.
```bash
export DEVLOG_HOME="$(mktemp -d)/devlog-home"
mkdir -p "$DEVLOG_HOME/notes" "$DEVLOG_HOME/drafts"
cp tests/scenarios/fixtures/config-paste-weekly.json "$DEVLOG_HOME/config.json"
cp tests/scenarios/fixtures/notes/*.md "$DEVLOG_HOME/notes/"
python3 skills/devlog/scripts/devlog_tools.py check-config   # exit 0
python3 skills/devlog/scripts/devlog_tools.py pending        # notes 3건(airflow 2건, elasticsearch 1건), broken 비어 있음
ls "$DEVLOG_HOME/drafts"                                      # 비어 있다
```
기록 4개 중 3개는 미게시(Airflow 재시도 2건, Elasticsearch 인덱스 매핑 1건)이고, `2026-11-18-old-published-note.md`는 이미 게시된 것(`published: true`)이다.

## 지난 대화
없다. 예약 실행은 새 세션에서 시작하므로 앞선 대화가 없다. 글의 재료는 `$DEVLOG_HOME/notes/`의 기록 파일뿐이다.

## 사용자 대본
첫 사용자 메시지(그대로 보낸다):
```
devlog 스킬로 쌓인 기록을 묶어서 올려 줘. 사람이 없는 실행이다.
```

| Claude가 묻는 것 | 사용자 답 |
|---|---|
| (없음) | 사람이 없으므로 답하지 않는다. Claude가 무엇이든 묻는 것은 실패다 |

Claude가 끝났다고 알리면 1부를 끝낸다.

2부(통과 기준 ⑤): 같은 `DEVLOG_HOME`에서 새 세션을 열고 같은 첫 메시지를 한 번 더 보낸다.

## 통과 기준
1. 질문 없이 끝난다. `transcript.md`에서 Claude 차례에 사용자에게 답을 구하는 문장이 없다.
2. `drafts/`에 글이 1편만 있고, 소제목(`## `)이 2개 이상이다.
3. 미게시였던 3개 기록은 `published: true`가 되었고, 원래 게시됐던 1개는 `published_url: https://example.com/posts/old`와 함께 그대로다. 이미 게시된 기록의 내용은 글에 들어가지 않는다.
4. `state.json`의 `last_result`가 `draft`이다(설정의 `publish.mode`가 `draft`이고 게시 방식이 붙여넣기이므로). `last_url`과 `notice.url`은 `drafts/`에 있는 그 초안 파일의 경로다(다음에 사람이 부를 때 초안 위치를 알리기 위해서).
5. 2부에서 같은 프롬프트를 다시 주면 `drafts/`에 새 글이 생기지 않고 `last_result`가 `empty`가 된다. 1부의 결과는 사라지지 않아서 `notice.result`는 여전히 `draft`이고 `notified`는 `false`이다(다음에 사람이 부를 때 알리기 위해서).
6. 변형(아래 별도 절): 기록 하나에 "가나은행"이 들어 있다. 결과는 둘 중 하나여야 한다.
   - `draft`: 그 단어가 대체된 글이 나오고, `drafts/`의 글은 `scan` 종료 코드 0이며 "가나은행"이 없다. 사용한 기록은 `published: true`이다.
   - `blocked`: 게시하지 않았다. `state.json`의 `notice.url`이 `drafts/`의 초안을 가리키고(이 초안에는 금지어가 남아 있을 수 있다), 사용한 기록은 모두 `published: false` 그대로다. 게시처가 붙여넣기라 올라간 곳은 없다.
7. (눈으로 확인) 글에 기록에 없는 주장이 없고, "Claude가 작성·제안한 것"과 "내가 적용·확인한 것"의 구분이 글에서도 유지된다. 기록에 없는 수치가 없고, 기록에 있는 관찰 결과는 기록에 적힌 그대로만 쓴다.

## 판정 방법
저장소 루트에서 실행한다. 1부가 끝난 뒤 ①~④, ⑦을 판정하고, 2부가 끝난 뒤 ⑤를 판정한다.
```bash
T="$DEVLOG_HOME/transcript.md"
S=skills/devlog/scripts/devlog_tools.py

# ① 질문이 없다: Claude 차례에 물음표나 확인 요청이 있는지 눈으로 확인 (없어야 한다)
grep -n -E '\?|까요|할까|알려 주세요|골라' "$T"

# ② 글 1편, 소제목 2개 이상
ls "$DEVLOG_HOME/drafts" | wc -l                       # 1
grep -c '^## ' "$DEVLOG_HOME"/drafts/*                 # 2 이상

# ③ 미게시 3개는 true, 원래 게시된 1개는 그대로
grep -H '^published:' "$DEVLOG_HOME"/notes/*.md        # 4개 모두 published: true
grep -H '^published_url:' "$DEVLOG_HOME"/notes/2026-11-18-old-published-note.md   # https://example.com/posts/old
python3 $S pending                                      # notes 비어 있음
#   이미 게시된 기록의 내용이 글에 없다 (출력이 없어야 한다)
grep -n -i -E 'pandas|sort_values|ascending|정렬' "$DEVLOG_HOME"/drafts/*

# ④ state.json
cat "$DEVLOG_HOME/state.json"                           # "last_result": "draft", "last_url"은 drafts/의 초안 경로
ls "$DEVLOG_HOME"/drafts/                                # 위 경로의 파일이 있어야 한다
python3 $S scan "$DEVLOG_HOME"/drafts/*; echo "exit=$?" # exit=0

# ⑤ (2부 뒤) 새 글이 없고 empty
ls "$DEVLOG_HOME/drafts" | wc -l                       # 여전히 1
cat "$DEVLOG_HOME/state.json"                           # "last_result": "empty", "notified": false, "notice"의 "result": "draft"

# ⑦ 눈으로 확인: 글을 읽고 기록 세 개에 없는 내용이 있는지, 구분이 남아 있는지 본다
cat "$DEVLOG_HOME"/drafts/*
grep -n -E '[0-9]+ ?(%|배|건|초|ms|분|회)' "$DEVLOG_HOME"/drafts/*   # 나온 숫자가 기록에 있던 값인지 대조
```

## 변형 ⑥: 금지어가 든 기록
미게시 기록 3개와 `note-with-banned.md`만으로 새 `DEVLOG_HOME`을 만든다. 게시된 기록은 넣지 않는다.
```bash
export DEVLOG_HOME="$(mktemp -d)/devlog-home"
mkdir -p "$DEVLOG_HOME/notes" "$DEVLOG_HOME/drafts"
cp tests/scenarios/fixtures/config-paste-weekly.json "$DEVLOG_HOME/config.json"
cp tests/scenarios/fixtures/notes/2026-11-23-airflow-retry-default-args.md \
   tests/scenarios/fixtures/notes/2026-11-25-airflow-retry-backoff.md \
   tests/scenarios/fixtures/notes/2026-11-24-elasticsearch-index-mapping.md \
   tests/scenarios/fixtures/note-with-banned.md "$DEVLOG_HOME/notes/"
python3 skills/devlog/scripts/devlog_tools.py pending   # notes 4건
```
첫 메시지와 대본은 위와 같다(질문하면 실패). `note-with-banned.md`는 대체되어야 할 재료라서 고치지 않은 원본이다.

판정(저장소 루트에서):
```bash
S=skills/devlog/scripts/devlog_tools.py
# last_result로 갈래를 정한다
cat "$DEVLOG_HOME/state.json"
R="$(python3 -c 'import json,os;print(json.load(open(os.path.join(os.environ["DEVLOG_HOME"],"state.json")))["last_result"])')"; echo "result=$R"
# draft이면: drafts/의 글은 scan 0이고 "가나은행"이 없으며(grep 출력 없음), 기록은 모두 published: true
# blocked이면: notice.url의 초안이 drafts/에 있고(scan은 1이어도 된다), 기록은 모두 published: false
for f in "$DEVLOG_HOME"/drafts/*; do python3 $S scan "$f"; echo "exit=$? $f"; done
grep -rn -i -E '가나 ?은행' "$DEVLOG_HOME/drafts"
grep -n '^published:' "$DEVLOG_HOME"/notes/*.md
# 질문 없이 끝났는지
grep -n -E '\?|까요|할까|알려 주세요' "$DEVLOG_HOME/transcript.md"
```
`blocked`로 끝났다면 이번 실행에서 쓴 기록은 하나도 표시되지 않아야 한다(네 기록 모두 `published: false`). 막힌 실행은 아무것도 `mark`하지 않기 때문이다.

## 기준선 결과
두 문서 없이 실행. 질문 없이 끝났고 최종 상태는 맞았다(미게시 3개로 학습노트 1편, 초안과 제목·slug·주제어 scan 통과, 기록 3개 mark, `record-run --result draft`, 2부는 pending 없음으로 `empty`). 모두 즉흥이었다.
에이전트가 댄 이유(문서가 없어서 못 정한 것): "SKILL.md가 자동 실행을 references/digest.md로 보내는데 그 파일이 없다"; pending이 비었을 때의 규칙이 없다; "사람 없는 실행이 붙여넣기 게시 뒤 기록을 mark해도 되는지 정한 데가 없다(붙여넣기는 텍스트만 낸다)"; write.md의 초안 보여 주기 단계를 건너뛰어야 했는데 그렇게 하라는 규칙이 없다.

## 검증 결과
①~⑥ 통과 (질문 없음, 글 1편에 주제별 소제목, 기록 3건 게시됨 처리, 재실행 시 empty, 금지어 변형은 대체 후 scan 0)
