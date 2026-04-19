import asyncio
import sys
import os
import sqlalchemy as sa

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import Base, init_db, get_engine
from app.models import Subscriber, SwapRequest, FraudSignal, AuditLog, OverrideLog, FeedbackEvent

async def initialize_database():
    print("🚀 Initializing GuardIQ Database...")
    await init_db()
    engine = get_engine()
    
    async with engine.begin() as conn:
        print("📁 Creating tables...")
        await conn.run_sync(Base.metadata.create_all)
    
    print("✅ Database initialized successfully!")

if __name__ == "__main__":
    asyncio.run(initialize_database())
