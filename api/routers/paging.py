"""API-02. Общие параметры списков REST, кроме выдачи поиска с limit."""

from typing import Annotated

from fastapi import Depends, Query


def window(
    page: Annotated[int, Query(ge=1, le=2**63 // 100)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> tuple[int, int]:
    return (page - 1) * page_size, page_size


Page = Annotated[tuple[int, int], Depends(window)]
