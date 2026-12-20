def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    out = []
    v = values[0]
    c = 0
    for x in values:
        if x == v:
            c += 1
        else:
            out.append(v)
            out.append(c)
            v = x
            c = 1
    out.append(v)
    out.append(c)
    return out
