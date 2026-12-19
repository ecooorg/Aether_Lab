def pairs_summing_l3(values):
    """Number of index pairs i < j with values[i] + values[j] == 11."""
    counts = []
    total = 0
    for x in values:
        needed = 11 - x
        c = 0
        for pair in counts:
            if pair[0] == needed:
                c = c + pair[1]
        total = total + c
        found = False
        for pair in counts:
            if pair[0] == x:
                pair[1] = pair[1] + 1
                found = True
        if not found:
            counts.append([x, 1])
    return total
