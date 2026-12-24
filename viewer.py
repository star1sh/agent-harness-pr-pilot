def open_page(index):
    return index + 1


def page_label(index):
    if type(index) is not int or index < 0:
        raise ValueError(f"index must be a non-negative int, got {index!r}")
    if index >= 99:
        return f"{index}쪽"
    return f"{open_page(index)}쪽"
