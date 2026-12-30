"""Working hypothesis for the guide's Blueflame setup with guaranteed ignite."""

def remaining_shocks(stacks, is_discharge):
    return max(0, stacks - int(is_discharge))


def discharge(z, shock, copies):
    """Use full converted SE shares, then gate outputs without renormalizing."""
    lightning, cold, fire = z["parts"]
    n = max(1, copies)
    return (lightning * n if shock else 0, cold * copies, fire * n)
