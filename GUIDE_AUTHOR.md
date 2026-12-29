# PR 올리는 사람용 안내 (초안)

내 기능을 만들어 main에 합칠 때 보는 문서다. 개발 방식은 각자 정한다(Claude Code, Codex, AI-DLC 개인 워크플로 등). 이 문서는 다른 기능과 만나는 곳과 올리는 절차만 다룬다.
규칙마다 근거는 SOURCES.md(기준별 근거 표)에 있다.

## 한눈에 보기
명세 작성 → (공유 규격을 바꾸면 합의 PR 먼저) → 개발·자체 검사 → "GitHub에 올려줘" → 필수 검사·AI 리뷰 → 지적 처리 → 승인 → 병합

## 1. 시작하기 전에
- components.yaml(기능 연결표)에서 내 기능의 paths(내가 고칠 수 있는 경로)와, 내가 보내는 값·받는 값을 확인한다.
- **공유 규격(다른 기능이 받는 값)의 형식이나 의미를 바꾸면 구현보다 합의 PR이 먼저다.** 합의 PR에는 입력 예시와 기대 동작만 담고, 받는 쪽 담당자의 승인을 받아 병합한 뒤 구현한다.
  - 예: 쪽 번호를 0부터에서 1부터로 바꾸려면, 먼저 "첫 쪽은 1로 보낸다, 뷰어는 그대로 1쪽을 연다"는 합의 PR을 뷰어 담당자에게 받는다.
- 내 기능 안에서만 바뀌고 다른 기능이 받는 값이 그대로면 합의 PR 없이 바로 개발한다.

## 2. 개발할 때 지킬 것
- 다른 담당자의 paths는 고치지 않는다. 필요하면 그 담당자에게 요청한다. CI의 harness 검사가 내가 owner가 아닌 기능의 파일 변경을 실패로 막는다.
- 정상·예외·경계값을 각각 시험으로 확인한다.
- **시험이 실패하면 시험이 아니라 코드를 고친다.** 통과시키려고 시험이나 기대값을 낮추거나 지우지 않는다. 특정 입력에서만 맞는 코드를 쓰지 않는다. 시험이 틀렸다고 생각되면 고치지 말고 알린다. (근거: Anthropic 플레이북·Prompting best practices, AI-DLC code-generation.md)
- 버그를 고칠 때는 재현 시험부터 만든다.
- 합성 자료(실제 자료가 아니라 시험용으로 만든 자료)만 쓴다. 실제 고객 자료와 비밀값은 코드, 로그, PR에 넣지 않는다.

## 3. 올리기
Claude Code(또는 Codex)에 **"GitHub에 올려줘"**라고 하면 submit-pr이 다음을 한다.
1. 최신 main을 확인하고 `submit/<작업-ID>` 브랜치를 만든다(같은 작업의 PR이 열려 있으면 그 PR에 이어 올린다).
2. 내 기능 경로만 담고, 시험과 제출 검사를 돌린다.
3. PR 양식(무엇을 왜, 영향 기능과 담당자, 관련 합의 PR, 자체 검사, 리뷰 질문)을 실제 변경에서 채운다.
4. PR 링크와 검사 상태를 알려 준다.

내가 할 일은 PR 설명이 사실과 맞는지 한 번 읽는 것이다.

## 4. PR을 올린 뒤
| 무엇이 왔나 | 할 일 |
|---|---|
| 필수 검사 실패(빨강) | 에이전트에게 "PR #번호 검사 실패 원인 고쳐서 다시 올려줘". 원인은 고치고, 시험을 고쳐서 통과시키지 않는다 |
| `[AI 리뷰]` 코멘트 | PR을 올리거나 새 커밋을 올리면 자동으로 달린다. 승인자가 지적마다 고칠 것·받아들임·해당 없음을 정하면 ‘고칠 것’은 고친다. 지적마다 아래 답변 양식으로 답한다(재제출 때 submit-pr가 함께 한다). 처음에는 AI 지적이 병합을 막지 않는다(지켜보기) |
| 승인자의 변경 요청 | 고쳐서 다시 올린다. 다시 올리면 이전 승인은 사라지고 다시 승인받아야 한다 |

리뷰 코멘트에 다는 답변 양식(팀 규칙):
```
**[답변 · 고침]**   (또는 안 고침 / 질문)
- 처리 내용: 무엇을 어떻게 고쳤나, 안 고친 이유, 묻고 싶은 것
- 바뀐 곳: `파일:줄` (커밋 abc1234)
- 확인: 돌린 시험과 결과, 미실행이면 이유
```

## 5. 병합
작성자 외 1명이 승인하고(공유 규격 파일이 바뀌었으면 받는 쪽 담당자 승인도), 필수 검사가 통과하고 ‘고칠 것’ 지적이 고쳐지면 병합한다. 처음에는 모든 PR에 1명이고, 위험 등급별 인원은 시범 자료가 쌓인 뒤 정한다. (근거: Anthropic 코드 리뷰 글 “start strict and loosen with evidence”)

