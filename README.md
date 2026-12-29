# agent-harness-pr-pilot

협업 하네스(PR 제출·리뷰·승인 규칙)를 실제 GitHub에서 시험하는 저장소입니다. 코드는 시험하려고 만든 작은 예제 프로그램(쪽 번호를 다루는 pages·viewer)이고, 실제 회사 코드나 고객 자료는 없습니다.

## 들어 있는 것
| 무엇 | 파일 |
|---|---|
| 시험용 예제 코드: pages(쪽 목록을 보내는 기능) → viewer(쪽 번호를 화면 글자로 만드는 기능) | `pages.py`, `viewer.py` |
| 공유 규격: pages가 보내고 viewer가 받는 값(첫 쪽 번호는 0부터) | `contracts/pages.json` |
| 예제 코드 시험 | `test_pages.py`, `test_viewer.py`, `test_integration.py`(두 기능을 이어서 확인) |
| 하네스 규칙 | `AGENTS.md`, `CLAUDE.md`, `REVIEW.md`(AI 리뷰 기준), `components.yaml`(기능 연결표), `.github/CODEOWNERS`, `.github/pull_request_template.md` |
| 스킬 | `.claude/skills/start-task`(“개발 시작”), `submit-pr`(“GitHub에 올려줘”), `review-pr`(“PR <번호> 리뷰해줘”, 승인자용) |
| 검사 스크립트 | `scripts/check_submission.py`(제출 규칙, 담당이 아닌 기능의 파일 변경), `scripts/post_review.py`(리뷰·답변을 양식대로 게시), `scripts/check_ai_review.py`(AI 리뷰가 최신 커밋에 있었는지) |
| PR 규칙·비밀값 검사 | `scripts/check_pr.py`(PR 양식 칸, 공유 규격 변경 시 합의 PR 링크, 지워진 시험 경고), `.gitleaks.toml`(비밀값 검사 설정) |
| CI | `.github/workflows/check.yml`(viewer·harness·secrets·scenarios), `.github/workflows/pr-rules.yml`(pr-rules) |
| AI 리뷰 두 가지 실행 방법 | 직접 실행(승인자가 자기 PC에서): `.github/workflows/ai-review-check.yml`(ai-review, 켜짐). 자동 실행(PR을 올리면 GitHub에서): `.github/workflows/ai-review-auto.yml`(ai-review-auto, 리뷰용 토큰을 넣기 전이라 꺼 둠) |
| 하네스 자체 시험 | `test_check_ai_review.py`, `test_check_submission.py`, `test_check_pr.py` |
| 안내·근거 | `GUIDE_AUTHOR.md`(PR 올리는 사람), `GUIDE_REVIEWER.md`(승인자), `SOURCES.md`(규칙별 원문 근거) |

## 설계 (12/29 기준)
```
[① 개발자 PC — 각자]
   사람이 만들 것을 말하면 AI가 명세 초안(specs/)을 쓰고, 사람이 기대 결과·예외를 확인해 확정
   Claude Code·Codex가 규칙(AGENTS.md)과 스킬을 따라 구현
   훅이 비밀값 파일·main 직접 push를 막음
        │  "GitHub에 올려줘" → submit-pr: 검사 → submit/작업 브랜치 → PR(양식은 AI가 실제 변경으로 채움)
        ▼
[② GitHub 저장소(이 시험 저장소)]
   PR이 열리면 GitHub Actions(GitHub 서버)가 자동으로:
     · harness  : 제출 검사(main에 있는 판의 검사기로), 담당이 아닌 기능의 파일 변경 차단
     · secrets  : 비밀값 내용 검사(gitleaks)
     · viewer   : 뷰어 시험
     · scenarios: 시험 전부
     · pr-rules : PR 양식 칸, 공유 규격을 바꿨으면 합의 PR 링크, 지워진 시험 경고
   AI 리뷰(두 가지 실행 방법 중 팀이 고른 것):
     · 직접 실행: 승인자가 자기 PC에서 "PR <번호> 리뷰해줘" → ai-review가 리뷰가 올라왔는지 확인
     · 자동 실행: PR이 열리거나 새 커밋이 오면 ai-review-auto가 리뷰하고 올라왔는지 확인(이 저장소는 토큰을 넣기 전이라 꺼 둠)
     · 어느 쪽이든 줄 코멘트·요약을 양식대로 달고, 지적 내용으로는 막지 않음
   병합 규칙: 검사 통과 + 작성자 외 승인 + (공유 규격이면) 받는 쪽 승인
        │
        ▼
[③ 사람 — 승인자]
   GitHub 웹에서 검사 결과와 AI 지적을 보고, 지적마다 고칠 것·받아들임·해당 없음을 정함
   승인 검토 코멘트를 남기고 승인 / 변경 요청
        │  지적·변경 요청이 오면 → ①로 돌아가 에이전트가 답변 양식으로 답하고 같은 PR에 수정
        ▼
   main 병합 → 이후 각자 자기 기능 유지보수 (같은 흐름 반복)
   하네스 파일(규칙·스킬·검사기·CI)은 PR이 아니라 설정 관리자가 로컬 시험 뒤 직접 반영
```

