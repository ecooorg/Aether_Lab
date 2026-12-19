def balanced_brackets(values):
    """Codes 1='(' 2=')' 3='[' 4=']': return 1 if the sequence is balanced and properly nested, else 0; any other code makes it unbalanced."""
    stack = []
    for item in values:
        if item == 1:
            stack.append(2)
        elif item == 3:
            stack.append(4)
        elif item == 2 or item == 4:
            if not stack:
                return 0
            if stack.pop() != item:
                return 0
        else:
            return 0
    if stack:
        return 0
    return 1
