# 헬스케어 AI/ML Engineer 지원용 구현·검증 근거

2026-12-07, 기준 저장소 main `1530c4c`. 원본은 README 제목만 존재했습니다. 기존 임상 연구 코드의 성과로 기술하지 않고 이번에 추가한 표형 ML 엔지니어링 데모로 제시합니다. 실제 채용 공고 원문이 제공되지 않아 아래 요건은 사용자가 요청한 기술 요건을 기준으로 구성했습니다.

## 요건별 구현 및 검증

| 지원 요건 | 구현/근거 파일 | 실제 실행한 검증 명령 | 확인 결과 |
|---|---|---|---|
| Python·PyTorch 모델 학습 | `neuroage/train.py`, `neuroage/core.py` | `python -m neuroage.train --data data/synthetic.csv --out artifacts/demo --seed 42 --epochs 250 --source "Repository CC0 synthetic fixture; generated seed 42; no human participants"` | MLP width 32, checkpoint epoch 99, CPU 학습 및 가중치 저장 완료 |
| 모델 비교·정량 평가 | `artifacts/demo/metrics.json` | 동일 train 명령 | Dummy/Ridge/XGBoost/MLP를 같은 70열 및 독립 test에서 비교; 아래 실측표 참조 |
| 데이터 누수 방지 | `neuroage/train.py`, `artifacts/demo/split.json`, `tests/test_pipeline.py` | `python -m pytest -q -p no:cacheprovider --tb=short` | ID 단위 분리, 세트 간 중복 0, train 중앙값/스케일 및 holdout 변경 시 train 통계 불변 검증 |
| 학습·서빙 일관성 | `neuroage/core.py`, `artifacts/demo/mlp/metadata.json`, `weights.pt` | train 명령 및 pytest | JSON으로 열 순서/통계/버전 보관, 학습 전처리 대 저장된 전처리 allclose 통과, 저장된 모델 대 학습 모델 검증 예측 일치 |
| FastAPI 추론·입력 검증 | `neuroage/api.py`, `tests/test_pipeline.py` | pytest 및 `python scripts/check_http.py` | 시작 시 1회 로드, 필수 66 ROI 포함 70개 필드, 타입/비유한 값/추가 필드 거절, 정상 요청 200/누락 ROI 422 |
| BAG·의료 도메인 지표 | `neuroage/api.py`, `docs/http_verification.json` | pytest 및 HTTP 명령 | 실제 나이는 입력 특성에서 제외; 나이 변경 시 예측 불변 및 BAG 차이 검증 |
| Linux CPU Docker 구성 | `Dockerfile`, `.dockerignore` | `docker build -t neuroage-mas:demo .` | Docker CLI 없음으로 실패. Linux 이미지/컨테이너 실행은 미검증; 로컬 Windows API 성공과 구분 |
| 테스트·재현성·문서화 | `tests/test_pipeline.py`, `requirements-lock.txt`, `docs/verification.json` | pytest | 14 passed, 1 deprecation warning, 29.19초. 기존 테스트는 원본에 없어 회귀 평가는 해당 없음 |

## 모델별 실측 결과

### 실제 실행: CC0 합성 예시, seed 42

Train 144 ID / 288행, validation 48 ID / 96행, test 48 ID / 96행입니다. ID는 모두 인공 참가자 식별자입니다. Windows 11, Intel64 Family 6 Model 140, Python 3.12.14, PyTorch 2.10.0+cpu, NumPy 2.4.2, sklearn 1.8.0, XGBoost 3.2.0에서 측정했습니다. Torch/XGBoost는 각각 1 thread, BLAS는 라이브러리 기본 설정입니다. 전체 환경은 metrics.json에 기록했습니다.

| 모델 | 검증 MAE (년) | 테스트 MAE (년) | 테스트 RMSE (년) | 테스트 ID / 행 | 후보 탐색+검증 시간 (초) |
|---|---:|---:|---:|---:|---:|
| Dummy | 13.6955 | 11.1429 | 13.2477 | 48 / 96 | 0.0026 |
| Ridge | 1.2853 | 1.0904 | 1.3592 | 48 / 96 | 0.0320 |
| XGBoost | 2.6012 | 2.1542 | 2.6378 | 48 / 96 | 4.3982 |
| PyTorch MLP | 1.3537 | 1.2674 | 1.5753 | 48 / 96 | 2.2625 |

