"""Wilson score interval for a binomial proportion. The 53 studies are not a random sample of
the field; the interval shows how precisely a proportion is fixed by this number of studies, treated as a sample of
similar studies, and is not an estimate for the field."""
import math

Z95 = 1.959964


def wilson(k, n, z=Z95):
    """Return (low, high) as proportions for k successes out of n; (0, 0) when n is 0."""
    if n == 0:
        return 0.0, 0.0
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def wilson_counts(k, n, z=Z95):
    """The interval in study counts (low * n, high * n), for drawing on a count axis."""
    lo, hi = wilson(k, n, z)
    return lo * n, hi * n
