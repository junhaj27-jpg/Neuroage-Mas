# Brain MRI: 영상·마스크·공간 정보로 결과 검토

[포트폴리오로 돌아가기](../ai_ml_portfolio.md) · [확인한 저장소](https://github.com/junhaj27-jpg/mri)

## 문제와 역할

프로필 원문은 정준하의 원본 영상 처리·시각화 프로토타입 개발을 설명합니다. 표형 ROI를 입력하는 NeuroAge-MAS와 달리 DICOM·NIfTI 볼륨에서 시작해 영상, 마스크, 부피와 3D 표면을 확인하는 연구용 웹 프로토타입입니다. 기존 공개 코드를 대조한 뒤 별도 Brain MRI 작업 사본에 CPU 합성 ROI 분할 비교를 구현·실행했습니다. 실제 환자 영상이나 외부 뇌 추출 도구는 실행하지 않았습니다.

## 상세 흐름과 코드 근거

| 단계 | 구현에서 확인한 내용 | 공개 코드 |
|---|---|---|
| DICOM/NIfTI | DICOM 시리즈 로딩, NIfTI canonical 변환, 배열·affine·spacing·메타데이터 관리 | [mri_loader.py](https://github.com/junhaj27-jpg/mri/blob/main/mri_loader.py) |
| 2D 검토 | 백분위수 강도 정규화, axial/coronal/sagittal 슬라이스, mask/region overlay | [preprocessing.py](https://github.com/junhaj27-jpg/mri/blob/main/preprocessing.py), [backend/server.py](https://github.com/junhaj27-jpg/mri/blob/main/backend/server.py) |
| 마스크 품질 | 최대 연결 요소·조각·경계 접촉 등 진단, 뇌 추출과 디버그 후보 마스크 구분 | [brain_mask.py](https://github.com/junhaj27-jpg/mri/blob/main/brain_mask.py), [skull_stripping.py](https://github.com/junhaj27-jpg/mri/blob/main/skull_stripping.py) |
| 영역 부피 | label별 voxel 집계, spacing 곱으로 mm³, 1000으로 나눠 mL, CSV 출력 | [region_segmentation.py](https://github.com/junhaj27-jpg/mri/blob/main/region_segmentation.py) |
| 3D 메시 | Marching Cubes, 다운샘플링·평활화·연결 요소 검사, GLB/STL export | [mesh_builder.py](https://github.com/junhaj27-jpg/mri/blob/main/mesh_builder.py) |
| 보고서 | 슬라이스·마스크·부피를 PDF 보고서로 구성 | [report.py](https://github.com/junhaj27-jpg/mri/blob/main/report.py) |
| 기존 smoke 검사 | metadata의 volume/shape/spacing 및 슬라이스 PNG 응답 확인 | [tools/check_mri_slice_api.py](https://github.com/junhaj27-jpg/mri/blob/main/tools/check_mri_slice_api.py) |

부피 공식은 `voxel 수 × spacing_z × spacing_y × spacing_x / 1000` cm³입니다. 예를 들어 20,000 voxel에서 1×1×1 mm이면 20 cm³, 0.5×0.5×2 mm이면 10 cm³입니다. 숫자는 계산 설명용입니다. 마스크 기반 부피를 시각화 메시의 매끄러운 외형과 구분하고, label·공간 단위·배열 축 순서를 함께 확인해야 합니다.

원문의 ‘영상 공간 정보 관리’를 모든 DICOM 방향·사선 격자의 정확한 물리 좌표 보장으로 확대하지 않습니다. 현재 DICOM 로더는 spacing 기반 대각 affine을 만들고 InstanceNumber 순서와 방향 메타데이터를 다룹니다. 사선 촬영, shear, 서로 다른 영상/마스크의 정합 정확성은 별도 검증이 필요합니다. 마스크가 경계에 닿거나 조각이 있다는 사실만으로 오류나 질병을 확정할 수 없습니다.

## 외부 도구와 실행 조건

HD-BET·SynthStrip 뇌 추출, SynthSeg·FastSurfer 영역 분할 경로는 실행 파일·모델 가중치·도구별 라이선스와 호환 환경을 별도로 준비해야 합니다. `build_final_brain_mesh_from_mask`는 신뢰하는 뇌 추출 방법의 마스크를 요구합니다. 밝기 임계값 디버그 후보는 종양 분할 성능으로 표현하지 않습니다. 이번에는 이 도구의 설치·분할 정확도·실제 실행 성공을 확인하지 않았습니다.

기술 맥락: Python·NumPy·pydicom·NiBabel·scikit-image·trimesh는 영상/메시 처리, Three.js·Plotly는 표시, Streamlit 및 별도 HTTP backend는 UI/요청 연결에 해당합니다. `backend/server.py`는 표준 라이브러리 HTTP 서버 경로로 확인했으며 현재 NeuroAge FastAPI와 동일 서버라고 설명하지 않습니다.

원 저장소에서 허가된 비식별 예시 영상과 도구 설정을 준비하고 서버의 8000 포트에 영상을 로드한 뒤 `python tools/check_mri_slice_api.py`를 실행할 수 있습니다. **명령 경로만 코드에서 확인했으며 이번에는 실행하지 않았습니다.** 예상 산출물은 `region_volumes.csv`, GLB/STL, PDF이지만 이번에 재생성하거나 임상 샘플을 Git에 포함하지 않았습니다. [공개 README](https://github.com/junhaj27-jpg/mri/blob/main/README.md)의 화면 자료와 위 코드가 현재 검토 가능한 근거입니다.

## 추가 실행: PyTorch 2D 합성 ROI 분할

기존 NIfTI 저장/로딩·정규화·axial 슬라이스·밝은 후보 마스크와 기존 오버레이 렌더러를 재사용했습니다. 작은 2D U-Net을 CPU에서 학습하고 원본 volume ID 단위 train 36/validation 12/test 12개로 분리했습니다. 각 볼륨의 8개 슬라이스는 하나의 세트에만 속하며 검증 세트에서 기존 기준선 percentile과 모델 checkpoint·확률 threshold를 선택했습니다.

| 방법 | validation Dice | test Dice | test IoU |
|---|---:|---:|---:|
| Threshold | 0.5973 | 0.5368 | 0.4283 |
| Tiny U-Net | 0.9602 | 0.9687 | 0.9399 |

이 수치는 자체 생성 CC0 타원체 합성 ROI, seed 42, test 12볼륨·96슬라이스의 macro-volume Dice/IoU입니다. 빈 정답 2볼륨/56슬라이스를 포함하며 둘 다 비면 1, 한쪽만 비면 0입니다. nonempty-GT 볼륨만 계산한 U-Net Dice/IoU는 0.9625/0.9279입니다. 저대비·고노이즈 예시와 빈 마스크 예시를 입력·정답·양쪽 예측·오버레이로 생성했습니다. U-Net은 29,321 parameters, epoch 40 / threshold .65, CPU 학습·검증 약 140.69초입니다.

검증은 **13 passed**이며 볼륨·슬라이스 분할 누수, 빈 마스크 지표, 기존 NIfTI roundtrip, 기준선 재사용, checkpoint 재로딩/변조, test 미로딩과 validation 선택, overlay PNG를 확인했습니다. 원래 서버 renderer와 공통 renderer의 PNG 바이트도 3개 fixture에서 동일했습니다. [검증된 결과 사본·코드 경로·해시](../brain_mri_segmentation_results.json)를 제공합니다.

새 구현은 [확인된 Brain MRI 저장소](https://github.com/junhaj27-jpg/mri)의 커밋 `90638cf`에 게시했습니다. [실험 안내](https://github.com/junhaj27-jpg/mri/blob/90638cf/docs/synthetic_segmentation.md) → [생성 코드](https://github.com/junhaj27-jpg/mri/blob/90638cf/segmentation/data.py) → [학습](https://github.com/junhaj27-jpg/mri/blob/90638cf/segmentation/train.py) → [평가](https://github.com/junhaj27-jpg/mri/blob/90638cf/segmentation/evaluate.py) → [테스트](https://github.com/junhaj27-jpg/mri/blob/90638cf/tests/test_segmentation.py) 순서로 검토할 수 있습니다. [실측 결과](https://github.com/junhaj27-jpg/mri/blob/90638cf/artifacts/synthetic_segmentation/metrics.json)와 [비교 그림](https://github.com/junhaj27-jpg/mri/blob/90638cf/artifacts/synthetic_segmentation/comparison.png)도 제공합니다. 기존 공개 [NIfTI 로더](https://github.com/junhaj27-jpg/mri/blob/main/mri_loader.py), [임계값 처리](https://github.com/junhaj27-jpg/mri/blob/main/utils/tumor_analysis.py), [서버 오버레이](https://github.com/junhaj27-jpg/mri/blob/main/backend/server.py)가 재사용 출발점입니다. 코드나 영상 볼륨을 이 포트폴리오 저장소로 복사하지 않았습니다.

원 Brain MRI 저장소에서 실제 실행한 명령:

```bash
python -m segmentation.generate --out data/synthetic_segmentation --seed 42
python -m segmentation.train --data data/synthetic_segmentation --out artifacts/synthetic_segmentation --epochs 40 --seed 42
python -m segmentation.evaluate --data data/synthetic_segmentation --run artifacts/synthetic_segmentation
python -m pytest -q -p no:cacheprovider --tb=short
```

이는 같은 합성 생성식 안의 단일 seed 비교입니다. 환자·스캐너·병변·실제 해부학적 영역의 분할 성능, 진단 유효성, HD-BET/SynthSeg 성능을 입증하지 않습니다. 최적 epoch가 사전 상한 40이므로 수렴 여부도 확정하지 않았습니다.
