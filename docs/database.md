# ERD와 SQLite 실험 DB

[README](../README.md) · [직무 포트폴리오](ai_ml_portfolio.md) · [실제 DDL](../neuroage/schema.sql) · [DB 코드/CLI](../neuroage/database.py) · [DB 테스트](../tests/test_database.py)

학습 결과 JSON을 조회 가능한 관계형 실험 카탈로그로 연결합니다. 대상자·방문·70개 특성은 기존 CSV 계약을 유지하며 DB에 복제하지 않습니다. 환자 관리 DB나 전체 연구 플랫폼의 유전체/종단 DB 설계와는 다른 **현재 공개 MLP 데모용 DB**입니다. Python 표준 `sqlite3`를 사용해 추가 서버 설치 없이 실행할 수 있습니다.

## ERD

```mermaid
erDiagram
    datasets ||--o{ experiment_runs : contains
    experiment_runs ||--|{ dataset_splits : summarizes
    experiment_runs ||--o{ model_results : compares
    model_results ||--o{ result_artifacts : links
    model_artifacts ||--o{ result_artifacts : reused_by
    model_artifacts ||--o{ inference_events : serves
    datasets {
        TEXT dataset_sha256 PK
        TEXT source
        INTEGER participant_count
        INTEGER record_count
        TEXT created_at
    }
    experiment_runs {
        TEXT run_id PK
        TEXT dataset_sha256 FK
        INTEGER seed
        TEXT environment_json
        TEXT created_at
    }
    dataset_splits {
        TEXT run_id PK,FK
        TEXT role PK
        INTEGER participant_count
        INTEGER record_count
    }
    model_results {
        TEXT result_id PK
        TEXT run_id FK
        TEXT model_name
        TEXT parameters_json
        REAL training_seconds
        REAL validation_mae
        REAL test_mae
        REAL test_rmse
    }
    model_artifacts {
        TEXT artifact_id PK
        TEXT model_version
        TEXT input_columns_json
        TEXT preprocessing_json
        TEXT weights_sha256
        TEXT created_at
    }
    result_artifacts {
        TEXT result_id PK,FK
        TEXT artifact_id PK,FK
    }
    inference_events {
        TEXT request_id PK
        TEXT artifact_id FK
        INTEGER status_code
        REAL elapsed_ms
        TEXT created_at
    }
```

## 테이블과 제약

| 테이블 | 보관하는 값 / 설계 이유 |
|---|---|
| datasets | 파일 SHA-256·출처·전체 인공 ID/행 수. 같은 파일의 출처·집계가 충돌하면 등록 거절 |
| experiment_runs | 보고서와 아티팩트 메타데이터의 canonical JSON 해시를 run ID로 사용, 시드·환경 연결 |
| dataset_splits | train/validation/test별 인원·행 수. 참가자 ID 자체는 저장하지 않음 |
| model_results | 실행별 모델·선택 설정·학습 시간·검증 MAE·테스트 MAE/RMSE; 실행+모델 UNIQUE |
| model_artifacts | 모델 버전·입력 열 순서·보완/스케일링 통계·가중치 해시. 가중치 본체는 기존 파일 유지 |
| result_artifacts | 같은 가중치·전처리를 여러 실행이 재사용할 수 있도록 M:N 연결 |
| inference_events | 무작위 request ID·아티팩트 FK·HTTP 상태·처리 시간·UTC 시각만 저장 |

`model_comparison` VIEW는 출처·seed·평가 인원과 모델 지표를 조인합니다. 모든 연결에서 foreign_keys=ON, 명시적 트랜잭션, JSON/상태/음수 값 CHECK를 사용합니다. `PRAGMA user_version=1`이며 알 수 없는 버전과 버전 없는 기존 타 DB는 거절합니다. 이것은 최초 스키마이며 향후 버전 변경에는 별도 마이그레이션이 필요합니다.

동일한 완료 보고서를 재등록하면 중복 생성하지 않습니다. 학습 시간이 다른 재실행은 다른 보고서이므로 새 run으로 남습니다. 등록 도중 실패하면 실행·모델·아티팩트 등록 전체를 롤백합니다. 참가자 분할 중복과 가중치 해시는 등록 전에 검사합니다. 원 CSV와 실제 아티팩트를 다시 학습·평가하는 작업을 DB import가 대신하지는 않습니다.

