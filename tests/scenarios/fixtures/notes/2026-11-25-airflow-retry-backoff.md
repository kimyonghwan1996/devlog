---
date: 2026-11-25
type: study
topics: [airflow, 재시도]
published: false
---
## 요약
재시도 간격이 짧아 같은 오류가 연달아 나서 지수 백오프를 켰다.

## 내용
- Claude가 제안: 지수 백오프(`retry_exponential_backoff`)와 최대 간격 설정.
- 내가 적용·확인: 새벽에 돌아가는 DAG 하나에 적용하고 하루 지나 알림을 확인했다.
- 재시도해도 소용없는 인증 오류는 바로 실패하도록 두었다.

## 수치
- 일시적 오류로 인한 새벽 실패 알림이 적용 뒤 하루 동안 없었다.

## 코드
```python
default_args = {
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(minutes=10),
}
```
