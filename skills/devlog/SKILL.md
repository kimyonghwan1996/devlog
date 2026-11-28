---
name: devlog
description: AI와 나눈 대화를 학습노트나 경력 기술 글로 정리해 블로그·노션에 올릴 때 쓴다. "포스팅해 줘", "블로그 글로 써 줘", "기록해 줘", "쌓인 기록 묶어서 올려 줘", "devlog 설정" 같은 요청에 쓴다.
---

# devlog

대화를 블로그 글로 만든다. 이 파일은 어디로 갈지만 정한다. 세부 절차는 `references/`의 문서를 따른다. 사용자 데이터는 `~/.devlog/`(또는 `$DEVLOG_HOME`)에 있다.

스크립트는 이 파일이 있는 폴더(스킬 폴더)의 `scripts/devlog_tools.py`이다. 항상 절대 경로로 부른다: `python3 <스킬 폴더 절대 경로>/scripts/devlog_tools.py <명령>`(Windows는 `python`). 문서에서 `devlog_tools.py <명령>`이라고 쓴 것은 모두 이 모양이다. 예약 실행은 다른 폴더에서 시작하고, 허용 목록도 이 절대 경로로 되어 있기 때문이다.

## 1. 맨 먼저 설정을 확인한다

`devlog_tools.py check-config`를 돌린다. 요청이 무엇이든 이 단계가 먼저다.

- 종료 코드 0: 설정이 유효하다. 2번으로 간다.
- 종료 코드 2(설정 파일 없음): `references/setup.md` 전체를 따른다.
- 종료 코드 1(오류): 출력의 `errors`에 나온 키에 해당하는 질문만 `references/setup.md`에서 골라 진행한다. 키가 비어 있는 오류(`invalid json`, `unreadable`)면 이유를 보여 주고, 사용자가 파일을 직접 고칠지 처음부터 다시 설정할지 묻는다. 말없이 덮어쓰지 않으며, 다시 설정할 때는 먼저 기존 파일을 `config.json.bak`으로 복사한다.

설정이 유효해지기 전에는 글이나 기록을 쓰지 않고, 초안도 만들지 않는다. 대외비 설정 없이 쓴 글에는 회사 정보가 그대로 들어가 공개될 수 있기 때문이다. 사용자가 "그냥 써 줘"라고 해도 설정부터 한다. 설정이 끝나면 처음 요청으로 돌아가 이어서 한다.

## 2. 파이썬이 없을 때

사람이 있는 실행에서는 파이썬이 있는지 실제로 돌려 본다: `python3 --version`(Windows는 `python --version`, 안 되면 `py --version`). 명령이 있어도 실패하면(Windows 스토어 바로가기 등) 없는 것으로 본다.

- 사람이 있는 실행은 계속할 수 있다. 각 문서의 "파이썬이 없으면" 방법을 쓴다: 설정은 `config.json`을 읽어 `references/setup.md`의 키 표와 대조, 검사는 `references/redact.md`의 "파이썬이 없을 때", 기록 이름과 미게시 목록은 `references/note.md`와 `references/digest.md`, 게시됨 표시는 기록 머리말을 직접 고친다.
- 예약 실행은 없다. 설정은 주기 `none`, 방식 `manual`로 저장한다. 3번(지난 결과 알림, 밀린 게시)은 건너뛴다.
- 사람이 없는 실행에서는 따로 확인하지 않는다. 1번의 `check-config`가 돌아 JSON을 냈으면 파이썬이 있는 것이다(`--version`은 예약 실행의 허용 목록에 없다). 그 명령 자체를 실행할 수 없으면 "파이썬이 없어 실행하지 않았다"는 한 줄로 끝낸다. 아무것도 쓰거나 게시하지 않는다.

## 3. 사람이 있는 실행의 확인

사람이 있는 실행이면 다음을 차례로 한다. 사람이 없는 실행에서는 둘 다 하지 않는다.

1. 지난 자동 실행 결과: `state.json`에 `"notified": false`이고 `notice`가 있으면 `notice`를 한 번 알린다(`last_result`는 이후 `empty` 실행이 덮어쓸 수 있어서 보지 않는다). `notice.result`가 `draft`면 초안 위치나 주소(`url`), `published`면 게시된 주소, `blocked`면 대외비 검사 때문에 올리지 않고 `url`의 초안으로 둔 것, `failed`면 게시에 실패한 것이다. 알린 뒤 `devlog_tools.py ack`를 돌린다. 같은 결과를 다시 알리지 않기 위해서다.
2. 밀린 게시: `devlog_tools.py due`를 돌린다. `true`이면 `references/schedule.md`의 "밀린 실행"대로 묻는다. 질문은 `scheduled_for`의 날짜로 하고 한 세션에 한 번만 한다. 사용자가 원하면 `references/digest.md`로 간다.

## 4. 요청에 따라 분기한다

| 요청 | 따를 문서 |
|---|---|
| "기록해 줘", "오늘 한 거 남겨 줘" | `references/note.md` |
| "포스팅해 줘", "글로 써 줘", "이 대화 블로그 글로" | `references/write.md` |
| "묶어서 올려 줘", "쌓인 기록 올려 줘", 또는 자동 실행 | `references/digest.md` |
| "설정 바꿔 줘", "devlog 설정" | `references/setup.md`(재설정) |
| "틀 다시 파악해 줘", "기존 글처럼 써 줘" | `references/learn-style.md` |

글은 사용자의 기존 글에서 파악해 둔 틀(`style.md`)이 있으면 그 모양으로 쓴다(`references/write.md`). 어떤 분기든 저장하거나 게시하기 전에 `references/redact.md`를 따르고, 게시는 `publisher.type`에 맞는 `references/publish-<type>.md`(github, notion, paste), 예약 등록과 해제는 `references/schedule.md`를 따른다.

## 5. 자동 실행

프롬프트에 "사람이 없는 실행"이라는 문구가 있으면 사용자에게 질문하지 않는다. 답할 사람이 없어 질문이 실행을 멈추기 때문이다. 설정에 저장된 값만 쓰고, 설정이 없거나 유효하지 않으면 아무것도 쓰지 않고 이유를 담은 한 줄 메시지로 끝낸다(설정이 없으면 `record-run`도 쓸 수 없다). 셸 명령은 이 스크립트와, 게시처가 GitHub이면 `git`, `gh`만 쓴다. 예약 실행의 허용 목록이 그것뿐이라 다른 명령은 거절된다.

## 6. 질문 방식

사용자에게 묻는 일은 한 번에 질문 하나만 한다. 여러 개를 한꺼번에 던지면 답이 섞이고 빠지는 것이 생긴다.
