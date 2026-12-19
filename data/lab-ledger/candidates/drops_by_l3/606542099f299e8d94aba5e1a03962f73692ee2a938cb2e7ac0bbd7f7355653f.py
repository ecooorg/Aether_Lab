def drops_by_l3(values):
    seen = []
    count = 0
    for x in values:
        t = x + 10
        count += sum(1 for s in seen if s >= t)
        seen.append(x)
    return count
