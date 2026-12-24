def open_page(index):
    return index + 1


def page_label(index):
    """0부터 시작하는 index를 1부터 시작하는 "N쪽" 문자열로 바꾼다."""
    if type(index) is not int or index < 0:
        raise ValueError(f"index must be a non-negative int, got {index!r}")
    return f"{open_page(index)}쪽"
