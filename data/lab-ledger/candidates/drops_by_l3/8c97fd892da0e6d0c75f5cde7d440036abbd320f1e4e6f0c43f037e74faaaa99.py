def drops_by_l3(values):
    count = 0
    seen = []
    for x in values:
        target = x + 10
        for s in seen:
            if s >= target:
                count = count + 1
        seen.append(x)
    return count
