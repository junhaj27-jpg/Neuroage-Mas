# NeuroAge-MAS 학습·추론 검증

DB 확장 이후의 최신 결과: [ERD·SQLite DB](database.md), [통합 테스트 20개 및 DB 검증 기록](database_verification.json). 아래 14개 테스트 기록은 DB 추가 전 검증 이력입니다.

헬스케어 AI/ML Engineer 포트폴리오용 **합성 데이터 엔지니어링 데모**입니다. 임상 예측 성능을 입증한 제품이 아닙니다.

## 기존 저장소 확인

최초 구현은 [지정한 저장소](https://github.com/junhaj27-jpg/Neuroage-Mas)의 초기 commit `1530c4c`를 기준으로 했고, 당시에는 README 제목만 있었습니다. 이번 재검증 시작점은 `170053d`, main이며 시작 시 미커밋 변경은 없었습니다. 이번에는 이미 있는 학습·전처리·MLP·FastAPI·Docker 경로를 재사용하고 기존 테스트 14개를 다시 실행했습니다. 적용할 AGENTS.md와 기존 Actions는 없었으며, 다른 저장소의 코드나 데이터는 혼합하지 않았습니다.

## 설치와 재현 (Python 3.12)

```bash
python -m venv .venv
source .venv/bin/activate
pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-lock.txt
python -m neuroage.sample
python -m neuroage.train --data data/synthetic.csv --out artifacts/demo --seed 42 --epochs 250 --source "Repository CC0 synthetic fixture; generated seed 42; no human participants"
python -m pytest -q
python -m uvicorn neuroage.api:app --host 127.0.0.1 --port 8000
```

Windows 활성화는 `.venv\Scripts\Activate.ps1`입니다. 의존성 설치 환경에 맞게 CPU PyTorch wheel을 사용하세요.

## 데이터·평가 범위

[data/synthetic.csv](../data/synthetic.csv)는 저장소의 [neuroage/sample.py](../neuroage/sample.py)에서 seed 42로 생성한 CC0 예시입니다. 인공 ID 240개, 각 2회 방문, 총 480행이며 사람이 참여한 데이터가 아닙니다. 출처와 열 정의는 [data/README.md](../data/README.md)에 있습니다. 임상 지표 4개와 MRI에서 추출된 ROI 형식을 모사한 66개 열을 사용합니다. **실제 MRI에서 ROI를 추출한 데이터는 아닙니다.** 원본 MRI 볼륨, 영상 전처리, CNN 구현 또는 해부학적 atlas 매핑은 없습니다.

`participant_id`로 60/20/20% train/validation/test를 나눕니다. 동일 ID의 두 방문은 항상 같은 세트에 속합니다. 나이(age)는 목표값이고, ID·방문 번호와 함께 입력에서 제외됩니다. 모든 모델은 같은 70열, 같은 분할, 학습 세트에만 적합한 median imputer/StandardScaler를 사용합니다. 명시적 null은 보관된 중앙값으로 처리하며, 누락된 열과 무한대는 거절합니다.

Dummy(mean), Ridge(alpha 1/10/100), XGBoost(80/160 trees), PyTorch MLP(width 32/64)를 비교합니다. 검증 MAE로 파라미터와 MLP epoch를 선택합니다. MLP는 Adam, lr .003, weight decay .001, 최대 250 epoch, 개선 없는 35 epoch 후 종료를 사용합니다. 목표값 표준화 역시 train에만 적합합니다. 테스트는 모든 선택이 끝난 후 최종 비교에만 사용하며, 테스트 결과로 배포 모델을 자동 선택하지 않습니다. API는 학습된 MLP를 제공합니다.

실행 결과는 [artifacts/demo/metrics.json](../artifacts/demo/metrics.json)(환경·시드·출처·모델 파라미터·시간·MAE/RMSE), [split.json](../artifacts/demo/split.json)(세트별 ID/행 수), [mlp/metadata.json](../artifacts/demo/mlp/metadata.json)(열 순서·전처리·버전·데이터/가중치 해시), [weights.pt](../artifacts/demo/mlp/weights.pt)에 저장합니다. 학습 시간은 각 모델의 후보 탐색 및 검증을 포함한 wall time이며 공통 전처리 시간은 별도입니다. sklearn/XGBoost는 비교 실험용이며 해당 모델의 서비스 아티팩트는 저장하지 않습니다.

### 실제 실행: CC0 합성 예시, seed 42

Train 144 ID / 288행, validation 48 ID / 96행, test 48 ID / 96행입니다. ID는 모두 인공 참가자 식별자입니다. Windows 11, Intel64 Family 6 Model 140, Python 3.12.14, PyTorch 2.10.0+cpu, NumPy 2.4.2, sklearn 1.8.0, XGBoost 3.2.0에서 측정했습니다. Torch/XGBoost는 각각 1 thread, BLAS는 라이브러리 기본 설정입니다. 전체 환경은 metrics.json에 기록했습니다.

| 모델 | 검증 MAE (년) | 테스트 MAE (년) | 테스트 RMSE (년) | 테스트 ID / 행 | 후보 탐색+검증 시간 (초) |
|---|---:|---:|---:|---:|---:|
| Dummy | 13.6955 | 11.1429 | 13.2477 | 48 / 96 | 0.0013 |
| Ridge | 1.2853 | 1.0904 | 1.3592 | 48 / 96 | 0.0238 |
| XGBoost | 2.6012 | 2.1542 | 2.6378 | 48 / 96 | 1.5812 |
| PyTorch MLP | 1.3537 | 1.2674 | 1.5753 | 48 / 96 | 1.3211 |

MLP(width 32, epoch 99)는 Ridge(alpha 100)보다 테스트 MAE가 약 0.177년 높았습니다. 합성 생성식이 선형적인 나이–ROI 관계를 부여하므로 선형 Ridge가 잘 맞는 결과와 부합합니다. 검증 MAE도 Ridge 1.2853 대 MLP 1.3537로 Ridge가 낮았습니다. MLP 우수성을 주장하지 않습니다. 개선 실험은 검증 세트 안에서 더 작은 네트워크/정규화 강도 탐색과 여러 참가자 분할 seed의 안정성 평가부터 수행할 수 있습니다. 이는 제안이며 실행한 개선 결과가 아닙니다. 테스트를 반복 튜닝에 사용하지 않고, 최종 주장은 새로운 외부 평가 자료로 확인해야 합니다.


## API

앱 시작 시 한 번 아티팩트를 읽고 CPU에서 추론합니다. 누락/손상 파일은 startup을 실패시킵니다. `MODEL_DIR`로 경로를 변경할 수 있습니다. 신뢰하는 자체 생성 아티팩트만 사용하세요. `GET /health`는 상태와 버전을 반환합니다. `POST /predict`는 필수 70개 특성 키를 가진 `features`와 선택적 `actual_age`를 받습니다. 문자열·bool·비유한 수·알 수 없는 필드·누락 ROI는 422입니다. 수치는 JSON number 또는 명시적 null입니다. 실제 나이는 0~130 범위이며 BAG 계산에만 쓰입니다.

완전한 66 ROI 요청은 [data/request.json](../data/request.json)에 있습니다(축약 요청은 유효하지 않습니다).

```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/predict -H 'Content-Type: application/json' --data-binary @data/request.json
```

응답 필드: `predicted_brain_age`, `model_version`, 실제 나이가 있을 때 `bag = predicted_brain_age - actual_age`. 실제 나이를 생략하면 bag도 생략합니다. 입력 열의 JSON 순서는 무관합니다.

로컬 실제 HTTP 응답 ([scripts/check_http.py](../scripts/check_http.py)):

```json
{
  "predicted_brain_age": 74.25466918945312,
  "model_version": "tabular-mlp-1.0.0",
  "bag": 0.556866761654959
}
```

검증: `/health` 200, `/predict` 200, `roi_66` 누락 422. 자세한 응답은 [docs/http_verification.json](http_verification.json)에 있습니다.

## Linux CPU Docker

먼저 위 명령으로 `artifacts/demo/mlp`를 학습한 후 빌드합니다. 데이터 전체를 이미지에 넣지 않고 추론 코드와 MLP 아티팩트만 복사합니다. Python 3.12 slim, CPU PyTorch wheel, libgomp1, 비root 사용자로 실행하도록 구성했습니다.

```bash
docker build -t neuroage-mas:demo .
docker run --rm -p 8000:8000 --name neuroage-mas neuroage-mas:demo
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/predict -H 'Content-Type: application/json' --data-binary @data/request.json
```

현재 Windows 실행 환경에서 `docker build -t neuroage-mas:demo .`를 시도했으나 `docker` 명령을 찾을 수 없다는 CommandNotFoundException이 발생했습니다. 이번 재시도도 같은 오류로 실패했습니다. 이미지 빌드, Linux 컨테이너 기동 및 컨테이너 내 HTTP는 **미검증**입니다. Dockerfile을 제공한 사실과 Docker 실행 성공은 구분합니다. 로컬 Python API 검증 결과는 [이번 재검증 기록](revalidation.json)에 별도로 기록합니다.

## 검증·한계

[tests/test_pipeline.py](../tests/test_pipeline.py)는 참가자 분할 중복, 학습 전용 보완값/스케일, 저장 전후 전처리 및 예측 일치, 아티팩트 로딩/손상/열 순서, 정상·오류 API 요청, 비유한 수, null, 요청 순서, BAG 및 실제 나이 변경 시 예측 불변, 요청별 재로딩 방지를 검증합니다. 결과와 실제 실행 명령은 [docs/ai_ml_portfolio.md](ai_ml_portfolio.md), [docs/verification.json](verification.json)에 있습니다.

합성 생성식이 나이와 ROI에 직접 연관성을 부여하므로 낮은 오차를 임상 일반화 근거로 사용할 수 없습니다. 외부 코호트 검증, 병원/스캐너 편향, 성별 등 하위집단 평가, 불확실성·보정·임상 유용성 검증은 수행하지 않았습니다. 단일 seed, 소규모 고정 분할의 예시 실험입니다. AWS 운영, STT/TTS 학습, OCR, LLM 미세조정 이력은 이 저장소/실행으로 확인되지 않았으므로 주장하지 않습니다. 실제 의료적 판단에 사용하지 마세요.

## 이번 재검증과 자동화

2026-12-07 기존 진입점으로 다시 학습했고 동일 입력·분할·지표와 MLP width 32 / epoch 99를 확인했습니다. 동일 고정 테스트를 재실행한 것이며 새로운 외부 코호트 검증은 아닙니다. 이 테스트를 보며 파라미터를 수정하지 않았습니다. 원자료·새 타깃·유전체를 추가하지 않았습니다.

- pytest: **14 passed, 1 warning, 15.55초**. 경고는 Starlette TestClient의 httpx transport deprecation입니다. [정리한 테스트 출력](revalidation_tests.txt).
- 실제 로컬 uvicorn HTTP: health 200, predict 200, ROI 누락 422. [응답](http_verification.json).
- HTTP 검사 스크립트의 `--base-url`은 기존 서버를 대상으로 같은 정상·오류 요청을 검증합니다. [추가 로컬 서버 검증](external_http/http_verification.json)은 Docker 실행 결과가 아닙니다.
- 현재 저장소에는 기존 Actions가 없어 [합성 검증 workflow](../.github/workflows/verify.yml)를 추가했습니다. CPU 학습 → pytest → Markdown 링크 검사 → 실제 HTTP → Docker 빌드/기동 → 컨테이너 정상·오류 요청 → 합성 결과 업로드 순서입니다. push/PR/workflow_dispatch 설정이며 배포 단계는 없습니다. **아직 GitHub Actions 실행 결과는 없습니다.**

Docker가 있는 별도 환경에서 정상·오류 요청을 함께 확인할 명령:

```bash
docker build -t neuroage-mas:demo .
docker run -d --name neuroage-mas -p 8000:8000 neuroage-mas:demo
python scripts/check_http.py --base-url http://127.0.0.1:8000 --output-dir docs/container-check
docker logs neuroage-mas
docker rm -f neuroage-mas
```

각 단계는 성공 여부를 확인하고 다음 단계를 실행해야 합니다. [이번 명령·환경·Git/컨테이너 상태](revalidation.json), [이전 최초 구현 당시 기록](verification.json)을 구분해 읽으세요. 프로젝트 루트에서 `python scripts/check_markdown_links.py`로 Markdown 상대 파일 링크를 검사합니다.
