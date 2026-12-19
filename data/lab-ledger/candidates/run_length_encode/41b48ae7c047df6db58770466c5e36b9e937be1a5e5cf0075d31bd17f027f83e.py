def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    res = []
    idx = 0
    n = len(values)
    while idx < n:
        start = idx
        while idx < n and values[idx] == values[start]:
            idx += 1
        res.extend([values[start], idx - start])
    return res
