def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    longest = 0
    current_run = 0
    previous_rem = -1
    for x in values:
        current_rem = x % 3
        if current_rem == previous_rem:
            current_run += 1
        else:
            current_run = 1
            previous_rem = current_rem
        if current_run > longest:
            longest = current_run
    return longest
