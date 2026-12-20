def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    longest = 0
    running = 0
    target = None
    for item in values:
        modval = item % 4
        if modval == target:
            running += 1
        else:
            target = modval
            running = 1
        if running > longest:
            longest = running
    return longest
