"""World & Geospatial router: cities, candidate public locations, and safety exclusion zones."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import City, Location, Treasure
from app.schemas.api import CityOut, LocationOut, TreasureOut

router = APIRouter(prefix="/world", tags=["world"])


@router.get("/cities", response_model=List[CityOut])
def list_cities(db: Session = Depends(get_db)):
    return db.query(City).order_by(City.name).all()


@router.get("/locations", response_model=List[LocationOut])
def list_locations(
    city_slug: Optional[str] = Query(default=None),
    include_exclusions: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    q = db.query(Location)
    if city_slug:
        city = db.query(City).filter(City.slug == city_slug).first()
        if not city:
            return []
        q = q.filter(Location.city_id == city.id)
    if not include_exclusions:
        q = q.filter(Location.is_exclusion_zone.is_(False))
    return q.order_by(Location.is_exclusion_zone, Location.zone_name).all()


@router.get("/treasures", response_model=List[TreasureOut])
def list_treasures(db: Session = Depends(get_db)):
    items = db.query(Treasure).all()
    return [
        TreasureOut(
            id=t.id,
            title=t.title,
            clue_text=t.clue_text,
            rarity=t.rarity,
            xp_reward=t.xp_reward,
            status=t.status,
            data_origin=t.data_origin,
            location=t.location,
        )
        for t in items
    ]
