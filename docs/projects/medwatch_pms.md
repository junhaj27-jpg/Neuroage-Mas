# MedWatch PMS: 규칙과 승인 당시 근거를 추적하는 업무 흐름

[포트폴리오로 돌아가기](../ai_ml_portfolio.md) · [확인한 저장소](https://github.com/junhaj27-jpg/medical-divice-pms)

## 문제와 역할

프로필 원문은 정준하의 의료기기 RA·QA 업무 지원 포트폴리오 개발을 설명합니다. 사건 접수, 위험도, CAPA, 규제보고 검토와 리콜이 분산되면 후속 담당자가 판단 근거를 되짚기 어렵습니다. 대표 흐름은 **불만 접수 → 이상사례 판단 → 위험평가 → CAPA 검토·등록 → 보고 검토 → 리콜 검토 → 관리자 승인 → 조치 완료·종료**입니다. 이번에는 공개 코드·기존 테스트·안내 문서를 확인했으며 Django DB나 사건 자료를 실행하지 않았습니다.

## 상세 흐름과 검토 근거

| 단계 | 구현 설명 | 확인한 공개 근거 |
|---|---|---|
| 접수·상태·권한 | 사건별 상태와 선행조건, STAFF/RA_QA/ADMIN 역할, 본인 사건과 개별 객체 권한, 담당자·기한 | [models.py](https://github.com/junhaj27-jpg/medical-divice-pms/blob/main/pms/models.py), [services.py](https://github.com/junhaj27-jpg/medical-divice-pms/blob/main/pms/services.py) |
| 위험평가·CAPA | 심각도×발생 가능성, 위험등급, 고위험 선행조건, 원인·시정/예방조치·증빙·효과성 평가·재조치 | [services.py](https://github.com/junhaj27-jpg/medical-divice-pms/blob/main/pms/services.py), [test_workflow.py](https://github.com/junhaj27-jpg/medical-divice-pms/blob/main/pms/test_workflow.py) |
| 규칙 적용 | 규칙의 버전·상태·근거, 명시적 사건 적용, 당시 입력·계산값 snapshot, 변경 영향 후보 검토 | [rule_impact.py](https://github.com/junhaj27-jpg/medical-divice-pms/blob/main/pms/rule_impact.py), [test_impact.py](https://github.com/junhaj27-jpg/medical-divice-pms/blob/main/pms/test_impact.py) |
| 리콜·회수 | 제품·UDI·LOT·시리얼, 거래처 통보·회신·부분 회수, 대상/회수 수량·미회수 사유 | [models.py](https://github.com/junhaj27-jpg/medical-divice-pms/blob/main/pms/models.py), [test_workflow.py](https://github.com/junhaj27-jpg/medical-divice-pms/blob/main/pms/test_workflow.py) |
| 승인·감사 | 요청 당시 허용 필드·관련 객체 내용을 정규화해 hash/snapshot, 변경 시 승인 무효·재승인, 승인/반려 이력 및 append-only 감사 모델 | [approval_integrity.py](https://github.com/junhaj27-jpg/medical-divice-pms/blob/main/pms/approval_integrity.py), [test_integrity.py](https://github.com/junhaj27-jpg/medical-divice-pms/blob/main/pms/test_integrity.py) |

규칙 조회와 사건에 실제 적용한 이력은 다릅니다. 새 규칙의 영향 분석만으로 기존 사건 기한을 자동 변경하지 않으며 명시적 재적용과 근거 검사를 요구합니다. 승인 스냅샷은 사건·위험평가·CAPA·보고·리콜·규칙 적용·증빙의 허용 필드를 대상으로 하며, 서술 원문과 환자정보를 그대로 복제하지 않습니다. 같은 객체 ID라도 승인 대상 내용이 달라지면 재승인이 필요합니다. 과거 snapshot·decision을 덮어쓰지 않고 변경 범위와 감사 이력을 남깁니다.

원문에 있는 반복 LOT 불만과 회수율 설명도 검토 사례입니다. 가령 대상 100개 중 회수 70개이면 70%지만, 나머지 거래처·잔여 수량·미회수 사유·후속 연락을 함께 확인해야 합니다. 이 숫자는 실제 운영 지표가 아닙니다. 위험점수와 보고 기한 규칙은 데모 내부 기준이며 법정 기한·규제 준수·전자서명을 자동 보장하지 않습니다.

## 재현 조건과 미실행 범위

기술 맥락: Django·DRF·SQLite/PostgreSQL은 업무 서버/저장, 서버 PDF와 규칙 기반 RA 도우미는 검토 지원에 해당합니다. 외부 AI 어댑터가 있더라도 실제 공급자 호출·LLM 학습·AWS 운영 이력으로 확대하지 않습니다.

원 저장소에서 의존성과 별도 테스트 DB를 준비한 뒤 다음 기존 테스트를 실행할 수 있습니다.

```bash
python manage.py test pms.test_workflow pms.test_impact pms.test_integrity --noinput
```

테스트 모듈과 클래스는 확인했지만 위 명령은 **이번 작업에서 실행하지 않았습니다**. 기존 README의 과거 테스트 수를 이번 통과 수로 옮기지 않았습니다. [규칙 개정·승인 시연 안내](https://github.com/junhaj27-jpg/medical-divice-pms/blob/main/IMPACT_APPROVAL_GUIDE.md)에서 절차와 검토 자료의 형태를 확인할 수 있습니다. 사건 DB, 승인 스냅샷 원본, 환자 자료, 내부 회사 증빙은 현재 Git 저장소에 복사하지 않았습니다.
