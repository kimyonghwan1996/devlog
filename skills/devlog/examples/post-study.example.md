# Airflow 재시도 설정: 횟수, 간격, 지수 백오프

## 한 줄 요약
Airflow 태스크는 `retries`, `retry_delay`, 지수 백오프로 일시적인 실패를 알아서 넘기게 할 수 있고, 그 전에 태스크가 멱등한지부터 확인해야 한다.

## 배경
외부 API가 잠깐 막힐 때마다 태스크가 실패해서 손으로 다시 돌리고 있었다. 자동으로 재시도하는 방법을 찾아봤다.

## 핵심 개념
- `retries`: 실패 뒤 다시 시도할 횟수.
- `retry_delay`: 시도 사이에 기다리는 시간.
- `retry_exponential_backoff`: 켜면 대기 시간이 시도할수록 늘어난다. `max_retry_delay`로 상한을 둔다.
- 재시도 중인 태스크는 `up_for_retry`, 모든 시도가 실패하면 `failed`가 되고 뒤따르는 태스크는 기본 규칙(`all_success`)에 따라 실행되지 않는다.

## 직접 해 본 것
외부 API를 호출하는 태스크에 지수 백오프를 적용했다.

```python
fetch = PythonOperator(
    task_id="fetch_data",
    python_callable=fetch_data,
    retries=5,
    retry_delay=timedelta(minutes=1),
    retry_exponential_backoff=True,
    max_retry_delay=timedelta(minutes=30),
)
```

적용한 뒤 일시적인 API 오류로는 더 이상 수동 재실행을 하지 않았다.

## 헷갈렸던 점
어떤 태스크에 재시도를 걸어도 되는지가 헷갈렸다. 같은 작업을 두 번 실행해도 결과가 같은지(멱등성)로 판단한다. 같은 데이터를 덮어쓰는 적재는 안전하지만, 중복 행을 추가하는 INSERT는 먼저 멱등하게 고친 뒤에 `retries`를 올려야 한다.

## 다음에 볼 것
재시도가 모두 소진됐을 때 알림을 받도록 `on_failure_callback`을 함께 거는 방법을 살펴볼 예정이다.
