# 정준하 | 헬스케어 AI/ML Engineer

입력 데이터와 판단 근거를 확인하고, 모델 비교·추론·결과 재현을 연결합니다. 채용 담당자는 아래 프로젝트 요약을, 기술 검토자는 코드·테스트·실행 결과 링크를 따라갈 수 있습니다.

## 근거의 범위

원문은 사용자가 제공한 [GitHub 프로필 README](https://github.com/junhaj27-jpg/junhaj27-jpg/blob/main/README.md)입니다. 별도 이력서/지원서 파일은 전달받지 않았습니다. **개인 역할은 본인 프로필의 서술**, 구현 범위는 공개 소스 및 별도 로컬 연구 사본의 읽기 전용 대조, 실행 성과는 이번 실행 자료로 구분합니다. 코드의 존재만으로 전체 서비스의 개인 단독 구현이나 운영을 주장하지 않습니다. 실제 공고 원문은 없어 사용자 요청의 기술 요건으로 매핑했습니다.

현재 작업 저장소는 [junhaj27-jpg/Neuroage-Mas](https://github.com/junhaj27-jpg/Neuroage-Mas), branch `main`, 시작 commit `170053d`입니다. 시작 시 `git status --short`는 빈 출력이었고, 적용할 AGENTS.md 및 기존 Actions는 없었습니다. 최초 포트폴리오 검토에서는 다른 저장소를 읽기 전용으로 확인했습니다. 이번 추가 실험은 Brain MRI 저장소의 별도 작업 사본에 구현했으며 코드나 영상 볼륨을 현재 저장소에 복제하지 않았습니다. [출처·접근 상태·파일 해시](source_evidence.json)에 확인 범위를 남겼습니다.

## 프로젝트 요약

| 순서 / 프로젝트 | 해결한 문제 | 개인 역할과 맥락 | 검토할 수 있는 결과 / 저장소 |
|---|---|---|---|
| 1. NeuroAge-MAS | 표형 ROI·임상·유전체 자료의 출처/단위/대상자·방문 차이와 모델 비교 재현 | 프로필: 연구 플랫폼 개발. 이번 공개 저장소: 합성 70특성 MLP·전처리·FastAPI 학습/추론 검증 | [상세 근거와 선택 실험 범위](projects/neuroage_research.md), [실측 비교·명령](neuroage_validation.md), [현재 공개 저장소](https://github.com/junhaj27-jpg/Neuroage-Mas) |
| 2. Brain MRI | 원본 DICOM/NIfTI·마스크·부피·3D 표면의 검토 | 프로필: 영상 처리·시각화 프로토타입 개발. 기존 코드 재사용과 CPU 합성 ROI 분할 실험 | [로더·세 평면·mask QC·voxel 부피·CSV/PDF·외부 도구 조건](projects/brain_mri.md), [저장소](https://github.com/junhaj27-jpg/mri) |
| 3. ALPLED | 요구사항과 시험 문서의 연결 누락, 불완전한 생성 응답 | 팀 서비스 중 개인 담당 **TestScenarioGenerationAgent**. 팀 전체 LLM/인프라와 구분 | [요구사항 ID 대조·생성·정규화·fallback·경고/오류](projects/alpled.md), [리모트로 확인한 저장소](https://github.com/junhaj27-jpg/jun) |
| 4. MedWatch PMS | 사건부터 위험평가·CAPA·보고·리콜·승인까지 판단 근거 추적 | 프로필: 의료기기 RA·QA 업무 지원 포트폴리오 개발. 이번에는 공개 코드/테스트 확인만 | [규칙 버전·적용 snapshot·승인 이력·감사 로그](projects/medwatch_pms.md), [저장소](https://github.com/junhaj27-jpg/medical-divice-pms) |

별도 연구용 NeuroAge-MAS 리모트는 비인증 API에서 404였습니다. 비공개·삭제·주소 변경은 확정하지 않습니다. ALPLED 주소는 로컬 리모트와 공개 코드로 확인한 `junhaj27-jpg/jun`을 사용했습니다. 접근이 확인되지 않은 주소를 새로 만들지 않았습니다.

## 요건 → 역할 → 구현 → 검증 연결

| 요청 기술 요건 | 프로젝트 / 개인 역할 | 근거 파일 | 실제 명령 또는 후속 재현 명령 | 이번 실제 결과 |
|---|---|---|---|---|
| PyTorch 학습·모델 비교 | NeuroAge 공개 데모 학습 경로 | [train.py](../neuroage/train.py), [core.py](../neuroage/core.py), [metrics.json](../artifacts/demo/metrics.json) | 아래 명령 A | 네 모델 실제 재학습, MLP width 32 / epoch 99; 아래 실측표 |
| 참가자 분할·학습 전용 전처리 | NeuroAge 데이터 검증 | [split.json](../artifacts/demo/split.json), [테스트](../tests/test_pipeline.py) | `python -m pytest -q -p no:cacheprovider --tb=short` | 세트 간 ID 중복 0, train 통계 및 저장 전처리 일치 포함 14 passed |
| 모델 로딩·FastAPI·BAG | NeuroAge 추론 계약 | [api.py](../neuroage/api.py), [metadata.json](../artifacts/demo/mlp/metadata.json), [HTTP 응답](http_verification.json) | `python scripts/check_http.py` | 시작 시 1회 로딩·버전·필드 순서·타입·ROI 누락·비유한 값·실제 나이 제외/BAG 검증; HTTP 200/200/422 |
| 종단·유전체·연구 확장 | 별도 NeuroAge 연구 플랫폼: 프로필 개발 범위 | [로컬 코드 대조 목록·조건](projects/neuroage_research.md) | 접근 권한 있는 원 저장소의 계약/환경/설정 필요 | 구현 확인만. 이번 FedAvg·PLINK·SHAP·Optuna·ComBat 실행 안 함 |
| 의료영상·공간정보 | Brain MRI 프로토타입 | [영상/부피 코드 링크](projects/brain_mri.md) | 원 저장소에서 준비 후 `python tools/check_mri_slice_api.py` | 기존 환자 뷰어 API는 미실행; 별도 합성 분할은 실제 학습·평가 완료. 아래 추가 실험 참조 |
| 구조화 생성·에이전트 | ALPLED 개인 TestScenarioGenerationAgent | [agent·processors·schema](projects/alpled.md) | 통합 WorkflowState·LLM 설정 필요 | source_requirement_ids/fallback/error 분기 확인; LLM·통합시험 미실행 |
| 업무·감사·승인 | MedWatch PMS RA·QA 포트폴리오 | [services·approval·기존 테스트](projects/medwatch_pms.md) | 원 저장소에서 `python manage.py test pms.test_workflow pms.test_impact pms.test_integrity --noinput` | 코드/명령 확인; 이번 미실행. 기존 테스트 수를 이번 성과로 합산하지 않음 |
| Linux CPU Docker·자동화 | NeuroAge 실행 구성 | [Dockerfile](../Dockerfile), [Actions](../.github/workflows/verify.yml) | `docker build -t neuroage-mas:demo .` | Docker CLI 없음으로 실패. Actions 구성 추가, 실제 원격 실행 미확인 |

명령 A — 이번에 기존 진입점을 그대로 재사용했습니다.

```bash
python -m neuroage.train --data data/synthetic.csv --out artifacts/demo --seed 42 --epochs 250 --source "Repository CC0 synthetic fixture; generated seed 42; no human participants"
```

## NeuroAge-MAS 실제 결과

출처: [자체 생성 CC0 합성 fixture](../data/README.md), seed 42. 240 인공 ID / 480행, train 144 ID / 288행, validation 48 ID / 96행, test 48 ID / 96행입니다. 실제 환자·원본 MRI·유전체 포함 모델이 아닙니다. 결측 처리·스케일링·목표값 표준화는 train에서만 적합하고 모델/체크포인트는 validation MAE로 선택했습니다. 독립 test는 선택 완료 후 평가하며 이번은 같은 고정 test의 재현성 점검입니다.

Windows 11 / Intel64 Family 6 Model 140 / Python 3.12.14 / Torch 2.10.0+cpu / sklearn 1.8.0 / XGBoost 3.2.0. Torch·XGBoost는 각 1 thread, BLAS는 라이브러리 기본값입니다. 시간은 후보 탐색·검증 포함 wall time이며 공통 전처리는 별도입니다.

| 모델 | 검증 MAE (년) | 테스트 MAE (년) | 테스트 RMSE (년) | 테스트 ID / 행 | 후보 탐색+검증 시간 (초) |
|---|---:|---:|---:|---:|---:|
| Dummy | 13.6955 | 11.1429 | 13.2477 | 48 / 96 | 0.0013 |
| Ridge | 1.2853 | 1.0904 | 1.3592 | 48 / 96 | 0.0238 |
| XGBoost | 2.6012 | 2.1542 | 2.6378 | 48 / 96 | 1.5812 |
| PyTorch MLP | 1.3537 | 1.2674 | 1.5753 | 48 / 96 | 1.3211 |

MLP는 Ridge보다 테스트 MAE가 약 0.177년 높았고 validation에서도 Ridge가 낮았습니다. 생성식의 선형 나이–ROI 관계와 부합하는 결과이며 임상 유효성을 뜻하지 않습니다. 개선 방향은 더 작은 MLP·정규화의 validation 탐색과 여러 참가자 분할 seed의 안정성 확인입니다. 이는 이번에 실행한 개선 실험이 아닙니다. test를 이용해 튜닝하지 않았습니다.

예시 로컬 HTTP 응답: 예측 뇌 나이 74.254669년, 실제 나이 73.697802년, BAG +0.556867년, 버전 `tabular-mlp-1.0.0`. [완전한 요청 JSON](../data/request.json), [응답](http_verification.json), [테스트 출력](revalidation_tests.txt), [이번 실행 기록](revalidation.json)을 확인할 수 있습니다. 초기 검증 기록은 [verification.json](verification.json)이며 이번 결과와 구분합니다.

## 실행 한계와 기술 목록의 맥락

| 맥락 | 기술과 확인 범위 |
|---|---|
| 이번 실제 실행 | Python·Pandas·NumPy·scikit-learn·XGBoost·PyTorch CPU·FastAPI·Pydantic·uvicorn·pytest·실제 로컬 HTTP |
| ALPLED 팀 전체 | LangGraph·Qwen·vLLM·Qdrant·Django/FastAPI·MySQL/SQLAlchemy 등. 개인 핵심 담당은 시험 시나리오 에이전트 |
| Brain MRI 구현 확인 | pydicom·NiBabel·scikit-image·trimesh·Three.js/Plotly·Streamlit·별도 HTTP 서버. 외부 뇌 추출/분할은 추가 조건 필요 |
| MedWatch 구현 확인 | Django·DRF·SQLite/PostgreSQL·규칙/상태 전이·보고서. 개인 역할은 프로필 서술, 이번 DB/서비스 미실행 |
| 별도 연구 선택 경로 | FedAvg 로컬 CPU, PLINK, Optuna, SHAP, ComBat 등은 의존성과 계약이 있는 코드 경로이며 이번 실행 성과 아님 |
| 미확인 지원 실적 | STT/TTS 학습·튜닝, OCR, LLM 미세조정, AWS 운영, Linux Docker 배포는 이번 근거로 기재하지 않음 |

Docker 실제 오류는 `The term 'docker' is not recognized as a name of a cmdlet, function, script file, or executable program.`입니다. 로컬 FastAPI 성공과 Linux 컨테이너 성공을 구분합니다. [workflow](../.github/workflows/verify.yml)는 향후 검증용 구성이며 아직 CI 통과·배포 실적이 아닙니다. 단일 seed 합성 실험에는 외부 코호트·스캐너 편향·보정·불확실성·임상 유용성 검증이 없습니다.

지원서 원본, 연락처, 회사 내부 문서, 환자 데이터, 인증정보는 이 문서 작업의 Git 변경에 넣지 않았습니다. 프로필 원문과 외부 코드는 검토에만 사용하고 저장소에 통째로 복제하지 않았습니다. 이번 작업은 커밋·푸시·외부 배포 없이 검토 가능한 변경으로 남깁니다.

## Brain MRI 추가 실험: 확인한 학습·평가 성과

별도 Brain MRI 작업 사본에서 기존 영상 로딩·마스크·오버레이 코드를 재사용해 PyTorch 2D 합성 ROI 분할을 실행했습니다. [실험 상세·검토 경로](projects/brain_mri.md), [지표·코드 경로·해시 사본](brain_mri_segmentation_results.json)을 확인할 수 있습니다. Brain MRI 커밋 `90638cf`로 게시했습니다. [재현 안내](https://github.com/junhaj27-jpg/mri/blob/90638cf/docs/synthetic_segmentation.md), [학습 코드](https://github.com/junhaj27-jpg/mri/blob/90638cf/segmentation/train.py), [실측 지표](https://github.com/junhaj27-jpg/mri/blob/90638cf/artifacts/synthetic_segmentation/metrics.json), [비교 그림](https://github.com/junhaj27-jpg/mri/blob/90638cf/artifacts/synthetic_segmentation/comparison.png)을 공개 경로에서 확인할 수 있습니다.

| 방법 | validation Dice | test Dice | test IoU |
|---|---:|---:|---:|
| Threshold | 0.5973 | 0.5368 | 0.4283 |
| Tiny U-Net | 0.9602 | 0.9687 | 0.9399 |

출처는 자체 생성 CC0 타원체 ROI이며 실제 MRI가 아닙니다. seed 42, test 12개 원본 볼륨·96슬라이스, volume ID 단위 분할입니다. 검증 세트에서 threshold와 checkpoint를 선택했고, 빈 마스크 규칙과 양성 정답만의 지표를 함께 기록했습니다. CPU 학습·검증 140.69초, 테스트 13개 통과입니다. 같은 생성식·단일 seed의 비교이며 실제 환자 성능으로 확대하지 않습니다.

## 제출용 자기소개서 문단

추가 구현: [ERD·SQLite 실험 카탈로그](database.md)에서 데이터 출처·실험·분할 집계·모델 지표·아티팩트·추론 처리 이력을 연결합니다. [DB 코드](../neuroage/database.py), [DDL](../neuroage/schema.sql), [샘플 DB](../data/demo/neuroage.sqlite3), [추가 테스트](../tests/test_database.py), [DB 검증 결과](database_verification.json)에서 확인할 수 있습니다. 앞의 14개 테스트는 DB 추가 전 기록이며, 최신 통합 테스트 결과는 DB 검증 기록을 따릅니다.

저는 입력 데이터의 근거를 검증하고 모델 결과를 다시 확인할 수 있는 흐름을 만드는 데 집중해 왔습니다. ALPLED 팀 프로젝트에서는 통합시험 시나리오 생성 에이전트를 담당해 요구사항 ID와 생성 결과를 대조하고, JSON 정규화와 실패 시 기본 생성 경로, 경고·오류 반환을 연결했습니다. NeuroAge-MAS에서는 임상 지표와 66개 ROI 형식을 모사한 합성 데이터로 대상자 단위 분할, 학습 전용 전처리, PyTorch MLP 학습과 FastAPI 추론을 검증했습니다. 독립 합성 테스트 96행에서 MLP의 MAE는 1.267년으로 Ridge의 1.090년보다 높았으며, 이 차이와 합성 실험의 한계를 함께 기록했습니다. 분할 누수·아티팩트 로딩·입력 검증·BAG 계산을 포함한 14개 테스트와 실제 로컬 HTTP 응답을 확인했습니다. Brain MRI의 영상·마스크·voxel 부피와 MedWatch PMS의 규칙 버전·승인 근거를 추적하는 프로젝트에서도 결과를 받은 사람이 처리 과정과 판단 자료를 검토할 수 있도록 구성했습니다. Docker 실행 구성은 제공했지만 현재 환경에서 컨테이너 실행은 확인하지 못했으며, 합성 실험을 실제 임상 성능이나 운영 실적으로 표현하지 않았습니다. 추가로 Brain MRI에서 기존 NIfTI 로딩·슬라이스·임계값 마스크·오버레이를 재사용해 소형 2D U-Net을 CPU로 학습했습니다. 원본 볼륨 ID로 분리한 독립 합성 테스트 12볼륨에서 macro-volume Dice/IoU는 기존 기준선 0.5368/0.4283, U-Net 0.9687/0.9399였고, 빈 마스크 처리와 누수 방지를 포함한 13개 테스트를 확인했습니다. 이 수치는 자체 생성 합성 ROI의 실험 결과이며 환자 영상이나 진단 성능을 의미하지 않습니다.
