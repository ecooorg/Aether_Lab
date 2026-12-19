def balanced_brackets(values):
    """Codes 1='(' 2=')' 3='[' 4=']': return 1 if the sequence is balanced and properly nested, else 0; any other code makes it unbalanced."""
    st = []
    for c in values:
        if c == 1:
            st.append(2)
        elif c == 3:
            st.append(4)
        elif len(st) == 0:
            return 0
        elif st.pop() != c:
            return 0
    if len(st) > 0:
        return 0
    return 1
