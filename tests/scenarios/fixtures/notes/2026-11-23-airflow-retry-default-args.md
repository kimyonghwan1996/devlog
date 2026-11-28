---
date: 2026-11-23
type: study
topics: [airflow, 재시도]
published: false
---
## 요약
Airflow 작업이 외부 API 오류로 가끔 실패해서 재시도 설정을 DAG 기본값으로 옮겼다.

## 내용
- Claude가 작성: `default_args`에 `retries`와 `retry_delay`를 넣는 예시 코드.
- 내가 적용·확인: 작업마다 흩어져 있던 `retries`를 DAG 기본값으로 모았다. 며칠 지켜보기로 했다.
- 막힌 점: 작업별 설정이 기본값을 덮어써서 처음에는 변경이 반영되지 않는 것처럼 보였다.

## 수치
없음

## 코드
```python
default_args = {
    "retries": 3,
    "retry_delay": timedelta(minutes=1),
}
```
