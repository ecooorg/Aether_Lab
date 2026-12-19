def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    unique_elements = list(set(values))
    if len(unique_elements) < 3:
        return 0
    unique_elements.sort()
    return unique_elements[2]
