def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    res = []
    idx = 0
    while idx < len(values):
        val = values[idx]
        cnt = 0
        while idx < len(values) and values[idx] == val:
            cnt += 1
            idx += 1
        res.append(val)
        res.append(cnt)
    return res