## 생성·등록·조회

저장소 루트에서 실행하세요. 일반 실행 DB는 Git에서 제외합니다.

```bash
python -m neuroage.database --db data/runtime.sqlite3 init
python -m neuroage.database --db data/runtime.sqlite3 import-run --run artifacts/demo
python -m neuroage.database --db data/runtime.sqlite3 inspect
```

새 학습을 곧바로 등록하려면 기존 학습 명령에 `--db data/runtime.sqlite3`를 추가합니다.

```bash
python -m neuroage.train --data data/synthetic.csv --out artifacts/demo --seed 42 --epochs 250 --source "Repository CC0 synthetic fixture; generated seed 42; no human participants" --db data/runtime.sqlite3
```

SQLite GUI(DB Browser for SQLite 등)에서 열거나 아래 쿼리로 비교할 수 있습니다.

```sql
SELECT model_name, test_mae, test_rmse, test_participants, test_records
FROM model_comparison ORDER BY test_mae;
SELECT status_code, COUNT(*) AS requests FROM inference_events GROUP BY status_code;
PRAGMA integrity_check;
PRAGMA foreign_key_check;
```

## API 처리 이력 연결

기존 API는 기본적으로 DB 없이 동작합니다. `NEUROAGE_DB`를 설정하면 시작 시 DB 초기화와 현재 아티팩트 등록을 수행하며, `POST /predict`의 정상·검증 오류 상태와 시간을 기록합니다.

```bash
NEUROAGE_DB=data/runtime.sqlite3 python -m uvicorn neuroage.api:app --host 127.0.0.1 --port 8000
```

PowerShell은 `$env:NEUROAGE_DB='data/runtime.sqlite3'`를 설정한 뒤 같은 uvicorn 명령을 실행합니다. CSV 내용·요청 JSON·IP·실제 나이·예측값·BAG·검증 오류 상세는 DB에 저장하지 않습니다. 요청마다 모델은 다시 읽지 않으며 SQLite 작업은 threadpool에서 수행합니다. DB 연결은 작업마다 열고 닫아 스레드 간 connection 공유를 피합니다. 시작 시 DB 초기화 실패는 앱 시작을 막지만, 실행 중 telemetry 쓰기 실패는 서버 로그를 남기고 예측 응답을 유지합니다. 따라서 완전한 감사·무손실 이벤트 저장을 보장하는 시스템으로 표현하지 않습니다.

Docker에서는 비root 사용자가 쓸 수 있는 볼륨 경로를 준비하고 `NEUROAGE_DB=/data/runtime.sqlite3`와 볼륨을 연결해야 합니다. 현재 Docker CLI가 없어 이 설정의 컨테이너 실행은 미검증입니다.

## 제공 샘플과 실제 검증

[샘플 SQLite DB](../data/demo/neuroage.sqlite3)는 기존 CC0 합성 예시 실행의 집계 지표·전처리 메타데이터와 로컬 예시 요청의 처리 이력만 담습니다. 임상·환자 DB가 아닙니다. [DB 검증 결과](database_verification.json)에 실제 테이블 수·제약·테스트 결과를 기록합니다. DB 예시 하나만 Git 예외로 포함하며 그 밖의 실행 DB와 journal/WAL 파일은 제외합니다.

2026-12-07 통합 테스트 **20 passed, 1 warning, 8.36초**입니다. 기존 14개에 DB 중복 등록·FK·롤백·분할 중복·스키마 보호·API 이력/실패 동작 검증 6개를 추가했습니다. 처음 테스트의 연결 정리 오류를 수정한 뒤 전체를 재실행했습니다. 샘플은 데이터셋 1개, 실험 1개, 분할 3개, 모델 결과 4개, 아티팩트 1개, 연결 1개, 추론 처리 이력 2개(200·422)입니다. `integrity_check=ok`, FK 오류 0건을 확인했습니다. [최종 테스트 출력](database_tests.txt).
