---
name: start-task
description: Agent 플랫폼의 명세를 받아 기능 구현을 시작하거나 기존 작업을 재개할 때 기준 버전과 작업 범위를 점검한다.
---

# 구현 전 점검

1. AGENTS.md와 작업 명세를 읽는다. 명세가 없거나 비었으면 사람이 말한 요구로 specs/<작업 ID>/spec.md 초안(목표, 제외 범위, 정상·예외 예시와 기대 결과, 완료 조건)을 쓰고, 사람이 확인해 확정한 뒤 구현한다. (근거: Anthropic 플레이북 #sd-s2 “The product owner reviews that spec, but doesn't write it.”, AI-DLC aidlc-workflows/AGENTS.md:138 “The person decides what to build (the idea and the spec)”) 작업 ID, 성공 조건, 제외 범위, 정상·예외 예시를 각각 한 줄로 요약한다.
   components.yaml(기능 연결표)에서 내 기능의 paths, owner, 내가 보내는 값(내 consumers)과 내가 받는 값(다른 기능의 consumers에 내 기능이 있는 값)을 확인한다. 그 값의 형식이나 해석을 새로 만들거나 바꿔야 하면, PR을 올리기 전에 그 기능 담당자에게 알리고 맞춰야 한다고 작성자에게 알린다.
2. git status --short와 git rev-parse HEAD로 시작 상태를 기록한다. 다른 작업이 같은 파일을 바꿨다면 별도 작업 공간을 사용하고 기존 변경을 보존한다.
3. 팀 저장소가 origin인지 확인한다. git fetch origin 후 git rev-parse origin/main으로 기준을 기록한다. 연결할 수 없으면 최신성 미확인이라고 표시한다. 원격을 읽었다는 이유로 로컬 작업을 덮어쓰지 않는다.
4. API와 호출부에서 입력·출력 필드, 단위, 문서 ID와 버전을 확인한다. 예를 들어 화면 쪽 번호 12와 내부 인덱스 11의 변환 책임을 확인한다.
5. 가능한 범위에서 변경 전 시험을 실행해 기존 실패와 신규 실패를 구분한다. 실제로 수행하지 않은 항목은 사유를 적는다.
6. 작업을 검토 가능한 변경 단위로 나눈다. 기대값이 상충하면 명세 결정을 요청한다. 이 절차에서는 PR을 생성하지 않는다.
