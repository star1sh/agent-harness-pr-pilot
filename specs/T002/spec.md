# T002 쪽 번호 표시 문자열 (시험용 명세)

- 작업 ID: T002
- 담당 기능: viewer (components.yaml)
- 목표: 화면에 보여 줄 쪽 번호 문자열을 만든다. 0부터 시작하는 index를 받아 1부터 시작하는 "N쪽"을 돌려준다.
- 구현 위치: viewer.py에 `page_label(index)` 추가. 쪽 번호 변환은 기존 `open_page`를 쓴다.
- 정상 예시: page_label(0) → "1쪽", page_label(11) → "12쪽"
- 예외 예시: 음수나 정수가 아닌 값은 ValueError (page_label(-1), page_label(1.5), page_label("3"))
- 시험: test_viewer.py에 정상·예외 시험을 추가하고 `python3 -m unittest -v test_viewer`로 확인
- 제외 범위: 공유 규격(contracts/) 변경, 다른 기능
