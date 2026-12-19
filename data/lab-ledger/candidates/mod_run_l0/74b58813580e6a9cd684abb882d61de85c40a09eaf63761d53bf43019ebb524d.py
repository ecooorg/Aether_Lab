def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    ans = 1
    run = 1
    for i in range(len(values) - 1):
        if (values[i] % 2) == (values[i + 1] % 2):
            run += 1
        else:
            if run > ans:
                ans = run
            run = 1
    if run > ans:
        ans = run
    return ans