| 단계 | 누가 | 어디서 | 쓰는 파일·설정 |
| --- | --- | --- | --- |
| 1. 명세 | AI가 초안, 기능 담당자가 확인·확정 | 각자 | specs/, start-task |
| 2. 합의 PR (공유 규격을 바꿀 때만) | 보내는 쪽이 올리고 받는 쪽이 승인 | GitHub | components.yaml, CODEOWNERS |
| 3. 구현·자체 검사 | 에이전트 | 개발자 PC | AGENTS.md, start-task, 훅 |
| 4. 올리기 | 에이전트 | 개발자 PC → GitHub | submit-pr, PR 양식, check_submission.py |
| 5. 자동 검사 | GitHub Actions | GitHub | check.yml(viewer, harness, secrets, scenarios), pr-rules.yml, check_pr.py, .gitleaks.toml |
| 6. AI 리뷰 | 직접 실행: 승인자의 Claude Code / 자동 실행: GitHub Actions | 승인자 PC / GitHub | REVIEW.md, review-pr, 공식 /code-review, post_review.py, ai-review-check.yml(직접) 또는 ai-review-auto.yml(자동, 토큰) |
| 7. 지적 처리 | 작성자 + 에이전트 | 개발자 PC | submit-pr로 다시 올리기(답변 양식, post_review.py reply) |
| 8. 승인·병합 | 승인자 | GitHub 웹 | 브랜치 보호, 승인자 안내서(승인 검토 양식) |

이 저장소에서:
- PR과 AI 리뷰는 하네스가 검사할 기능 코드(예제 코드) 변경에만 씁니다. 하네스 파일만 바뀐 PR은 AI 리뷰 확인이 통과시킵니다.
- 공유 규격(`contracts/`)을 바꿀 때는 규격 기록만 바꾸는 합의 PR을 먼저 내고, 받는 쪽 담당자 승인·병합 뒤 구현합니다.
- 지금 필수 검사는 viewer·harness·scenarios입니다. secrets·pr-rules·AI 리뷰 확인은 실제 PR에서 동작을 확인한 뒤 필수 검사에 넣습니다.

## main 보호 설정
- 필수 검사 viewer·harness·scenarios 통과(GitHub Actions가 남긴 결과만 인정), 최신 main 반영
- 관리자도 우회 금지. 하네스 파일을 반영할 때만 설정 관리자가 잠깐 풀고 다시 켭니다
- 작성자가 아닌 1명 승인, CODEOWNERS 승인, 새 커밋이 올라오면 이전 승인 무효, 마지막에 push한 사람은 승인할 수 없음
- ‘대화 해결 필수’는 끔(지켜보기 중이라 AI 지적이 병합을 막지 않게), GitHub Actions의 PR 승인 허용은 끔

## 열려 있는 PR
- #16~#19, #21~#24: 시험용 PR. 병합하지 않습니다.

그 밖의 PR은 [열린 PR 목록](https://github.com/star1sh/agent-harness-pr-pilot/pulls)에서 봅니다.

## 직접 해 보기
```
git config --local core.hooksPath hooks   # 훅 켜기(내용을 먼저 확인)
python3 -m unittest discover -v           # 시험 전부
```
- 개발: Claude Code에 만들 것을 말하고 “개발 시작 <작업 ID>”라고 합니다. 명세가 없으면 AI가 `specs/<작업 ID>/spec.md` 초안을 쓰고, 기대 결과와 예외를 확인해 확정하면 구현합니다. 끝나면 “GitHub에 올려줘”라고 합니다. `specs/T002/spec.md`는 이미 구현·병합된 예시입니다(#14).
- 담당과 계정: 기능별 담당(owner)과 설정 관리자(admin)는 `components.yaml`이, 승인해야 하는 사람은 `.github/CODEOWNERS`가 정합니다. 이 시험 저장소는 시험용 계정 2개(작성자·설정 관리자용, 승인자용)로 돌리고, 팀이 쓸 때는 두 파일의 계정과 브랜치 보호 설정만 바꾸면 됩니다.
  - 담당이 아닌 기능의 파일을 바꾸면 harness 검사가 실패합니다.
  - 승인은 작성자가 아닌 계정으로만 됩니다. 공유 규격(`contracts/`)을 바꾸는 PR은 그 경로의 담당자가 승인합니다.
