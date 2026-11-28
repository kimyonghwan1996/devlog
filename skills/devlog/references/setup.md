# 첫 설정과 재설정

스킬을 처음 부르면 설정부터 한다. 설정은 `~/.devlog/config.json`(또는 `$DEVLOG_HOME/config.json`)에 저장한다. 스크립트는 SKILL.md에 적은 대로 절대 경로로 부른다(`python3 <스킬 폴더 절대 경로>/scripts/devlog_tools.py <명령>`, 이 문서에서는 `devlog_tools.py <명령>`으로 줄여 쓴다).

## 지킬 규칙

- 설정이 유효해지기 전에는 글, 초안, 기록을 만들지 않는다. 사용자가 "이 대화 포스팅해 줘"라고 해서 불렀어도 첫 응답은 설정 질문이다. 대외비 설정 없이 쓴 글에는 회사 정보가 그대로 담겨 공개될 수 있다. 원래 요청은 설정이 끝난 뒤에 이어서 한다.
- 질문은 한 번에 하나다. 한 차례에 질문 하나만 하고 답을 받은 뒤 다음으로 간다. 여러 개를 묶어 물으면 답이 빠지고 섞인다. 사용자가 여러 항목을 한꺼번에 답하면 받아 두고, 아직 안 물은 항목은 순서대로 하나씩 확인한다.
- 질문 순서는 1번부터 9번이다(0번은 자동). 순서를 바꾸거나 합치지 않는다.
- `config.json`은 9번에서 확정을 받은 뒤에만 쓴다. 도중에는 답을 대화 안에 들고 있기만 한다. 확정 전에 파일이 있으면 중간 상태가 유효한 설정처럼 쓰인다.
- 6번(대외비)은 건너뛸 수 없다. 사용자가 "넘어가자", "나중에"라고 해도 건너뛰지 않고, 왜 필요한지 한 문장으로 말한 뒤 다시 묻는다. 숨길 단어가 없는 사람은 "없음"이라고 직접 답해야 한다.

## 0. 환경 점검 (자동, 질문 아님)

아래를 확인하고 결과를 한 번에 표로 보여 준다. 같은 응답 끝에 1번 질문을 이어서 묻는다. "이대로 진행할까요?" 같은 별도 확인은 하지 않는다.

| 항목 | 확인 방법 | 없을 때 |
|---|---|---|
| 운영체제 | `uname -s`(Windows는 `ver`) | 알 수 없으면 사용자에게 한 번 묻는다 |
| `python3` | `python3 --version`(Windows는 `python --version`, 안 되면 `py --version`)을 실제로 돌린다. 명령이 있어도 실패하면(Windows 스토어 바로가기 등) 없는 것으로 본다 | 스크립트를 못 쓴다. 사람이 있을 때는 수동 방식(설정은 아래 키 표와 직접 대조, 검사는 `references/redact.md`의 "파이썬이 없을 때")으로 쓸 수 있고, 예약 실행은 할 수 없어 8번은 묻지 않고 주기 `none`, 방식 `manual`로 저장한다고 알린다. Python 3.9 이상을 설치하면 예약과 기계 검사를 쓸 수 있다고 덧붙인다 |
| `git` | `git --version` | GitHub 게시는 MCP가 있을 때만 가능하다고 알린다 |
| `gh` | `gh --version`, 있으면 `gh auth status` | 로그인이 안 되어 있으면 `gh auth login`을 안내한다 |
| 연결된 MCP | 현재 사용할 수 있는 도구 목록에서 GitHub, 노션 항목을 찾는다 | 필요한 MCP가 없으면 연결 방법을 안내한다. GitHub는 `git`과 `gh`가 있으면 그것으로 진행한다 |
| `claude` 명령 | `command -v claude`(Windows는 `where claude`) | 없으면 8번의 `os` 방식은 "터미널용 Claude Code 설치 필요"로 표시한다 |
| 로컬 예약 작업 | 이 세션이 이 컴퓨터의 Claude 데스크톱 앱에서 돌고 있고, 로컬 예약 작업을 만드는 도구가 있는지 본다. 클라우드나 웹 세션의 예약 도구는 세지 않는다(클라우드 작업은 `~/.devlog/`를 읽을 수 없다). 확실하지 않으면 "이 컴퓨터의 데스크톱 앱에서 쓰고 계신가요?"라고 묻는다 | 없으면 8번의 `claude` 방식은 "이 컴퓨터의 데스크톱 앱에서만 가능"으로 표시한다 |

## 1. 게시처

질문: "어디에 올릴까요? GitHub 블로그 / 노션 / 그 외(붙여넣기용으로만 정리)"

