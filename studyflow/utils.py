from datetime import datetime, date
from typing import List, Dict, Any

WEEKDAYS_ORDER = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
COLLEGE_DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"]
HOLIDAY_DAYS = ["Friday", "Saturday"]

STREAM_SUBJECTS: Dict[str, List[str]] = {
    "Science": [
        "Physics", "Chemistry", "Higher Mathematics",
        "Biology", "ICT", "English", "Bangla"
    ],
    "Arts / Humanities": [
        "History", "Geography", "Civics", "Economics",
        "Sociology", "Logic", "English", "Bangla"
    ],
    "Commerce / Business Studies": [
        "Accounting", "Finance and Banking",
        "Business Organization and Management",
        "Economics", "ICT", "English", "Bangla"
    ],
}

ROUTINE_CATEGORIES = [
    "Morning revision",
    "College classes",
    "Academic study",
    "Writing practice",
    "Programming practice",
    "Mathematics practice",
    "Revision",
    "Reading books",
    "Personal development",
    "Weekly planning",
    "Rest and recreation",
    "Sleep",
]

TIMER_MODES = [
    "Pomodoro",
    "Focus Timer",
    "Custom Timer",
    "Reading Timer",
    "Writing Timer",
    "Coding Timer",
    "Revision Timer",
]

CODING_LANGUAGES = ["Python", "C", "C++", "Java", "JavaScript", "HTML/CSS", "Other"]

CODING_TRACKS = [
    "Python learning",
    "Data Structures and Algorithms",
    "Competitive Programming",
    "Web Development",
    "AI / Machine Learning learning",
]


def today_str() -> str:
    return date.today().isoformat()


def current_weekday_name() -> str:
    py_wd = date.today().weekday()
    mapping = {
        6: "Sunday",
        0: "Monday",
        1: "Tuesday",
        2: "Wednesday",
        3: "Thursday",
        4: "Friday",
        5: "Saturday",
    }
    return mapping[py_wd]


def is_weekend_holiday(weekday: str) -> bool:
    return weekday in HOLIDAY_DAYS


def greeting_for_hour(hour: int) -> str:
    if 5 <= hour < 12:
        return "Good Morning"
    if 12 <= hour < 17:
        return "Good Afternoon"
    if 17 <= hour < 22:
        return "Good Evening"
    return "Late Night Focus"


def format_mm_ss(total_seconds: int) -> str:
    safe = max(0, int(total_seconds))
    mins, secs = divmod(safe, 60)
    hrs, rem_mins = divmod(mins, 60)
    if hrs > 0:
        return f"{hrs:02d}:{rem_mins:02d}:{secs:02d}"
    return f"{rem_mins:02d}:{secs:02d}"


def safe_int(value: Any, default: int = 0, min_val: int = 0, max_val: int = 100000) -> int:
    try:
        parsed = int(str(value).strip())
        return max(min_val, min(max_val, parsed))
    except (ValueError, TypeError):
        return default


def safe_float(value: Any, default: float = 0.0, min_val: float = 0.0, max_val: float = 24.0) -> float:
    try:
        parsed = float(str(value).strip())
        return max(min_val, min(max_val, parsed))
    except (ValueError, TypeError):
        return default


def count_words(text: str) -> int:
    if not text or not text.strip():
        return 0
    return len(text.strip().split())


def parse_iso_date(date_str: str) -> date | None:
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except Exception:
        return None
