def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    unique_elements = set(values)
    if len(unique_elements) < 3:
        return 0
    first = min(unique_elements)
    unique_elements.discard(first)
    second = min(unique_elements)
    unique_elements.discard(second)
    third = min(unique_elements)
    return third
