"""Idempotent development seed data for the Mumbai pilot (clearly marked as pilot_dev_seed)."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.models import (
    Achievement,
    City,
    CommercialPackage,
    Location,
    Mission,
    PlayerStatistics,
    Treasure,
    User,
    UserPreference,
    UserProfile,
)


def seed_database(db: Session) -> None:
    """Seed pilot reference data only if not already present."""
    if db.query(City).filter(City.slug == "mumbai").first():
        return

    now = datetime.now(timezone.utc)

    # 1. Pilot City: Mumbai, India
    mumbai = City(
        slug="mumbai",
        name="Mumbai",
        state_name="Maharashtra",
        country_code="IN",
        center_lat=19.0760,
        center_lng=72.8777,
        default_zoom=11.4,
        is_pilot_active=True,
    )
    db.add(mumbai)
    db.flush()

    # 2. Candidate Public Locations & Safety Exclusion Zones
    # All marked 'candidate_review' & 'pilot_dev_seed' — human safety validation required before production launch.
    locations_spec = [
        dict(
            zone_name="Marine Drive",
            name="Marine Drive Promenade (Candidate)",
            description="Public seafront walkway. Candidate zone for walking & skyline clue missions. Stay strictly on the pedestrian promenade.",
            category="landmark",
            lat=18.9438,
            lng=72.8235,
            proximity_radius_m=180,
            safety_status="candidate_review",
            accessibility_notes="Flat pedestrian pavement; avoid peak traffic crossings.",
            is_exclusion_zone=False,
        ),
        dict(
            zone_name="Fort",
            name="Fort Heritage Precinct (Candidate)",
            description="Historic district known for Gothic & Art Deco public facades. Candidate zone for architecture & history puzzles.",
            category="heritage",
            lat=18.9322,
            lng=72.8336,
            proximity_radius_m=150,
            safety_status="candidate_review",
            accessibility_notes="Public sidewalks only; stay clear of carriageways and active entrances.",
            is_exclusion_zone=False,
        ),
        dict(
            zone_name="Bandra",
            name="Bandra Bandstand Walkway (Candidate)",
            description="Coastal public promenade suited for sunset discovery and creative photography clues.",
            category="promenade",
            lat=19.0445,
            lng=72.8195,
            proximity_radius_m=160,
            safety_status="candidate_review",
            accessibility_notes="Pedestrian promenade; do not climb coastal rocks or tetrapods.",
            is_exclusion_zone=False,
        ),
        dict(
            zone_name="Powai",
            name="Powai Lakefront Park (Candidate)",
            description="Green lakeside public area suited for calm walking missions and geography challenges.",
            category="park",
            lat=19.1246,
            lng=72.9056,
            proximity_radius_m=170,
            safety_status="candidate_review",
            accessibility_notes="Stay on designated park paths; keep away from water edges.",
            is_exclusion_zone=False,
        ),
        dict(
            zone_name="Thane",
            name="Upvan Lake Public Promenade (Candidate)",
            description="Scenic public lakefront promenade in Thane for city exploration and team discovery challenges.",
            category="park",
            lat=19.2183,
            lng=72.9547,
            proximity_radius_m=170,
            safety_status="candidate_review",
            accessibility_notes="Daytime pedestrian zone recommended.",
            is_exclusion_zone=False,
        ),
        dict(
            zone_name="Safety Exclusion",
            name="Active Railway Corridor (Restricted)",
            description="EXCLUSION ZONE — No missions, clues, or treasures may ever be placed near railway tracks or active transit corridors.",
            category="restricted",
            lat=19.0178,
            lng=72.8428,
            proximity_radius_m=450,
            safety_status="rejected",
            accessibility_notes="Strictly prohibited for gameplay.",
            is_exclusion_zone=True,
        ),
        dict(
            zone_name="Safety Exclusion",
            name="Sea Link Active Roadway (Restricted)",
            description="EXCLUSION ZONE — Active multi-lane expressway. Gameplay on active roads is permanently blocked.",
            category="restricted",
            lat=19.0321,
            lng=72.8152,
            proximity_radius_m=500,
            safety_status="rejected",
            accessibility_notes="Strictly prohibited for gameplay.",
            is_exclusion_zone=True,
        ),
    ]

    loc_map: dict[str, Location] = {}
    for spec in locations_spec:
        loc = Location(city_id=mumbai.id, data_origin="pilot_dev_seed", **spec)
        db.add(loc)
        db.flush()
        loc_map[spec["zone_name"] if not spec["is_exclusion_zone"] else spec["name"]] = loc

    # 3. Pilot Missions (clearly flagged as pilot_dev_seed)
    missions_spec = [
        dict(
            location_id=loc_map["Marine Drive"].id,
            title="Arc of the Arabian Sea",
            description="Follow the iconic curve of Marine Drive from the pedestrian promenade and uncover three public maritime history clues.",
            category="Discovery",
            difficulty="easy",
            estimated_minutes=20,
            reward_xp=150,
            verification_method="gps_plus_clue",
            safety_guidance="Walk strictly on the seafront promenade. Pause before reading your screen and never cross active traffic lanes mid-clue.",
            instructions="Arrive within the candidate zone marker, pause safely on the pavement, and solve the horizon bearing question (Phase 2 verification).",
            completion_conditions="Proximity check + 2 public landmark clue answers.",
            status="candidate_review",
            is_sponsored=False,
            is_daily=True,
            expires_at=now + timedelta(days=7),
        ),
        dict(
            location_id=loc_map["Fort"].id,
            title="Real-World Detective: Stone & Clocktower",
            description="Study public Victorian and Art Deco architectural details along Fort's historic walkways to decode the final compass cipher.",
            category="Historical",
            difficulty="medium",
            estimated_minutes=35,
            reward_xp=280,
            verification_method="gps_plus_text_clue",
            safety_guidance="Remain on public sidewalks. Do not enter private buildings, offices, or active doorways.",
            instructions="Inspect the visible facade reliefs from the public plaza and assemble the 4-letter architectural keyword.",
            completion_conditions="Proximity check + cipher keyword verification.",
            status="candidate_review",
            is_sponsored=False,
            is_daily=False,
            expires_at=now + timedelta(days=30),
        ),
        dict(
            location_id=loc_map["Bandra"].id,
            title="Coastal Stride Walking Challenge",
            description="Illustrative sponsored mission example: complete a safe evening promenade walk along Bandra Bandstand to unlock bonus explorer XP.",
            category="Sponsored",
            difficulty="easy",
            estimated_minutes=25,
            reward_xp=200,
            verification_method="gps_plus_qr",
            safety_guidance="Stay strictly on the paved promenade. Do not step onto rocks or coastal barriers. Always pause before viewing your phone.",
            instructions="Follow the pedestrian trail checkpoints and scan the approved event marker (sandbox example — no live sponsor active).",
            completion_conditions="Safe promenade check-in + example QR checkpoint.",
            status="candidate_review",
            is_sponsored=True,
            sponsor_name="Example Sportswear Partner (Demo)",
            is_daily=False,
            expires_at=now + timedelta(days=14),
        ),
        dict(
            location_id=loc_map["Powai"].id,
            title="Latitude & Lakefront Optics",
            description="Combine geography and observation at Powai Lakefront Park to triangulate three public landmarks across the basin.",
            category="Geography",
            difficulty="medium",
            estimated_minutes=30,
            reward_xp=240,
            verification_method="gps_plus_mcq",
            safety_guidance="Remain on designated public walking trails and keep a safe distance from the water edge.",
            instructions="Complete three compass-bearing multiple-choice questions using visible hillside landmarks.",
            completion_conditions="Proximity check + 3/3 geography questions.",
            status="candidate_review",
            is_sponsored=False,
            is_daily=False,
            expires_at=now + timedelta(days=30),
        ),
        dict(
            location_id=loc_map["Thane"].id,
            title="Secret Agent Network: Signal at Upvan",
            description="A multi-stage city exploration challenge set around Thane's Upvan public promenade. Decode encrypted waypoints with your squad.",
            category="Team",
            difficulty="hard",
            estimated_minutes=45,
            reward_xp=420,
            verification_method="gps_plus_photo_clue",
            safety_guidance="Daytime group participation advised. Never trespass onto private grounds or obstruct public walkways.",
            instructions="Work with 2+ explorers to log all visible public signage hints along the approved perimeter trail.",
            completion_conditions="Stage checkpoints + team completion confirmation.",
            status="candidate_review",
            is_sponsored=False,
            is_daily=False,
            expires_at=now + timedelta(days=21),
        ),
        dict(
            location_id=loc_map["Fort"].id,
            title="Urban Symmetry Photo Study",
            description="Capture a safe, unobstructed public art or heritage geometry composition from the street-level walkway.",
            category="Photography",
            difficulty="easy",
            estimated_minutes=15,
            reward_xp=130,
            verification_method="image_evidence",
            safety_guidance="Do not stand in roadways to frame photos. Respect public privacy and avoid photographing individuals without consent.",
            instructions="Submit a single outdoor composition showing architectural symmetry from a public footpath.",
            completion_conditions="Photo evidence upload + safety moderation check.",
            status="candidate_review",
            is_sponsored=False,
            is_daily=False,
            expires_at=now + timedelta(days=30),
        ),
    ]

    for m_spec in missions_spec:
        db.add(Mission(city_id=mumbai.id, data_origin="pilot_dev_seed", **m_spec))

    # 4. Pilot Treasures (digital collectibles — never digging or disturbing property)
    treasures_spec = [
        dict(
            location_id=loc_map["Marine Drive"].id,
            title="Tidal Compass Shard",
            clue_text="Where the curved streetlamps meet the Arabian horizon, face due west from the pedestrian promenade.",
            rarity="rare",
            xp_reward=120,
        ),
        dict(
            location_id=loc_map["Fort"].id,
            title="Art Deco Meridian Token",
            clue_text="Count the sunburst arches visible from the public corner crossing without stepping off the footpath.",
            rarity="epic",
            xp_reward=250,
        ),
        dict(
            location_id=loc_map["Powai"].id,
            title="Highland Basin Relay",
            clue_text="Located digitally along the east-facing park viewing point overlooking the hills.",
            rarity="common",
            xp_reward=60,
        ),
        dict(
            location_id=loc_map["Bandra"].id,
            title="Arabian Starlight Relic",
            clue_text="Time-limited digital collectible orbiting the northern edge of the Bandstand walkway.",
            rarity="legendary",
            xp_reward=500,
        ),
    ]
    for t_spec in treasures_spec:
        db.add(Treasure(city_id=mumbai.id, status="candidate_review", data_origin="pilot_dev_seed", **t_spec))

    # 5. Achievements Catalog
    achievements_spec = [
        ("first-signal", "First Signal", "Create your explorer profile and complete privacy setup.", "onboarding", "compass", 50),
        ("zone-scout", "Zone Scout", "Accept your first city exploration mission.", "exploration", "map-pin", 75),
        ("safety-first", "Safe Pathfinder", "Review mission safety guidance across 3 districts.", "safety", "shield", 100),
        ("mumbai-pioneer", "Mumbai Pioneer", "Explore candidate zones in Marine Drive, Fort, and Bandra.", "city", "globe", 250),
        ("relic-seeker", "Relic Seeker", "Unlock your first digital treasure collectible.", "treasure", "gem", 150),
    ]
    for slug, title, desc, cat, icon, xp in achievements_spec:
        db.add(
            Achievement(
                slug=slug,
                title=title,
                description=desc,
                category=cat,
                icon_key=icon,
                xp_bonus=xp,
            )
        )

    # 6. Editable Commercial Packages (illustrative starting prices as requested)
    packages_spec = [
        dict(
            slug="discovery-starter",
            name="Discovery Starter",
            starting_price_inr=2999,
            is_custom_quote=False,
            is_illustrative_price=True,
            summary="Illustrative entry package for local businesses testing a single approved public discovery mission.",
            benefits=[
                "1 Sponsored Mission slot (Mumbai pilot zone)",
                "Clear 'SPONSORED' disclosure badge",
                "Aggregated area-level completion summary",
                "Manual admin review & safety clearance",
            ],
        ),
        dict(
            slug="city-explorer",
            name="City Explorer",
            starting_price_inr=14999,
            is_custom_quote=False,
            is_illustrative_price=True,
            summary="Illustrative multi-zone campaign package for retail brands, malls, and event organisers.",
            benefits=[
                "Up to 5 Sponsored Missions or 1 Branded Treasure Hunt",
                "Custom QR validation checkpoints",
                "Verified completion & cost-per-completion reporting",
                "Agency team collaboration option",
            ],
        ),
        dict(
            slug="national-expedition",
            name="National Expedition",
            starting_price_inr=None,
            is_custom_quote=True,
            is_illustrative_price=True,
            summary="Custom quotation for multi-city tournaments, City vs City events, and enterprise agency partnerships.",
            benefits=[
                "Multi-city arena configuration across India",
                "Configurable agency commissions",
                "Dedicated campaign moderation & anti-cheat review",
                "Custom SLA & downloadable executive reports",
            ],
        ),
    ]
    for p_spec in packages_spec:
        db.add(CommercialPackage(**p_spec))

    # 7. Development-only Admin Account (so Control Portal can be tested locally)
    settings = get_settings()
    if settings.is_dev:
        dev_admin = User(
            email="admin@earthbound.dev",
            password_hash=hash_password("EarthboundDev!2026"),
            role="super_admin",
            email_verified=True,
            privacy_consent_at=now,
        )
        db.add(dev_admin)
        db.flush()
        db.add(
            UserProfile(
                user_id=dev_admin.id,
                username="mission_control",
                display_name="EARTHBOUND Control (Dev)",
                avatar_key="orbit",
                preferred_language="en",
                city_name="Mumbai",
                interests=["architecture", "geography", "safety"],
            )
        )
        db.add(UserPreference(user_id=dev_admin.id))
        db.add(PlayerStatistics(user_id=dev_admin.id, level=1, total_xp=0))

    db.commit()
