def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    best = 0
    current = 0
    target = None
    for item in values:
        mod = item % 4
        if mod == target:
            current += 1
        else:
            target = mod
            current = 1
        if current > best:
            best = current
    return best
