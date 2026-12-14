
def duration_string(duration: float) -> str:
    """Generate a human-friendly format based on duration in seconds.
        Output will look like 20.0 mins, 30.5 hours, 30.0 days, or 1.2 years.
    Args:
        duration (float): duration in seconds

    Returns:
        str: the human-friendly string format
    """
    SECS_PER_MIN = 60
    SECS_PER_HOUR = 60 * SECS_PER_MIN
    SECS_PER_DAY = 24 * SECS_PER_HOUR
    SECS_PER_YEAR = 365 * SECS_PER_DAY

    if duration <= 0:
        return "0.0 mins"
    elif duration < SECS_PER_HOUR:
        string = f"{duration / SECS_PER_MIN:,.1f} mins"
    elif duration < 100 * SECS_PER_HOUR:
        string = f"{duration / SECS_PER_HOUR:,.1f} hours"
    elif duration < 400 * SECS_PER_DAY:
        string = f"{duration / SECS_PER_DAY:,.1f} days"
    else:
        string = f"{duration / SECS_PER_YEAR:,.1f} years"
    return string

