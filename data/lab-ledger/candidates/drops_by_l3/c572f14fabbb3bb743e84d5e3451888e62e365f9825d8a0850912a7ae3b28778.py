def drops_by_l3(values):
    return sum(x - y >= 10 for i, x in enumerate(values) for y in values[i + 1:])