| 답 | `publisher.type` |
|---|---|
| GitHub 블로그 | `github` |
| 노션 | `notion` |
| 그 외 | `paste` |

- GitHub: 이어서 레포 이름(`owner/repo`), 로컬 경로, 글 폴더를 한 번에 하나씩 묻는다. `publisher.github.repo`, `.path`, `.posts_dir`를 채운다. 글 폴더는 모르면 블로그 종류에서 추정해 제안한다(Jekyll `_posts`, Hugo `content/posts`, Astro `src/content/blog`).
- 노션: 올릴 페이지나 데이터베이스 주소를 묻는다. `publisher.notion.parent`.
- 그 외: 추가 질문 없이 2번으로 간다.

### GitHub 글 형식 파악 (`publisher.github.format`)

경로의 `posts_dir`에서 최근 글 3편을 읽어 머리말에 쓰는 키(`front_matter`)와 파일 이름 규칙(`filename`)을 채운다. 글이 없으면 블로그 루트에서 설정 파일로 종류를 가려 기본 형식을 쓴다.

| 발견한 파일 | 종류 | `front_matter` | `filename` |
|---|---|---|---|
| `_config.yml` | Jekyll | `title, date, categories, tags` | `YYYY-MM-DD-slug.md` |
| `hugo.toml`(또는 `config.toml`) | Hugo | `title, date, tags, draft` | `slug.md` |
| `astro.config.*` | Astro | `title, pubDate, description, tags` | `slug.md` |

셋 다 없고 글도 없으면 사용자에게 어떤 블로그인지 한 번 묻는다. 결과는 9번에서 다른 값과 함께 보여 준다.

## 2. 직종

질문: "어떤 일을 하시나요?" 답을 그대로 `owner.job`에 저장한다. 글의 관점과 용어에 쓴다.

## 3. 기본 글 종류

질문: "주로 무엇을 쓰나요? 학습노트 / 경력 기술 / 둘 다"

| 답 | `writing.default_type` |
|---|---|
| 학습노트 | `study` |
| 경력 기술 | `career` |
| 둘 다 | `ask` (글을 쓸 때마다 묻는다) |

## 4. 독자와 말투

두 번에 나눠 묻는다. 먼저 "누가 읽나요?"(`writing.reader`, 예: 동료 개발자), 그다음 "말투는 어떻게 할까요?"(`writing.tone`, 예: "~다", "~습니다")를 묻는다. 답은 그대로 저장한다.

## 5. 글 형식

한 번에 하나씩 묻는다.

1. "길이는 어느 정도로 할까요? 짧게 / 보통 / 길게" → `writing.length`: 짧게 `short`, 보통 `medium`, 길게 `long`.
2. "코드를 글에 넣을까요?" → `writing.include_code`: 포함 `true`, 빼기 `false`.
3. "카테고리와 태그에 정해 둔 규칙이 있나요? 없으면 '없음'." → `writing.taxonomy`에 자유 문장으로 저장한다(예: "카테고리는 학습·경력 중 하나, 태그는 소문자 영어"). 게시처가 GitHub이고 1번에서 읽은 기존 글에 뚜렷한 규칙이 보이면 그것을 기본 답으로 제안하고 맞는지 묻는다. 답이 "없음"이나 "알아서 해 줘"처럼 규칙이 아니면 키를 저장하지 않는다. 그 말을 규칙으로 저장하면 글을 쓸 때 규칙처럼 읽히기 때문이다.

## 6. 대외비 (건너뛸 수 없음)

네 번에 나눠 묻는다. 순서대로 하나씩 묻는다.

