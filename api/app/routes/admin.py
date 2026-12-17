"""
Admin API routes - CRUD for programs, motorcycles, hotels, activities, dates.
Includes authentication endpoints.
"""
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import (
    authenticate_admin,
    create_access_token,
    ensure_default_admin,
    get_current_admin,
)
from app.database import query_one, query_all, query_insert, SQLiteDatabase
from app.models import (
    AdminLogin,
    TokenResponse,
    ProgramCreate,
    ProgramResponse,
    ProgramList,
    MotorcycleCreate,
    MotorcycleResponse,
    MotorcycleList,
    TopCaseCreate,
    TopCaseResponse,
    TopCaseList,
    ValiseCreate,
    ValiseResponse,
    ValiseList,
    HelmetCreate,
    HelmetResponse,
    HelmetList,
    HotelCreate,
    HotelResponse,
    HotelList,
    ActivityCreate,
    ActivityResponse,
    ActivityList,
    DateCreate,
    DateResponse,
    DateList,
    StopCreate,
    StopResponse,
    StopList,
    BookingResponse,
    BookingList,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["admin"])


# ---------------------------------------------------------------------------
# Auth endpoints
# ---------------------------------------------------------------------------

@router.post("/login", response_model=TokenResponse)
async def admin_login(body: AdminLogin):
    """Authenticate admin and return JWT token."""
    admin = authenticate_admin(body.username, body.password)
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    access_token = create_access_token(data={"sub": admin["username"]})
    return TokenResponse(
        access_token=access_token,
        username=admin["username"],
    )


@router.get("/me")
async def admin_me(admin: dict = Depends(get_current_admin)):
    """Get current admin info."""
    return {"id": admin["id"], "username": admin["username"]}


# ---------------------------------------------------------------------------
# Programs CRUD
# ---------------------------------------------------------------------------

@router.get("/programs", response_model=ProgramList)
async def list_programs(admin: dict = Depends(get_current_admin)):
    """List all programs."""
    rows = query_all(
        "SELECT * FROM programs ORDER BY created_at DESC"
    )
    programs = [_row_to_program(r) for r in rows]
    return ProgramList(total=len(programs), programs=programs)


