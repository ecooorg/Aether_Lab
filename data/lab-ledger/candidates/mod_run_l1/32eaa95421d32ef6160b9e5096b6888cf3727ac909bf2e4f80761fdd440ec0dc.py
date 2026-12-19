def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    rems = [v % 3 for v in values]
    runs = []
    i = 0
    while i < len(rems):
        j = i
        while j < len(rems) and rems[j] == rems[i]:
            j += 1
        runs.append(j - i)
        i = j
    return max(runs) if runs else 0