1. 금지어: "글에 들어가면 안 되는 단어(회사, 고객사, 프로젝트, 사람 이름 등)를 알려 주세요. 쉼표로 구분해 주세요. 숨길 단어가 없으면 '없음'이라고 답해 주세요." 단어는 `confidentiality.banned_terms`에 쉼표로 쪼개 공백을 다듬은 목록으로 저장하고, "없음"이면 `[]`이다. "없음"은 금지어만 비운다. 기본 보호 규칙(3번)은 따로 묻고, 이 답으로 바꾸지 않는다.
   - 영문과 숫자로만 된 네 글자 이상의 단어가 있으면(예: "LINE", "Meta") 한 번 설명하고 묻는다. "영문 금지어는 다른 단어 안에 들어 있어도 걸립니다. 예를 들어 'LINE'은 'pipeline'에서도 걸려 그 글의 게시가 막힙니다. 따로 쓰인 단어일 때만 걸리게 할 금지어가 있나요? 없으면 '없음'." 사용자가 고른 단어만 `confidentiality.whole_word_terms`에 넣는다(금지어 목록에 쓴 것과 같은 철자로). 그 단어는 앞뒤에 다른 영문자나 숫자가 붙지 않은 곳에서만 걸리고, 띄어쓰기나 하이픈으로 나뉜 형태는 여전히 걸린다. 대신 다른 글자에 바로 붙여 쓴 형태(예: `LinePay`)는 놓치므로, 회사나 프로젝트의 고유한 이름에는 권하지 않는다고 함께 알린다. 한글이 든 금지어에는 이 설정을 쓸 수 없다. "없음"이면 키를 넣지 않는다.
   - 두 글자 이하인 단어가 있으면 그 단어마다 한 번 확인한다. 짧은 단어는 뜻하지 않은 곳에서 걸려 게시가 자주 막힐 수 있어서다. 영문과 숫자로만 된 단어(예: 영문 약자)는 "이 단어는 앞뒤에 다른 영문자나 숫자가 붙지 않고 따로 쓰인 곳이면 어디서든 걸립니다. 그대로 둘까요?", 한글이 든 단어는 "이 단어는 다른 단어 안에 들어 있어도 걸립니다. 그대로 둘까요?"라고 묻는다. 빼라고 하면 목록에서 뺀다.
2. 대체 표현(1번에 단어가 있을 때만): "숨긴 단어를 대신 어떻게 쓸까요? `원래 단어→대체 표현` 형태로 알려 주세요. 없으면 '없음'." → `confidentiality.replacements`. 답이 없거나 금지어가 없으면 빈 객체 `{}`.
3. 기본 보호 규칙: "기본 보호 규칙을 켤까요? 키, 내부 주소, 이메일, 전화번호를 자동으로 찾고, 실명과 보안 취약점 세부 내용은 Claude가 읽어서 가립니다. 켜 두기를 권합니다." → `confidentiality.default_rules`: 켬 `true`, 끔 `false`.
4. 검사 예외: "검사가 무시해도 되는 값이 있나요? 예: 블로그에 공개해 둔 내 이메일. 없으면 '없음'." → `confidentiality.allow`에 정확한 문자열 목록으로 저장한다. "없음"이면 `[]`. 금지어는 예외에 넣지 않는다. 예외는 키, 주소, 이메일, 전화번호 검사에만 적용되고, 금지어는 예외에 있어도 항상 걸리기 때문이다. 금지어를 쓰고 싶으면 1번에서 빼게 한다.

그다음 `confidentiality.mode`를 정한다.

- 금지어가 하나 이상이거나 기본 보호 규칙이 켜져 있으면 `restricted`다.
- 금지어가 없고 기본 보호 규칙도 끈 경우에만("제한 없음") "회사 정보가 그대로 공개될 수 있고, 기계 검사가 아무것도 막지 않습니다. 그래도 제한 없이 진행할까요?"를 한 번 더 묻는다. 명시적으로 긍정할 때만 `mode: "none"`으로 저장한다(`banned_terms`는 `[]`, `default_rules`는 `false`). 그렇지 않으면 6번의 1부터 다시 묻는다.

사용자가 6번을 넘어가자고 하면: "이 질문은 건너뛸 수 없습니다. 답이 없으면 글을 쓸 때 회사 정보가 그대로 공개될 수 있어요. 숨길 단어가 있나요? 없다면 '없음'이라고 답해 주세요."라고 말하고 다시 묻는다.

## 7. 게시 방식

질문: "글이 완성되면 초안으로 두고 확인 후 올릴까요, 바로 올릴까요?"

| 답 | `publish.mode` |
|---|---|
| 초안 | `draft` |
| 바로 게시 | `direct` |

## 8. 주기와 예약 방식

0번 점검에서 파이썬이 없었으면 이 질문을 하지 않는다. 주기 `none`, 방식 `manual`로 정하고 "파이썬이 없어 예약 실행은 쓸 수 없고, 쌓인 기록은 직접 부를 때 묶는다"고 알린다.

질문 1: "정기적으로 쌓인 기록을 묶어 올릴까요? 안 함 / 매일 / 매주 / 매월"

| 답 | `schedule.cadence` | 추가로 묻는 것 |
|---|---|---|
| 안 함 | `none` | 없음. `runner`는 묻지 않고 `manual`로 저장한다. `day`, `day_of_month`, `time`은 저장하지 않는다 |
| 매일 | `daily` | 시각 |
| 매주 | `weekly` | 요일, 시각 |
| 매월 | `monthly` | 날짜(1~31), 시각 |

