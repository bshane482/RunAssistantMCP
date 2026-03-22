import os
import math
import googlemaps
import urllib.parse
from functools import lru_cache

# Load API key
MAPS_KEY = os.environ.get("GOOGLE_MAPS_API_KEY")
if not MAPS_KEY:
    raise RuntimeError("GOOGLE_MAPS_API_KEY is required")

gmaps = googlemaps.Client(key=MAPS_KEY)

METERS_TO_MILES_CONV = 1609.34
EARTH_RADIUS_M = 6371000


def normalize_route_type(route_type: str) -> str:
    """
    Normalize user/LLM route_type input to supported internal values.
    """
    if not route_type:
        return "out_and_back"

    rt = route_type.lower().replace("-", " ").replace("_", " ").strip()

    if rt in {"out and back", "out back", "out-and-back"}:
        return "out_and_back"
    if rt in {"loop", "circuit"}:
        return "loop"

    return "invalid"


def destination_point(lat, lng, distance_miles, bearing_degrees):
    """
    Returns a new latitude/longitude coordinate by moving a certain distance in a
    specific direction. This uses the inverse Haversine formula to get an accurate
    result over larger distances.
    """

    # Convert miles to meters
    distance_m = distance_miles * METERS_TO_MILES_CONV

    # Convert all values to radians
    bearing = math.radians(bearing_degrees)
    lat1 = math.radians(lat)
    lng1 = math.radians(lng)

    # Apply the formula for the destination point
    lat2 = math.asin(
        math.sin(lat1) * math.cos(distance_m / EARTH_RADIUS_M) +
        math.cos(lat1) * math.sin(distance_m / EARTH_RADIUS_M) * math.cos(bearing)
    )

    lng2 = lng1 + math.atan2(
        math.sin(bearing) * math.sin(distance_m / EARTH_RADIUS_M) * math.cos(lat1),
        math.cos(distance_m / EARTH_RADIUS_M) - math.sin(lat1) * math.sin(lat2)
    )

    return math.degrees(lat2), math.degrees(lng2)


def geocode_address(address: str):
    """
    Takes the natural language address or place and returns its formatted
    exact address and coordinates to be used for route generation.
    """

    results = gmaps.geocode(address)
    if not results:
        return {"error": "not_found"}

    loc = results[0]["geometry"]["location"]
    return {
        "address": results[0]["formatted_address"],
        "lat": loc["lat"],
        "lng": loc["lng"],
    }


def snap_to_walkable(lat, lng):
    """
    Convert a raw latitude/longitude point into a walkable, routable
    address using reverse geocoding.
    """

    results = gmaps.reverse_geocode((lat, lng))
    if not results:
        return f"{lat},{lng}"
    return results[0]["formatted_address"]


def google_maps_link(origin: str, destination: str, waypoints: list[str] | None):
    """
    Build a clickable Google Maps directions URL using origin, destination,
    and optional waypoints.
    """
    base = "https://www.google.com/maps/dir/?api=1"

    params = {
        "origin": origin,
        "destination": destination,
        "travelmode": "walking",
    }

    if waypoints:
        params["waypoints"] = "|".join(waypoints)

    return f"{base}&{urllib.parse.urlencode(params)}"


@lru_cache(maxsize=256)
def _directions_cached(origin, destination, waypoints_key):
    """
    Cached wrapper around the Google Directions API.
    """

    return gmaps.directions(
        origin=origin,
        destination=destination,
        waypoints=waypoints_key.split("|") if waypoints_key else None,
        mode="walking",
        avoid=["highways", "ferries"],
        optimize_waypoints=False,
    )


def get_route(origin, destination, waypoints):
    """
    The public wrapper for requesting a walking route with optional waypoints.
    Handles waypoint normalization and cache key construction.
    """

    wp_key = "|".join(waypoints) if waypoints else ""
    return _directions_cached(origin, destination, wp_key)


def route_distance_miles(route):
    """
    Compute the total walking distance of a route in miles.
    Uses the distances returned by the Google Directions API.
    """

    meters = sum(leg["distance"]["value"] for leg in route["legs"])
    return meters / METERS_TO_MILES_CONV


def generate_out_and_back(start_lat, start_lng, target_miles):
    """
    Generate an out-and-back walking route that converges on a target distance.
  
    Starts with a straight line guess, measures the actual distance, and adjusts
    the waypoint distance proportionally until it is within tolerance.
    """

    # Set tolerance (in miles) and bearing for consistency
    tolerance = 0.10
    bearing = 30
    guess = target_miles / 2

    origin = f"{start_lat},{start_lng}"

    best = None
    best_error = float("inf")

    # Obtain best out-and-back estimate
    for i in range(6):
        # Adjust destination point based on guess approximate
        lat, lng = destination_point(start_lat, start_lng, guess, bearing)
        midpoint = snap_to_walkable(lat, lng)

        directions = get_route(origin, origin, [midpoint])
        if not directions:
            break

        route = directions[0]
        actual = route_distance_miles(route)
        error = abs(actual - target_miles)

        # Keep the best current route
        if error < best_error:
            best = route
            best_error = error

        if error <= tolerance:
            break

        # Adjust guess based on observed error
        guess *= target_miles / actual

    return best


