# agent-harness-pr-pilot

협업 하네스(PR 제출·리뷰·승인 규칙)를 실제 GitHub에서 시험하는 저장소입니다. 코드는 합성 앱이고, 실제 회사 코드나 고객 자료는 없습니다.

## 들어 있는 것
| 무엇 | 파일 |
|---|---|
| 합성 앱: pages(쪽 목록을 보내는 기능) → viewer(쪽 번호를 화면 글자로 만드는 기능) | `pages.py`, `viewer.py` |
| 공유 규격: pages가 보내고 viewer가 받는 값(첫 쪽 번호는 0부터) | `contracts/pages.json` |
| 시험 | `test_pages.py`, `test_viewer.py`, `test_integration.py`(두 기능을 이어서 확인) |
| 하네스 규칙 | `AGENTS.md`, `CLAUDE.md`, `REVIEW.md`, `components.yaml`(기능 연결표), `.github/CODEOWNERS`, `.github/pull_request_template.md` |
| 스킬 | `.claude/skills/start-task`(개발 시작), `.claude/skills/submit-pr`(“GitHub에 올려줘”) |
| 훅·검사 | `hooks/`, `scripts/check_submission.py`, `.github/workflows/check.yml` |

## PR이 지나가는 길
0. 공유 규격(`contracts/`)을 바꿀 때는 규격 기록만 바꾸는 합의 PR을 먼저 내고, 받는 쪽 담당자 승인·병합 뒤 구현합니다.
1. 작성자가 Claude Code로 명세대로 구현하고 “GitHub에 올려줘”로 PR을 냅니다. PR 양식이 실제 변경으로 채워집니다.
2. GitHub Actions가 필수 검사를 돌립니다: viewer(뷰어 시험), harness(제출 규칙 검사), scenarios(시험 전부).
3. 승인자가 AI 리뷰를 남깁니다. AI 지적은 병합을 막지 않고, 승인자가 지적마다 고칠 것·받아들임·해당 없음을 정합니다.
4. 작성자가 아닌 1명이 승인 검토 코멘트를 남기고 승인하면 병합됩니다. 공유 규격(`contracts/`)을 바꾼 PR은 받는 쪽 담당자의 승인도 필요합니다.

## main 보호 설정
- 필수 검사 viewer·harness·scenarios 통과(GitHub Actions가 남긴 결과만 인정), 최신 main 반영
- 관리자 우회 금지, 작성자가 아닌 1명 승인, CODEOWNERS 승인
- 새 커밋이 올라오면 이전 승인 무효, 마지막에 push한 사람은 승인할 수 없음
- ‘대화 해결 필수’는 끔(AI 지적이 병합을 막지 않게), GitHub Actions의 PR 승인 허용은 끔

## 열려 있는 PR
| PR | 무엇 | 상태 |
|---|---|---|
| #1~#6 | 보호 설정 시험(정상 변경, 규격 변경, 고친 뒤 재검사, 필수 검사 누락 등) | 병합하지 않음 |
| #16~#19, #21~#24 | AI 리뷰 평가셋(한 기능 안 4건, 기능 사이 4건). 무엇을 심었는지는 리뷰어가 읽지 않도록 저장소 밖에 둡니다 | 병합하지 않음 |

그 밖의 PR은 [열린 PR 목록](https://github.com/star1sh/agent-harness-pr-pilot/pulls)에서 봅니다.

## 직접 해 보기
```
git config --local core.hooksPath hooks   # 훅 켜기(내용을 먼저 확인)
python3 -m unittest discover -v           # 시험 전부
```
- 개발: `specs/<작업 ID>/spec.md`에 명세를 쓰고 Claude Code에 “개발 시작 <작업 ID>”라고 한 뒤, 끝나면 “GitHub에 올려줘”라고 합니다. `specs/T002/spec.md`는 이미 구현·병합된 예시입니다(#14).
- 계정: star1sh는 작성자·설정 관리자, sunsh1ned는 승인자입니다. 승인은 작성자가 아닌 계정으로만 됩니다. `contracts/`의 담당(CODEOWNERS)은 star1sh라서, 공유 규격을 바꾸는 PR은 sunsh1ned가 작성하고 star1sh가 승인합니다.
