"""Frozen, supported-response reliability estimate. Never open fixtures at runtime."""


def smoothed_precision(passed: int, released: int) -> float:
    """Posterior mean of a binomial pass rate under a uniform Beta(1, 1) prior."""
    if not 0 <= passed <= released:
        raise ValueError("Inconsistent calibration counts")
    return (passed + 1) / (released + 2)


# Fitted on the development replay only. Recompute with python -m chronis.audit.
SUPPORTED = smoothed_precision(15, 15)
