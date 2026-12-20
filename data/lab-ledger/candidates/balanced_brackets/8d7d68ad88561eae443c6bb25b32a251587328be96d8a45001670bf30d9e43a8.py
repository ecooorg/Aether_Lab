def balanced_brackets(values):
    """Codes 1='(' 2=')' 3='[' 4=']': return 1 if the sequence is balanced and properly nested, else 0; any other code makes it unbalanced."""
    stack = []
    for val in values:
        if val == 1:
            stack.append(2)
        elif val == 3:
            stack.append(4)
        elif val == 2 or val == 4:
            if len(stack) == 0 or stack.pop() != val:
                return 0
        else:
            return 0
    return 1 if len(stack) == 0 else 0
