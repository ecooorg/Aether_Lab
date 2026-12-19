def mod_run_l3(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 7 (Python %); 0 for an empty list."""
    if not values:
        return 0
    ans = 1
    current = 1
    for i in range(1, len(values)):
        if values[i] % 7 == values[i - 1] % 7:
            current += 1
        else:
            current = 1
        if current > ans:
            ans = current
    return ans
