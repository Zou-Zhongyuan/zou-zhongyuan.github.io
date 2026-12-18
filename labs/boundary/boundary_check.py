"""Export policy. Counts outside the accepted interval have zero allowance."""

LIMIT = 50


def _status(count: int, limit: int) -> tuple[bool, int, bool]:
    if type(count) is not int or count < 0:
        raise ValueError("count must be a non-negative integer")
    allowed = count >= 1 and count <= limit
    remaining = limit - count if allowed else 0
    at_limit = count == limit
    return allowed, remaining, at_limit


def export_status(count: int) -> tuple[bool, int, bool]:
    """Return (allowed, remaining, at_limit) at the published limit of 50."""
    return _status(count, LIMIT)
