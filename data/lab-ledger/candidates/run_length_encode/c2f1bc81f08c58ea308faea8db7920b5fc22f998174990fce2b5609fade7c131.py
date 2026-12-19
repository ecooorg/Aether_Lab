def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    out = []
    p = values[0]
    k = 0
    for x in values:
        if x == p:
            k += 1
        else:
            out.append(p)
            out.append(k)
            p = x
            k = 1
    out.append(p)
    out.append(k)
    return out
