"""
Widget-facing routes — public API for the embed widget.
No authentication required. Returns program data, dates, motorcycles,
hotels, activities, and handles booking submissions.
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.database import query_one, query_all, query_insert, get_database, SQLiteDatabase
from app.models import (
    ProgramResponse,
    ProgramList,
    DateResponse,
    MotorcycleResponse,
    TopCaseResponse,
    ValiseResponse,
    HelmetResponse,
    HotelResponse,
    ActivityResponse,
    BookingCreate,
    BookingResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/widget", tags=["widget"])


# ---------------------------------------------------------------------------
# Public: list all active programs
# ---------------------------------------------------------------------------

@router.get("/programs", response_model=ProgramList)
async def widget_programs():
    """Return all active programs for the widget."""
    rows = query_all(
        "SELECT * FROM programs WHERE active = 1 ORDER BY name"
    )
    programs = [_row_to_program(r) for r in rows]
    return ProgramList(total=len(programs), programs=programs)


# ---------------------------------------------------------------------------
# Public: get a single program's full detail (dates, bikes, hotels, activities)
# ---------------------------------------------------------------------------

@router.get("/programs/{program_slug}")
async def widget_program_detail(program_slug: str):
    """Return a full program detail with all related data for the widget.

    Accepts either the program's `slug` or its `package_code`.
    """
    program = query_one(
        "SELECT * FROM programs WHERE (slug = ? OR package_code = ?) AND active = 1",
        (program_slug, program_slug),
    )
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")

    dates = query_all(
        "SELECT * FROM dates WHERE program_id = ? AND active = 1 AND available_spots > 0 ORDER BY start_date",
        (program["id"],),
    )
    motorcycles = query_all(
        "SELECT * FROM motorcycles WHERE program_id = ? AND available = 1 ORDER BY brand, model",
        (program["id"],),
    )
    top_cases = query_all(
        "SELECT * FROM top_cases WHERE program_id = ? AND active = 1 ORDER BY liters",
        (program["id"],),
    )
    valises = query_all(
        "SELECT * FROM valises WHERE program_id = ? AND active = 1 ORDER BY liters",
        (program["id"],),
    )
    helmets = query_all(
        "SELECT * FROM helmets WHERE program_id = ? AND active = 1 ORDER BY size",
        (program["id"],),
    )
    stop_rows = query_all(
        "SELECT * FROM stops WHERE program_id = ? ORDER BY sort_order, day_from",
        (program["id"],),
    )
    activities = query_all(
        "SELECT * FROM activities WHERE program_id = ? ORDER BY name",
        (program["id"],),
    )

    stops = []
    for stop in stop_rows:
        stop_hotels = query_all(
            "SELECT * FROM hotels WHERE stop_id = ? AND available = 1 ORDER BY stars DESC, name",
            (stop["id"],),
        )
        stops.append({
            "id": stop["id"],
            "program_id": stop["program_id"],
            "location": stop["location"],
            "day_from": stop.get("day_from", 1),
            "day_to": stop.get("day_to", 1),
            "sort_order": stop.get("sort_order", 0),
            "hotels": [_row_to_hotel(r) for r in stop_hotels],
        })

    return {
        "program": _row_to_program(program),
        "dates": [_row_to_date(r) for r in dates],
        "motorcycles": [_row_to_motorcycle(r) for r in motorcycles],
        "top_cases": [_row_to_top_case(r) for r in top_cases],
        "valises": [_row_to_valise(r) for r in valises],
        "helmets": [_row_to_helmet(r) for r in helmets],
        "stops": stops,
        "activities": [_row_to_activity(r) for r in activities],
    }


# ---------------------------------------------------------------------------
# Public: submit a booking
# ---------------------------------------------------------------------------

@router.post("/bookings", response_model=BookingResponse)
async def widget_create_booking(body: BookingCreate):
    """Submit a new booking from the widget."""
    # Validate program exists
    program = query_one("SELECT * FROM programs WHERE id = ? AND active = 1", (body.program_id,))
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")

    # Insurance is mandatory for bike reservations
    if not body.insurance_accepted:
        raise HTTPException(
            status_code=400,
            detail="Insurance acceptance is required to submit a reservation",
        )

    # Calculate total price
    total_price = program["base_price"]
    total_price += program["insurance_price"] or 0

    if body.date_id:
        date_row = query_one("SELECT * FROM dates WHERE id = ? AND program_id = ?", (body.date_id, body.program_id,))
        if not date_row:
            raise HTTPException(status_code=404, detail="Date not found")
        if date_row["available_spots"] <= 0:
            raise HTTPException(status_code=400, detail="No spots available for this date")
        if date_row["price_override"] is not None:
            total_price = date_row["price_override"]
            total_price += program["insurance_price"] or 0

    if body.motorcycle_id:
        moto = query_one("SELECT * FROM motorcycles WHERE id = ? AND program_id = ?", (body.motorcycle_id, body.program_id,))
        if not moto:
            raise HTTPException(status_code=404, detail="Motorcycle not found")
        # Add motorcycle cost for the trip duration
        days = program["duration_days"] or 1
        total_price += moto["price_per_day"] * days

    # Optional gear: top case picked by liters
    if body.top_case_id:
        top_case = query_one("SELECT * FROM top_cases WHERE id = ? AND program_id = ? AND active = 1", (body.top_case_id, body.program_id,))
        if not top_case:
            raise HTTPException(status_code=404, detail="Top case not found")
        total_price += top_case["price"]

    # Optional gear: rear valise picked by liters
    if body.valise_id:
        valise = query_one("SELECT * FROM valises WHERE id = ? AND program_id = ? AND active = 1", (body.valise_id, body.program_id,))
        if not valise:
            raise HTTPException(status_code=404, detail="Valise not found")
        total_price += valise["price"]

    # Optional helmet picked by size
    if body.helmet_id:
        helmet = query_one("SELECT * FROM helmets WHERE id = ? AND program_id = ? AND active = 1", (body.helmet_id, body.program_id,))
        if not helmet:
            raise HTTPException(status_code=404, detail="Helmet not found")
        total_price += helmet["price"]

    # Optional passenger(s)
    passenger_count = max(0, body.passenger_count or 0)
    total_price += (program["passenger_price"] or 0) * passenger_count

    # Per-stop hotel choices (new model). Fall back to legacy single hotel_id.
    hotel_days = {}  # stop_id -> (hotel_id, nights)
    if body.stop_hotels:
        for item in body.stop_hotels:
            stop = query_one(
                "SELECT * FROM stops WHERE id = ? AND program_id = ?",
                (item.stop_id, body.program_id),
            )
            if not stop:
                raise HTTPException(status_code=404, detail="Stop not found")
            nights = (stop["day_to"] or 1) - (stop["day_from"] or 1) + 1
            if item.hotel_id:
                hotel = query_one("SELECT * FROM hotels WHERE id = ?", (item.hotel_id,))
                if not hotel or hotel["stop_id"] != item.stop_id:
                    raise HTTPException(status_code=404, detail="Hotel not found for stop")
                hotel_days[item.stop_id] = (item.hotel_id, nights)
                total_price += hotel["price_per_night"] * nights
    elif body.hotel_id:
        hotel = query_one("SELECT * FROM hotels WHERE id = ?", (body.hotel_id,))
        if not hotel:
            raise HTTPException(status_code=404, detail="Hotel not found")
        nights = program["duration_nights"] or 1
        hotel_days[0] = (body.hotel_id, nights)
        total_price += hotel["price_per_night"] * nights

    # Optional extra activities the customer selected (only non-included ones are chargeable)
    if body.activity_ids:
        for act_id in body.activity_ids:
            act = query_one(
                "SELECT * FROM activities WHERE id = ? AND program_id = ?",
                (act_id, body.program_id),
            )
            if not act:
                raise HTTPException(status_code=404, detail="Activity not found")
            if not act["included"] and act["extra_price"]:
                total_price += act["extra_price"]

    # Insert booking
    participants = max(1, body.participants or 1)
    booking_id = query_insert(
        """INSERT INTO bookings (program_id, date_id, motorcycle_id, top_case_id, valise_id, helmet_id,
           passenger_count, insurance_accepted, hotel_id,
           customer_name, customer_email, customer_phone, notes, participants, total_price, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')""",
        (body.program_id, body.date_id, body.motorcycle_id, body.top_case_id,
         body.valise_id, body.helmet_id, passenger_count, 1 if body.insurance_accepted else 0,
         body.hotel_id, body.customer_name, body.customer_email, body.customer_phone,
         body.notes, participants, total_price),
    )
    if not booking_id:
        raise HTTPException(status_code=500, detail="Failed to create booking")

    if (body.stop_hotels or body.hotel_id) and hotel_days:
        conn = SQLiteDatabase.get_connection()
        for stop_id, (hotel_id, nights) in hotel_days.items():
            conn.execute(
                "INSERT INTO booking_stops (booking_id, stop_id, hotel_id, nights) VALUES (?, ?, ?, ?)",
                (booking_id, stop_id, hotel_id, nights),
            )
        conn.commit()

    if body.activity_ids:
        conn = SQLiteDatabase.get_connection()
        for act_id in body.activity_ids:
            conn.execute(
                "INSERT INTO booking_activities (booking_id, activity_id) VALUES (?, ?)",
                (booking_id, act_id),
            )
        conn.commit()

    if body.date_id:
        conn = SQLiteDatabase.get_connection()
        conn.execute(
            "UPDATE dates SET available_spots = MAX(0, available_spots - ?) WHERE id = ?",
            (participants, body.date_id),
        )
        conn.commit()

    booking = query_one("SELECT * FROM bookings WHERE id = ?", (booking_id,))
    return _row_to_booking(booking)


