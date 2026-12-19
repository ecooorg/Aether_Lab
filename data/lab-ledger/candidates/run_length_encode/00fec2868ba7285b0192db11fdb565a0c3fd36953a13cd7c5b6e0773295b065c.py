def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    res = []
    val = values[0]
    cnt = 0
    for v in values:
        if v == val:
            cnt += 1
        else:
            res.append(val)
            res.append(cnt)
            val = v
            cnt = 1
    res.append(val)
    res.append(cnt)
    return res
