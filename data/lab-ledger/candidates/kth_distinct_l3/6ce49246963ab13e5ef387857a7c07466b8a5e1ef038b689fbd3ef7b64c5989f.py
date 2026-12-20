def kth_distinct_l3(values):
    """The 5-th smallest distinct value; 0 if there are fewer than 5 distinct values."""
    unique_values = set(values)
    if len(unique_values) < 5:
        return 0
    top_values = []
    for x in unique_values:
        top_values.append(x)
        top_values.sort()
        if len(top_values) > 5:
            top_values.pop()
    return top_values[4]
