def drops_by_l0(values):
    """Number of index pairs i < j with values[i] - values[j] >= 1."""
    count = 0
    values_list = list(values)
    i = 0
    n = len(values_list)
    while i < n:
        j = i + 1
        v_i = values_list[i]
        while j < n:
            if v_i > values_list[j]:
                count = count + 1
            j = j + 1
        i = i + 1
    return count
