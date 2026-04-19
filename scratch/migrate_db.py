import asyncio
from sqlalchemy import text
from app.core.database import init_db, get_engine

async def migrate():
    await init_db()
    engine = get_engine()
    
    async with engine.begin() as conn:
        print("🚀 Running Database Migration...")
        # Add columns if they don't exist
        await conn.execute(text("ALTER TABLE swap_requests ADD COLUMN IF NOT EXISTS msisdn VARCHAR(20)"))
        await conn.execute(text("ALTER TABLE swap_requests ADD COLUMN IF NOT EXISTS request_city VARCHAR(100)"))
        await conn.execute(text("ALTER TABLE swap_requests ADD COLUMN IF NOT EXISTS request_circle VARCHAR(20)"))
        await conn.execute(text("ALTER TABLE swap_requests ADD COLUMN IF NOT EXISTS device_id VARCHAR(64)"))
        print("✅ Migration Complete!")

if __name__ == "__main__":
    asyncio.run(migrate())
