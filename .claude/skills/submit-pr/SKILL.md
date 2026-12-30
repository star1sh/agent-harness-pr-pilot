---
name: submit-pr
description: Agent 플랫폼 작업을 GitHub PR로 제출하거나 기존 PR에 수정 사항을 반영해 달라는 명시적 요청에 사용한다. 코드 설명이나 리뷰 요청만으로는 전송하지 않는다.
---

# PR 제출

## 1. 제출 대상 확인
- AGENTS.md, 작업 ID, 명세 링크, 허용 경로, 기준 저장소를 확인한다. 예시 기본값은 origin/main이다.
- 허용 경로는 components.yaml(기능 연결표)에 있는 내 기능의 paths다. owner가 빈칸이면 명세에 적힌 경로를 내 기능으로 본다. 다른 담당자의 paths가 바뀌었으면 전송하지 않고 그 담당자에게 요청한다. 어느 기능의 paths에도 없는 경로는 PR 1절 변경 범위에 적는다. AI-DLC 개인 워크플로 파일(.claude/ 아래 하네스 스킬이 아닌 파일, aidlc/, .aidlc-version, .gitignore·.gitattributes의 AI-DLC 표시 구역)은 올리지 않는다.
- 공유 규격의 형식·의미가 바뀌었으면 받는 쪽 담당자와 맞췄는지 작성자에게 묻는다. 맞췄으면 PR 설명의 ‘공유 규격 변경’ 줄에 누구(@계정)와 무엇을 맞췄는지 적고 그 담당자를 리뷰어로 요청한다. 맞추지 않았으면 전송하지 않고 먼저 맞추라고 알린다.
- git status --short와 git diff, git diff --cached로 미커밋 파일까지 확인한다. 작업과 무관한 변경은 삭제하지 않고 로컬에 둔다.
- 원격 URL이 팀 저장소인지 확인한 뒤 git fetch origin을 실행한다. 실패하면 전송하지 않는다.
- gh pr list로 대상 저장소·base·작업 ID·head가 맞는 열린 PR을 찾는다. 복수 후보나 모호한 대상은 선택하지 않는다.

## 2. 브랜치와 제출물 준비
- 최초 제출은 최신 origin/main에서 submit/<작업-ID>를 만들고 필요한 변경만 옮긴다. 원래 작업 폴더에 별도 변경이 있으면 Git worktree로 분리한다.
- 수정 제출은 기존 PR의 원격 브랜치를 기준으로 한다. 다른 사람이 추가한 변경을 보존한다. 최신 main을 반영하되 강제 푸시하지 않는다.
- 충돌을 명세만으로 해결할 수 없으면 차이를 설명하고 전송을 멈춘다. 추가 변경이 없고 기준 버전과 검사 결과가 유효하면 기존 PR 링크만 반환한다.

## 3. 검사
- 선택한 파일만 스테이징한다. python3 scripts/check_submission.py staged를 실행하고 통과하면 제출 커밋을 만든다.
- 깨끗한 제출 폴더에서 저장소가 지정한 빌드·기능 시험과(정해져 있으면) 보안 검사를 실행한다. 필수 검사 명령이 정의되지 않았거나 실패하면 제출을 보류한다.
- git rev-parse origin/main과 git rev-parse HEAD의 결과로 python3 scripts/check_submission.py range BASE_SHA HEAD_SHA를 실행한다.
- 마지막 원격 조회에서 main이 바뀌면 2단계부터 반복한다. 검사 후 코드가 바뀌면 재검사한다.

## 4. 설명과 전송
- PR 양식은 저장소 루트에서 .github/pull_request_template.md → .github/PULL_REQUEST_TEMPLATE.md → .github/pull_request_template/ 아래 .md 하나 → .github/PULL_REQUEST_TEMPLATE/ 아래 .md 하나 순서로 찾는다. 여러 개면 멈추고 묻는다. (근거: OpenAI openai/skills yeet “Template candidates, in order”, Apache-2.0)
- 찾은 PR 양식에 맞춰 문제, 선택 이유, 대안, 한계, 영향받는 기능과 담당자, 공유 규격 변경과 맞춘 상대, 예외, 위험도별 질문을 실제 diff에서 작성한다.
- 시험한 SHA, 기대값과 실제값, 미확인 범위, 시스템 평가 ID를 구분한다. 예시 수치를 실측처럼 쓰지 않는다.
- 승인된 제출 브랜치에만 검사한 커밋을 올린다. 처음이면 gh pr create, 같은 브랜치의 PR이 이미 있으면 새로 만들지 않고 그 PR을 갱신한다. 갱신할 때 제목과 본문을 지금 diff 전체에 맞게 고치고 재검사 결과를 넣는다. 타인의 코멘트를 덮어쓰지 않는다. (근거: 같은 파일 “If a PR already exists, update that PR in place. Do not create another PR”, “Edit the PR title and body so they reflect the actual net change in the diff.”)
- PR 본문은 실제 줄바꿈이 있는 임시 파일에 써서 --body-file로 넘기고, gh는 GH_PROMPT_DISABLED=1 GIT_TERMINAL_PROMPT=0으로 실행해 입력을 기다리지 않게 한다. (근거: 같은 파일 “Write the PR description to a temp file with real newlines and pass it via `--body-file`”)
- 재제출할 때는 PR 양식의 [재제출 때 갱신] 칸을 모두 다시 확인한다: 3절 전체(main을 다시 조회한 커밋과 시각, 검사한 제출 커밋), 2절의 되돌리는 방법(커밋이 늘었으면 병합 커밋 기준), 4절 표(새 시험과 결과). 바뀐 것이 없으면 그대로라고 적는다.
- 답하기 전에 지적이 맞는지 코드와 시험으로 확인한다. 틀린 지적이면 근거와 함께 ‘수정 안 함’, 뜻이 애매하면 고치지 말고 ‘질문’으로 답한다. (근거: obra/superpowers receiving-code-review “Verify before implementing. Ask before assuming.”, MIT)
- 재제출할 때는 리뷰 코멘트(AI·사람)마다 답변을 저장소 밖 임시 파일 replies.json에 정리해(comment_id, result: 수정 완료 / 수정 안 함 / 질문, what: 처리 내용, where: 바뀐 곳과 커밋, check: 확인한 시험) `python3 scripts/post_review.py reply <번호> --replies <replies.json>`로 답한다. 답변 첫 줄은 `[작성자 답변] ✅ 수정 완료` 모양이고, 마지막 ‘다음’ 줄에 이어서 승인자가 할 일이 자동으로 붙는다. 본문을 명령줄에 넣지 않는다. (양식은 팀 규칙)
- PR 링크, 제출 SHA, CI 대기·통과·실패 상태를 반환한다. CI 재실행과 병합은 별도 절차다.
