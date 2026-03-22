from dotenv import load_dotenv
load_dotenv()

import sys
import argparse
from fastmcp import FastMCP

# Import tool functions
from tools.utils import estimate_runtime
from tools.weather_tool import get_weather_for_coords, get_weather_for_place
from tools.maps_tool import geocode_address, generate_route, generate_route_direct

# Initialize MCP server
mcp = FastMCP("Run Assistant")

@mcp.tool()
def runtime_estimate(distance_miles: float, pace_min_per_mile: float):
    """
    Estimate the duration of a run in minutes given the distance in miles
    and pace in minutes per mile.
    """
    return estimate_runtime(distance_miles, pace_min_per_mile)

@mcp.tool()
def weather_for_coords(lat: float, lng: float):
    """Get current weather for a latitude/longitude pair."""
    return get_weather_for_coords(lat, lng)

@mcp.tool()
def weather_for_place(place: str):
    """Get current weather for a city or place name."""
    return get_weather_for_place(place)

@mcp.tool()
def geocode(address: str):
    """Gets the latitude and longitude values for a given address."""
    return geocode_address(address)

@mcp.tool()
def generate_running_route(origin_lat: float, origin_lng: float, distance_miles: float = None,
                           route_type: str = "out_and_back"):
    """Generates a running route (out-and-back or loop) using geometric waypoint generation."""
    return generate_route(origin_lat, origin_lng, distance_miles, route_type)

@mcp.tool()
def direct_route(places: list[str]):
    """Generates a multi-waypoint direct route."""
    mode = "walking"
    return generate_route_direct(places, mode=mode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Assistant MCP server")
    parser.add_argument("--transport", choices=["http", "stdio"], default="http",
                        help="Transport type (http or stdio), default is http")
    parser.add_argument("--host", default="0.0.0.0", help="Host for HTTP server, default is 0.0.0.0")
    parser.add_argument("--port", type=int, default=8080, help="Port for HTTP server, default is 8080")
    
    args = parser.parse_args()

    if args.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(transport="http", host=args.host, port=args.port)