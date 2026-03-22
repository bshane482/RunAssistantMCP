def estimate_runtime(distance_miles: float, pace_min_per_mile: float = 10.0):
    """
    Estimate the total running time given the distance in miles,
    and the pace in minutes per mile.
    Returns the total minutes for the run.
    """
    
    if distance_miles <= 0:
        raise ValueError("Distance must be greater than 0 miles.")

    if pace_min_per_mile <= 0:
        raise ValueError("Pace must be greater than 0 minutes per mile.")

    total_minutes = distance_miles * pace_min_per_mile
    return {
        "distance_miles": distance_miles,
        "pace_min_per_mile": pace_min_per_mile,
        "estimated_runtime_minutes": total_minutes
    }