# ---------------------------------------------------------------------------
# Row-to-model helpers
# ---------------------------------------------------------------------------

def _row_to_program(row: dict) -> ProgramResponse:
    return ProgramResponse(
        id=row["id"],
        name=row["name"],
        slug=row["slug"],
        package_code=row.get("package_code"),
        description=row.get("description", ""),
        duration_days=row.get("duration_days", 0),
        duration_nights=row.get("duration_nights", 0),
        base_price=row.get("base_price", 0),
        insurance_price=row.get("insurance_price", 0),
        passenger_price=row.get("passenger_price", 0),
        image=row.get("image"),
        active=bool(row.get("active", 1)),
        created_at=row.get("created_at"),
        updated_at=row.get("updated_at"),
    )


def _row_to_date(row: dict) -> DateResponse:
    return DateResponse(
        id=row["id"],
        program_id=row["program_id"],
        start_date=row["start_date"],
        end_date=row["end_date"],
        available_spots=row.get("available_spots", 20),
        price_override=row.get("price_override"),
        active=bool(row.get("active", 1)),
        created_at=row.get("created_at"),
    )


def _row_to_motorcycle(row: dict) -> MotorcycleResponse:
    return MotorcycleResponse(
        id=row["id"],
        program_id=row["program_id"],
        brand=row["brand"],
        model=row["model"],
        year=row.get("year"),
        cc=row.get("cc"),
        storage_capacity=row.get("storage_capacity", 0),
        image=row.get("image"),
        price_per_day=row.get("price_per_day", 0),
        available=bool(row.get("available", 1)),
        created_at=row.get("created_at"),
    )