def generate_loop(start_lat, start_lng, target_miles):
    """
    Generate a loop route by searching multiple waypoint configurations
    and selecting the closest match based on converging distances.

    Tries multiple bearing pairs, and builds triangular loop candidates
    based on actual distance then selects the route closest to target.
    """

    # Bearing pairs for loop formation
    bearings = [(0, 120), (45, 165), (90, 210), (135, 255)]
    origin = f"{start_lat},{start_lng}"

    best = None
    best_error = float("inf")
    tolerance = 0.10

    # Obtain best loop estimate
    for b1, b2 in bearings:
        # Initial guess distance for each waypoint
        guess_distance = target_miles / 3

        for i in range(3):
            # Compute destination points directly into lat/lng variables
            lat1, lng1 = destination_point(start_lat, start_lng, guess_distance, b1)
            lat2, lng2 = destination_point(start_lat, start_lng, guess_distance, b2)

            # Snap each to a valid walkable address
            wp1 = snap_to_walkable(lat1, lng1)
            wp2 = snap_to_walkable(lat2, lng2)

            directions = get_route(origin, origin, [wp1, wp2])
            if not directions:
                break

            route = directions[0]
            actual = route_distance_miles(route)
            error = abs(actual - target_miles)

            # Keep the best current route
            if error < best_error:
                best_route = route
                best_error = error

            if error <= tolerance:
                break

            # Adjust guess based on observed error
            guess_distance *= target_miles / actual

    return best_route


def generate_route(start_lat: float, start_lng: float, distance_miles: float,
                   route_type: str = "out_and_back"):
    """
    Generates a running/walking route given a starting point and desired distance.

    Two route types are available including:
        - "out_and_back" : halfway out and then return to starting point
        - "loop" : a loop using two waypoints
    """

    # Normalize route type from user
    route_type = normalize_route_type(route_type)

    # Determine route type function calls
    if route_type == "out_and_back":
        route = generate_out_and_back(start_lat, start_lng, distance_miles)
    elif route_type == "loop":
        route = generate_loop(start_lat, start_lng, distance_miles)

    else:
        return {"error": f"Invalid route_type '{route_type}'."}
    
    if not route:
        return {"error": "No walking route found."}

    # Determine key waypoints for Google Maps link
    origin = f"{start_lat},{start_lng}"
    destination = origin
    waypoints = []

    # Append all directional data to return
    legs = route["legs"]

    legs_info = []
    total_distance_m = 0
    total_duration_s = 0

    for leg in legs:
        dist_m = leg["distance"]["value"]
        dur_s = leg["duration"]["value"]

        total_distance_m += dist_m
        total_duration_s += dur_s

        step_list = []

        for step in leg["steps"]:
            step_list.append({
                "distance_text": step["distance"]["text"],
                "duration_text": step["duration"]["text"],
                "html_instructions": step["html_instructions"],
                "maneuver": step.get("maneuver", ""),
                "start_location": step["start_location"],
                "end_location": step["end_location"],
            })

        legs_info.append({
            "origin": (leg["start_location"]["lat"], leg["start_location"]["lng"]),
            "destination": (leg["end_location"]["lat"], leg["end_location"]["lng"]),
            "distance_meters": dist_m,
            "distance_miles": round(dist_m / METERS_TO_MILES_CONV, 2),
            "duration_seconds": dur_s,
            "duration_minutes": round(dur_s / 60, 2),
            "distance_text": leg["distance"]["text"],
            "duration_text": leg["duration"]["text"],
            "steps": step_list,
        })

        # Capture waypoints using leg values
        if leg["start_location"]:
            wp = f'{leg["start_location"]["lat"]},{leg["start_location"]["lng"]}'
            if wp != origin:
                waypoints.append(wp)

    maps_link = google_maps_link(origin, destination, waypoints)

    return {
        "legs": legs_info,
        "total_distance_meters": total_distance_m,
        "total_distance_miles": round(total_distance_m / METERS_TO_MILES_CONV, 2),
        "total_duration_seconds": total_duration_s,
        "total_duration_minutes": round(total_duration_s / 60, 2),
        "polyline": route["overview_polyline"]["points"],
        "start": (start_lat, start_lng),
        "route_type": route_type,
        "google_maps_url": maps_link,
    }


def generate_route_direct(places: list[str], mode: str = "walking"):
    """
    Generates a direct walking route using multiple waypoints between
    explicitly provided places by the user.
    """

    if len(places) < 2:
        return {"error": "At least two places required for direct routing."}

    origin = places[0]
    destination = places[-1]
    waypoints = places[1:-1]

    try:
        directions = gmaps.directions(
            origin=origin,
            destination=destination,
            waypoints=waypoints,
            mode=mode,
            avoid=["highways", "ferries"],
            optimize_waypoints=False
        )
    except Exception as e:
        return {"error": f"Google Maps API error: {str(e)}"}

    if not directions:
        return {"error": "No walking route found."}
    
    route = directions[0]

    # Calculate total meters and seconds for all legs
    total_m = sum(leg["distance"]["value"] for leg in route["legs"])
    total_s = sum(leg["duration"]["value"] for leg in route["legs"])

    maps_link = google_maps_link(origin, destination, waypoints)

    return {
        "route_type": "direct",
        "total_distance_miles": round(total_m / METERS_TO_MILES_CONV, 2),
        "total_duration_minutes": round(total_s / 60, 1),
        "polyline": route["overview_polyline"]["points"],
        "google_maps_url": maps_link,
    }
