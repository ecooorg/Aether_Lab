def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    best = 0
    current = 0
    previous = None
    for item in values:
        remainder = item % 3
        if remainder == previous:
            current += 1
        else:
            current = 1
            previous = remainder
        if current > best:
            best = current
    return best
