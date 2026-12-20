def balanced_brackets(values):
    stack = []
    for x in values:
        if x == 1:
            stack.append(2)
        elif x == 3:
            stack.append(4)
        elif x == 2:
            if not stack or stack.pop() != 2:
                return 0
        elif x == 4:
            if not stack or stack.pop() != 4:
                return 0
        else:
            return 0
    return 0 if stack else 1
