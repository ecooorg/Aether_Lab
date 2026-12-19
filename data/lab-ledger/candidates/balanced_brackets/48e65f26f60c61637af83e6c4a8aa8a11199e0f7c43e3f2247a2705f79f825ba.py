def balanced_brackets(values):
    stack = []
    for value in values:
        if value in [1, 3]:
            stack.append(value)
        elif value == 2:
            if len(stack) == 0 or stack.pop() != 1:
                return 0
        elif value == 4:
            if len(stack) == 0 or stack.pop() != 3:
                return 0
        else:
            return 0
    if len(stack) == 0:
        return 1
    return 0
