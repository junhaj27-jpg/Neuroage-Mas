# NeuroAge-MAS 연구 플랫폼과 공개 MLP 데모의 범위

[포트폴리오로 돌아가기](../ai_ml_portfolio.md)

## 역할과 해결한 문제

제공된 프로필 원문에서 정준하는 표 형식 뇌 체적·임상·유전체 자료의 입력 검증, 종단 분석, 모델 비교, 내부 결과 검토와 보고서 생성을 연결하는 연구 플랫폼 개발을 설명합니다. 단위·방문·특수 결측 코드가 다른 자료를 모델에 넣기 전에 대상자 ID, 방문 순서, 날짜·기간, 부피 단위, 코드북과 매핑 근거를 검토하는 것이 핵심입니다. 개인 역할은 본인 프로필의 서술이며, 코드 존재만으로 모든 파일의 단독 저작을 증명하지는 않습니다.

공개 [현재 저장소](https://github.com/junhaj27-jpg/Neuroage-Mas)는 66 ROI 형식과 임상 지표를 모사한 합성 자료의 뇌 나이 MLP 데모입니다. 별도 로컬 연구 사본의 리모트는 [PostMarketSurveillance/NeuroAge-MAS](https://github.com/PostMarketSurveillance/NeuroAge-MAS)이며, 2026-12-07 비인증 GitHub API 조회는 404였습니다. 비공개·삭제·주소 변경을 구별할 수 없어 **외부 접근 미확인**으로 기록합니다. 두 저장소의 코드와 데이터를 합치지 않았습니다.

## 원문의 분석 흐름과 로컬 코드 대조

| 단계 | 원문의 상세 설명 | 읽기 전용으로 확인한 별도 연구 사본의 경로 | 이번 실행 여부 |
|---|---|---|---|
| 입력 계약 | 대상자·방문·단위·결측 코드·출처를 검증하고 자료를 연결 | `src/neuroage_mas/data_contracts.py`, `linkage.py`, `data_confirmation.py` | 코드 확인; 원자료 실행 안 함 |
| 종단 변화 | 동일 ROI의 추적−기준 절대 변화, 기준값 대비 상대 변화, 기간 근거가 있을 때만 연간 환산 | `src/neuroage/build_longitudinal.py`, `src/neuroage_mas/volume_workflow.py` | 코드 확인; 이번 분석 미실행 |
| 모델 비교 | 선형·비선형 기준선, 대상자 분할, 학습 fold 내부 전처리 | `src/neuroage/train.py`, `src/neuroage_mas/pipelines/supervised_multimodal.py` | 현재 공개 데모의 네 모델만 별도 재실행 |
| 결합·튜닝 | 조기 결합, 고정 가중치, OOF stacking, 선택적 탐색 | `src/neuroage_mas/pipelines/advanced_learning.py` | 선택 경로 코드 확인; 이번 실행 안 함 |
| 보고·검토 | 입력·설정·결과 해시와 실행 상태, 정합성 검사, 내부 연구 승인, 보고서 | `src/neuroage/reporting.py`, `src/neuroage_mas/platform/report_exports.py` | 코드 확인; 이번 연구 보고서 생성 안 함 |

위 경로는 현재 공개 저장소에 있는 파일이 아닙니다. 공개로 열 수 없는 경로에 가짜 GitHub 파일 링크를 달지 않았으며, 존재·해시 확인 목록은 [출처 기록](../source_evidence.json)에 있습니다.

종단 변화의 설명용 예: 기준 100 cm³, 2년 후 94 cm³라면 절대 변화 −6 cm³, 상대 변화 −6%, 연간 절대 변화 −3 cm³/년입니다. 이는 실측값이 아닙니다. 방문 순서만으로 경과 연수를 만들어내지 않으며 YYYYMM 자료를 정확한 일수로 표현하지 않습니다. 임상 자료의 ‘당뇨 첫 확인 조사일’도 실제 발병일과 구분해야 합니다.

## 선택 실험: 구현과 실행을 구분

| 기술 | 확인한 구현과 실행 조건 | 이번 확인 결과 |
|---|---|---|
| PyTorch MLP | 현재 [학습](../../neuroage/train.py)·[모델/저장/추론](../../neuroage/core.py); CPU PyTorch 설치, 70개 표형 특성, 명시적 출처 | 실제 학습 완료. [실측 결과](../neuroage_validation.md) 참조 |
| CPU FedAvg | 별도 `src/neuroage_mas/pipelines/federated.py`: 참여자 가중치로 상태를 집계하는 로컬 CPU 시뮬레이션; Torch·명시적 split/target/site 설정 필요 | 코드 확인만. 병원 간 연합학습·분산 운영·개인정보 보호 성과를 주장하지 않음 |
| Optuna | 별도 `pipelines/advanced_learning.py`: 기본 비활성, trial/시간/fit 예산 및 내부 fold 설정, 패키지 없으면 unavailable | 구현 확인; 이번 튜닝 실행 안 함 |
| SHAP | 별도 `src/neuroage/explainability.py`: validation에서 설명 모델 선택·가산성 검사, 의존성/모델 조건 불충족 시 차단 기록 | 구현 확인; 이번 SHAP 실행 안 함. 예측 기여도를 인과 효과로 해석하지 않음 |
| ComBat | 별도 `src/neuroage/harmonization.py`: neuroHarmonize, 확인된 site/scanner/protocol·생물학적 공변량 필요, train/fold만 fit, 미지 배치·강한 교란 차단 | 구현 확인; 이번 실행 안 함. 종단 ComBat으로 표현하지 않음 |
| 유전체 QC/PCA/PRS/GWAS | 별도 `pipelines/genomic_interface.py`, `platform/genomic_jobs.py`: PLINK BED/BIM/FAM, FID/IID 매핑, genome build, PLINK 실행 파일·적절한 가중치/출처 필요 | 래퍼·입력 검사 코드 확인; PLINK·유전 PC·PRS·GWAS 이번 실행 안 함 |

현재 공개 MLP 입력에는 유전체, 실제 MRI, 나이 특성, 3D CNN, FedAvg·SHAP·Optuna·ComBat이 포함되지 않습니다. 유전체 연계 구현이 있다는 사실과 유전체 포함 모델을 학습했다는 주장을 구분합니다. 프로필의 bootstrap·conformal·drift·TF-IDF 근거 검색·SQLite 큐와 worker 설명도 별도 연구 플랫폼의 범위이며 이번 공개 MLP 검증으로 그 실행을 입증하지 않습니다.

## 검토 순서

공개 데모는 [데이터 정의](../../data/README.md) → [참가자 분할·학습](../../neuroage/train.py) → [입력/아티팩트](../../neuroage/core.py) → [API](../../neuroage/api.py) → [테스트](../../tests/test_pipeline.py) → [지표](../../artifacts/demo/metrics.json) → [HTTP 응답](../http_verification.json)으로 확인할 수 있습니다. 별도 연구 기능은 접근 권한이 있는 원 저장소에서 계약·설정·입력 허가와 산출물의 해시를 확인한 뒤 재현해야 합니다. 이번에는 환자 자료나 제공기관 문서를 읽어 분석하거나 Git에 복사하지 않았습니다.
