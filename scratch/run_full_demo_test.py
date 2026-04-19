import asyncio
import httpx
import time

API_BASE = "http://localhost:8000/api/v1"
API_KEY = "dev_secret_key_12345"
MSISDN = "916786066392"
HEADERS = {"X-API-Key": API_KEY}

async def run_scenarios():
    async with httpx.AsyncClient() as client:
        print("🚀 SCENARIO A: Normal Baseline (Expected: APPROVE)")
        res_a = await client.post(f"{API_BASE}/swap-request", json={
            "msisdn": MSISDN,
            "request_city": "Kolkata",
            "request_circle": "WB",
            "device_id": "TEST_DEV_NORMAL",
            "request_source": "app"
        }, headers=HEADERS)
        print(f"Result A: {res_a.json().get('decision')} | Score: {res_a.json().get('risk_score')}\n")

        print("🚀 SCENARIO B: Suspicious Middle (Expected: LLM EVALUATED / Grey Zone)")
        # Changing circle to UNKNOWN triggers +50 geo score
        res_b = await client.post(f"{API_BASE}/swap-request", json={
            "msisdn": MSISDN,
            "request_city": "Kolkata",
            "request_circle": "UNKNOWN",
            "device_id": "TEST_DEV_SUSPICIOUS",
            "request_source": "api"
        }, headers=HEADERS)
        print(f"Result B: {res_b.json().get('decision')} | Score: {res_b.json().get('risk_score')}")
        print(f"LLM Reasoning: {res_b.json().get('llm_reasoning')}\n")

        print("🚀 SCENARIO C: High-Risk Fraud (Expected: SHORT_CIRCUIT / FREEZE)")
        # Perform 3 rapid requests for the same MSISDN to trigger Velocity 
        print("Spamming 3 requests to trigger velocity...")
        for i in range(3):
            res_c = await client.post(f"{API_BASE}/swap-request", json={
                "msisdn": MSISDN,
                "request_city": "Sus_City",
                "request_circle": "Sus_Circle",
                "device_id": "TEST_DEV_FRAUD",
                "request_source": "api"
            }, headers=HEADERS)
            print(f"Attempt {i+1}: {res_c.json().get('decision')} | Score: {res_c.json().get('risk_score')}")
        
        last_id = None
        # Get the ID of the last blocked request from the dashboard endpoint
        decisions_res = await client.get(f"{API_BASE}/decisions", headers=HEADERS)
        for d in decisions_res.json().get("decisions", []):
            if d.get("status") == "BLOCKED":
                last_id = d.get("id")
                break
        
        if last_id:
            print(f"\n🚀 SCENARIO D: Operational Override (ID: {last_id})")
            res_d = await client.post(f"{API_BASE}/decisions/{last_id}/override", headers=HEADERS)
            print(f"Override Result: {res_d.json()}")
        else:
            print("❌ Scenario D failed: No blocked ID found.")

if __name__ == "__main__":
    asyncio.run(run_scenarios())
