"""Quick test script — checks API key loading and makes a live traffic request."""
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("GOOGLE_ROUTES_API_KEY", "")

print("=" * 50)
print(f"Key found : {'YES' if key else 'NO'}")
print(f"Key length: {len(key)}")
print(f"Key prefix: {key[:8]}..." if len(key) > 8 else f"Key value : '{key}'")
print("=" * 50)

if not key or key == "your_google_routes_api_key_here":
    print("ERROR: API key not set in .env file!")
    exit(1)

async def test():
    from services.google_routes import fetch_routes_with_traffic
    from services.traffic_scorer import score_all_routes

    print("\nCalling Google Routes API...")
    try:
        raw = await fetch_routes_with_traffic(
            api_key=key,
            origin="Hyderabad, India",
            destination="Secunderabad, India",
        )
        scored, recommended = score_all_routes(raw)
        print(f"\n[OK] SUCCESS -- {len(scored)} route(s) returned")
        print(f"   Recommended: Route {recommended}")
        for r in scored:
            print(f"\n   Route {r['route_id']}: {r['description']}")
            print(f"     Free-flow    : {r['free_flow_duration_min']:.1f} min")
            print(f"     With traffic : {r['traffic_aware_duration_min']:.1f} min")
            print(f"     Delay        : +{r['traffic_delay_min']:.1f} min")
            print(f"     Score        : {r['traffic_score']}/100 ({r['overall_traffic_level']})")
            print(f"     Segments     : {len(r['segments'])}")
    except Exception as e:
        print(f"\n[FAIL] {e}")

asyncio.run(test())
