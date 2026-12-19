def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    best = 0
    current = 0
    previous = None
    for x in values:
        current_rem = x % 3
        if current_rem == previous:
            current += 1
        else:
            current = 1
            previous = current_rem
        if current > best:
            best = current
    return best
