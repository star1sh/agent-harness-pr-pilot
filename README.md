# agent-harness-pr-pilot

협업 하네스(PR 제출·리뷰·승인 규칙)를 실제 GitHub에서 시험하는 저장소입니다. 처음이면 작성자는 [작성자 가이드](GUIDE_AUTHOR.md), 승인자는 [승인자 가이드](GUIDE_REVIEWER.md)부터 읽습니다. 코드는 시험하려고 만든 작은 예제 프로그램(쪽 번호를 다루는 pages·viewer)이고, 실제 회사 코드나 고객 자료는 없습니다.

## 들어 있는 것
| 무엇 | 파일 |
|---|---|
| 시험용 예제 코드: pages(쪽 목록을 보내는 기능) → viewer(쪽 번호를 화면 글자로 만드는 기능) | `pages.py`, `viewer.py` |
| 공유 규격: pages가 보내고 viewer가 받는 값(첫 쪽 번호는 0부터) | `contracts/pages.json` |
| 예제 코드 시험 | `test_pages.py`, `test_viewer.py`, `test_integration.py`(두 기능을 이어서 확인) |
| 하네스 규칙 | `AGENTS.md`, `CLAUDE.md`, `REVIEW.md`(AI 리뷰 기준), `components.yaml`(기능 연결표), `.github/CODEOWNERS`, `.github/pull_request_template.md` |
| 스킬 | `.claude/skills/start-task`(“개발 시작”), `submit-pr`(“GitHub에 올려줘”), `review-pr`(“PR <번호> 리뷰해줘”, 승인자용) |
| 검사 스크립트 | `scripts/check_submission.py`(제출 규칙, 담당이 아닌 기능의 파일 변경), `scripts/post_review.py`(리뷰·답변을 양식대로 게시), `scripts/check_ai_review.py`(AI 리뷰가 최신 커밋에 있었는지) |
| PR 규칙·비밀값 검사 | `scripts/check_pr.py`(PR 양식 칸, 공유 규격 변경 시 맞춘 상대, 지워진 시험 경고), `.gitleaks.toml`(비밀값 검사 설정) |
| CI | `.github/workflows/check.yml`(viewer·harness·secrets·scenarios), `.github/workflows/pr-rules.yml`(pr-rules) |
| AI 리뷰 두 가지 실행 방법 | 직접 실행(승인자가 자기 PC에서): `.github/workflows/ai-review-check.yml`(ai-review, 켜짐, PR 코멘트가 달릴 때 돎). 자동 실행(PR을 올리면 GitHub에서): `.github/workflows/ai-review-auto.yml`(ai-review-auto, 꺼 둠: 리뷰용 토큰이 없고, 공개 저장소라 GitHub 기본 정책이 막는 PR 이벤트(pull_request_target)를 Actions 정책에서 허용해야 함) |
| 하네스 자체 시험 | `test_check_ai_review.py`, `test_check_submission.py`, `test_check_pr.py` |
| 안내·근거 | [GUIDE_AUTHOR.md](GUIDE_AUTHOR.md)(작성자 가이드), [GUIDE_REVIEWER.md](GUIDE_REVIEWER.md)(승인자 가이드), [SOURCES.md](SOURCES.md)(규칙별 원문 근거) |

## 설계 (12/30 기준)
```
[① 개발자 PC — 작성자 + AI]
   1. 명세: 작성자가 만들 것을 말하면 AI가 명세 초안(specs/)을 씀(기대값이 어긋나면 물음)
            작성자가 답하고 기대 결과·예외를 확인해 확정함
   2. 개발: AI가 코드와 시험을 만들고 PC에서 시험함. 요구 해석이 갈리면 멈추고 작성자에게 물음
   3. PR 문서화와 올리기: 작성자가 "GitHub에 올려줘" → AI가 검사를 돌리고 PR 양식을 실제 변경으로 채움
            (무엇을·왜, 고른 방법과 대안, 시험 결과, 리뷰어에게 묻는 질문, 공유 규격 변경)
            작성자가 읽고 사실과 맞는지, 이유와 질문이 빠지지 않았는지 확인한 뒤 PR이 올라감
        ▼
[② GitHub(이 시험 저장소) — GitHub Actions(자동 검사)와 AI 리뷰]
   4. 자동 검사: 뷰어 시험, 제출 규칙(담당이 아닌 기능의 파일 포함), 비밀값, 시험 전부, PR 양식 빈칸
   5. AI 리뷰: 직접 실행(승인자가 "PR <번호> 리뷰해줘") 또는 자동 실행(PR을 올리면 자동, 이 저장소는 꺼 둠)
            → 줄 코멘트(첫 줄에 지적 등급과 뜻, 둘째 줄에 할 일)와 요약(명세 충족 여부·충돌 여부·코드 최적성, 결과는 모두 표). 지적 내용으로는 막지 않음
        ▼
[③ 사람 — 승인자]
   6. 지적 판단: 지적마다 고칠 것·받아들임·해당 없음을 정함
        │ 고칠 것이 있으면 → ①로: 작성자가 AI에게 고치게 하고, AI가 답변 양식으로 답한 뒤 같은 PR에 다시 올림 → 4부터 다시
   7. 승인: 승인 검토 코멘트를 남기고 승인 / 변경 요청
        ▼
   main에 합쳐짐 → 이후 각자 자기 기능 유지보수 (같은 흐름 반복)
```

