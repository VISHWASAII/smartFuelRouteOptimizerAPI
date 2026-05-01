from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
import requests
from route_app.services import geocode, get_route, calculate_fuel_stops
from django.shortcuts import render

@api_view(['POST'])
def route_view(request):
    start = request.data.get('start')
    end   = request.data.get('end')

    print("REQUEST DATA:", request.data)
    print("START:", start)
    print("END:", end)

    if not start or not end:
        return Response({"error": "start and end are required"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        print("Geocoding start...")
        start_coords = geocode(start)
        print("Start coords:", start_coords)

        print("Geocoding end...")
        end_coords = geocode(end)
        print("End coords:", end_coords)

        print("Getting route...")
        total_miles, polyline = get_route(start_coords, end_coords)
        print("Total miles:", total_miles)

        print("Calculating fuel stops...")
        fuel_stops, total_cost = calculate_fuel_stops(polyline, total_miles)

        return Response({
            "start": start,
            "end": end,
            "total_distance_miles": round(total_miles, 1),
            "total_fuel_cost_usd": total_cost,
            "fuel_stops": fuel_stops,
            "route_polyline": polyline,
        })

    except ValueError as e:
        print("ValueError:", str(e))
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return Response({"error": f"Unexpected error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
def map_view(request):
    return render(request, 'route_app/route_map.html')