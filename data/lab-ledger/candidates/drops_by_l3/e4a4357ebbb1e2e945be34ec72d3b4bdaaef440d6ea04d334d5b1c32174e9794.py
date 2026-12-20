def drops_by_l3(values):
    count = 0
    seen = []
    for x in values:
        for s in seen:
            if s - x >= 10:
                count += 1
        seen.append(x)
    return count
