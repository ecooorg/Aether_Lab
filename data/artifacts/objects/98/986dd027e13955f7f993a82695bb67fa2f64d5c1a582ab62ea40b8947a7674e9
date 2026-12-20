def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    out = []
    curr = values[0]
    count = 0
    for val in values:
        if val == curr:
            count += 1
        else:
            out += [curr, count]
            curr = val
            count = 1
    out += [curr, count]
    return out
