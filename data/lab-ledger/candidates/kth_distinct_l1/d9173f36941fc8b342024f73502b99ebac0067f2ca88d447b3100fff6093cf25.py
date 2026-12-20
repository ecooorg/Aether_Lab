def kth_distinct_l1(values):
    """The 2-th smallest distinct value; 0 if there are fewer than 2 distinct values."""
    unique_elements = list(set(values))
    if len(unique_elements) < 2:
        return 0
    unique_elements.sort()
    return unique_elements[1]
