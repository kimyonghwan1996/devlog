---
date: 2026-11-27
type: study
topics: [airflow, 재시도]
published: false
---
## 요약
Airflow 작업이 외부 API 오류로 가끔 실패해서 재시도 설정을 조정했다. 재시도 횟수와 간격을 늘리고 지수 백오프를 켜서 일시적인 오류는 사람이 손대지 않아도 넘어가게 했다.

## 내용
- 내가 확인: 작업 단위로 `retries`만 지정해 두었고, 간격이 짧아 같은 오류가 연달아 났다.
- Claude가 작성: 재시도 설정을 DAG 기본값(`default_args`)으로 올리고, 간격을 점점 늘리는 지수 백오프를 켜는 설정 코드(아래 `## 코드`).
- 내가 적용·확인: 제안한 설정을 DAG에 넣어 배포하고, 한 주 동안 새벽 실패 알림을 지켜봤다.
- 내가 판단: 재시도해도 소용없는 오류(인증 실패 등)는 재시도하지 않고 바로 실패하도록 두었다.

## 수치
- 재시도 횟수: 1회에서 3회로
- 재시도 간격: 1분에서 시작해 최대 10분까지
- 일시적 오류로 인한 새벽 실패 알림이 주 3~4건에서 0건으로 줄었다.

## 코드
```python
default_args = {
    "retries": 3,
    "retry_delay": timedelta(minutes=1),
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(minutes=10),
}
```
