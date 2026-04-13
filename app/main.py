from fastapi import FastAPI
from app.database import engine, Base

app = FastAPI(title="JWT Auth Lab")


@app.on_event("startup")
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@app.get("/")
async def root():
    return {"message": "Welcome to JWT Auth Lab"}
