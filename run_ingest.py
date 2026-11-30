import asyncio
from app.db.session import AsyncSessionLocal
from app.services.ingest_service import process_ingest

async def main():
    async with AsyncSessionLocal() as db:
        await process_ingest(db)

if __name__ == "__main__":
    asyncio.run(main())