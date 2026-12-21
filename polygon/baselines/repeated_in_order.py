def repeated_in_order(values: list[int]) -> list[int]:
    """Distinct repeated values in the order of their second occurrence. Baseline uses slow list membership tests."""
    seen: list[int] = []
    result: list[int] = []
    for value in values:
        if value not in seen:
            seen.append(value)
        else:
            if value not in result:
                result.append(value)
    return result
