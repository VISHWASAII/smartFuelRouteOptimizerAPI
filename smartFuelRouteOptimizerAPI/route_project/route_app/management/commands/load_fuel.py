import os, csv
from django.core.management.base import BaseCommand
from route_app.models import FuelStation

class Command(BaseCommand):
    help = 'Load fuel prices using offline city coordinates'

    def handle(self, *args, **kwargs):
        base_dir = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        )

        # Step 1: Build city/state → lat/lon lookup from offline CSV
        self.stdout.write("Building city lookup...")
        city_lookup = {}
        cities_path = os.path.join(base_dir, 'E:/Spotter-ai/smartFuelRouteOptimizerAPI/uscities.csv')
        with open(cities_path, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                key = (row["city"].strip().upper(), row["state_id"].strip().upper())
                city_lookup[key] = (float(row["lat"]), float(row["lng"]))
        self.stdout.write(f"Loaded {len(city_lookup)} city coordinates.")

        # Step 2: Load fuel stations
        FuelStation.objects.all().delete()
        stations = []
        seen_keys = set()
        not_found = 0

        fuel_path = os.path.join(base_dir, 'E:/Spotter-ai/smartFuelRouteOptimizerAPI/fuel-prices-for-be-assessment.csv')
        with open(fuel_path, encoding='utf-8') as f:
            rows = list(csv.DictReader(f))

        for row in rows:
            key = (row["OPIS Truckstop ID"], row["Retail Price"])
            if key in seen_keys:
                continue
            seen_keys.add(key)

            city  = row["City"].strip().upper()
            state = row["State"].strip().upper()
            lat, lon = city_lookup.get((city, state), (None, None))
            if lat is None:
                not_found += 1

            stations.append(FuelStation(
                opis_id=int(row["OPIS Truckstop ID"]),
                name=row["Truckstop Name"],
                address=row["Address"],
                city=row["City"],
                state=row["State"],
                rack_id=int(row["Rack ID"]) if row["Rack ID"].strip() else None,
                retail_price=float(row["Retail Price"]),
                latitude=lat,
                longitude=lon,
            ))

        FuelStation.objects.bulk_create(stations)
        self.stdout.write(self.style.SUCCESS(
            f'Done in seconds! {len(stations)} stations loaded. '
            f'{len(stations)-not_found} geocoded, {not_found} not found.'
        ))