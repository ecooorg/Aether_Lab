def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    unique_elements = set(values)
    if len(unique_elements) < 3:
        return 0
    smallest_three = []
    for element in unique_elements:
        if len(smallest_three) < 3:
            smallest_three.append(element)
            smallest_three.sort()
        elif element < smallest_three[2]:
            smallest_three[2] = element
            smallest_three.sort()
    return smallest_three[2]
