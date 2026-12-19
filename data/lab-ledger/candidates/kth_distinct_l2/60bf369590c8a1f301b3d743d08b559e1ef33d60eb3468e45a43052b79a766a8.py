def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    unique_elements = set(values)
    if len(unique_elements) < 3:
        return 0
    first_min = min(unique_elements)
    unique_elements.discard(first_min)
    second_min = min(unique_elements)
    unique_elements.discard(second_min)
    return min(unique_elements)