## 권장 (각자 선택)
개인 개발 단계라 공통 규칙으로 강제하지 않는다(각자 방식). 원문에 있는 방법이라 쓰면 도움이 된다.
- **구현 전 계획 승인**: start-task 뒤 바꿀 파일·순서·시험을 계획으로 적고, 사람이 승인한 뒤 구현한다. 승인한 계획을 PR에 링크하면 AI 리뷰가 diff를 계획과 대조할 수 있다. (근거: AI-DLC 13-customization.md:298-299 “Before code generation builds from a code plan, AI-DLC asks you to approve that plan.”, 플레이북 #sd-s3 “Commit the approved plan as plan.md. The plan joins the audit trail, and the PR review play (Stage 5: Deploy) checks the eventual diff against it.”)
- **명세 항목 ↔ 시험 연결**: 명세의 예시마다 ID(예: T002-1)를 붙이고, 그 예시를 확인하는 시험 이름이나 주석에 같은 ID를 적는다. PR 4절 표에서 빠진 ID가 바로 보인다. (근거: AI-DLC sensors/aidlc-traceability.md:34 “Fails on `GAP`, `ORPHAN`, missing coverage rows, or undeclared upstream IDs.” AI-DLC 기록 파일이 있어야 도는 센서라 그대로는 못 쓰고 같은 효과만 낸다)
- **중요 규칙의 시험 빈틈 찾기(ACH)**: 꼭 지켜야 하는 규칙(예: 개인정보, 개수 제한)을 골라, 그 규칙을 어기는 결함을 코드 사본에 넣어 보고 기존 시험이 못 잡으면 ‘지금 코드에선 통과·결함 코드에선 실패’하는 시험을 만든다. 만든 시험은 일반 PR처럼 리뷰받고 저장소에 남긴다. 지금 코드를 기준으로 하므로 이미 있는 결함은 못 찾는다. PR마다가 아니라 필요할 때 따로 한다. (근거: Meta ACH 논문 §1 “currently not caught (unkilled) by any existing test case”, §4.1 “ACH submits tests, as diffs, through the normal review process”, §7 “ACH is an offline technology”, §8; AI-DLC test-strategy-patterns.md:52-57 변이 시험)

## 막혔을 때 (GitHub·훅 메시지)
| 메시지 | 뜻 | 할 일 |
|---|---|---|
| `Required status check "…" is failing` | 필수 검사 실패 | 원인을 고쳐 다시 올린다 |
| `Required status check "…" is expected` | 필수 검사가 돌지 않음 | 워크플로를 바꿨는지 확인한다. 검사 이름을 바꾸면 병합되지 않는다 |
| harness `다른 담당자 기능의 파일 변경` | components.yaml에서 내가 owner가 아닌 기능의 파일을 바꿈 | 그 파일을 빼고, 필요한 변경은 그 담당자에게 요청한다 |
| `ai-review` 실패 | 최신 커밋에 대한 AI 리뷰 요약이 없거나 양식이 빠짐(새 커밋을 올리면 다시 리뷰해야 함). 하네스 파일만 바꾼 PR은 해당 없음 | 작업 기록을 보고 다시 돌린다. 토큰이 없는 저장소면 승인자에게 “PR <번호> 리뷰해줘”를 요청한다 |
| `pr-rules` 실패 | PR 양식 1~4절이 비었거나, 공유 규격(contracts/)을 바꿨는데 합의 PR 링크(#번호)가 없음 | PR 설명을 채우거나 링크를 넣는다(설명을 고치면 다시 검사됨) |
| `secrets` 실패 | 커밋에 비밀값으로 보이는 내용이 있음(값은 로그에 가려짐) | 그 값을 지우고 키를 바꾼다. 커밋 이력에 남았으면 설정 관리자에게 알린다 |
| `At least 1 approving review is required` | 승인 없음 | 승인자에게 리뷰를 요청한다 |
| `Waiting on code owner review from …` | 공유 규격 파일의 받는 쪽 담당자 승인 대기 | 합의 PR 절차를 지켰는지 확인하고 담당자에게 요청한다 |
| `All comments must be resolved` | 해결되지 않은 리뷰 코멘트가 있음(지켜보기가 끝나 ‘대화 해결 필수’를 켠 뒤에만 나옴) | 고치거나 답한 뒤 해결 처리한다 |
| `New changes require approval from someone other than the last pusher` | 마지막으로 올린 사람이 아닌 다른 사람의 승인이 필요 | 다른 사람에게 승인을 요청한다 |
| 훅 `submit/ 브랜치만 허용` | main이나 다른 브랜치로 직접 push함 | "GitHub에 올려줘"로 올린다 |
| 훅 `제출 제외 경로 발견` | .env, 키 파일, customer-data가 섞임 | 그 파일을 빼고 다시 올린다 |

## 하지 말 것
- main에 직접 push, 강제 push, 훅 건너뛰기(`--no-verify`)
- 시험 삭제·기대값 낮추기·특정 입력만 맞추는 코드
- 봇이나 자동화로 승인하기
