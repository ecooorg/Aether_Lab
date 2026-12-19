def kth_distinct_l1(values):
    """The 2-th smallest distinct value; 0 if there are fewer than 2 distinct values."""
    s = sorted(list(set(values)))
    return s[1] if len(s) >= 2 else 0
