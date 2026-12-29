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

## PR로 시험하는 것과 아닌 것
- PR과 AI 리뷰는 하네스가 검사할 **기능 코드**(예제 코드) 변경에만 씁니다.
- **하네스 파일**(규칙, 스킬, 검사 스크립트, CI, README)은 설정 관리자가 로컬 시험으로 확인한 뒤 main에 직접 반영합니다. 하네스 파일만 바뀐 PR은 ai-review 검사가 통과시킵니다.

## 기능 PR이 지나가는 길
0. 공유 규격(`contracts/`)을 바꿀 때는 규격 기록만 바꾸는 합의 PR을 먼저 내고, 받는 쪽 담당자 승인·병합 뒤 구현합니다.
1. 작성자가 Claude Code로 명세대로 구현하고 “GitHub에 올려줘”로 PR을 냅니다. PR 양식이 실제 변경으로 채워집니다.
2. GitHub Actions가 검사를 돌립니다.
   - 필수 검사: viewer(뷰어 시험), harness(제출 규칙, 담당이 아닌 기능의 파일 변경), scenarios(시험 전부)
   - 함께 도는 검사: secrets(비밀값), pr-rules(PR 양식 칸, 합의 PR 링크, 지워진 시험 경고), 그리고 AI 리뷰 확인(직접 실행은 ai-review, 자동 실행은 ai-review-auto). 실제 PR에서 동작을 확인한 뒤 필수 검사에 넣습니다.
3. AI 리뷰가 줄 코멘트와 요약을 양식대로 답니다. 두 가지 실행 방법을 모두 만들어 두었습니다. 직접 실행은 승인자가 자기 PC의 Claude Code에서 “PR <번호> 리뷰해줘”로 돌리고, ai-review가 그 리뷰가 최신 커밋에 있는지 확인합니다. 자동 실행은 PR을 올리면 GitHub Actions가 돌립니다(ai-review-auto). 지금은 직접 실행이 켜져 있고, 자동 실행은 리뷰용 토큰을 넣으면 켭니다. AI 지적은 아직 병합을 막지 않습니다(지켜보기). 승인자가 지적마다 고칠 것·받아들임·해당 없음을 정합니다.
4. 작성자는 지적마다 답변 양식(고침·안 고침·질문)으로 답하고 같은 PR에 고쳐 올립니다.
5. 작성자가 아닌 1명이 승인 검토 코멘트를 남기고 승인하면 병합됩니다. 공유 규격을 바꾼 PR은 받는 쪽 담당자의 승인도 필요합니다.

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
- 개발: `specs/<작업 ID>/spec.md`에 명세를 쓰고 Claude Code에 “개발 시작 <작업 ID>”라고 한 뒤, 끝나면 “GitHub에 올려줘”라고 합니다. `specs/T002/spec.md`는 이미 구현·병합된 예시입니다(#14).
- 계정과 담당:
  - star1sh: 설정 관리자, viewer 담당
  - sunsh1ned: 승인자, pages 담당
  - 담당이 아닌 기능의 파일을 바꾸면 harness 검사가 실패합니다. 승인은 작성자가 아닌 계정으로만 됩니다.
  - `contracts/`의 담당은 star1sh라서, 공유 규격을 바꾸는 PR은 sunsh1ned가 작성하고 star1sh가 승인합니다.
