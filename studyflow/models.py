from typing import Dict, Any, List
from studyflow.utils import today_str, STREAM_SUBJECTS, WEEKDAYS_ORDER


def default_profile() -> Dict[str, Any]:
    return {
        "name": "",
        "grade": "Class 11",
        "institution": "",
        "stream": "Science",
        "daily_study_target_hours": 6.0,
        "college_schedule": "09:00 AM - 02:30 PM",
        "sleep_schedule": "11:30 PM - 06:30 AM",
        "preferred_study_time": "Evening & Night",
        "programming_skill_level": "Intermediate",
        "academic_goals": "",
        "daily_writing_target_mins": 60,
        "daily_coding_target_mins": 60,
        "dark_mode": True,
        "notifications": {
            "study_reminders": True,
            "routine_reminders": True,
            "exam_reminders": True,
            "break_reminders": True,
            "daily_goal_reminders": True,
            "assignment_reminders": True,
        },
    }


def default_regular_day_templates() -> List[Dict[str, Any]]:
    return [
        {"title": "Morning Revision", "category": "Morning revision", "start_time": "06:30", "end_time": "07:30", "duration_mins": 60, "recurring": True},
        {"title": "College Classes", "category": "College classes", "start_time": "09:00", "end_time": "14:30", "duration_mins": 330, "recurring": True},
        {"title": "Core Academic Study", "category": "Academic study", "start_time": "16:30", "end_time": "18:30", "duration_mins": 120, "recurring": True},
        {"title": "Writing Practice", "category": "Writing practice", "start_time": "19:00", "end_time": "19:45", "duration_mins": 45, "recurring": True},
        {"title": "Programming Practice", "category": "Programming practice", "start_time": "20:00", "end_time": "21:15", "duration_mins": 75, "recurring": True},
        {"title": "Mathematics Practice", "category": "Mathematics practice", "start_time": "21:15", "end_time": "22:15", "duration_mins": 60, "recurring": True},
        {"title": "Night Revision & Prep", "category": "Revision", "start_time": "22:15", "end_time": "23:00", "duration_mins": 45, "recurring": True},
        {"title": "Sleep", "category": "Sleep", "start_time": "23:30", "end_time": "06:30", "duration_mins": 420, "recurring": True},
    ]


def default_holiday_day_templates() -> List[Dict[str, Any]]:
    return [
        {"title": "Deep Academic Study Block", "category": "Academic study", "start_time": "08:00", "end_time": "10:30", "duration_mins": 150, "recurring": True},
        {"title": "Mathematics Problem Marathon", "category": "Mathematics practice", "start_time": "10:45", "end_time": "12:15", "duration_mins": 90, "recurring": True},
        {"title": "Rest & Recreation", "category": "Rest and recreation", "start_time": "12:30", "end_time": "15:00", "duration_mins": 150, "recurring": True},
        {"title": "Programming & Build Project", "category": "Programming practice", "start_time": "15:30", "end_time": "17:30", "duration_mins": 120, "recurring": True},
        {"title": "Reading Books", "category": "Reading books", "start_time": "18:00", "end_time": "19:00", "duration_mins": 60, "recurring": True},
        {"title": "Weekly Revision", "category": "Revision", "start_time": "19:30", "end_time": "21:00", "duration_mins": 90, "recurring": True},
        {"title": "Weekly Planning & Personal Growth", "category": "Weekly planning", "start_time": "21:15", "end_time": "22:00", "duration_mins": 45, "recurring": True},
        {"title": "Sleep", "category": "Sleep", "start_time": "23:30", "end_time": "07:00", "duration_mins": 450, "recurring": True},
    ]


def build_initial_weekly_routines() -> Dict[str, List[Dict[str, Any]]]:
    weekly: Dict[str, List[Dict[str, Any]]] = {}
    counter = 1
    for day in WEEKDAYS_ORDER:
        templates = default_holiday_day_templates() if day in ("Friday", "Saturday") else default_regular_day_templates()
        day_items = []
        for idx, tpl in enumerate(templates):
            day_items.append({
                "id": counter,
                "weekday": day,
                "title": tpl["title"],
                "category": tpl["category"],
                "start_time": tpl["start_time"],
                "end_time": tpl["end_time"],
                "duration_mins": tpl["duration_mins"],
                "actual_mins": 0,
                "completed": False,
                "recurring": tpl["recurring"],
                "order": idx,
            })
            counter += 1
        weekly[day] = day_items
    return weekly


def build_default_subjects(stream: str) -> List[Dict[str, Any]]:
    names = STREAM_SUBJECTS.get(stream, STREAM_SUBJECTS["Science"])
    return [
        {
            "id": i + 1,
            "name": name,
            "total_chapters": 10,
            "completed_chapters": 0,
            "practice_count": 0,
            "revision_count": 0,
            "study_mins": 0,
        }
        for i, name in enumerate(names)
    ]


def empty_database() -> Dict[str, Any]:
    return {
        "schema_version": 2,
        "onboarded": False,
        "last_active_date": today_str(),
        "profile": default_profile(),
        "weekly_routines": build_initial_weekly_routines(),
        "subjects_by_stream": {
            "Science": build_default_subjects("Science"),
            "Arts / Humanities": build_default_subjects("Arts / Humanities"),
            "Commerce / Business Studies": build_default_subjects("Commerce / Business Studies"),
        },
        "study_sessions": [],
        "writing_sessions": [],
        "writing_notes": [],
        "coding_sessions": [],
        "coding_projects": [
            {"id": 1, "title": "StudyFlow Mobile Planner", "language": "Python", "track": "Python learning", "progress": 35}
        ],
        "exams_assignments": [],
    }
