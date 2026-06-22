import uvicorn
from app.database import init_db

if __name__ == "__main__":
    # Ensure database is initialized before starting the server
    init_db()
    print("Starting FastAPI Backend Server on http://localhost:8000")
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
