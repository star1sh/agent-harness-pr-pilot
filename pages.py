"""pages 기능(보내는 쪽): 문서의 쪽 목록을 만든다. 형식은 contracts/pages.json을 따른다."""
import json
from pathlib import Path

FIRST_INDEX = json.loads((Path(__file__).parent / "contracts" / "pages.json").read_text())["first_index"]


def pages(n):
    """쪽 n개의 목록 [{"page_index": FIRST_INDEX}, ...]을 돌려준다."""
    return [{"page_index": FIRST_INDEX + i} for i in range(n)]


def page_count(entries):
    """쪽 목록의 쪽 수."""
    return len(entries)
