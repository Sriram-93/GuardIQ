import asyncio
from sqlalchemy import text
from app.core.database import init_db, get_engine

async def check():
    await init_db()
    engine = get_engine()
    async with engine.connect() as conn:
        res = await conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name = 'swap_requests'"))
        columns = [r[0] for r in res]
        print(f"Columns in swap_requests: {columns}")

if __name__ == "__main__":
    asyncio.run(check())
