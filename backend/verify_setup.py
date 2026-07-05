"""
Verification script to test the project setup.

Run this to diagnose any issues before starting the API.
"""

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(__file__))

print("=" * 60)
print("Codity AI - Project Setup Verification")
print("=" * 60)

# 1. Check Python version
print("\n1. Python Version")
print(f"   Python: {sys.version}")
if sys.version_info < (3, 12):
    print("   ⚠️  WARNING: Python 3.12+ required")
else:
    print("   ✅ OK")

# 2. Check dependencies
print("\n2. Required Dependencies")
deps = [
    "fastapi",
    "uvicorn",
    "sqlalchemy",
    "psycopg",
    "pydantic",
    "jose",
    "passlib",
    "alembic",
]

missing = []
for dep in deps:
    try:
        __import__(dep)
        print(f"   ✅ {dep}")
    except ImportError:
        print(f"   ❌ {dep}")
        missing.append(dep)

if missing:
    print(f"\n   Missing: {', '.join(missing)}")
    print("   Install with: pip install -r requirements.txt")
else:
    print("   ✅ All dependencies installed")

# 3. Check app imports
print("\n3. Application Imports")
try:
    from app.config import settings
    print("   ✅ config.py")
except Exception as e:
    print(f"   ❌ config.py: {e}")

try:
    from app.domain.models import Base
    print("   ✅ domain/models.py")
except Exception as e:
    print(f"   ❌ domain/models.py: {e}")

try:
    from app.database.engine import engine
    print("   ✅ database/engine.py")
except Exception as e:
    print(f"   ❌ database/engine.py: {e}")

try:
    from app.main import app
    print("   ✅ main.py")
except Exception as e:
    print(f"   ❌ main.py: {e}")

# 4. Check configuration
print("\n4. Configuration")
try:
    from app.config import settings
    print(f"   ✅ DEBUG: {settings.debug}")
    print(f"   ✅ API_HOST: {settings.api_host}")
    print(f"   ✅ API_PORT: {settings.api_port}")
    print(f"   ✅ DATABASE_URL configured")
except Exception as e:
    print(f"   ❌ Configuration error: {e}")

# 5. Check database connection
print("\n5. Database Connection")
try:
    from app.database.engine import engine
    from sqlalchemy import text
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        _ = result.scalar_one()
        print("   ✅ PostgreSQL connection successful")
except Exception as e:
    print(f"   ❌ PostgreSQL error: {e}")
    print("   Ensure:")
    print("     - PostgreSQL is running")
    print("     - DATABASE_URL is correct in .env")

# 6. Check models
print("\n6. SQLAlchemy Models")
try:
    from app.domain.models import Base
    model_count = len(Base.registry.mappers)
    print(f"   ✅ Models registered: {model_count}")
except Exception as e:
    print(f"   ❌ Models error: {e}")

print("\n" + "=" * 60)
print("Verification Complete")
print("=" * 60)
