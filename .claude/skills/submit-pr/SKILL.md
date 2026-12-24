---
name: submit-pr
description: Agent 플랫폼 작업을 GitHub PR로 제출하거나 기존 PR에 수정 사항을 반영해 달라는 명시적 요청에 사용한다. 코드 설명이나 리뷰 요청만으로는 전송하지 않는다.
---

# PR 제출

## 1. 제출 대상 확인
- AGENTS.md, 작업 ID, 명세 링크, 허용 경로, 기준 저장소를 확인한다. 예시 기본값은 origin/main이다.
- 허용 경로는 components.yaml(기능 연결표)에 있는 내 기능의 paths다. owner가 빈칸이면 명세에 적힌 경로를 내 기능으로 본다. 다른 담당자의 paths가 바뀌었으면 전송하지 않고 그 담당자에게 요청한다. 어느 기능의 paths에도 없는 경로는 PR 1절 변경 범위에 적는다. AI-DLC 개인 워크플로 파일(.claude/ 아래 하네스 스킬이 아닌 파일, aidlc/, .aidlc-version, .gitignore·.gitattributes의 AI-DLC 표시 구역)은 올리지 않는다.
- 합의 PR: 공유 규격의 기록(입력 예시와 기대 동작)만 바꾸는 PR은 PR 양식에 합의 PR로 표시하고 받는 쪽 담당자를 리뷰어로 요청해 전송한다. 구현 코드가 섞여 있으면 나눠서 낸다.
- 구현 PR: 내 기능이 보내거나 받는 공유 규격의 형식·의미가 바뀌었는데 승인·병합된 합의 PR이 없으면 전송하지 않고 합의 PR부터 요청한다.
- git status --short와 git diff, git diff --cached로 미커밋 파일까지 확인한다. 작업과 무관한 변경은 삭제하지 않고 로컬에 둔다.
- 원격 URL이 팀 저장소인지 확인한 뒤 git fetch origin을 실행한다. 실패하면 전송하지 않는다.
- gh pr list로 대상 저장소·base·작업 ID·head가 맞는 열린 PR을 찾는다. 복수 후보나 모호한 대상은 선택하지 않는다.

## 2. 브랜치와 제출물 준비
- 최초 제출은 최신 origin/main에서 submit/<작업-ID>를 만들고 필요한 변경만 옮긴다. 원래 작업 폴더에 별도 변경이 있으면 Git worktree로 분리한다.
- 수정 제출은 기존 PR의 원격 브랜치를 기준으로 한다. 다른 사람이 추가한 변경을 보존한다. 최신 main을 반영하되 강제 푸시하지 않는다.
- 충돌을 명세만으로 해결할 수 없으면 차이를 설명하고 전송을 멈춘다. 추가 변경이 없고 기준 버전과 검사 결과가 유효하면 기존 PR 링크만 반환한다.

## 3. 검사
- 선택한 파일만 스테이징한다. python3 scripts/check_submission.py staged를 실행하고 통과하면 제출 커밋을 만든다.
- 깨끗한 제출 폴더에서 저장소가 지정한 빌드·기능 시험과 보안 검사를 실행한다. 필수 검사 명령이 정의되지 않았거나 실패하면 제출을 보류한다.
- git rev-parse origin/main과 git rev-parse HEAD의 결과로 python3 scripts/check_submission.py range BASE_SHA HEAD_SHA를 실행한다.
- 마지막 원격 조회에서 main이 바뀌면 2단계부터 반복한다. 검사 후 코드가 바뀌면 재검사한다.

## 4. 설명과 전송
- .github/pull_request_template.md에 맞춰 문제, 선택 이유, 대안, 한계, 영향받는 기능과 담당자, 관련 합의 PR 링크, 예외, 위험도별 질문을 실제 diff에서 작성한다.
- 시험한 SHA, 기대값과 실제값, 미확인 범위, 시스템 평가 ID를 구분한다. 예시 수치를 실측처럼 쓰지 않는다.
- 승인된 제출 브랜치에만 검사한 커밋을 올린다. 처음이면 gh pr create, 수정이면 기존 PR에 변경 요약과 재검사 결과를 추가한다. 타인의 코멘트를 덮어쓰지 않는다.
- PR 링크, 제출 SHA, CI 대기·통과·실패 상태를 반환한다. CI 재실행과 병합은 별도 절차다.
