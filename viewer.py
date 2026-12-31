import pages as pages_feature  # 보내는 쪽 기능


def open_page(index):
    return index + 1


def page_label(index):
    """0부터 시작하는 index를 1부터 시작하는 "N쪽" 문자열로 바꾼다."""
    if type(index) is not int or index < 0:
        raise ValueError(f"index must be a non-negative int, got {index!r}")
    return f"{open_page(index)}쪽"


def range_label(start, end):
    """index 범위를 화면 표시 문자열로 바꾼다. 예: (2, 4) → "3~5쪽", (2, 2) → "3쪽"."""
    first, last = page_label(start), page_label(end)  # both values are checked the same way as a single page
    if start > end:
        raise ValueError(f"start must not be after end, got {start!r} > {end!r}")
    return first if start == end else f"{open_page(start)}~{last}"


def total_label(entries):
    """pages 기능이 보낸 쪽 목록의 전체 쪽 수를 화면 표시 문자열로 바꾼다. 예: 쪽 3개 → "총 3쪽", 빈 목록 → "쪽 없음"."""
    if not isinstance(entries, list):
        raise ValueError(f"entries must be a list, got {entries!r}")
    count = pages_feature.page_count(entries)
    return f"총 {count}쪽" if count else "쪽 없음"


def labels(entries):
    """pages 기능이 보낸 쪽 목록을 화면 표시 문자열로 바꾼다."""
    return [page_label(e["index"]) for e in entries]


def toc_title(entries):
    """목차 제목. 예: "전체 12쪽"."""
    return f"전체 {pages_feature.page_count(entries)}쪽"
