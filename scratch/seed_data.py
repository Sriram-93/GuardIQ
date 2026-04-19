import asyncio
import sys
import os
import random

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import get_db, init_db
from app.models.subscriber import Subscriber

async def seed_data():
    print("🌱 Seeding GuardIQ Data...")
    await init_db()
    async for db in get_db():
        # Clear existing subscribers if any
        # await db.execute(sa.text("DELETE FROM subscribers"))
        
        cities = [
            ("Chennai", "TN"), ("Mumbai", "MH"), ("Delhi", "DL"), 
            ("Bangalore", "KA"), ("Hyderabad", "TS"), ("Pune", "MH"),
            ("Kolkata", "WB"), ("Ahmedabad", "GJ")
        ]
        
        subscribers = []
        for i in range(30):
            msisdn = f"91{random.randint(6000000000, 9999999999)}"
            city, circle = random.choice(cities)
            
            # Create some high risk profiles
            if i < 5:
                risk_tier = "HIGH"
                balance = random.uniform(50, 200)
            elif i < 10:
                risk_tier = "MEDIUM"
                balance = random.uniform(200, 1000)
            else:
                risk_tier = "LOW"
                balance = random.uniform(1000, 50000)

            sub = Subscriber(
                msisdn=msisdn,
                account_number=f"ACC_{10000+i}",
                id_number=f"ID_{20000+i}",
                full_name=f"Subscriber_{i}",
                home_city=city,
                home_circle=circle,
                risk_tier=risk_tier,
                current_balance=balance,
                operator_code="IN-GEO",
                is_active=True
            )
            subscribers.append(sub)
        
        db.add_all(subscribers)
        await db.commit()
        print(f"✅ Successfully seeded {len(subscribers)} subscribers.")
        break # Exit after one session

if __name__ == "__main__":
    asyncio.run(seed_data())
