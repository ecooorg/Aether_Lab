def mod_run_l3(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 7 (Python %); 0 for an empty list."""
    if not values:
        return 0
    longest = 1
    current = 1
    target = values[0] % 7
    for x in values[1:]:
        rem = x % 7
        if rem == target:
            current += 1
        else:
            target = rem
            current = 1
        if current > longest:
            longest = current
    return longest
