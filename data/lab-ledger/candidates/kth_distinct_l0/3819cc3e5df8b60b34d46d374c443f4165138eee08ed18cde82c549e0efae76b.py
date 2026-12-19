def kth_distinct_l0(values):
    """The 1-th smallest distinct value; 0 if there are fewer than 1 distinct values."""
    s = set(values)
    return min(s) if len(s) >= 1 else 0
