"""
Pydantic models for the IONOS Mototour Widget API
"""
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime


# ---------------------------------------------------------------------------
# Admin models
# ---------------------------------------------------------------------------

class AdminLogin(BaseModel):
    """Admin login request"""
    username: str
    password: str


class TokenResponse(BaseModel):
    """JWT token response"""
    access_token: str
    token_type: str = "bearer"
    username: str


class AdminCreate(BaseModel):
    """Create a new admin"""
    username: str
    password: str


# ---------------------------------------------------------------------------
# Program models
# ---------------------------------------------------------------------------

class ProgramCreate(BaseModel):
    """Create/update a program"""
    name: str
    slug: str
    package_code: Optional[str] = None
    description: Optional[str] = ""
    duration_days: int = 0
    duration_nights: int = 0
    base_price: float = 0
    insurance_price: float = 0
    passenger_price: float = 0
    image: Optional[str] = None
    active: bool = True


class ProgramResponse(BaseModel):
    """Program response"""
    id: int
    name: str
    slug: str
    package_code: Optional[str] = None
    description: Optional[str] = ""
    duration_days: int = 0
    duration_nights: int = 0
    base_price: float = 0
    insurance_price: float = 0
    passenger_price: float = 0
    image: Optional[str] = None
    active: bool = True
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ProgramList(BaseModel):
    """List of programs"""
    total: int
    programs: List[ProgramResponse]


# ---------------------------------------------------------------------------
# Motorcycle models
# ---------------------------------------------------------------------------

class MotorcycleCreate(BaseModel):
    """Create/update a motorcycle"""
    program_id: int
    brand: str
    model: str
    year: Optional[int] = None
    cc: Optional[int] = None
    storage_capacity: float = 0
    image: Optional[str] = None
    price_per_day: float = 0
    available: bool = True


class MotorcycleResponse(BaseModel):
    """Motorcycle response"""
    id: int
    program_id: int
    brand: str
    model: str
    year: Optional[int] = None
    cc: Optional[int] = None
    storage_capacity: float = 0
    image: Optional[str] = None
    price_per_day: float = 0
    available: bool = True
    created_at: Optional[str] = None


class MotorcycleList(BaseModel):
    """List of motorcycles"""
    total: int
    motorcycles: List[MotorcycleResponse]


# ---------------------------------------------------------------------------
# Option catalog models (top cases / valises / helmets per program)
# ---------------------------------------------------------------------------

class TopCaseCreate(BaseModel):
    """Create/update a top case option"""
    program_id: int
    liters: float = 0
    price: float = 0
    active: bool = True


class TopCaseResponse(BaseModel):
    """Top case option response"""
    id: int
    program_id: int
    liters: float = 0
    price: float = 0
    active: bool = True
    created_at: Optional[str] = None


class TopCaseList(BaseModel):
    """List of top cases"""
    total: int
    top_cases: List[TopCaseResponse]


class ValiseCreate(BaseModel):
    """Create/update a rear valise option"""
    program_id: int
    liters: float = 0
    price: float = 0
    active: bool = True


class ValiseResponse(BaseModel):
    """Rear valise option response"""
    id: int
    program_id: int
    liters: float = 0
    price: float = 0
    active: bool = True
    created_at: Optional[str] = None


class ValiseList(BaseModel):
    """List of rear valises"""
    total: int
    valises: List[ValiseResponse]


class HelmetCreate(BaseModel):
    """Create/update a helmet option (picked by size)"""
    program_id: int
    size: str
    price: float = 0
    active: bool = True


class HelmetResponse(BaseModel):
    """Helmet option response"""
    id: int
    program_id: int
    size: str
    price: float = 0
    active: bool = True
    created_at: Optional[str] = None


class HelmetList(BaseModel):
    """List of helmets"""
    total: int
    helmets: List[HelmetResponse]


# ---------------------------------------------------------------------------
# Hotel models
# ---------------------------------------------------------------------------

class HotelCreate(BaseModel):
    """Create/update a hotel"""
    program_id: int
    stop_id: Optional[int] = None
    name: str
    stars: int = 3
    location: Optional[str] = None
    image: Optional[str] = None
    price_per_night: float = 0
    available: bool = True


class HotelResponse(BaseModel):
    """Hotel response"""
    id: int
    program_id: int
    stop_id: Optional[int] = None
    name: str
    stars: int = 3
    location: Optional[str] = None
    image: Optional[str] = None
    price_per_night: float = 0
    available: bool = True
    created_at: Optional[str] = None


class HotelList(BaseModel):
    """List of hotels"""
    total: int
    hotels: List[HotelResponse]


