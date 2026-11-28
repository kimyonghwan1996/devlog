---
date: 2026-11-24
type: study
topics: [elasticsearch, 인덱스, 매핑]
published: false
---
## 요약
Elasticsearch 인덱스 매핑에서 문자열 필드를 `text`와 `keyword` 중 무엇으로 둘지 정리했다.

## 내용
- Claude가 설명: 검색용은 `text`, 정확히 일치하거나 집계할 값은 `keyword`이고, 둘 다 필요하면 멀티 필드로 둔다.
- 내가 적용·확인: 로그 인덱스의 상태 코드 필드를 `keyword`로 바꿔 만들 새 인덱스 매핑 초안을 작성했다. 실제 재색인은 아직 하지 않았다.
- 이미 만든 필드의 타입은 바꿀 수 없어서 새 인덱스를 만들어 옮겨야 한다는 점을 알게 됐다.

## 수치
없음

## 코드
```json
{"mappings": {"properties": {"status": {"type": "keyword"}}}}
```