- 요일은 `mon tue wed thu fri sat sun`으로 저장한다(월요일 `mon`, 금요일 `fri`). 시각은 `HH:MM` 24시간제 문자열이다(예: `"18:00"`). 날짜는 `schedule.day_of_month`.
- 이 항목들도 한 번에 하나씩 묻는다.

질문 2(주기를 골랐을 때만): "예약은 어떤 방식으로 할까요?" 0번 결과로 고를 수 있는 것만 보여 준다.

| 답 | `schedule.runner` | 조건 |
|---|---|---|
| Claude 예약 작업 | `claude` | 이 컴퓨터의 Claude 데스크톱 앱에서 만드는 로컬 예약 작업이다. 0번 점검에서 가능하다고 나온 때만 고를 수 있다. 불가능한데 사용자가 고르면 이유를 설명하고 다시 묻는다. 이 경우 `claude`를 저장하지 않는다 |
| 컴퓨터 예약(cron, 작업 스케줄러) | `os` | 0번 점검에서 `claude` 명령이 있고 게시처가 노션이 아닐 때만 고를 수 있다. `claude` 명령이 없으면 "터미널용 Claude Code 설치 필요", 게시처가 노션이면 "노션은 쓸 수 없음: 명령줄 실행에서는 커넥터를 쓸 수 없다. Claude 예약 작업이나 수동을 고르세요"로 보여 준다. 사용자가 고르면 이유를 설명하고 다시 묻는다. 이 경우 `os`를 저장하지 않는다 |
| 수동(직접 부를 때만) | `manual` | 항상 가능 |

## 9. 확정

모은 값 전체를 표로 보여 준다(게시처, 직종, 글 종류, 독자, 말투, 길이, 코드, 카테고리·태그 규칙(`taxonomy`, 없으면 "없음"), 금지어, 따로 쓰인 단어일 때만 거는 금지어(`whole_word_terms`, 없으면 "없음"), 대체 표현, 기본 보호 규칙, 검사 예외(`allow`), 게시 방식, 주기와 방식). 그리고 "이대로 저장할까요?"라고 묻는다. 고칠 항목을 말하면 그 항목만 다시 묻고 표를 다시 보여 준다.

긍정을 받은 뒤에만 `config.json`을 쓴다. 폴더가 없으면 만든다. 기존 파일이 깨져 있어 다시 설정하는 경우에는 쓰기 전에 기존 파일을 `config.json.bak`으로 복사한다. 기존 설정이 있었다면 쓰기 전에 그 `schedule` 값(변경 전 값)을 대화에 적어 둔다. 예약을 지울 때 어느 방식으로 등록했는지 알아야 하는데, 파일을 쓰고 나면 사라지기 때문이다. 저장 후:

1. `devlog_tools.py check-config`를 돌려 종료 코드 0인지 확인한다. 아니면 `errors`의 키를 고쳐 다시 확인한다. 파이썬이 없으면 아래 키 표와 직접 대조한다.
2. 주기가 `none`이 아니고 처음 설정했거나 주기·방식이 바뀌었으면 `devlog_tools.py record-run --result empty`를 한 번 돌린다. 기준 시각을 지금으로 두어, 예약이 생기기 전의 날짜를 밀린 실행으로 묻지 않게 하기 위해서다.
3. 처음 설정에서 주기가 `none`이 아니거나, 재설정에서 주기·방식이 바뀌었으면 `references/schedule.md`로 가서 예약을 등록하거나 고친다. 변경 전 `schedule` 값이 있으면 함께 넘긴다.
4. 마지막으로 묻는다: "작업이 끝나면 Claude가 먼저 기록할지 묻게 할까요?" 동의하면 사용자 지침 파일 `~/.claude/CLAUDE.md`에 넣을 아래 한 줄을 보여 주고, 먼저 파일에 같은 줄이 이미 있는지 확인하고, 있으면 묻지 않고 넘어간다. 없을 때만 한 번 더 동의를 받은 뒤 파일 끝에 추가한다. 거절하면 아무것도 쓰지 않는다.

   `작업을 마칠 때 devlog 스킬로 기록을 남길지 한 번 물어본다.`
5. 설정이 끝났으니 사용자가 처음 이 스킬을 부른 이유(원래 요청)로 돌아가 `SKILL.md`의 분기대로 이어서 한다.

## 재설정

