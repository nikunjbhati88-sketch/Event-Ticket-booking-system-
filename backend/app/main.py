from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import PyMongoError

from .config import FRONTEND_URL
from .database import client, create_indexes
from .routes import auth, bookings, events


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        client.admin.command("ping")
        create_indexes()
    except PyMongoError:
        client.close()
        raise
    try:
        yield
    finally:
        client.close()


app = FastAPI(
    title="Evently API",
    description="Event Ticket Booking System",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(events.router)
app.include_router(bookings.router)


@app.get("/")
def root():
    return {"message": "Welcome to Evently"}


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "message": "Evently API is running",
    }