def _row_to_top_case(row: dict) -> TopCaseResponse:
    return TopCaseResponse(
        id=row["id"],
        program_id=row["program_id"],
        liters=row.get("liters", 0),
        price=row.get("price", 0),
        active=bool(row.get("active", 1)),
        created_at=row.get("created_at"),
    )


def _row_to_valise(row: dict) -> ValiseResponse:
    return ValiseResponse(
        id=row["id"],
        program_id=row["program_id"],
        liters=row.get("liters", 0),
        price=row.get("price", 0),
        active=bool(row.get("active", 1)),
        created_at=row.get("created_at"),
    )


def _row_to_helmet(row: dict) -> HelmetResponse:
    return HelmetResponse(
        id=row["id"],
        program_id=row["program_id"],
        size=row.get("size", ""),
        price=row.get("price", 0),
        active=bool(row.get("active", 1)),
        created_at=row.get("created_at"),
    )


def _row_to_hotel(row: dict) -> HotelResponse:
    return HotelResponse(
        id=row["id"],
        program_id=row["program_id"],
        stop_id=row.get("stop_id"),
        name=row["name"],
        stars=row.get("stars", 3),
        location=row.get("location"),
        image=row.get("image"),
        price_per_night=row.get("price_per_night", 0),
        available=bool(row.get("available", 1)),
        created_at=row.get("created_at"),
    )


def _row_to_activity(row: dict) -> ActivityResponse:
    return ActivityResponse(
        id=row["id"],
        program_id=row["program_id"],
        name=row["name"],
        description=row.get("description"),
        included=bool(row.get("included", 1)),
        extra_price=row.get("extra_price", 0),
        created_at=row.get("created_at"),
    )


def _row_to_booking(row: dict) -> BookingResponse:
    return BookingResponse(
        id=row["id"],
        program_id=row["program_id"],
        date_id=row.get("date_id"),
        motorcycle_id=row.get("motorcycle_id"),
        top_case_id=row.get("top_case_id"),
        valise_id=row.get("valise_id"),
        helmet_id=row.get("helmet_id"),
        passenger_count=row.get("passenger_count", 0),
        insurance_accepted=bool(row.get("insurance_accepted", 0)),
        hotel_id=row.get("hotel_id"),
        customer_name=row["customer_name"],
        customer_email=row["customer_email"],
        customer_phone=row.get("customer_phone"),
        notes=row.get("notes"),
        participants=row.get("participants", 1),
        total_price=row.get("total_price", 0),
        status=row.get("status", "pending"),
        created_at=row.get("created_at"),
    )
