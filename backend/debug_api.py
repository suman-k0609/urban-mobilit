"""
Quick diagnostic: call the Google Routes API directly and print
exactly what speedReadingIntervals look like in the response.
Run from the backend directory: python debug_api.py
"""
import asyncio, json, os
from dotenv import load_dotenv
from services.google_routes import _call_routes_api, ROUTES_API_URL, AWARE_FIELD_MASK
import httpx
from datetime import datetime, timezone, timedelta

load_dotenv()

async def main():
    api_key = os.getenv("GOOGLE_ROUTES_API_KEY", "")
    future_utc = (datetime.now(timezone.utc) + timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")

    async with httpx.AsyncClient() as client:
        result = await _call_routes_api(
            client, api_key,
            origin="Gurugram, Haryana",
            destination="Delhi",
            routing_preference="TRAFFIC_AWARE",
            field_mask=AWARE_FIELD_MASK,
            departure_time=future_utc,
            extra_computations=["TRAFFIC_ON_POLYLINE"],
        )

    routes = result.get("routes", [])
    print(f"\nTotal routes returned: {len(routes)}\n")
    for i, route in enumerate(routes):
        desc = route.get("description", "N/A")
        adv = route.get("travelAdvisory", {})
        intervals = adv.get("speedReadingIntervals", [])
        legs = route.get("legs", [])
        leg_intervals = legs[0].get("travelAdvisory", {}).get("speedReadingIntervals", []) if legs else []
        print(f"Route {i} ({desc}):")
        print(f"  travelAdvisory.speedReadingIntervals count: {len(intervals)}")
        print(f"  legs[0].travelAdvisory.speedReadingIntervals count: {len(leg_intervals)}")
        if intervals:
            print(f"  First 3 intervals: {json.dumps(intervals[:3], indent=2)}")
        elif leg_intervals:
            print(f"  First 3 leg intervals: {json.dumps(leg_intervals[:3], indent=2)}")
        else:
            print("  ⚠️  NO speed intervals found at all!")
        print()

asyncio.run(main())