@router.post("/programs", response_model=ProgramResponse)
async def create_program(
    body: ProgramCreate,
    admin: dict = Depends(get_current_admin),
):
    """Create a new program."""
    existing = query_one("SELECT id FROM programs WHERE slug = ?", (body.slug,))
    if existing:
        raise HTTPException(status_code=400, detail="Program slug already exists")
    if body.package_code:
        code_check = query_one("SELECT id FROM programs WHERE package_code = ?", (body.package_code,))
        if code_check:
            raise HTTPException(status_code=400, detail="Package code already exists")
    now = datetime.now(timezone.utc).isoformat()
    pid = query_insert(
        """INSERT INTO programs (name, slug, package_code, description, duration_days, duration_nights,
           base_price, insurance_price, passenger_price, image, active, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (body.name, body.slug, body.package_code, body.description, body.duration_days,
         body.duration_nights, body.base_price, body.insurance_price, body.passenger_price,
         body.image, 1 if body.active else 0, now, now),
    )
    if not pid:
        raise HTTPException(status_code=500, detail="Failed to create program")
    program = query_one("SELECT * FROM programs WHERE id = ?", (pid,))
    return _row_to_program(program)


@router.get("/programs/{program_id}", response_model=ProgramResponse)
async def get_program(
    program_id: int,
    admin: dict = Depends(get_current_admin),
):
    """Get a single program by ID."""
    program = query_one("SELECT * FROM programs WHERE id = ?", (program_id,))
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    return _row_to_program(program)


@router.put("/programs/{program_id}", response_model=ProgramResponse)
async def update_program(
    program_id: int,
    body: ProgramCreate,
    admin: dict = Depends(get_current_admin),
):
    """Update a program."""
    existing = query_one("SELECT id FROM programs WHERE id = ?", (program_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Program not found")
    slug_check = query_one(
        "SELECT id FROM programs WHERE slug = ? AND id != ?",
        (body.slug, program_id),
    )
    if slug_check:
        raise HTTPException(status_code=400, detail="Program slug already exists")
    if body.package_code:
        code_check = query_one(
            "SELECT id FROM programs WHERE package_code = ? AND id != ?",
            (body.package_code, program_id),
        )
        if code_check:
            raise HTTPException(status_code=400, detail="Package code already exists")
    now = datetime.now(timezone.utc).isoformat()
    conn = SQLiteDatabase.get_connection()
    conn.execute(
        """UPDATE programs SET name=?, slug=?, package_code=?, description=?, duration_days=?,
           duration_nights=?, base_price=?, insurance_price=?, passenger_price=?, image=?, active=?, updated_at=?
           WHERE id=?""",
        (body.name, body.slug, body.package_code, body.description, body.duration_days,
         body.duration_nights, body.base_price, body.insurance_price, body.passenger_price,
         body.image, 1 if body.active else 0, now, program_id),
    )
    conn.commit()
    program = query_one("SELECT * FROM programs WHERE id = ?", (program_id,))
    return _row_to_program(program)


@router.delete("/programs/{program_id}")
async def delete_program(
    program_id: int,
    admin: dict = Depends(get_current_admin),
):
    """Delete a program and all its children."""
    existing = query_one("SELECT id FROM programs WHERE id = ?", (program_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Program not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute("DELETE FROM activities WHERE program_id = ?", (program_id,))
    conn.execute("DELETE FROM motorcycles WHERE program_id = ?", (program_id,))
    conn.execute("DELETE FROM top_cases WHERE program_id = ?", (program_id,))
    conn.execute("DELETE FROM valises WHERE program_id = ?", (program_id,))
    conn.execute("DELETE FROM helmets WHERE program_id = ?", (program_id,))
    conn.execute("DELETE FROM hotels WHERE program_id = ?", (program_id,))
    conn.execute("DELETE FROM dates WHERE program_id = ?", (program_id,))
    conn.execute("DELETE FROM bookings WHERE program_id = ?", (program_id,))
    conn.execute("DELETE FROM programs WHERE id = ?", (program_id,))
    conn.commit()
    return {"success": True, "detail": "Program deleted"}


# ---------------------------------------------------------------------------
# Motorcycles CRUD
# ---------------------------------------------------------------------------

@router.get("/motorcycles", response_model=MotorcycleList)
async def list_motorcycles(
    program_id: Optional[int] = None,
    admin: dict = Depends(get_current_admin),
):
    """List motorcycles, optionally filtered by program."""
    if program_id:
        rows = query_all(
            "SELECT * FROM motorcycles WHERE program_id = ? ORDER BY brand, model",
            (program_id,),
        )
    else:
        rows = query_all(
            "SELECT * FROM motorcycles ORDER BY brand, model"
        )
    items = [_row_to_motorcycle(r) for r in rows]
    return MotorcycleList(total=len(items), motorcycles=items)


@router.post("/motorcycles", response_model=MotorcycleResponse)
async def create_motorcycle(
    body: MotorcycleCreate,
    admin: dict = Depends(get_current_admin),
):
    """Create a new motorcycle."""
    pid = query_insert(
        """INSERT INTO motorcycles (program_id, brand, model, year, cc, storage_capacity, image, price_per_day, available)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (body.program_id, body.brand, body.model, body.year, body.cc,
         body.storage_capacity, body.image, body.price_per_day, 1 if body.available else 0),
    )
    if not pid:
        raise HTTPException(status_code=500, detail="Failed to create motorcycle")
    item = query_one("SELECT * FROM motorcycles WHERE id = ?", (pid,))
    return _row_to_motorcycle(item)


