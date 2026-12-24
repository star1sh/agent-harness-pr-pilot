import pages as pages_feature  # 보내는 쪽 기능


def open_page(index):
    return index + 1


def page_label(index):
    if type(index) is not int or index < 0:
        raise ValueError(f"index must be a non-negative int, got {index!r}")
    return f"{open_page(index)}쪽"


def labels(entries):
    """pages 기능이 보낸 쪽 목록을 화면 표시 문자열로 바꾼다."""
    return [page_label(e["index"]) for e in entries]


def toc_title(entries):
    """목차 제목. 예: "전체 12쪽"."""
    return f"전체 {pages_feature.page_count(entries)}쪽"
