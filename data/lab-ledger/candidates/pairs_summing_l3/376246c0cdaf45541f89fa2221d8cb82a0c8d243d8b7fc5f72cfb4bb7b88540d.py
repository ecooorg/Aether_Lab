def pairs_summing_l3(values):
    counts = [0] * 41
    offset = 20
    total = 0
    for x in values:
        needed = 11 - x
        if -20 <= needed <= 20:
            total += counts[needed + offset]
        if -20 <= x <= 20:
            counts[x + offset] += 1
    return total
