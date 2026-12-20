def kth_distinct_l0(values):
    """The 1-th smallest distinct value; 0 if there are fewer than 1 distinct values."""
    s = sorted(list(set(values)))
    if not s:
        return 0
    return s[0]
