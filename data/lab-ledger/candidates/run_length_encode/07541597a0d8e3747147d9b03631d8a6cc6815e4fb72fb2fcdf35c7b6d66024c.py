def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    res = []
    v = values[0]
    c = 1
    idx = 1
    while idx < len(values):
        if values[idx] == v:
            c += 1
        else:
            res.extend([v, c])
            v = values[idx]
            c = 1
        idx += 1
    res.extend([v, c])
    return res
