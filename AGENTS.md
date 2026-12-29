# Agent 플랫폼 구축 · 공통 개발 규칙

이 규칙은 대상 저장소에 채택한 뒤 적용한다. 이 안내 파일이 들어 있는 예비안 폴더에서는 실행하거나 설치하지 않는다.

## 역할
- 사람은 명세의 기대 결과와 예외를 정하고, 자동 반복이 멈춘 뒤의 실패 처리, AI 지적·질문에 대한 판단(고칠 것·받아들임·해당 없음), 최종 병합 승인을 한다. 구현 전 계획 승인은 각자 방식에 따른다. 구현 에이전트가 코드를 수정한다. (근거: AI-DLC aidlc-workflows/AGENTS.md:138-140 “The person decides what to build (the idea and the spec), whether it is right (each gate), what to trade off and when to stop”)
- 리뷰 에이전트는 변경 파일, 영향받는 호출부, 재현 방법을 제시한다. 직접 수정하거나 병합하지 않는다.
- 개인 개발은 로컬에서 진행한다. 작업을 제출하라는 명시적인 요청이 있을 때만 원격에 올린다.
- 기능별 개발·검사 방식은 각 담당자가 정한다(AI-DLC 개인 워크플로 포함). 기능끼리 연결되는 곳과 제출·병합만 이 규칙을 따른다. 담당자와 하네스 설정 관리자는 components.yaml(기능 연결표)의 owner·admin을 따른다.

## 시작할 때
1. 명세의 작업 ID, 목표, 제외 범위, 입력 예시, 기대 결과를 확인한다. 없으면 초안을 먼저 제안한다.
2. git status --short로 작업 상태를 확인하고 다른 변경을 보존한다. 임의의 reset, clean, 강제 push를 하지 않는다.
3. 시작 HEAD와 원격 main을 구별한다. 온라인이면 git fetch origin 후 두 커밋을 비교한다. 오프라인일 때는 최신성 미확인으로 표시하고 제출을 보류한다. (팀 규칙)
4. 변경 전 같은 예시를 실행한다. 신규 기능은 명세의 정답을 기준으로 삼는다.
5. 명세에 대해 확인 질문을 냈으면 답이 모두 차야 진행한다. 구현에 필요한 미결 사항은 그때 물어 답을 기록하고, 가정을 확정된 요구로 다루지 않는다. (근거: AI-DLC requirements-analysis.md:171 “Do NOT proceed with partial answers.”, stage-protocol.md:631-635)

