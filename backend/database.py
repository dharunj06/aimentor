"""
Database connection — MongoDB via Motor.
Falls back to in-memory mode if MongoDB is unavailable.
"""

client = None
db = None

async def connect_db():
    global client, db
    try:
        from motor.motor_asyncio import AsyncIOMotorClient
        from config import MONGODB_URL, DATABASE_NAME
        client = AsyncIOMotorClient(MONGODB_URL, serverSelectionTimeoutMS=3000)
        # Ping to verify connection quickly
        await client.admin.command("ping")
        db = client[DATABASE_NAME]
        print(f"✅ Connected to MongoDB: {DATABASE_NAME}")
    except Exception as e:
        print(f"⚠️  MongoDB unavailable ({e}) — running in in-memory demo mode")
        db = None

async def close_db():
    global client
    if client:
        client.close()

def get_db():
    return db
