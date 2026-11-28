---
date: 2026-11-18
type: study
topics: [pandas, 정렬]
published: true
published_url: https://example.com/posts/old
---
## 요약
pandas에서 여러 열 기준 정렬 순서를 지정하는 방법을 정리했다.

## 내용
- Claude가 작성: `sort_values`에 `by`와 `ascending` 리스트를 같이 넘기는 예시.
- 내가 적용·확인: 월별 집계표에 적용해 보았다.

## 수치
없음

## 코드
```python
df.sort_values(by=["month", "amount"], ascending=[True, False])
```
