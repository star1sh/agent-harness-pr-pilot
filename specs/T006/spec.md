# T006 쪽 범위 표시 문자열 (시험용 명세)

- 작업 ID: T006
- 담당 기능: viewer (components.yaml)
- 목표: 여러 쪽에 걸친 내용의 쪽 범위를 화면에 보여 줄 문자열로 만든다. 0부터 시작하는 index 두 개(시작, 끝)를 받아 "3~5쪽"처럼 돌려준다.
- 구현 위치: viewer.py에 `range_label(start, end)` 추가. 쪽 번호 변환과 값 검사는 기존 `page_label`·`open_page`를 쓴다.
- 정상 예시: range_label(2, 4) → "3~5쪽", range_label(0, 0) → "1쪽"(시작과 끝이 같으면 한 쪽만)
- 예외 예시: 음수나 정수가 아닌 값은 ValueError(page_label과 같음). 시작이 끝보다 크면 ValueError(range_label(3, 2))
- 시험: test_viewer.py에 정상·예외 시험을 추가하고 `python3 -m unittest -v test_viewer`로 확인
- 제외 범위: 공유 규격(contracts/) 변경, pages 기능
