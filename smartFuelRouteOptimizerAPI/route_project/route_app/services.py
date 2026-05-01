# route_app/services.py
import requests
from math import radians, sin, cos, sqrt, atan2
from route_app.models import FuelStation

MAX_RANGE = 500      # miles
MPG = 10
TANK_CAPACITY = 50   # gallons (500 miles / 10 mpg)
REFUEL_AT = 400      # refuel when 400 miles used (safe buffer)

def haversine(lat1, lon1, lat2, lon2):
    """Distance in miles between two lat/lon points."""
    R = 3958.8
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat/2)**2 + cos(lat1)*cos(lat2)*sin(dlon/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1-a))

def geocode(location: str):
    """Convert city name to lat/lon using Nominatim."""
    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": f"{location}, USA", "format": "json", "limit": 1, "countrycodes": "us"}
    headers = {"User-Agent": "fuel-route-app/1.0"}
    resp = requests.get(url, params=params, headers=headers, timeout=10)
    data = resp.json()
    if not data:
        raise ValueError(f"Could not find location: {location}")
    return float(data[0]["lat"]), float(data[0]["lon"])

ORS_API_KEY = "eyJvcmciOiI1YjNjZTM1OTc4NTExMTAwMDFjZjYyNDgiLCJpZCI6IjY0NTg0MTg5Y2QxMzQxNzdiYTQ1YjI2YWU3ZjA4NzM5IiwiaCI6Im11cm11cjY0In0="   # paste your key here

def get_route(start_coords, end_coords):
    """ORS API call — returns distance in miles + polyline points."""
    url = "https://api.openrouteservice.org/v2/directions/driving-car/geojson"
    
    headers = {
        "Authorization": ORS_API_KEY,
        "Content-Type": "application/json"
    }
    
    body = {
        "coordinates": [
            [start_coords[1], start_coords[0]],   # ORS expects [lon, lat]
            [end_coords[1],   end_coords[0]]
        ]
    }

    try:
        resp = requests.post(url, json=body, headers=headers, timeout=15)
        print("ORS status code:", resp.status_code)
        print("ORS response preview:", resp.text[:200])

        if resp.status_code != 200:
            raise ValueError(f"Route API returned status {resp.status_code}: {resp.text[:100]}")

        data = resp.json()

    except requests.exceptions.Timeout:
        raise ValueError("Route API timed out — try again")
    except requests.exceptions.ConnectionError:
        raise ValueError("Could not connect to route API")

    route = data["features"][0]
    distance_meters = route["properties"]["summary"]["distance"]
    distance_miles  = distance_meters / 1609.34

    # ORS returns [lon, lat] — swap to [lat, lon]
    polyline = [[p[1], p[0]] for p in route["geometry"]["coordinates"]]

    return distance_miles, polyline

def find_cheapest_station_near(lat, lon, radius_miles=50):
    """Find cheapest fuel station within radius of a point."""
    # Get all stations with coordinates
    stations = FuelStation.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False
    )
    
    candidates = []
    for station in stations:
        dist = haversine(lat, lon, station.latitude, station.longitude)
        if dist <= radius_miles:
            candidates.append((dist, station))
    
    if not candidates:
        return None
    
    # Sort by price (cheapest first), then by distance as tiebreaker
    candidates.sort(key=lambda x: (x[1].retail_price, x[0]))
    return candidates[0][1]

def calculate_fuel_stops(polyline, total_miles):
    """
    Walk the polyline and find refuel points every REFUEL_AT miles.
    Returns list of fuel stop info dicts.
    """
    stops = []
    miles_since_refuel = 0
    total_cost = 0
    prev_point = polyline[0]

    for point in polyline[1:]:
        segment_miles = haversine(
            prev_point[0], prev_point[1],
            point[0], point[1]
        )
        miles_since_refuel += segment_miles

        if miles_since_refuel >= REFUEL_AT:
            station = find_cheapest_station_near(point[0], point[1])
            if station:
                gallons = miles_since_refuel / MPG
                cost = gallons * station.retail_price
                total_cost += cost
                stops.append({
                    "station_name": station.name,
                    "city": station.city,
                    "state": station.state,
                    "price_per_gallon": round(station.retail_price, 3),
                    "gallons_needed": round(gallons, 2),
                    "cost_at_stop": round(cost, 2),
                    "location": {"lat": station.latitude, "lon": station.longitude},
                })
            miles_since_refuel = 0

        prev_point = point

    # Final leg (remaining miles after last stop)
    if miles_since_refuel > 0:
        last = polyline[-1]
        station = find_cheapest_station_near(last[0], last[1])
        if station:
            gallons = miles_since_refuel / MPG
            cost = gallons * station.retail_price
            total_cost += cost
            stops.append({
                "station_name": station.name,
                "city": station.city,
                "state": station.state,
                "price_per_gallon": round(station.retail_price, 3),
                "gallons_needed": round(gallons, 2),
                "cost_at_stop": round(cost, 2),
                "location": {"lat": station.latitude, "lon": station.longitude},
            })

    return stops, round(total_cost, 2)