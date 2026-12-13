from pymongo import ASCENDING, MongoClient

from .config import DATABASE_NAME, MONGODB_URL


client = MongoClient(MONGODB_URL, serverSelectionTimeoutMS=5000)
db = client[DATABASE_NAME]
database = db
users_collection = db["users"]
events_collection = db["events"]
bookings_collection = db["bookings"]


def create_indexes():
    users_collection.create_index([("email", ASCENDING)], unique=True)
    events_collection.create_index([("event_code", ASCENDING)], unique=True)
    events_collection.create_index([("event_date", ASCENDING)])
    bookings_collection.create_index([("user_id", ASCENDING)])
    bookings_collection.create_index([("event_id", ASCENDING)])
