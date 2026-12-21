def dedupe_stable(values: list[int]) -> list[int]:
    """Remove duplicates and keep the first occurrence order. Baseline uses a slow list membership test."""
    result: list[int] = []
    for value in values:
        if value not in result:
            result.append(value)
    return result
