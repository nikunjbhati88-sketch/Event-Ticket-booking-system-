from datetime import datetime, timezone
import re

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.errors import DuplicateKeyError

from ..database import bookings_collection, events_collection
from ..schemas import AddSeatsRequest, EventRequest, EventUpdateRequest
from ..security import get_admin_user


router = APIRouter(prefix="/api/events", tags=["Events"])


def public_event(event):
    return {
        "id": str(event["_id"]),
        "event_code": event["event_code"],
        "name": event["name"],
        "venue": event["venue"],
        "category": event["category"],
        "event_date": event["event_date"].isoformat(),
        "ticket_price": event["ticket_price"],
        "available_seats": event["seats_available"],
        "description": event.get("description", ""),
    }


def parse_object_id(event_id: str):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return ObjectId(event_id)


@router.get("/")
def list_events(
    q: str | None = Query(default=None),
    name: str | None = Query(default=None),
    category: str | None = Query(default=None),
    venue: str | None = Query(default=None),
    from_date: str | None = Query(default=None, alias="from"),
    to_date: str | None = Query(default=None, alias="to"),
    min_price: float | None = Query(default=None, ge=0, alias="minPrice"),
    max_price: float | None = Query(default=None, ge=0, alias="maxPrice"),
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Minimum price cannot exceed maximum price")

    filters = {"event_date": {"$gt": datetime.now(timezone.utc)}}
    if q:
        pattern = {"$regex": re.escape(q), "$options": "i"}
        filters["$or"] = [{"name": pattern}, {"venue": pattern}, {"category": pattern}]
    if name:
        filters["name"] = {"$regex": re.escape(name), "$options": "i"}
    if category:
        filters["category"] = category
    if venue:
        filters["venue"] = {"$regex": re.escape(venue), "$options": "i"}
    if from_date:
        try:
            filters.setdefault("event_date", {})["$gte"] = datetime.fromisoformat(from_date.replace("Z", "+00:00"))
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid from date") from exc
    if to_date:
        try:
            filters.setdefault("event_date", {})["$lte"] = datetime.fromisoformat(to_date.replace("Z", "+00:00"))
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid to date") from exc
    if min_price is not None:
        filters.setdefault("ticket_price", {})["$gte"] = min_price
    if max_price is not None:
        filters.setdefault("ticket_price", {})["$lte"] = max_price

    return [public_event(event) for event in events_collection.find(filters).sort("event_date", 1)]


@router.get("/{event_id}")
def get_event(event_id: str):
    object_id = parse_object_id(event_id)
    event = events_collection.find_one({"_id": object_id})
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return public_event(event)


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_event(data: EventRequest, _admin=Depends(get_admin_user)):
    event_date = data.event_date
    if event_date.tzinfo is None:
        event_date = event_date.replace(tzinfo=timezone.utc)
    if event_date <= datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Event date must be in the future")

    event = data.model_dump()
    event["event_code"] = event["event_code"].strip()
    event["name"] = event["name"].strip()
    event["venue"] = event["venue"].strip()
    event["category"] = event["category"].strip()
    event["event_date"] = event_date
    try:
        result = events_collection.insert_one(event)
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Event code already exists") from exc
    event["_id"] = result.inserted_id
    return {"id": str(result.inserted_id), "message": "Event created"}


@router.put("/{event_id}")
def update_event(event_id: str, data: EventUpdateRequest, _admin=Depends(get_admin_user)):
    object_id = parse_object_id(event_id)
    updates = {key: value for key, value in data.model_dump(exclude_unset=True).items() if value is not None}
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No event fields supplied")
    if "event_date" in updates:
        event_date = updates["event_date"]
        if event_date.tzinfo is None:
            event_date = event_date.replace(tzinfo=timezone.utc)
        if event_date <= datetime.now(timezone.utc):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Event date must be in the future")
        updates["event_date"] = event_date
    for key in ("event_code", "name", "venue", "category"):
        if key in updates:
            updates[key] = updates[key].strip()
    try:
        result = events_collection.update_one({"_id": object_id}, {"$set": updates})
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Event code already exists") from exc
    if not result.matched_count:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return {"message": "Event updated"}


@router.delete("/{event_id}")
def delete_event(event_id: str, _admin=Depends(get_admin_user)):
    object_id = parse_object_id(event_id)
    if bookings_collection.find_one({"event_id": object_id}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete an event with booking history",
        )
    result = events_collection.delete_one({"_id": object_id})
    if not result.deleted_count:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return {"message": "Event deleted"}


@router.post("/{event_id}/add-seats")
def add_seats(event_id: str, data: AddSeatsRequest, _admin=Depends(get_admin_user)):
    object_id = parse_object_id(event_id)
    result = events_collection.update_one({"_id": object_id}, {"$inc": {"seats_available": data.seats}})
    if not result.matched_count:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return {"message": "Seats added"}


@router.post("/{event_id}/seats")
def add_seats_alias(event_id: str, data: AddSeatsRequest, _admin=Depends(get_admin_user)):
    return add_seats(event_id, data, _admin)