MLP(width 32, epoch 99)는 Ridge(alpha 100)보다 테스트 MAE가 약 0.177년 높았습니다. 합성 생성식이 선형적인 나이–ROI 관계를 부여하므로 선형 Ridge가 잘 맞는 결과와 부합합니다. 검증 MAE도 Ridge 1.2853 대 MLP 1.3537로 Ridge가 낮았습니다. MLP 우수성을 주장하지 않습니다. 개선 실험은 검증 세트 안에서 더 작은 네트워크/정규화 강도 탐색과 여러 참가자 분할 seed의 안정성 평가부터 수행할 수 있습니다. 이는 제안이며 실행한 개선 결과가 아닙니다. 테스트를 반복 튜닝에 사용하지 않고, 최종 주장은 새로운 외부 평가 자료로 확인해야 합니다.

MLP 추론 예시: 예측 뇌 나이 74.254669년, 실제 나이 73.697802년, BAG +0.556867년. 검증 데이터와 독립된 임상 검증을 뜻하지 않는 단일 합성 레코드의 API 응답입니다.

## 실제 실행과 실패 범위

명령 전체와 상태는 `docs/verification.json`에 기록했습니다. 표준 venv/pip는 sandbox의 임시 디렉터리 및 캐시 접근 PermissionError로 실패했습니다. 전역 환경을 변경하지 않고 작업 폴더에 wheel을 내려받아 SHA256 확인 후 압축 해제했고, 버전은 requirements-lock.txt로 남겼습니다. 실행 시 번들 Python 3.12.14와 작업 폴더의 PYTHONPATH를 사용했고, pytest의 외부 플러그인 자동 로드를 껐습니다.

첫 테스트는 학습이 끝나기 전에 실행해 아티팩트 없음 오류와 임시 폴더 권한 오류가 났습니다. 완료된 학습 산출물을 사용하고 테스트용 임시 폴더 생성 방식을 수정한 후 최종 14개가 모두 통과했습니다. Starlette TestClient의 httpx transport 사용에 대한 deprecation warning 1개가 남아 있습니다. 실제 루프백 HTTP 검증은 별도 uvicorn 프로세스를 시작·종료해 수행했습니다.

Docker 실제 오류: `The term 'docker' is not recognized as a name of a cmdlet, function, script file, or executable program.` 이미지 빌드·컨테이너 기동·컨테이너 HTTP 성공 이력은 없습니다. 커밋·푸시·외부 배포는 수행하지 않았습니다.

## 데이터 범위와 미확인 경력

데이터는 자체 생성 CC0 합성 예시 480행입니다. 공개 임상 코호트, MRI 영상이나 실제 환자 측정치가 아닙니다. 66 ROI는 MRI 유래 표형 입력의 형식을 모사한 임의 단위의 숫자이며 영상 추출 기능은 없습니다. 임상 일반화, 외부 검증, 실제 병원 운영, AWS 운영, STT/TTS 학습, OCR, LLM 미세조정은 확인된 성과로 기재하지 않습니다. 합성 생성식에 포함된 강한 선형 신호와 단일 seed 실험이라는 한계가 있습니다.

## 자기소개서용 문단

헬스케어 AI/ML 엔지니어링 역량을 보여주기 위해 NeuroAge-MAS 저장소에 임상 지표와 66개 ROI 형식을 모사한 합성 표형 데이터 기반의 학습·추론 파이프라인을 구현했습니다. 동일 ID의 반복 방문이 서로 다른 세트에 섞이지 않도록 참가자 단위로 데이터를 분리하고, 학습 세트에서만 적합한 전처리를 PyTorch MLP와 FastAPI 추론에서 재사용했습니다. 독립 합성 테스트 96행에서 MLP의 MAE는 1.267년으로 Ridge의 1.090년보다 높았으며, 모델의 우수성을 과장하지 않고 비교 결과와 한계를 기록했습니다. 분할 누수, 아티팩트 로딩, 입력 검증 및 BAG 계산을 포함한 14개 테스트와 실제 로컬 HTTP 요청을 검증했고, Linux CPU Docker 실행 구성을 추가했습니다. 다만 현재 환경에 Docker가 없어 컨테이너 실행은 검증하지 못했으며, 합성 데이터 실험을 실제 임상 성능이나 운영 경험으로 표현하지 않았습니다.
