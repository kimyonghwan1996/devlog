#!/usr/bin/env bash
# 가짜 GitHub 블로그를 만든다: <dir>/remote.git(빈 원격)과 <dir>/blog(복제본).
# 사용법: make_fake_blog.sh <폴더>
# 네트워크를 쓰지 않는다. <dir>/blog가 이미 있으면 아무것도 하지 않고 실패한다.
set -euo pipefail

if [ $# -ne 1 ]; then
  echo "사용법: $0 <폴더>" >&2
  exit 2
fi
dir="$1"
if [ -e "$dir/blog" ] || [ -e "$dir/remote.git" ]; then
  echo "이미 있다: $dir/blog 또는 $dir/remote.git. 다른 폴더를 쓴다." >&2
  exit 1
fi

mkdir -p "$dir"
git init --bare --initial-branch=main "$dir/remote.git" >/dev/null
git clone "$dir/remote.git" "$dir/blog" >/dev/null 2>&1
cd "$dir/blog"
git checkout -B main >/dev/null 2>&1
git config user.name "Hong Gildong"
git config user.email "hong@example.com"

mkdir -p _posts
cat > _config.yml <<'YML'
title: 홍길동의 개발 노트
url: https://honggildong.github.io
YML
cat > _posts/2026-11-01-hello.md <<'MD'
---
title: "안녕하세요"
date: 2026-11-01 09:00:00 +0900
categories: [학습]
tags: [intro, blog]
---

블로그를 시작한다.
MD
cat > _posts/2026-11-10-second.md <<'MD'
---
title: "두 번째 글"
date: 2026-11-10 09:00:00 +0900
categories: [학습]
tags: [git, notes]
---

두 번째 글이다.
MD

git add _config.yml _posts
git commit -m "init blog" >/dev/null
git push -u origin main >/dev/null 2>&1
echo "$dir/blog"
