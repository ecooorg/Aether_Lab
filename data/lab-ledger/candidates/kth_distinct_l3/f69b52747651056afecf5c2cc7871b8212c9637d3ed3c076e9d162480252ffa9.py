def kth_distinct_l3(values):
    """The 5-th smallest distinct value; 0 if there are fewer than 5 distinct values."""
    unique_sorted = sorted(list(set(values)))
    if len(unique_sorted) < 5:
        return 0
    return unique_sorted[4]