"설정 바꿔 줘"로 불리면 `config.json`을 읽어 현재 값을 표로 보여 주고(9번의 항목 전부, `taxonomy`, `allow`, `whole_word_terms` 포함) "어느 항목을 바꿀까요?"를 묻는다. 바꿀 항목에 해당하는 질문만 진행한다. 게시처를 노션으로 바꾸는데 방식이 `os`이면 8번의 질문 2도 다시 묻는다(노션은 `os` 방식을 쓸 수 없다). 6번을 다시 묻는 경우에도 "제한 없음" 확인 규칙과 두 글자 이하 단어 확인은 같다. 바꾼 뒤 변경 전후를 보여 주고 확정을 받은 뒤 저장한다. 저장 직전과 직후에 할 일은 9번과 같다: 쓰기 전에 변경 전 `schedule` 값을 적어 두고, 쓴 뒤 `check-config`를 확인하고, 주기·방식이 바뀌었으면 `record-run --result empty`를 돌린 뒤 `references/schedule.md`로 간다.

`check-config`가 종료 코드 1을 낸 경우에도 같은 방식으로, `errors`에 나온 키에 해당하는 질문만 진행한다.

## 설정 키 표

| 키 | 허용 값 | 필수 조건 | 질문 |
|---|---|---|---|
| `owner.job` | 비어 있지 않은 문자열 | 항상 | 2 |
| `publisher.type` | `github` \| `notion` \| `paste` | 항상 | 1 |
| `publisher.github.repo`, `.path`, `.posts_dir` | 문자열 | `type`이 `github`일 때 | 1 |
| `publisher.github.format.front_matter` | 문자열 목록 | 선택 | 1 (기존 글에서 파악) |
| `publisher.github.format.filename` | 문자열 | 선택 | 1 (기존 글에서 파악) |
| `publisher.notion.parent` | 문자열 | `type`이 `notion`일 때 | 1 |
| `writing.default_type` | `study` \| `career` \| `ask` | 항상 | 3 |
| `writing.reader`, `writing.tone` | 비어 있지 않은 문자열 | 항상 | 4 |
| `writing.length` | `short` \| `medium` \| `long` | 항상 | 5 |
| `writing.include_code` | `true` \| `false` | 항상 | 5 |
| `writing.taxonomy` | 비어 있지 않은 문자열(자유 문장) | 선택 | 5 |
| `confidentiality.mode` | `restricted` \| `none` | 항상(필수) | 6 |
| `confidentiality.banned_terms`, `.allow` | 문자열 목록 | 선택 | 6 |
| `confidentiality.whole_word_terms` | 문자열 목록. 금지어 중 따로 쓰인 단어일 때만 걸리게 할 영문·숫자 단어 | 선택 | 6 |
| `confidentiality.replacements` | 문자열→문자열 객체 | 선택 | 6 |
| `confidentiality.default_rules` | `true` \| `false` | 항상 | 6 |
| `publish.mode` | `draft` \| `direct` | 항상 | 7 |
| `schedule.cadence` | `none` \| `daily` \| `weekly` \| `monthly` | 항상 | 8 |
| `schedule.day` | `mon` ~ `sun` | `cadence`가 `weekly`일 때 | 8 |
| `schedule.day_of_month` | 1~31 | `cadence`가 `monthly`일 때 | 8 |
| `schedule.time` | `HH:MM` | `cadence`가 `none`이 아닐 때 | 8 |
| `schedule.runner` | `claude` \| `os` \| `manual` | 항상 | 8 |

## 완성된 설정 예시

```json
{
  "owner": {"job": "백엔드 개발자"},
  "publisher": {
    "type": "github",
    "github": {
      "repo": "honggildong/honggildong.github.io",
      "path": "~/blog/honggildong.github.io",
      "posts_dir": "_posts",
      "format": {
        "front_matter": ["title", "date", "categories", "tags"],
        "filename": "YYYY-MM-DD-slug.md"
      }
    },
    "notion": {"parent": "<페이지 또는 데이터베이스 주소>"}
  },
  "writing": {
    "default_type": "study",
    "reader": "동료 개발자",
    "tone": "~다",
    "length": "medium",
    "include_code": true,
    "taxonomy": "카테고리는 학습·경력 중 하나, 태그는 소문자 영어"
  },
  "confidentiality": {
    "mode": "restricted",
    "banned_terms": ["가나은행", "ABC시스템"],
    "allow": [],
    "whole_word_terms": [],
    "replacements": {"가나은행": "금융권 고객사"},
    "default_rules": true
  },
  "publish": {"mode": "draft"},
  "schedule": {
    "cadence": "weekly",
    "day": "fri",
    "day_of_month": 1,
    "time": "18:00",
    "runner": "claude"
  }
}
```

게시처가 `paste`이면 `publisher`에는 `"type": "paste"`만 둔다. 주기가 `none`이면 `schedule`은 `{"cadence": "none", "runner": "manual"}`이다.
