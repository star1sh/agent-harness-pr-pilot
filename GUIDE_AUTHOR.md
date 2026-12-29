# 작성자 가이드

내 기능을 만들어 main에 합칠 때 순서대로 보는 문서입니다. 코드는 내가 직접 고치지 않고 Claude Code(또는 Codex)에게 말로 시킵니다. 규칙 원문은 AGENTS.md, 규칙마다의 근거는 SOURCES.md에 있습니다.

## GitHub PR 페이지에서 볼 곳
| 보고 싶은 것 | 어디서 | 예: 시험 저장소 PR #35 |
|---|---|---|
| 검사 결과와 병합이 막힌 이유 | Conversation 탭 맨 아래 병합 상자. 검사 기록(로그)은 Checks 탭 | [PR 페이지](https://github.com/star1sh/agent-harness-pr-pilot/pull/35) · [Checks](https://github.com/star1sh/agent-harness-pr-pilot/pull/35/checks) |
| AI 리뷰 요약 `[AI 리뷰] 결과` | Conversation 탭의 코멘트. AI가 쓴 검사 보고서라 병합을 막거나 열지 않음 | [1회째](https://github.com/star1sh/agent-harness-pr-pilot/pull/35#issuecomment-8178082551) · [2회째](https://github.com/star1sh/agent-harness-pr-pilot/pull/35#issuecomment-8178165190) |
| AI 줄 코멘트(🔴 🟡 🟣) | Files changed 탭의 해당 줄 바로 아래. Conversation 탭에도 묶음으로 보임 | [🔴 빈 목록](https://github.com/star1sh/agent-harness-pr-pilot/pull/35#discussion_r5083122550) · [🔴 list가 아닌 값](https://github.com/star1sh/agent-harness-pr-pilot/pull/35#discussion_r5083122559) · [🟡 예외 시험](https://github.com/star1sh/agent-harness-pr-pilot/pull/35#discussion_r5083122567) |
| 내 답변(✅ ❌ ❓) | 그 줄 코멘트 대화 안 | [✅ 고침](https://github.com/star1sh/agent-harness-pr-pilot/pull/35#discussion_r5083135246) |
| 승인자 결정 `승인 검토` | Conversation 탭에 ‘requested changes’(반려) 또는 ‘approved’(승인) 표시와 함께 보이는 리뷰. 이것이 병합을 막거나 엶 | [변경 요청](https://github.com/star1sh/agent-harness-pr-pilot/pull/35#pullrequestreview-6541532316) · [승인](https://github.com/star1sh/agent-harness-pr-pilot/pull/35#pullrequestreview-6541569853) |

## 한 바퀴 예: PR #35 (반려 → 수정 → 승인)
1. 작성자가 PR을 올림 → 자동 검사 5개 통과. AI 리뷰가 아직 없어 ai-review는 ‘Expected’(대기)이고 병합이 막힘
2. 승인자가 AI 리뷰를 돌림 → 줄 코멘트 3건(🔴 2, 🟡 1)과 요약 1회째 → ai-review 통과
3. 승인자가 ‘변경 요청’(승인 검토 3번 표: 3건 모두 고칠 것) → PR이 ‘Changes requested’가 되고 병합이 막힘
4. 작성자가 AI에게 “고칠 것으로 정해진 지적을 고쳐서 다시 올려줘” → 새 커밋, PR 설명 6칸 갱신, 지적마다 ✅ 답변 → 자동 검사는 다시 통과, ai-review는 새 커밋이라 다시 대기
5. 승인자가 AI 리뷰를 다시 돌림(2회째) → 고쳐진 것 확인, 새 🟡 1건은 요약의 ‘이전 범위 지적’에 → ai-review 통과
6. 작성자가 PR 설명을 고치고, 승인자가 ‘승인’(새 🟡은 받아들임, 별도 작업으로) → 병합 상자가 초록
7. 작성자가 병합

## 처음 한 번 준비
- 팀 저장소를 내 PC에 받습니다(`git clone`).
- 훅을 켭니다: `git config --local core.hooksPath hooks`. 켜기 전에 hooks/ 내용을 읽어 봅니다. 훅은 비밀값 파일 커밋과 main 직접 push를 막아 줍니다.
- GitHub CLI에 내 계정으로 로그인합니다: `gh auth login`.
- components.yaml에서 내가 담당하는 기능(owner)과 내가 고칠 수 있는 경로(paths)를 확인합니다.

## 1. 만들 것 정하기(명세)
- Claude Code에 이렇게 말합니다: “개발 시작 T005: 검색에 연도 필터를 넣고 싶어”
- AI가 모르는 점을 묻습니다(예: “연도가 없는 자료는 어떻게 할까요?”). 답합니다.
- AI가 `specs/T005/spec.md` 초안을 보여 줍니다. 목표, 하지 않을 것, 정상·예외 예시와 기대 결과, 완료 조건을 확인하고 맞으면 “확정”이라고 합니다.
- 다른 기능과 주고받는 변수·함수·값이 바뀌게 되면, 그 기능 담당자에게 먼저 말로 알리고 맞춥니다.

## 2. 개발
- AI가 코드와 시험을 만들고 내 PC에서 시험을 돌립니다.
- AI가 멈추고 물으면(요구를 어떻게 해석할지 갈릴 때) 답합니다.
- 시험이 실패하면 시험을 고쳐서 통과시키지 않습니다. AI가 코드를 고칩니다.

## 3. PR 문서화와 올리기
“GitHub에 올려줘”라고 합니다. AI가 최신 main을 확인하고, `submit/<작업 ID>` 브랜치를 만들고, 검사를 돌린 뒤, PR 설명(양식 6칸)을 실제 변경으로 채워 PR을 만듭니다.

PR 설명은 리뷰어와 나중에 보는 사람이 읽는 결정 기록입니다. 아래를 확인하고, 틀리거나 빠진 것이 있으면 “PR 설명의 ○○를 고쳐줘”라고 합니다.

| 칸 | 확인할 것 |
|---|---|
| 1. 해결할 문제 | 무엇을 왜 하는지, 명세 링크. 공유 규격이 바뀌었으면 ‘공유 규격 변경’ 줄에 누구(@계정)와 무엇을 맞췄는지 |
| 2. 구현 결정 | 고른 방법과, 다른 방법을 고르지 않은 이유가 실제와 맞는지 |
| 3. 제출 기준 | AI가 채움(기준 커밋, 검사한 커밋) |
| 4. 자체 검사 | 표의 ‘실제 결과’가 정말 돌린 결과인지(예상값을 적지 않았는지) |
| 5. 집중 리뷰 요청 | 리뷰어가 꼭 봐 줬으면 하는 곳과 질문. 빠졌으면 AI에게 보태게 함 |
| 6. 재제출 이력 | 처음엔 비어 있음. 다시 올릴 때 AI가 채움 |

## 4. PR을 올린 뒤 GitHub에서 볼 곳
PR 페이지 아래쪽 검사 목록을 봅니다. 모두 초록이면 됩니다.

| 검사 | 보는 것 |
|---|---|
| harness | 제출 규칙(금지 파일, 담당이 아닌 기능의 파일) |
| secrets | 비밀값 |
| tests | 시험 전부 |
| pr-rules | PR 설명 빈칸, 공유 규격 변경 줄. 지워진 시험이 있으면 경고 |
| ai-review 또는 ai-review-auto | AI 리뷰가 최신 커밋에 올라왔는지 |

빨강이면 Claude Code에 “PR #12 검사 실패 원인 고쳐서 다시 올려줘”라고 합니다. PR 설명 문제(pr-rules)면 설명만 고치면 다시 검사됩니다.

## 5. AI 리뷰가 달리면
- 저장소가 자동 실행 방식이면 PR을 올리면 몇 분 안에, 직접 실행 방식이면 승인자가 돌렸을 때 달립니다.
- 읽는 법: 🔴 Important(병합 전에 고칠 버그), 🟡 Nit(사소한 문제), 🟣 Pre-existing(이 PR 전부터 있던 문제). 각 코멘트에 판정·위치·문제·근거·영향·재현·제안이 한 줄씩 있습니다.
- 고치는 것은 승인자가 ‘고칠 것’으로 정한 지적만입니다. 승인자의 승인 검토 코멘트 3번 표에 있습니다.
- “PR #12에서 고칠 것으로 정해진 지적을 고쳐서 다시 올려줘”라고 합니다. AI가 고치고, 지적마다 답변을 답니다: ✅ 고침 / ❌ 안 고침(이유) / ❓ 질문. 답변이 맞는지 내가 확인합니다.
- 다시 올리면 자동 검사가 다시 돕니다. AI 리뷰는 자동 실행이면 다시 돌고, 직접 실행이면 승인자가 다시 돌릴 때까지 ai-review가 대기입니다. 이전 승인은 사라지고, 변경 요청은 승인자가 다시 볼 때까지 남습니다.
- AI가 통과할 때까지 혼자 반복하지 않습니다. 한 번 고칠 때마다 내가 “다시 올려줘”라고 시키고 승인자가 다시 봅니다. 같은 PR의 AI 리뷰가 3회째면 다음 수정 전에 접근부터 다시 봅니다.

## 6. 반려(변경 요청)됐을 때
- 승인자의 ‘승인 검토’ 코멘트에서 ‘결정: 변경 요청’ 줄과 이유, 3번 표(고칠 것)를 봅니다.
- 무엇을 고치라는지 모르겠으면 그 코멘트에 질문으로 답합니다.
- 고친 뒤 5번처럼 다시 올리면 승인자가 다시 봅니다.

## 7. 승인되면
- 필수 검사가 모두 초록이고 승인이 있으면 PR 아래 ‘Merge’ 버튼이 열립니다. 작성자나 승인자가 병합합니다.
- “Merging is blocked”가 보이면 아래 표에서 이유를 찾습니다.

## 막혔을 때 (GitHub·훅 메시지)
| 메시지 | 뜻 | 할 일 |
|---|---|---|
| `Required status check "…" is failing` | 필수 검사 실패 | 원인을 고쳐 다시 올린다 |
| `Required status check "…" is expected` | 필수 검사가 돌지 않음 | 워크플로를 바꿨는지 확인한다. 검사 이름을 바꾸면 병합되지 않는다 |
| harness `다른 담당자 기능의 파일 변경` | 내가 owner가 아닌 기능의 파일을 바꿈 | 그 파일을 빼고, 필요한 변경은 그 담당자에게 요청한다 |
| `pr-rules` 실패 | PR 설명 1~4칸이 비었거나, 공유 규격(contracts/)을 바꿨는데 ‘공유 규격 변경’ 줄에 맞춘 상대(@계정)가 없음 | PR 설명을 채우거나 그 줄에 누구와 무엇을 맞췄는지 적는다(설명을 고치면 다시 검사됨) |
| `secrets` 실패 | 커밋에 비밀값으로 보이는 내용이 있음(값은 로그에 가려짐) | 그 값을 지우고 키를 바꾼다. 커밋 이력에 남았으면 설정 관리자에게 알린다 |
| `ai-review` 실패, 또는 `"ai-review" is expected`(직접 실행) | 최신 커밋에 대한 AI 리뷰 요약이 없거나 양식이 덜 참. 새 커밋에는 다시 리뷰할 때까지 결과가 없음. 하네스 파일만 바꾼 PR은 해당 없음 | 승인자에게 “PR <번호> 리뷰해줘”를 요청한다 |
| `ai-review-auto` 실패(자동 실행) | 자동 리뷰가 끝나지 않았거나 요약이 올라가지 않음 | 작업 기록을 보고 다시 돌린다. 인증 비밀값이 없으면 설정 관리자에게 알린다 |
| `At least 1 approving review is required` | 승인 없음 | 승인자에게 리뷰를 요청한다 |
| `Waiting on code owner review from …` | 공유 규격 파일의 받는 쪽 담당자 승인 대기 | 그 담당자와 맞췄는지 확인하고 승인을 요청한다 |
| `Changes requested` | 승인자가 변경을 요청함 | 6번을 본다 |
| `New changes require approval from someone other than the last pusher` | 마지막으로 올린 사람이 아닌 다른 사람의 승인이 필요 | 다른 사람에게 승인을 요청한다 |
| 훅 `submit/ 브랜치만 허용` | main이나 다른 브랜치로 직접 push함 | “GitHub에 올려줘”로 올린다 |
| 훅 `제출 제외 경로 발견` | .env, 키 파일, customer-data가 섞임 | 그 파일을 빼고 다시 올린다 |

## 하지 말 것
- 코드 직접 고치기, main에 직접 push, 강제 push, 훅 건너뛰기(`--no-verify`)
- 시험 삭제, 기대값 낮추기, 특정 입력에서만 맞는 코드
- 봇이나 자동화로 승인하기
- 실제 고객 자료나 비밀값을 코드·로그·PR에 넣기(시험에는 시험용으로 만든 자료만)
