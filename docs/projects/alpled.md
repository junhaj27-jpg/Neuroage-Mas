# ALPLED: 요구사항을 추적하는 통합시험 시나리오 에이전트

[포트폴리오로 돌아가기](../ai_ml_portfolio.md) · [리모트와 공개 코드로 확인한 ALPLED 저장소](https://github.com/junhaj27-jpg/jun)

## 팀 서비스와 개인 역할

ALPLED는 제안요청서·회의록을 바탕으로 요구사항·설계·테스트 등 개발 산출물을 생성·수정·관리하는 멀티 에이전트 AI-DLC 문서 자동화 **팀 프로젝트**입니다. 프로필 원문과 팀 README에서 정준하의 참여를 확인했고, 개인 담당은 **TestScenarioGenerationAgent**로 서술돼 있습니다. Python·LangGraph·FastAPI·Django·Qwen·vLLM·Qdrant·MySQL·SQLAlchemy 등은 팀 전체 구성입니다. 이 목록을 모두 개인 구현·모델 학습·운영 경험으로 적지 않습니다.

개인 사례는 선행 요구사항과 인터페이스 자료를 시험 시나리오·케이스·절차로 바꾸면서 연결 누락과 불완전한 LLM 응답을 다루는 것입니다. 이번 검토는 공개 소스 읽기이며 LLM 호출·모델 미세조정·실제 통합시험을 실행하지 않았습니다.

## 생성 흐름과 근거

| 단계 | 확인한 처리 | 코드 |
|---|---|---|
| 요청 분기 | `docs_cd=TS`, `udt_yn=N/Y` 확인, 생성/수정 분기, 부적절한 모드 실패 | [agent.py](https://github.com/junhaj27-jpg/jun/blob/main/ALPLED-CORE/agents/test_scenario/agent.py) |
| 선행 입력 | `integrated_requirement_json_list`, `reference_interface_json_list` 필수 검사, 기능 요구사항 필터·압축 | [agent.py](https://github.com/junhaj27-jpg/jun/blob/main/ALPLED-CORE/agents/test_scenario/agent.py) |
| 시나리오·추적 | 시나리오 생성 후 원본 ID와 `source_requirement_ids` 대조, 누락 요구사항 보완 | [scenario_generator.py](https://github.com/junhaj27-jpg/jun/blob/main/ALPLED-CORE/agents/test_scenario/processors/scenario_generator.py) |
| 케이스 | 시나리오별 케이스와 요구사항 참조 전달, 자료형·기본값 정규화 | [testcase_generator.py](https://github.com/junhaj27-jpg/jun/blob/main/ALPLED-CORE/agents/test_scenario/processors/testcase_generator.py) |
| 절차·상세 | 케이스 절차 뼈대에 인터페이스·화면 ID·입력·예상결과 연결, 최종 절차로 설명 생성 | [step_generator.py](https://github.com/junhaj27-jpg/jun/blob/main/ALPLED-CORE/agents/test_scenario/processors/step_generator.py) |
| 실패·정규화 | JSON 파싱/정규화, 호출·파싱 실패의 기본 생성 경로, warning과 error 반환 | [schemas.py](https://github.com/junhaj27-jpg/jun/blob/main/ALPLED-CORE/agents/test_scenario/schemas.py), [agent.py](https://github.com/junhaj27-jpg/jun/blob/main/ALPLED-CORE/agents/test_scenario/agent.py) |

공통 `LLMClient`, 병렬 호출 유틸리티와 `WorkflowState`를 사용하며 선행 `document_merge_agent` 출력을 받아 결과를 `agent_outputs`에 연결합니다. 반환되는 목록은 `scenario_json_list`, `test_case_json_list`, `step_json_list`, `step_detail_json_list`이며 `warnings`에는 보완·기본값 사용 등의 검토 정보를, `errors`에는 처리 불가 원인을 담습니다. 시험의 예상결과와 실제 `test_result`는 다른 값이며, 문서 생성만으로 시험 통과라고 쓰지 않습니다.

## 상세 검토 사례

1. **요구사항 연결 누락:** 기능 요구사항 ID가 생성된 `source_requirement_ids`에 없다면 보완 시나리오와 경고를 확인합니다. ID 연결률은 시험 내용의 충분성을 보장하지 않아 조건·입력·예상결과를 사람이 검토해야 합니다.
2. **LLM 응답 불일치:** JSON 파싱 실패 시 해당 단계의 기본 생성 경로를 사용하고 어떤 정보가 기본값으로 채워졌는지 경고로 구분합니다. 반환 성공과 내용 완결성은 별도입니다.
3. **필수 선행 입력 없음:** 요구사항 또는 인터페이스 목록 누락이면 `TS_REQUIREMENT_MISSING`, `TS_INTERFACE_REFERENCE_MISSING` 등 오류로 생성 불가를 반환합니다. 경고를 남기며 생성한 경우와 구분합니다.
4. **절차와 설명의 일치:** 확정한 최종 절차를 기준으로 설명을 생성해 수정 전 요약이 남는 문제를 줄입니다. 화면 ID·사전조건·예상결과는 인터페이스 근거와 대조합니다.

위 사례는 코드의 분기 설명이며 이번에 LLM으로 재현한 실행 결과나 정량 개선율이 아닙니다. [팀 README](https://github.com/junhaj27-jpg/jun/blob/main/README.md)와 위 반환 스키마가 검토 근거입니다. 현재 확인한 경로에서 독립 pytest 진입점은 확보하지 못했습니다. 통합 재현에는 원 저장소의 선행 상태 계약·프로젝트 의존성·허가된 입력과 LLM 실행 설정이 필요하며, 이번 저장소에 회사 문서·FT 데이터·토큰·비밀번호를 복제하지 않았습니다.