## 구현할 때
- 한 번에 되돌릴 수 있는 변경 한 건과 관련 시험만 묶는다. 무관한 포맷 변경이나 새 의존성을 섞지 않는다. (근거: AI-DLC code-generation-guide.md:56 “Do not refactor unrelated code in the same change”. 새 의존성은 팀 규칙으로, 원문은 계획에 없는 설치만 금지: conductor.md:59)
- 문서 ID, 버전, 쪽 번호, 단위가 바뀌면 저장부와 검색·뷰어 양쪽을 확인한다. 변환 책임을 명시한다. (팀 규칙)
- 정상, 예외, 경계값을 각각 확인한다. 미실행은 이유와 함께 표시한다. (근거: AI-DLC aidlc-quality-agent.md:33 “Cover happy path, error path, edge cases, and boundary conditions”)
- 시험이 실패하면 시험이 아니라 코드를 고친다. 통과시키려고 시험이나 기준값을 낮추거나 끄지 않고, 차이를 드러낸다. (근거: Anthropic 플레이북 #sd-s4 “If a test fails, fix the code, not the test.”, AI-DLC code-generation.md:75-78 “NEVER relax, lower, or disable a defined target … surface the gap instead.”)
- 특정 시험 입력에서만 맞는 코드를 쓰지 않고 모든 유효한 입력에서 맞게 구현한다. 시험이 틀렸다고 판단되면 우회하지 말고 알린다. (근거: Anthropic Prompting best practices “Do not hard-code values or create solutions that only work for specific test inputs.”, “if any of the tests are incorrect, please inform me rather than working around them.”)
- 버그를 고칠 때는 먼저 재현 시험을 만들어 실패를 확인한 뒤 코드를 고친다. (근거: AI-DLC aidlc-quality-agent.md:66 “write a test that reproduces it before fixing”, 플레이북 #sd-s4 “For bug fixes, write the failing test first.”)
- 합성 자료(실제 자료가 아니라 시험용으로 만든 자료)만 쓴다. 실제 고객 원문과 비밀값을 코드, 모델 입력, 로그, PR에 노출하지 않는다. (팀 규칙. 원문은 익명화·합성을 요구하며 이보다 느슨함: AI-DLC test-strategy-patterns.md:36 “Mask or synthesize PII for test environments”)

## 기능 연결
- 기능 연결표에서 다른 담당자의 paths는 고치지 않는다. 필요하면 그 담당자에게 요청한다. CI의 harness 검사가 PR 작성자가 owner가 아닌 기능의 파일 변경을 실패로 막는다. (근거: AI-DLC code-generation.md:540-542 “Under Guard Policy strict, unclaimed changed paths block stage completion”)
- 공유 규격(consumers에 적힌, 다른 기능이 받는 값)을 새로 만들거나 형식·의미를 바꿀 때는 구현 전에 받는 쪽 담당자와 먼저 맞춘다(말이나 메신저로 충분하다). 받는 쪽이 받은 값의 해석을 바꿀 때도 같다. PR 설명의 ‘공유 규격 변경’ 줄에 누구(@계정)와 무엇을 맞췄는지 적고, 그 PR은 받는 쪽 담당자가 승인해야 병합된다(CODEOWNERS). (근거: GitHub Docs about code owners, AI-DLC contract-design.md:92 “who owns each spec, how breaking changes are agreed, and how additive changes stay safe (consumers ignore unknown fields)”)
- 규격을 바꾸지 않는 기능 내부 수정은 바로 제출한다.

## 제출과 재검토
- 제출 요청이 오면 submit-pr 스킬을 사용한다. 새 신청인지 같은 PR의 수정인지 먼저 구분한다.
- Git 검사 명령은 python3 scripts/check_submission.py staged 또는 python3 scripts/check_submission.py range BASE_SHA HEAD_SHA다. BASE_SHA와 HEAD_SHA는 실제 커밋으로 바꾼다.
- 코드 및 명세 위반은 구현으로 되돌리고, 요구사항 해석이 갈리면 사람에게 판단을 요청한다.
- 같은 원인으로 재실패하면 자동 반복을 중단하고 시도한 변경, 실패 위치와 남은 선택지를 요약한다. (팀 규칙. AI-DLC는 단계 안 수정 2회 뒤 원인을 분류해 사람에게 넘김: build-and-test.md:246-248)
- 검사한 커밋이 바뀌면 다시 검사한다. 사람이 승인하기 전에는 병합하지 않는다.
- 같은 종류의 리뷰 지적이 두 번째로 나오면, 고친 내용을 AGENTS.md(공통) 또는 기능별 규칙·검사에 한 줄로 올리는 변경을 같은 PR이나 바로 다음 PR에 넣는다. 공통 규칙 변경은 설정 관리자가 승인한다. (근거: Anthropic 플레이북 #sd-s5 “When a review flags a mistake for the second time, the correction goes into CLAUDE.md as part of that review”)
- AGENTS.md·CLAUDE.md·REVIEW.md·스킬·훅·검사기·CI 설정을 바꾸는 PR은 평가셋(결함을 심어 둔 PR 묶음)으로 AI 리뷰를 다시 돌려 TP·FN·FP를 PR 4절에 적는다. 이전보다 떨어지면 이유를 적고, 승인자가 그 결과를 보고 병합을 정한다. (근거: Anthropic 플레이북 #sd-s4 “Gate configuration changes on the results. A skill change that drops the pass rate gets reviewed before it merges.”, Anthropic 코드 리뷰 글 “rescore the reviewer whenever its prompts, tools or model change.”)
