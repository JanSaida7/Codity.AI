"""
Minimal test to verify the FastAPI app can start without security.

Use this to verify basic imports and setup work correctly.
"""

import sys

print("Testing basic imports...")

try:
    print("1. Importing config...")
    from app.config import settings
    print(f"   ✅ Config loaded: DEBUG={settings.debug}")
    
    print("2. Importing database...")
    from app.database.engine import engine, SessionLocal
    print(f"   ✅ Database configured")
    
    print("3. Importing models...")
    from app.domain.models import Base, User, Organization, Project, Queue, Job
    print(f"   ✅ Models imported")
    
    print("4. Importing FastAPI...")
    from fastapi import FastAPI
    print(f"   ✅ FastAPI imported")
    
    print("5. Creating simple test app...")
    test_app = FastAPI()
    
    @test_app.get("/health")
    async def health():
        return {"status": "ok"}
    
    print(f"   ✅ Test app created")
    
    print("\n✅ All basic tests passed!")
    print("\nYou can now run: uvicorn app.main:app --reload")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