| 어디서 | 단계 | AI가 하는 일 | 사람이 하는 일 |
| --- | --- | --- | --- |
| 개발자 PC | 1. 명세 | 명세 초안 작성, 기대값이 어긋나면 질문 | 작성자: 만들 것을 말하고, 질문에 답하고, 기대 결과·예외를 확정 |
| 개발자 PC | 2. 개발 | 코드·시험 작성, PC에서 시험 | 작성자: 요구 해석이 갈리면 정함 |
| 개발자 PC | 3. PR 문서화와 올리기 | 검사 후 PR 양식을 실제 변경으로 채우고 PR을 만듦 | 작성자: “GitHub에 올려줘”라고 하고, PR 설명이 사실과 맞는지·이유와 리뷰어에게 묻는 질문이 빠지지 않았는지 확인 |
| GitHub | 4. 자동 검사 | 없음. GitHub Actions가 필수 검사(시험 전부, 제출 규칙, 비밀값, PR 설명 양식)를 돌림 | 작성자: PR 화면 아래 병합 상자에서 실패(❌)한 검사를 보면 Claude Code에 “PR 12 검사 실패 원인 고쳐서 다시 올려줘”라고 지시. AI가 검사 기록을 읽고 고쳐 다시 올림. PR 설명 양식 실패(pr-rules)는 설명만 고치면 다시 검사 |
| GitHub | 5. AI 리뷰 | 줄 코멘트와 요약을 양식대로 남김 | 승인자: 직접 실행이면 “PR <번호> 리뷰해줘” |
| GitHub → 개발자 PC | 6. 지적 판단과 고치기 | 고치고 답변 양식으로 답함 | 승인자: 지적마다 고칠지 정함. 작성자: 고칠 것을 AI에게 시키고 답변을 확인 |
| GitHub | 7. 승인·합치기 | - | 승인자: 승인 검토 코멘트(맨 위 결정, 확인 항목 8줄 표, 지적 판정 표)를 쓰고 승인 또는 변경 요청 |

PR을 올리기 전에, 다른 기능과 연결된 변수·함수·값(공유 규격)이 바뀌었으면 그 기능 담당자에게 알립니다(말이나 메신저로). PR 설명의 ‘공유 규격 변경’ 줄에 누구와 무엇을 맞췄는지 적고, 공유 규격 파일이 바뀐 PR은 그 담당자가 승인해야 병합됩니다(CODEOWNERS).

이 저장소에서:
- PR과 AI 리뷰는 하네스가 검사할 기능 코드(예제 코드) 변경에만 씀. 하네스 파일만 바뀐 PR은 PR에 코멘트가 달리면 AI 리뷰 확인(ai-review)이 통과시킴
- 필수 검사: viewer·harness·scenarios·secrets·pr-rules·ai-review. 이 중 secrets·pr-rules·ai-review는 PR #34에서 동작을 확인하고 넣음

## main 보호 설정
- 필수 검사 viewer·harness·scenarios·secrets·pr-rules·ai-review 통과(GitHub Actions가 남긴 결과만 인정), 최신 main 반영
- 관리자도 우회 금지. 하네스 파일을 반영할 때만 설정 관리자가 잠깐 풀고 다시 켬
- 작성자가 아닌 1명 승인, CODEOWNERS 승인, 새 커밋이 올라오면 이전 승인 무효, 마지막에 push한 사람은 승인할 수 없음
- ‘Require conversation resolution’ 설정(PR 코멘트 대화가 모두 해결돼야 병합됨)은 끔. 시범 기간(AI 리뷰를 돌리되 지적이 있어도 병합은 막지 않는 처음 몇 주) 동안 AI 지적이 병합을 막지 않게 하기 위함
- ‘GitHub Actions의 PR 생성·승인 허용’은 끔

## 열려 있는 PR
- #16~#19, #21~#24: 시험용 PR. 병합하지 않음

그 밖의 PR은 [열린 PR 목록](https://github.com/star1sh/agent-harness-pr-pilot/pulls)에서 확인할 수 있습니다.

## 직접 해 보기
```
git config --local core.hooksPath hooks   # 훅 켜기(내용을 먼저 확인)
python3 -m unittest discover -v           # 시험 전부
```
- 개발: Claude Code에 만들 것을 말하고 “개발 시작 <작업 ID>”라고 함. 명세가 없으면 AI가 `specs/<작업 ID>/spec.md` 초안을 쓰고, 작성자가 기대 결과와 예외를 확인해 확정하면 AI가 구현함. 끝나면 “GitHub에 올려줘”라고 함. 이미 구현·병합된 예시: `specs/T002/spec.md`(#14)
- 담당과 계정: 기능별 담당(owner)과 설정 관리자(admin)는 `components.yaml`, 승인해야 하는 사람은 `.github/CODEOWNERS`가 정함. 이 시험 저장소는 시험용 계정 2개(작성자·설정 관리자용, 승인자용)로 돌림. 팀이 쓸 때는 두 파일의 계정 말고도 시험 명령(check.yml), 필수 검사 이름, 스킬·PR 양식의 위치 같은 값을 팀 저장소에 맞게 바꿈
  - 담당이 아닌 기능의 파일을 바꾸면 harness 검사가 실패함
  - 승인은 작성자가 아닌 계정으로만 가능. 공유 규격(`contracts/`)을 바꾸는 PR은 그 경로의 담당자가 승인
