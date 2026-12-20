def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    unique_elements = set(values)
    if len(unique_elements) < 3:
        return 0
    smallest = min(unique_elements)
    unique_elements.discard(smallest)
    second = min(unique_elements)
    unique_elements.discard(second)
    return min(unique_elements)
