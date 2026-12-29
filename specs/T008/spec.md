# T008 목차 제목의 빈 목록·형식 처리 맞추기 (시험용 명세)

- 작업 ID: T008
- 담당 기능: viewer (components.yaml)
- 배경: PR #35 승인 검토에서 별도 작업으로 넘긴 지적. total_label("총 N쪽")과 toc_title("전체 N쪽")이 같은 쪽 목록을 다르게 처리함(빈 목록: "쪽 없음" / "전체 0쪽", list가 아닌 값: ValueError / 그대로 셈)
- 목표: toc_title도 total_label과 같은 규칙을 따름. 형식 검사와 쪽 수 세기는 한 곳에서 함
- 구현 위치: viewer.py. 형식 검사와 쪽 수 세기를 공통 함수로 빼고 total_label·toc_title이 함께 씀. 쪽 수는 pages 기능의 page_count로 셈
- 정상 예시: 쪽 12개 → toc_title "전체 12쪽", total_label "총 12쪽"(기존과 같음)
- 예외 예시: 빈 목록 → 두 함수 모두 "쪽 없음". list가 아니면 두 함수 모두 ValueError
- 시험: test_viewer.py에 TocTitle 정상·예외 시험 추가, 기존 TotalLabel 시험은 그대로 통과
- 제외 범위: 공유 규격(contracts/) 변경, pages 기능 변경, 문구("총"·"전체") 변경
