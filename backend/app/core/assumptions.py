"""Every prototype assumption in one place. None of these are official limits."""

DEMO_ZONE = "demo"

# radius: metres around the real centre. capacity: people we call "full".
ZONES = {
    "ramkund": {"radius": 120, "capacity": 12000},
    "panchavati": {"radius": 100, "capacity": 7000},
    "kalaram": {"radius": 70, "capacity": 3500},
    "tapovan": {"radius": 300, "capacity": 14000},
    "nashik_road": {"radius": 200, "capacity": 9000},
    "cbs": {"radius": 120, "capacity": 7000},
    "trimbakeshwar": {"radius": 100, "capacity": 5000},
    "kushavarta": {"radius": 80, "capacity": 3000},
}
DEMO_CAPACITY = 5
DEMO_RADIUS = 60

# How wrong each source may be, as a share of its value.
RELATIVE_ERROR = {
    "simulator": 0.15,
    "camera": 0.15,
    "phone_demo": 0.05,
    "phone": 0.30,
    "telecom_sim": 0.25,
    "report": 0.35,
}
# Seconds until a reading is worth nothing. A person cannot send a new report every minute,
# so a report lives longer than a phone or simulator reading.
MAX_AGE = {"report": 600}
DEFAULT_MAX_AGE = 60

RISK_WEIGHTS = {
    "crowd": 25,
    "growth": 15,
    "traffic": 20,
    "incidents": 20,
    "capacity": 15,
    "teams": 5,
}
FULL_GROWTH = 0.30  # Growing by 30% of capacity in 15 minutes gives all the growth points.
URGENCY_WEIGHT = {"low": 0.1, "medium": 0.25, "high": 0.5, "critical": 1.0}

# Seconds an alert may wait for a person before it is escalated.
ESCALATE_AFTER = {"critical": 60, "high": 180}

PHONE_SILENCE_SECONDS = 15
MAX_GPS_ERROR_METRES = 50
PEOPLE_PER_TEAM = 1500

FAMILY_DISTANCE_METRES = 100
FAMILY_GRACE_SECONDS = 30