# ---------------------------------------------------------------------------
# Stop models (itinerary stop on a moto tour)
# ---------------------------------------------------------------------------

class StopCreate(BaseModel):
    """Create/update a stop"""
    program_id: int
    location: str
    day_from: int = 1
    day_to: int = 1
    sort_order: int = 0


class StopResponse(BaseModel):
    """Stop response"""
    id: int
    program_id: int
    location: str
    day_from: int = 1
    day_to: int = 1
    sort_order: int = 0
    created_at: Optional[str] = None


class StopList(BaseModel):
    """List of stops"""
    total: int
    stops: List[StopResponse]


# ---------------------------------------------------------------------------
# Activity models
# ---------------------------------------------------------------------------

class ActivityCreate(BaseModel):
    """Create/update an activity"""
    program_id: int
    name: str
    description: Optional[str] = None
    included: bool = True
    extra_price: float = 0


class ActivityResponse(BaseModel):
    """Activity response"""
    id: int
    program_id: int
    name: str
    description: Optional[str] = None
    included: bool = True
    extra_price: float = 0
    created_at: Optional[str] = None


class ActivityList(BaseModel):
    """List of activities"""
    total: int
    activities: List[ActivityResponse]


# ---------------------------------------------------------------------------
# Date models
# ---------------------------------------------------------------------------

class DateCreate(BaseModel):
    """Create/update a date"""
    program_id: int
    start_date: str
    end_date: str
    available_spots: int = 20
    price_override: Optional[float] = None
    active: bool = True


class DateResponse(BaseModel):
    """Date response"""
    id: int
    program_id: int
    start_date: str
    end_date: str
    available_spots: int = 20
    price_override: Optional[float] = None
    active: bool = True
    created_at: Optional[str] = None


class DateList(BaseModel):
    """List of dates"""
    total: int
    dates: List[DateResponse]


# ---------------------------------------------------------------------------
# Booking models
# ---------------------------------------------------------------------------

class BookingStopItem(BaseModel):
    """A customer's hotel choice for one itinerary stop"""
    stop_id: int
    hotel_id: Optional[int] = None


class BookingCreate(BaseModel):
    """Create a booking"""
    program_id: int
    date_id: Optional[int] = None
    motorcycle_id: Optional[int] = None
    top_case_id: Optional[int] = None
    valise_id: Optional[int] = None
    helmet_id: Optional[int] = None
    passenger_count: int = 0
    insurance_accepted: bool = False
    hotel_id: Optional[int] = None
    stop_hotels: Optional[List[BookingStopItem]] = None
    activity_ids: Optional[List[int]] = None
    participants: int = 1
    customer_name: str
    customer_email: str
    customer_phone: Optional[str] = None
    notes: Optional[str] = None


class BookingResponse(BaseModel):
    """Booking response"""
    id: int
    program_id: int
    date_id: Optional[int] = None
    motorcycle_id: Optional[int] = None
    top_case_id: Optional[int] = None
    valise_id: Optional[int] = None
    helmet_id: Optional[int] = None
    passenger_count: int = 0
    insurance_accepted: bool = False
    hotel_id: Optional[int] = None
    customer_name: str
    customer_email: str
    customer_phone: Optional[str] = None
    notes: Optional[str] = None
    participants: int = 1
    total_price: float = 0
    status: str = "pending"
    created_at: Optional[str] = None
    top_case_label: Optional[str] = None
    valise_label: Optional[str] = None
    helmet_label: Optional[str] = None
    motorcycle_label: Optional[str] = None
    date_label: Optional[str] = None
    hotel_label: Optional[str] = None


class BookingList(BaseModel):
    """List of bookings"""
    total: int
    bookings: List[BookingResponse]


# ---------------------------------------------------------------------------
# Widget response models
# ---------------------------------------------------------------------------

class StopWithHotels(BaseModel):
    """Stop detail with its available hotels"""
    id: int
    program_id: int
    location: str
    day_from: int = 1
    day_to: int = 1
    sort_order: int = 0
    hotels: List[HotelResponse] = []


class WidgetProgramSummary(BaseModel):
    """Widget program summary with available options"""
    program: ProgramResponse
    dates: List[DateResponse]
    motorcycles: List[MotorcycleResponse]
    top_cases: List[TopCaseResponse]
    valises: List[ValiseResponse]
    helmets: List[HelmetResponse]
    stops: List[StopWithHotels] = []
    activities: List[ActivityResponse]


class WidgetSummary(BaseModel):
    """Widget summary with all programs"""
    programs: List[ProgramResponse]


class HealthCheck(BaseModel):
    """Health check response"""
    status: str
    database: str
    timestamp: datetime
