def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    res = [values[0], 0]
    for v in values:
        if res[-2] == v:
            res[-1] += 1
        else:
            res.append(v)
            res.append(1)
    return res
