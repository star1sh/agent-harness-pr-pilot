---
name: review-pr
description: 승인자가 "PR <번호> 리뷰해줘"처럼 다른 사람의 PR에 AI 리뷰를 남겨 달라고 명시적으로 요청할 때 사용한다. Claude Code 내장 /code-review로 리뷰하고 결과를 정해진 양식으로 PR에 남긴다. 승인·변경 요청·병합·파일 수정은 하지 않는다.
---

# AI 리뷰 남기기 (승인자용)

승인자 자신의 Claude Code에서 돈다. 모델 사용은 승인자의 Claude 구독 사용량으로 처리되고 API 키나 추가 청구가 없다. 리뷰 내용은 공식 도구(내장 /code-review)가 만들고, 이 스킬은 결과를 양식에 맞춰 PR에 남기기만 한다(양식은 팀 규칙).

## 1. 준비 확인
- Claude Code가 v2.1.333 이상인지 본다. 낮으면 main의 REVIEW.md를 따르지 않으므로 멈추고 알린다.
- gh가 승인자 본인 계정으로 로그인돼 있는지 gh auth status로 본다.
- gh repo view --json nameWithOwner로 저장소를, gh pr view <번호> --json state,isDraft,baseRefName,headRefOid,author로 PR을 확인한다. 열린 상태, 초안 아님, base가 main인지 본다. 승인자가 작성자 본인이면 멈춘다.
- git fetch origin main을 실행한다. 내장 /code-review는 마지막으로 가져온 main의 REVIEW.md를 리뷰 기준으로 쓴다.

## 2. 리뷰 실행
- 내장 /code-review를 `medium <번호>`로 실행한다. --comment는 붙이지 않는다(게시는 3단계에서 양식대로 한다).
- 결과의 지적마다 파일, 줄, 등급(Important / Nit / Pre-existing), 요약, 실패 상황, 고치는 방향을 정리한다. 리뷰가 실행하지 않은 시험이나 명령이 있으면 그대로 적는다.

## 3. PR에 남기기
- 지적마다 줄 코멘트를 남긴다. 명령은 `gh api repos/<저장소>/pulls/<번호>/comments -f commit_id=<head SHA> -f path=<파일> -F line=<줄> -f side=RIGHT -f body=<본문>` 형태로 쓴다. 본문 양식:
```
**[AI 리뷰 · Important] 한 줄 요약**
- 문제: 무엇이 잘못됐나
- 근거: 명세·규칙·코드 위치
- 재현: 입력 → 기대 / 실제 (실행하지 않았으면 그렇게 적는다)
- 제안: 고치는 방향 (있을 때)
```
- 줄이 PR 변경 범위 밖이라 GitHub가 거부하면 줄 코멘트를 포기하고 요약 코멘트에 `파일:줄`과 함께 적는다.
- 지적이 없어도 요약 코멘트를 1개 남긴다. 명령은 `gh pr comment <번호> --body-file -`(본문은 표준 입력)로 쓴다. 양식:
```
### [AI 리뷰] 결과
코멘트만 남기며 병합을 막지 않습니다. 지적마다 승인자가 고칠 것·받아들임·해당 없음을 정합니다.

| 등급 | 건수 |
|---|---|
| Important | 0 |
| Nit | 0 |
| Pre-existing | 0 |

**먼저 볼 것**
1. `파일:줄` [등급] 한 줄 요약

<details><summary>확인한 범위</summary>

- 리뷰 도구: Claude Code 내장 /code-review (medium), REVIEW.md 기준 커밋 <main의 REVIEW.md 커밋>
- 확인하지 않은 것: 실행하지 않은 시험·명령 등
</details>
```

## 4. 마무리
- 남긴 코멘트 링크와 등급별 건수를 승인자에게 알려 준다.
- 승인자에게 GUIDE_REVIEWER.md의 승인 코멘트 양식으로 지적마다 고칠 것·받아들임·해당 없음을 정하라고 알린다. 승인·변경 요청은 승인자가 직접 한다.
- 하지 않는 것: 승인, 변경 요청, 병합, 파일 수정, 커밋, 다른 PR에 코멘트.
