def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    out = []
    val = values[0]
    cnt = 0
    for x in values:
        if x == val:
            cnt += 1
        else:
            out += [val, cnt]
            val = x
            cnt = 1
    out += [val, cnt]
    return out
