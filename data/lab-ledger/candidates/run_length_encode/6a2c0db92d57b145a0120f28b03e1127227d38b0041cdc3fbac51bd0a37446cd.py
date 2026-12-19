def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    res = []
    i = 0
    while i < len(values):
        v = values[i]
        c = 0
        while i < len(values) and values[i] == v:
            c += 1
            i += 1
        res.append(v)
        res.append(c)
    return res
