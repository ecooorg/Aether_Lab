def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    res = []
    curr = values[0]
    cnt = 0
    for v in values:
        if v == curr:
            cnt += 1
        else:
            res += [curr, cnt]
            curr = v
            cnt = 1
    res += [curr, cnt]
    return res
