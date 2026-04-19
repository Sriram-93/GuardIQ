import asyncio
from sqlalchemy import select
from app.core.database import init_db, get_session_factory
from app.models.subscriber import Subscriber

async def get_test_sub_info():
    await init_db()
    factory = get_session_factory()
    async with factory() as db:
        result = await db.execute(select(Subscriber).limit(1))
        sub = result.scalar_one_or_none()
        if sub:
            print(f"MSISDN: {sub.msisdn}")
            print(f"CITY: {sub.home_city}")
            print(f"CIRCLE: {sub.home_circle}")
        else:
            print("No subscribers found.")

if __name__ == "__main__":
    asyncio.run(get_test_sub_info())
