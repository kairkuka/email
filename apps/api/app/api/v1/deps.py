from fastapi import Query


class Pagination:
    """Reusable query-param dependency for offset/limit pagination."""

    DEFAULT_LIMIT = 50
    MAX_LIMIT = 500

    def __init__(
        self,
        limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
        offset: int = Query(default=0, ge=0),
    ) -> None:
        self.limit = limit
        self.offset = offset
