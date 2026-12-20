def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    out = []
    curr = values[0]
    cnt = 0
    for x in values:
        if x == curr:
            cnt += 1
        else:
            out.append(curr)
            out.append(cnt)
            curr = x
            cnt = 1
    out.append(curr)
    out.append(cnt)
    return out
