#!/usr/bin/env bash
# make_fake_blog.sh로 만든 가짜 블로그에, 구성이 같은 학습 글 3편을 더해 올린다.
# 세 글 모두 소제목이 "문제 / 시도 / 배운 점"이고 제목이 "[주제] 내용" 형식이며 "~했다" 체다.
# 사용법: add_styled_posts.sh <make_fake_blog.sh에 준 폴더>
set -euo pipefail
if [ $# -ne 1 ] || [ ! -d "$1/blog/_posts" ]; then
  echo "사용법: $0 <가짜 블로그 폴더>" >&2
  exit 2
fi
cd "$1/blog"
post() {  # 파일 이름, 제목, 태그, 문제, 시도, 배운 점
  cat > "_posts/$1" <<MD
---
title: "$2"
date: ${1:0:10} 21:00:00 +0900
categories: [학습]
tags: [$3]
---

## 문제

$4

## 시도

1. 공식 문서에서 관련 설정을 찾았다.
2. $5
3. 작은 예제로 다시 돌려 봤다.

## 배운 점

- $6
- 다음에는 로그부터 확인하기로 했다.
MD
}
post 2026-11-12-pandas-merge.md "[Pandas] merge 뒤 행이 늘어나는 이유" "pandas, merge" \
  "두 표를 합쳤더니 행 수가 원래보다 늘어났다." "키 열에 중복이 있는지 세어 봤다." "키가 중복되면 조합만큼 행이 늘어난다."
post 2026-11-15-docker-cache.md "[Docker] 빌드 캐시가 매번 깨지는 이유" "docker, build" \
  "코드 한 줄만 바꿔도 의존성 설치가 다시 돌았다." "COPY 순서를 바꿔 의존성 파일을 먼저 복사했다." "자주 바뀌는 파일은 Dockerfile 뒤쪽에 둔다."
post 2026-11-20-git-rebase.md "[Git] rebase 중 충돌을 푸는 순서" "git, rebase" \
  "rebase 도중 같은 충돌이 커밋마다 반복됐다." "충돌을 풀고 continue를 반복하는 대신 커밋을 먼저 합쳤다." "커밋을 정리한 뒤 rebase하면 충돌이 한 번으로 줄어든다."
git add _posts
git commit -m "add styled posts" >/dev/null
git push origin main >/dev/null 2>&1
echo "styled posts added"
