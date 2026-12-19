def kth_distinct_l3(values):
    """The 5-th smallest distinct value; 0 if there are fewer than 5 distinct values."""
    unique_elements = set(values)
    if len(unique_elements) < 5:
        return 0
    result_list = sorted(list(unique_elements))
    return result_list[4]
