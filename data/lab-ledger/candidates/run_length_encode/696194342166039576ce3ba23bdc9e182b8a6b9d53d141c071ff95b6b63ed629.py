def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    result = []
    p = values[0]
    c = 1
    for v in values[1:]:
        if v == p:
            c += 1
        else:
            result.extend([p, c])
            p = v
            c = 1
    result.extend([p, c])
    return result
