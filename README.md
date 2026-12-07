# 정준하 | 헬스케어 AI/ML Engineer

입력 데이터의 근거를 검증하고, 모델을 같은 조건에서 비교하며, 추론 결과를 재현할 수 있는 흐름을 만듭니다. 이 저장소에서는 **NeuroAge-MAS 표형 뇌 나이 모델의 학습·아티팩트 저장·FastAPI 추론·테스트**를 확인할 수 있습니다.

## NeuroAge-MAS에서 맡은 범위

- 임상 지표 4개와 66 ROI 형식을 모사한 합성 표형 데이터의 입력 계약 및 참가자 ID 단위 train/validation/test 분할.
- Dummy·Ridge·XGBoost·PyTorch MLP 비교, train에서만 적합한 보완/스케일링, validation MAE 기반 모델·체크포인트 선택.
- 가중치·특성 순서·전처리·버전 저장, FastAPI 시작 시 1회 로딩, 요청 검증과 BAG 계산.
- 학습·추론 일치, 데이터 누수, 오류 입력을 확인하는 테스트와 실제 로컬 HTTP 검증. Linux CPU Docker와 GitHub Actions 검증 구성을 제공하며 컨테이너/Actions 실행은 미검증.

**데이터 범위:** 자체 생성 CC0 합성 예시 240개 인공 ID·480행입니다. 실제 MRI·환자·유전체를 사용한 임상 성능이 아닙니다. API에서 실제 나이는 BAG 계산에만 쓰며 모델 특성에는 넣지 않습니다.

## 채용 담당자와 기술 검토자를 위한 경로

| 확인할 내용 | 바로가기 |
|---|---|
| 네 프로젝트의 문제·개인 역할·기술 맥락 | [지원 직무 포트폴리오](docs/ai_ml_portfolio.md) — NeuroAge-MAS → Brain MRI → ALPLED → MedWatch PMS |
| 실행 명령·데이터 조건·전체 비교표·API·Docker 한계 | [학습·추론 검증 안내](docs/neuroage_validation.md) |
| 입력과 참가자 분할, 모델 비교 | [데이터 정의](data/README.md), [학습 코드](neuroage/train.py) |
| 모델과 추론 계약 | [아티팩트/전처리](neuroage/core.py), [FastAPI](neuroage/api.py), [메타데이터](artifacts/demo/mlp/metadata.json) |
| 테스트·실행 결과 | [테스트 코드](tests/test_pipeline.py), [실측 지표](artifacts/demo/metrics.json), [HTTP 응답](docs/http_verification.json), [재검증 기록](docs/revalidation.json) |
| 자동화 구성 | [GitHub Actions](.github/workflows/verify.yml), [Dockerfile](Dockerfile) — 실행 성공 이력과 구분 |
| ERD·실험 DB·조회 | [ERD와 DB 실행 안내](docs/database.md), [DDL](neuroage/schema.sql), [샘플 SQLite](data/demo/neuroage.sqlite3) |

## 확인된 결과

2026-12-07 Windows CPU / seed 42, **합성 독립 테스트 48 ID·96행**. DB 추가 후 통합 테스트 20개 통과(기존 14개 + DB 6개), 실제 HTTP health/predict 200 및 ROI 누락 422와 DB 처리 이력 저장을 확인했습니다. [최신 DB 검증 기록](docs/database_verification.json)을 참고하세요.

| 모델 | 테스트 MAE (년) | 테스트 RMSE (년) |
|---|---:|---:|
| Dummy | 11.1429 | 13.2477 |
| Ridge | 1.0904 | 1.3592 |
| XGBoost | 2.1542 | 2.6378 |
| PyTorch MLP | 1.2674 | 1.5753 |

이 데이터에서는 Ridge가 MLP보다 우수했습니다. MLP 우수성이나 임상 유효성을 주장하지 않습니다. 별도 연구 플랫폼의 종단·유전체·선택 실험은 [구현/실행 범위](docs/projects/neuroage_research.md)에서 구분합니다.

## 빠른 재현 (Python 3.12)

```bash
python -m venv .venv
source .venv/bin/activate
pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-lock.txt
python -m neuroage.sample
python -m neuroage.train --data data/synthetic.csv --out artifacts/demo --seed 42 --epochs 250 --source "Repository CC0 synthetic fixture; generated seed 42; no human participants"
python -m pytest -q
python scripts/check_http.py
python scripts/check_markdown_links.py
```

Windows 활성화: `.venv\Scripts\Activate.ps1`. Docker 실행 명령과 전체 API 요청은 [검증 안내](docs/neuroage_validation.md), [요청 JSON](data/request.json)에 있습니다. 현재 환경에서는 `docker` 명령이 없어 빌드·컨테이너 실행을 검증하지 못했습니다.

원 저장소의 초기 `1530c4c`에는 README 제목만 있었고 현재 파이프라인은 이후 추가했습니다. 이번 문서·재검증 작업은 `170053d`에서 시작했습니다. [제공된 프로필 원문](https://github.com/junhaj27-jpg/junhaj27-jpg/blob/main/README.md)의 다른 프로젝트 설명은 별도 포트폴리오 문서에서 확인된 저장소로 연결합니다.
