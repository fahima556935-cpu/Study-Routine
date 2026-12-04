import json
import os
import shutil
from typing import Dict, Any
from studyflow.models import (
    empty_database,
    default_profile,
    build_initial_weekly_routines,
    build_default_subjects,
)
from studyflow.utils import today_str, safe_int, WEEKDAYS_ORDER


class StudyFlowDatabase:
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)
        self.db_path = os.path.join(self.base_dir, "studyflow_v2.json")
        self.legacy_path = os.path.join(self.base_dir, "studyflow_data.json")
        self.backup_path = os.path.join(self.base_dir, "studyflow_backup.json")
        self.data: Dict[str, Any] = self._load_and_migrate()
        self._handle_daily_rollover()

    def _load_json_safe(self, path: str) -> Dict[str, Any] | None:
        if not os.path.exists(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            return loaded if isinstance(loaded, dict) else None
        except Exception:
            return None

    def _load_and_migrate(self) -> Dict[str, Any]:
        base = empty_database()
        raw = self._load_json_safe(self.db_path)

        if raw is None:
            legacy = self._load_json_safe(self.legacy_path)
            if legacy is not None:
                raw = self._migrate_from_legacy(legacy)
            else:
                backup = self._load_json_safe(self.backup_path)
                if backup is not None:
                    raw = backup

        if raw is None:
            self.save(base)
            return base

        merged = self._sanitize_schema(raw, base)
        self.save(merged)
        return merged

    def _migrate_from_legacy(self, legacy: Dict[str, Any]) -> Dict[str, Any]:
        migrated = empty_database()
        migrated["onboarded"] = bool(legacy.get("onboarded", False))

        lprof = legacy.get("profile", {}) if isinstance(legacy.get("profile"), dict) else {}
        prof = migrated["profile"]
        prof["name"] = str(lprof.get("name", ""))
        prof["grade"] = str(lprof.get("grade", "Class 11"))
        prof["institution"] = str(lprof.get("institution", ""))
        stream = str(lprof.get("stream", "Science"))
        prof["stream"] = stream if stream in migrated["subjects_by_stream"] else "Science"
        prof["daily_study_target_hours"] = float(lprof.get("daily_study_hours", 6.0) or 6.0)
        prof["sleep_schedule"] = str(lprof.get("sleep_schedule", prof["sleep_schedule"]))
        prof["college_schedule"] = str(lprof.get("college_schedule", prof["college_schedule"]))
        prof["preferred_study_time"] = str(lprof.get("preferred_time", prof["preferred_study_time"]))
        prof["programming_skill_level"] = str(lprof.get("coding_level", "Intermediate"))
        prof["academic_goals"] = str(lprof.get("goals", ""))

        lsubs = legacy.get("subjects", {})
        if isinstance(lsubs, dict):
            for s_name, s_list in lsubs.items():
                if s_name in migrated["subjects_by_stream"] and isinstance(s_list, list) and s_list:
                    migrated["subjects_by_stream"][s_name] = [
                        {
                            "id": idx + 1,
                            "name": str(item.get("name", f"Subject {idx+1}")),
                            "total_chapters": safe_int(item.get("chapters_total"), 10, 1, 200),
                            "completed_chapters": safe_int(item.get("chapters_done"), 0, 0, 200),
                            "practice_count": safe_int(item.get("metric_a"), 0) + safe_int(item.get("metric_b"), 0),
                            "revision_count": 0,
                            "study_mins": safe_int(item.get("minutes"), 0),
                        }
                        for idx, item in enumerate(s_list) if isinstance(item, dict)
                    ]

        for idx, s in enumerate(legacy.get("sessions", []) if isinstance(legacy.get("sessions"), list) else []):
            if isinstance(s, dict):
                migrated["study_sessions"].append({
                    "id": idx + 1,
                    "mode": str(s.get("mode", "Focus Timer")),
                    "subject": str(s.get("subject", "General Study")),
                    "duration_mins": safe_int(s.get("minutes"), 1, 1, 1440),
                    "date": str(s.get("date", today_str())),
                })

        for idx, w in enumerate(legacy.get("writing_logs", []) if isinstance(legacy.get("writing_logs"), list) else []):
            if isinstance(w, dict):
                migrated["writing_sessions"].append({
                    "id": idx + 1,
                    "topic": str(w.get("topic", "Writing Practice")),
                    "subject": str(w.get("subject", "General")),
                    "mode": "Digital" if str(w.get("mode", "")).lower() == "digital" else "Handwritten",
                    "pages": safe_int(w.get("pages"), 0),
                    "words": safe_int(w.get("words"), 0),
                    "duration_mins": safe_int(w.get("minutes"), 1, 1, 1440),
                    "logged_manually": True,
                    "date": str(w.get("date", today_str())),
                })

        for idx, c in enumerate(legacy.get("coding_logs", []) if isinstance(legacy.get("coding_logs"), list) else []):
            if isinstance(c, dict):
                migrated["coding_sessions"].append({
                    "id": idx + 1,
                    "language": str(c.get("language", "Python")),
                    "track": "Python learning",
                    "topic": str(c.get("topic", "Coding Practice")),
                    "problems_solved": safe_int(c.get("problems"), 0),
                    "duration_mins": safe_int(c.get("minutes"), 1, 1, 1440),
                    "date": str(c.get("date", today_str())),
                })

        for idx, e in enumerate(legacy.get("exams", []) if isinstance(legacy.get("exams"), list) else []):
            if isinstance(e, dict):
                migrated["exams_assignments"].append({
                    "id": idx + 1,
                    "title": str(e.get("title", "Exam")),
                    "subject": str(e.get("subject", "General")),
                    "item_type": "Assignment" if str(e.get("type", "")).upper() == "ASSIGNMENT" else "Exam",
                    "due_date": str(e.get("due", today_str())),
                    "preparation_pct": 0,
                    "completed": bool(e.get("done", False)),
                })

        return migrated

    def _sanitize_schema(self, raw: Dict[str, Any], base: Dict[str, Any]) -> Dict[str, Any]:
        out = dict(base)
        out["onboarded"] = bool(raw.get("onboarded", False))
        out["last_active_date"] = str(raw.get("last_active_date", today_str()))

        prof = default_profile()
        raw_prof = raw.get("profile", {})
        if isinstance(raw_prof, dict):
            prof.update({k: v for k, v in raw_prof.items() if k in prof and k != "notifications"})
            if isinstance(raw_prof.get("notifications"), dict):
                prof["notifications"].update(raw_prof["notifications"])
        out["profile"] = prof

        weekly = build_initial_weekly_routines()
        raw_weekly = raw.get("weekly_routines", {})
        if isinstance(raw_weekly, dict):
            for day in WEEKDAYS_ORDER:
                if isinstance(raw_weekly.get(day), list):
                    cleaned_day = []
                    for idx, item in enumerate(raw_weekly[day]):
                        if isinstance(item, dict) and item.get("title"):
                            cleaned_day.append({
                                "id": safe_int(item.get("id"), idx + 1, 1, 9999999),
                                "weekday": day,
                                "title": str(item.get("title", "")),
                                "category": str(item.get("category", "Academic study")),
                                "start_time": str(item.get("start_time", "08:00")),
                                "end_time": str(item.get("end_time", "09:00")),
                                "duration_mins": safe_int(item.get("duration_mins"), 60, 5, 1440),
                                "actual_mins": safe_int(item.get("actual_mins"), 0, 0, 1440),
                                "completed": bool(item.get("completed", False)),
                                "recurring": bool(item.get("recurring", True)),
                                "order": safe_int(item.get("order"), idx, 0, 9999),
                            })
                    weekly[day] = cleaned_day
        out["weekly_routines"] = weekly

        subs_map = {}
        raw_subs = raw.get("subjects_by_stream", {})
        for stream in ["Science", "Arts / Humanities", "Commerce / Business Studies"]:
            if isinstance(raw_subs, dict) and isinstance(raw_subs.get(stream), list) and raw_subs[stream]:
                subs_map[stream] = raw_subs[stream]
            else:
                subs_map[stream] = build_default_subjects(stream)
        out["subjects_by_stream"] = subs_map

        for list_key in ["study_sessions", "writing_sessions", "writing_notes", "coding_sessions", "coding_projects", "exams_assignments"]:
            out[list_key] = raw.get(list_key, []) if isinstance(raw.get(list_key), list) else []

        return out

    def _handle_daily_rollover(self):
        current = today_str()
        if self.data.get("last_active_date") != current:
            self.reset_daily_routine_completion(save_now=False)
            self.data["last_active_date"] = current
            self.save(self.data)

    def reset_daily_routine_completion(self, save_now: bool = True):
        for day in WEEKDAYS_ORDER:
            for item in self.data.get("weekly_routines", {}).get(day, []):
                item["completed"] = False
                item["actual_mins"] = 0
        if save_now:
            self.save(self.data)

    def next_id(self, records: list) -> int:
        max_id = 0
        for r in records:
            if isinstance(r, dict):
                max_id = max(max_id, safe_int(r.get("id"), 0))
        return max_id + 1

    def save(self, payload: Dict[str, Any] | None = None) -> bool:
        target = payload if payload is not None else self.data
        tmp_path = self.db_path + ".tmp"
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(target, f, indent=2, ensure_ascii=False)
            os.replace(tmp_path, self.db_path)
            shutil.copyfile(self.db_path, self.backup_path)
            return True
        except Exception:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
            return False

    def export_backup(self, destination_path: str) -> bool:
        try:
            with open(destination_path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False

    def import_backup(self, source_path: str) -> bool:
        loaded = self._load_json_safe(source_path)
        if not loaded:
            return False
        self.data = self._sanitize_schema(loaded, empty_database())
        return self.save(self.data)

    def reset_all_data(self):
        self.data = empty_database()
        self.save(self.data)
