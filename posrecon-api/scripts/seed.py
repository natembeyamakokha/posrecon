"""
Seed POSRecon production DB.
Usage: python scripts/seed.py --url http://localhost:8003
"""
import asyncio, argparse, httpx, json


async def seed(base_url: str):
    async with httpx.AsyncClient(base_url=base_url, timeout=30) as client:
        # Health
        r = await client.get("/v1/health")
        print(f"Health: {r.json()}")

        # API key
        r = await client.post("/v1/auth/keys", json={"name": "production-key", "rate_limit": 100000})
        key_data = r.json()
        KEY = key_data.get("key", "")
        print(f"\nAPI Key: {KEY}")
        print("SAVE THIS KEY — it will not be shown again.\n")

        H = {"X-API-Key": KEY}

        # Terminals
        for t in [
            {"terminal_ref": "TRM-01", "name": "Till 1 - Main Branch", "location": "Ground Floor", "camera_id": "CAM-01-TILL"},
            {"terminal_ref": "TRM-02", "name": "Till 2 - Main Branch", "location": "Ground Floor", "camera_id": "CAM-02-TILL"},
            {"terminal_ref": "TRM-03", "name": "Teller 1 - Banking Hall", "location": "1st Floor", "camera_id": "CAM-03-BANKING"},
        ]:
            r = await client.post("/v1/terminals", json=t, headers=H)
            print(f"Terminal {t['terminal_ref']}: {r.status_code}")

        # Cashiers
        for c in [
            {"cashier_ref": "CSH-001", "full_name": "Jane Wanjiru", "employee_id": "EQ001"},
            {"cashier_ref": "CSH-002", "full_name": "Peter Otieno", "employee_id": "EQ002"},
            {"cashier_ref": "CSH-003", "full_name": "Mary Akinyi", "employee_id": "EQ003"},
        ]:
            r = await client.post("/v1/cashiers", json=c, headers=H)
            print(f"Cashier {c['cashier_ref']}: {r.status_code}")

        print("\nSeed complete.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://localhost:8003")
    args = p.parse_args()
    asyncio.run(seed(args.url))
