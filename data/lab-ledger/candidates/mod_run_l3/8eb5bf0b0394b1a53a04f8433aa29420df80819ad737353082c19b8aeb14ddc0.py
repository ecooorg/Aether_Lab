def mod_run_l3(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 7 (Python %); 0 for an empty list."""
    best = 0
    current = 0
    last = None
    for item in values:
        rem = item % 7
        if rem == last:
            current += 1
        else:
            current = 1
            last = rem
        if current > best:
            best = current
    return best
