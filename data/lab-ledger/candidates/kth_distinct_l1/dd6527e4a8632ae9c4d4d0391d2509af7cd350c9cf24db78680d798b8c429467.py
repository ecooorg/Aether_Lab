def kth_distinct_l1(values):
    """The 2-th smallest distinct value; 0 if there are fewer than 2 distinct values."""
    unique_elements = sorted(list(set(values)))
    if len(unique_elements) < 2:
        return 0
    return unique_elements[1]
