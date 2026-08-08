import asyncio
from sqlalchemy import select
from app.database.session import SessionLocal
from app.models.db_models import DocumentMetadata

async def check():
    async with SessionLocal() as db:
        res = await db.execute(select(DocumentMetadata))
        for row in res.scalars().all():
            print(f"ID: {row.id}")
            print(f"Filename: {row.filename}")
            print(f"File Path: {row.file_path}")
            print("-" * 50)

if __name__ == "__main__":
    asyncio.run(check())
