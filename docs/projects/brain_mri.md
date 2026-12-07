# Brain MRI: 영상·마스크·공간 정보로 결과 검토

[포트폴리오로 돌아가기](../ai_ml_portfolio.md) · [확인한 저장소](https://github.com/junhaj27-jpg/mri)

## 문제와 역할

프로필 원문은 정준하의 원본 영상 처리·시각화 프로토타입 개발을 설명합니다. 표형 ROI를 입력하는 NeuroAge-MAS와 달리 DICOM·NIfTI 볼륨에서 시작해 영상, 마스크, 부피와 3D 표면을 확인하는 연구용 웹 프로토타입입니다. 이번 작업에서는 공개 코드의 존재와 동작 경로를 읽어 확인했으며 영상 처리·임상 데이터·외부 도구를 실행하지 않았습니다.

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