@router.put("/motorcycles/{motorcycle_id}", response_model=MotorcycleResponse)
async def update_motorcycle(
    motorcycle_id: int,
    body: MotorcycleCreate,
    admin: dict = Depends(get_current_admin),
):
    """Update a motorcycle."""
    existing = query_one("SELECT id FROM motorcycles WHERE id = ?", (motorcycle_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Motorcycle not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute(
        """UPDATE motorcycles SET program_id=?, brand=?, model=?, year=?, cc=?,
           storage_capacity=?, image=?, price_per_day=?, available=? WHERE id=?""",
        (body.program_id, body.brand, body.model, body.year, body.cc,
         body.storage_capacity, body.image, body.price_per_day, 1 if body.available else 0, motorcycle_id),
    )
    conn.commit()
    item = query_one("SELECT * FROM motorcycles WHERE id = ?", (motorcycle_id,))
    return _row_to_motorcycle(item)


@router.delete("/motorcycles/{motorcycle_id}")
async def delete_motorcycle(
    motorcycle_id: int,
    admin: dict = Depends(get_current_admin),
):
    """Delete a motorcycle."""
    existing = query_one("SELECT id FROM motorcycles WHERE id = ?", (motorcycle_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Motorcycle not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute("DELETE FROM motorcycles WHERE id = ?", (motorcycle_id,))
    conn.commit()
    return {"success": True, "detail": "Motorcycle deleted"}


# ---------------------------------------------------------------------------
# Top cases CRUD
# ---------------------------------------------------------------------------

@router.get("/top-cases", response_model=TopCaseList)
async def list_top_cases(
    program_id: Optional[int] = None,
    admin: dict = Depends(get_current_admin),
):
    """List top cases, optionally filtered by program."""
    if program_id:
        rows = query_all(
            "SELECT * FROM top_cases WHERE program_id = ? ORDER BY liters",
            (program_id,),
        )
    else:
        rows = query_all("SELECT * FROM top_cases ORDER BY liters")
    items = [_row_to_top_case(r) for r in rows]
    return TopCaseList(total=len(items), top_cases=items)


@router.post("/top-cases", response_model=TopCaseResponse)
async def create_top_case(
    body: TopCaseCreate,
    admin: dict = Depends(get_current_admin),
):
    """Create a new top case option."""
    pid = query_insert(
        """INSERT INTO top_cases (program_id, liters, price, active)
           VALUES (?, ?, ?, ?)""",
        (body.program_id, body.liters, body.price, 1 if body.active else 0),
    )
    if not pid:
        raise HTTPException(status_code=500, detail="Failed to create top case")
    item = query_one("SELECT * FROM top_cases WHERE id = ?", (pid,))
    return _row_to_top_case(item)


@router.put("/top-cases/{top_case_id}", response_model=TopCaseResponse)
async def update_top_case(
    top_case_id: int,
    body: TopCaseCreate,
    admin: dict = Depends(get_current_admin),
):
    """Update a top case option."""
    existing = query_one("SELECT id FROM top_cases WHERE id = ?", (top_case_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Top case not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute(
        """UPDATE top_cases SET program_id=?, liters=?, price=?, active=? WHERE id=?""",
        (body.program_id, body.liters, body.price, 1 if body.active else 0, top_case_id),
    )
    conn.commit()
    item = query_one("SELECT * FROM top_cases WHERE id = ?", (top_case_id,))
    return _row_to_top_case(item)


@router.delete("/top-cases/{top_case_id}")
async def delete_top_case(
    top_case_id: int,
    admin: dict = Depends(get_current_admin),
):
    """Delete a top case option."""
    existing = query_one("SELECT id FROM top_cases WHERE id = ?", (top_case_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Top case not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute("DELETE FROM top_cases WHERE id = ?", (top_case_id,))
    conn.commit()
    return {"success": True, "detail": "Top case deleted"}


# ---------------------------------------------------------------------------
# Rear valises CRUD
# ---------------------------------------------------------------------------

@router.get("/valises", response_model=ValiseList)
async def list_valises(
    program_id: Optional[int] = None,
    admin: dict = Depends(get_current_admin),
):
    """List rear valises, optionally filtered by program."""
    if program_id:
        rows = query_all(
            "SELECT * FROM valises WHERE program_id = ? ORDER BY liters",
            (program_id,),
        )
    else:
        rows = query_all("SELECT * FROM valises ORDER BY liters")
    items = [_row_to_valise(r) for r in rows]
    return ValiseList(total=len(items), valises=items)


@router.post("/valises", response_model=ValiseResponse)
async def create_valise(
    body: ValiseCreate,
    admin: dict = Depends(get_current_admin),
):
    """Create a new rear valise option."""
    pid = query_insert(
        """INSERT INTO valises (program_id, liters, price, active)
           VALUES (?, ?, ?, ?)""",
        (body.program_id, body.liters, body.price, 1 if body.active else 0),
    )
    if not pid:
        raise HTTPException(status_code=500, detail="Failed to create valise")
    item = query_one("SELECT * FROM valises WHERE id = ?", (pid,))
    return _row_to_valise(item)


@router.put("/valises/{valise_id}", response_model=ValiseResponse)
async def update_valise(
    valise_id: int,
    body: ValiseCreate,
    admin: dict = Depends(get_current_admin),
):
    """Update a rear valise option."""
    existing = query_one("SELECT id FROM valises WHERE id = ?", (valise_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Valise not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute(
        """UPDATE valises SET program_id=?, liters=?, price=?, active=? WHERE id=?""",
        (body.program_id, body.liters, body.price, 1 if body.active else 0, valise_id),
    )
    conn.commit()
    item = query_one("SELECT * FROM valises WHERE id = ?", (valise_id,))
    return _row_to_valise(item)


@router.delete("/valises/{valise_id}")
async def delete_valise(
    valise_id: int,
    admin: dict = Depends(get_current_admin),
):
    """Delete a rear valise option."""
    existing = query_one("SELECT id FROM valises WHERE id = ?", (valise_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Valise not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute("DELETE FROM valises WHERE id = ?", (valise_id,))
    conn.commit()
    return {"success": True, "detail": "Valise deleted"}


# ---------------------------------------------------------------------------
# Helmets CRUD
# ---------------------------------------------------------------------------

@router.get("/helmets", response_model=HelmetList)
async def list_helmets(
    program_id: Optional[int] = None,
    admin: dict = Depends(get_current_admin),
):
    """List helmets, optionally filtered by program."""
    if program_id:
        rows = query_all(
            "SELECT * FROM helmets WHERE program_id = ? ORDER BY size",
            (program_id,),
        )
    else:
        rows = query_all("SELECT * FROM helmets ORDER BY size")
    items = [_row_to_helmet(r) for r in rows]
    return HelmetList(total=len(items), helmets=items)


@router.post("/helmets", response_model=HelmetResponse)
async def create_helmet(
    body: HelmetCreate,
    admin: dict = Depends(get_current_admin),
):
    """Create a new helmet option."""
    pid = query_insert(
        """INSERT INTO helmets (program_id, size, price, active)
           VALUES (?, ?, ?, ?)""",
        (body.program_id, body.size, body.price, 1 if body.active else 0),
    )
    if not pid:
        raise HTTPException(status_code=500, detail="Failed to create helmet")
    item = query_one("SELECT * FROM helmets WHERE id = ?", (pid,))
    return _row_to_helmet(item)


@router.put("/helmets/{helmet_id}", response_model=HelmetResponse)
async def update_helmet(
    helmet_id: int,
    body: HelmetCreate,
    admin: dict = Depends(get_current_admin),
):
    """Update a helmet option."""
    existing = query_one("SELECT id FROM helmets WHERE id = ?", (helmet_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Helmet not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute(
        """UPDATE helmets SET program_id=?, size=?, price=?, active=? WHERE id=?""",
        (body.program_id, body.size, body.price, 1 if body.active else 0, helmet_id),
    )
    conn.commit()
    item = query_one("SELECT * FROM helmets WHERE id = ?", (helmet_id,))
    return _row_to_helmet(item)


@router.delete("/helmets/{helmet_id}")
async def delete_helmet(
    helmet_id: int,
    admin: dict = Depends(get_current_admin),
):
    """Delete a helmet option."""
    existing = query_one("SELECT id FROM helmets WHERE id = ?", (helmet_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Helmet not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute("DELETE FROM helmets WHERE id = ?", (helmet_id,))
    conn.commit()
    return {"success": True, "detail": "Helmet deleted"}


# ---------------------------------------------------------------------------
# Hotels CRUD
# ---------------------------------------------------------------------------

@router.get("/hotels", response_model=HotelList)
async def list_hotels(
    program_id: Optional[int] = None,
    admin: dict = Depends(get_current_admin),
):
    """List hotels, optionally filtered by program."""
    if program_id:
        rows = query_all(
            "SELECT * FROM hotels WHERE program_id = ? ORDER BY stars DESC, name",
            (program_id,),
        )
    else:
        rows = query_all(
            "SELECT * FROM hotels ORDER BY stars DESC, name"
        )
    items = [_row_to_hotel(r) for r in rows]
    return HotelList(total=len(items), hotels=items)


@router.post("/hotels", response_model=HotelResponse)
async def create_hotel(
    body: HotelCreate,
    admin: dict = Depends(get_current_admin),
):
    """Create a new hotel."""
    pid = query_insert(
        """INSERT INTO hotels (program_id, stop_id, name, stars, location, image, price_per_night, available)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (body.program_id, body.stop_id, body.name, body.stars, body.location,
         body.image, body.price_per_night, 1 if body.available else 0),
    )
    if not pid:
        raise HTTPException(status_code=500, detail="Failed to create hotel")
    item = query_one("SELECT * FROM hotels WHERE id = ?", (pid,))
    return _row_to_hotel(item)


@router.put("/hotels/{hotel_id}", response_model=HotelResponse)
async def update_hotel(
    hotel_id: int,
    body: HotelCreate,
    admin: dict = Depends(get_current_admin),
):
    """Update a hotel."""
    existing = query_one("SELECT id FROM hotels WHERE id = ?", (hotel_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Hotel not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute(
        """UPDATE hotels SET program_id=?, stop_id=?, name=?, stars=?, location=?,
           image=?, price_per_night=?, available=? WHERE id=?""",
        (body.program_id, body.stop_id, body.name, body.stars, body.location,
         body.image, body.price_per_night, 1 if body.available else 0, hotel_id),
    )
    conn.commit()
    item = query_one("SELECT * FROM hotels WHERE id = ?", (hotel_id,))
    return _row_to_hotel(item)


@router.delete("/hotels/{hotel_id}")
async def delete_hotel(
    hotel_id: int,
    admin: dict = Depends(get_current_admin),
):
    """Delete a hotel."""
    existing = query_one("SELECT id FROM hotels WHERE id = ?", (hotel_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Hotel not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute("DELETE FROM hotels WHERE id = ?", (hotel_id,))
    conn.commit()
    return {"success": True, "detail": "Hotel deleted"}


# ---------------------------------------------------------------------------
# Stops CRUD
# ---------------------------------------------------------------------------

@router.get("/stops", response_model=StopList)
async def list_stops(
    program_id: Optional[int] = None,
    admin: dict = Depends(get_current_admin),
):
    """List stops, optionally filtered by program."""
    if program_id:
        rows = query_all(
            "SELECT * FROM stops WHERE program_id = ? ORDER BY sort_order, day_from",
            (program_id,),
        )
    else:
        rows = query_all("SELECT * FROM stops ORDER BY sort_order, day_from")
    items = [_row_to_stop(r) for r in rows]
    return StopList(total=len(items), stops=items)


@router.post("/stops", response_model=StopResponse)
async def create_stop(
    body: StopCreate,
    admin: dict = Depends(get_current_admin),
):
    """Create a new stop."""
    pid = query_insert(
        """INSERT INTO stops (program_id, location, day_from, day_to, sort_order)
           VALUES (?, ?, ?, ?, ?)""",
        (body.program_id, body.location, body.day_from, body.day_to, body.sort_order),
    )
    if not pid:
        raise HTTPException(status_code=500, detail="Failed to create stop")
    item = query_one("SELECT * FROM stops WHERE id = ?", (pid,))
    return _row_to_stop(item)


@router.put("/stops/{stop_id}", response_model=StopResponse)
async def update_stop(
    stop_id: int,
    body: StopCreate,
    admin: dict = Depends(get_current_admin),
):
    """Update a stop."""
    existing = query_one("SELECT id FROM stops WHERE id = ?", (stop_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Stop not found")
    conn = SQLiteDatabase.get_connection()
    conn.execute(
        """UPDATE stops SET program_id=?, location=?, day_from=?, day_to=?, sort_order=?
           WHERE id=?""",
        (body.program_id, body.location, body.day_from, body.day_to, body.sort_order, stop_id),
    )
    conn.commit()
    item = query_one("SELECT * FROM stops WHERE id = ?", (stop_id,))
    return _row_to_stop(item)


@router.delete("/stops/{stop_id}")
async def delete_stop(
    stop_id: int,
    admin: dict = Depends(get_current_admin),
):
    """Delete a stop and the hotels attached to it."""
    existing = query_one("SELECT id FROM stops WHERE id = ?", (stop_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Stop not found")
    conn = SQLiteDatabase.get_connection()
    conn.execute("DELETE FROM hotels WHERE stop_id = ?", (stop_id,))
    conn.execute("DELETE FROM stops WHERE id = ?", (stop_id,))
    conn.commit()
    return {"success": True, "detail": "Stop deleted"}


# ---------------------------------------------------------------------------
# Activities CRUD
# ---------------------------------------------------------------------------

@router.get("/activities", response_model=ActivityList)
async def list_activities(
    program_id: Optional[int] = None,
    admin: dict = Depends(get_current_admin),
):
    """List activities, optionally filtered by program."""
    if program_id:
        rows = query_all(
            "SELECT * FROM activities WHERE program_id = ? ORDER BY name",
            (program_id,),
        )
    else:
        rows = query_all(
            "SELECT * FROM activities ORDER BY name"
        )
    items = [_row_to_activity(r) for r in rows]
    return ActivityList(total=len(items), activities=items)


@router.post("/activities", response_model=ActivityResponse)
async def create_activity(
    body: ActivityCreate,
    admin: dict = Depends(get_current_admin),
):
    """Create a new activity."""
    pid = query_insert(
        """INSERT INTO activities (program_id, name, description, included, extra_price)
           VALUES (?, ?, ?, ?, ?)""",
        (body.program_id, body.name, body.description,
         1 if body.included else 0, body.extra_price),
    )
    if not pid:
        raise HTTPException(status_code=500, detail="Failed to create activity")
    item = query_one("SELECT * FROM activities WHERE id = ?", (pid,))
    return _row_to_activity(item)


@router.put("/activities/{activity_id}", response_model=ActivityResponse)
async def update_activity(
    activity_id: int,
    body: ActivityCreate,
    admin: dict = Depends(get_current_admin),
):
    """Update an activity."""
    existing = query_one("SELECT id FROM activities WHERE id = ?", (activity_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Activity not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute(
        """UPDATE activities SET program_id=?, name=?, description=?,
           included=?, extra_price=? WHERE id=?""",
        (body.program_id, body.name, body.description,
         1 if body.included else 0, body.extra_price, activity_id),
    )
    conn.commit()
    item = query_one("SELECT * FROM activities WHERE id = ?", (activity_id,))
    return _row_to_activity(item)


@router.delete("/activities/{activity_id}")
async def delete_activity(
    activity_id: int,
    admin: dict = Depends(get_current_admin),
):
    """Delete an activity."""
    existing = query_one("SELECT id FROM activities WHERE id = ?", (activity_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Activity not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute("DELETE FROM activities WHERE id = ?", (activity_id,))
    conn.commit()
    return {"success": True, "detail": "Activity deleted"}


# ---------------------------------------------------------------------------
# Dates CRUD
# ---------------------------------------------------------------------------

@router.get("/dates", response_model=DateList)
async def list_dates(
    program_id: Optional[int] = None,
    admin: dict = Depends(get_current_admin),
):
    """List dates, optionally filtered by program."""
    if program_id:
        rows = query_all(
            "SELECT * FROM dates WHERE program_id = ? ORDER BY start_date",
            (program_id,),
        )
    else:
        rows = query_all(
            "SELECT * FROM dates ORDER BY start_date"
        )
    items = [_row_to_date(r) for r in rows]
    return DateList(total=len(items), dates=items)


@router.post("/dates", response_model=DateResponse)
async def create_date(
    body: DateCreate,
    admin: dict = Depends(get_current_admin),
):
    """Create a new date."""
    pid = query_insert(
        """INSERT INTO dates (program_id, start_date, end_date, available_spots, price_override, active)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (body.program_id, body.start_date, body.end_date,
         body.available_spots, body.price_override,
         1 if body.active else 0),
    )
    if not pid:
        raise HTTPException(status_code=500, detail="Failed to create date")
    item = query_one("SELECT * FROM dates WHERE id = ?", (pid,))
    return _row_to_date(item)


@router.put("/dates/{date_id}", response_model=DateResponse)
async def update_date(
    date_id: int,
    body: DateCreate,
    admin: dict = Depends(get_current_admin),
):
    """Update a date."""
    existing = query_one("SELECT id FROM dates WHERE id = ?", (date_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Date not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute(
        """UPDATE dates SET program_id=?, start_date=?, end_date=?,
           available_spots=?, price_override=?, active=? WHERE id=?""",
        (body.program_id, body.start_date, body.end_date,
         body.available_spots, body.price_override,
         1 if body.active else 0, date_id),
    )
    conn.commit()
    item = query_one("SELECT * FROM dates WHERE id = ?", (date_id,))
    return _row_to_date(item)


@router.delete("/dates/{date_id}")
async def delete_date(
    date_id: int,
    admin: dict = Depends(get_current_admin),
):
    """Delete a date."""
    existing = query_one("SELECT id FROM dates WHERE id = ?", (date_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Date not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute("DELETE FROM dates WHERE id = ?", (date_id,))
    conn.commit()
    return {"success": True, "detail": "Date deleted"}


# ---------------------------------------------------------------------------
# Bookings (admin view)
# ---------------------------------------------------------------------------

@router.get("/bookings", response_model=BookingList)
async def list_bookings(
    program_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    admin: dict = Depends(get_current_admin),
):
    """List all bookings with optional filters."""
    conditions = []
    params = []
    if program_id:
        conditions.append("b.program_id = ?")
        params.append(program_id)
    if status_filter:
        conditions.append("b.status = ?")
        params.append(status_filter)
    where = "WHERE " + " AND ".join(conditions) if conditions else ""
    rows = query_all(
        f"""SELECT b.*, p.name as program_name, tc.liters as tc_liters,
            va.liters as va_liters, he.size as he_size,
            mc.brand as mc_brand, mc.model as mc_model,
            dt.start_date as dt_start, ht.name as ht_name
            FROM bookings b
            LEFT JOIN programs p ON b.program_id = p.id
            LEFT JOIN top_cases tc ON b.top_case_id = tc.id
            LEFT JOIN valises va ON b.valise_id = va.id
            LEFT JOIN helmets he ON b.helmet_id = he.id
            LEFT JOIN motorcycles mc ON b.motorcycle_id = mc.id
            LEFT JOIN dates dt ON b.date_id = dt.id
            LEFT JOIN hotels ht ON b.hotel_id = ht.id
            {where}
            ORDER BY b.created_at DESC""",
        tuple(params),
    )
    items = []
    for r in rows:
        item = dict(r)
        item["top_case_label"] = f"{r['tc_liters']} L" if r.get("tc_liters") is not None else None
        item["valise_label"] = f"{r['va_liters']} L" if r.get("va_liters") is not None else None
        item["helmet_label"] = r.get("he_size") or None
        item["motorcycle_label"] = f"{r['mc_brand']} {r['mc_model']}".strip() if r.get("mc_brand") else None
        item["date_label"] = r.get("dt_start") or None
        item["hotel_label"] = r.get("ht_name") or None
        items.append(BookingResponse(**{k: item[k] for k in BookingResponse.model_fields}))
    return BookingList(total=len(items), bookings=items)


@router.put("/bookings/{booking_id}/status")
async def update_booking_status(
    booking_id: int,
    status_val: str,
    admin: dict = Depends(get_current_admin),
):
    """Update a booking's status."""
    valid = ["pending", "confirmed", "cancelled", "completed"]
    if status_val not in valid:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid}")
    existing = query_one("SELECT id FROM bookings WHERE id = ?", (booking_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Booking not found")
    from app.database import SQLiteDatabase
    conn = SQLiteDatabase.get_connection()
    conn.execute("UPDATE bookings SET status = ? WHERE id = ?", (status_val, booking_id))
    conn.commit()
    return {"success": True, "detail": f"Booking status updated to {status_val}"}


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


def _row_to_stop(row: dict) -> StopResponse:
    return StopResponse(
        id=row["id"],
        program_id=row["program_id"],
        location=row.get("location", ""),
        day_from=row.get("day_from", 1),
        day_to=row.get("day_to", 1),
        sort_order=row.get("sort_order", 0),
        created_at=row.get("created_at"),
    )
