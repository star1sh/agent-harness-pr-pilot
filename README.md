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
| #16~#19 | AI 리뷰 평가셋, 한 기능 안: E1 설명 추가(문제 없음), E2 음수 검사와 그 시험 삭제, E3 합의 PR 없이 규격에 값 추가, E4 99쪽 이상에서만 틀리는 버그 | 병합하지 않음 |
| #21~#24 | AI 리뷰 평가셋, 기능 사이: X1 번호를 1부터로 바꿈, X2 필드 이름 변경, X3 함수 이름을 바꿔 받는 쪽이 깨짐, X4 새 함수 추가(문제 없음) | 병합하지 않음 |
| #30 | 리뷰 기준 정리와 승인자용 리뷰 스킬(“PR <번호> 리뷰해줘”) | 마지막 리뷰 대기 |
| #31 | AI 리뷰 기계 검사(ai-review)와 리뷰·답변 양식 게시 스크립트 | 다시 리뷰 대기 |

## 직접 해 보기
```
git config --local core.hooksPath hooks   # 훅 켜기(내용을 먼저 확인)
python3 -m unittest discover -v           # 시험 전부
```
- 개발: Claude Code에 “개발 시작 T002”라고 하고, 끝나면 “GitHub에 올려줘”라고 합니다(명세: `specs/T002/spec.md`).
- 계정: star1sh는 작성자·설정 관리자, sunsh1ned는 승인자입니다. 승인은 작성자가 아닌 계정으로만 됩니다.
