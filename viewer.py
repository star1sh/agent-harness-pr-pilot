def open_page(index):
    return index + 1


def page_label(index):
    if type(index) is not int:
        raise ValueError(f"index must be a non-negative int, got {index!r}")
    return f"{open_page(index)}쪽"
