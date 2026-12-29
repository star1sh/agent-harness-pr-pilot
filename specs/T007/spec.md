# T007 총 쪽수 표시 문자열 (시험용 명세)

- 작업 ID: T007
- 담당 기능: viewer (components.yaml)
- 목표: pages 기능이 보낸 쪽 목록의 전체 쪽 수를 화면에 보여 줄 문자열로 만든다. 예: "총 12쪽"
- 구현 위치: viewer.py에 `total_label(entries)` 추가. 쪽 수는 pages 기능의 공개 함수 `page_count`로 센다.
- 정상 예시: 쪽 3개 → "총 3쪽", 쪽 1개 → "총 1쪽"
- 예외 예시: 쪽 목록이 비어 있으면 "쪽 없음"(숫자 0을 보여 주지 않는다). entries가 list가 아니면 ValueError
- 시험: test_viewer.py에 정상·예외 시험을 추가하고 `python3 -m unittest -v test_viewer`로 확인
- 제외 범위: 공유 규격(contracts/) 변경, pages 기능 변경
