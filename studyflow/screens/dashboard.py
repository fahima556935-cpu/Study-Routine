from datetime import datetime
from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.metrics import dp
from studyflow.components.buttons import PrimaryButton, AccentButton
from studyflow.components.cards import SurfaceCard, SectionTitle, MetricBar
from studyflow.components.navigation import BottomNavBar
from studyflow.utils import (
    today_str,
    current_weekday_name,
    is_weekend_holiday,
    greeting_for_hour,
    format_mm_ss,
    parse_iso_date,
)


class DashboardScreen(Screen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(name="dashboard", **kwargs)
        self.app_ref = app_ref
        self.timer_status_lbl = None

    def on_pre_enter(self, *_):
        self._build_ui()

    def _build_ui(self):
        self.clear_widgets()
        p = self.app_ref.palette
        db_data = self.app_ref.db.data
        prof = db_data["profile"]

        today = today_str()
        weekday = current_weekday_name()
        day_type = "Weekend / Holiday Schedule" if is_weekend_holiday(weekday) else "Regular College Day"
        greeting = greeting_for_hour(datetime.now().hour)

        today_routines = db_data["weekly_routines"].get(weekday, [])
        completed_tasks = [r for r in today_routines if r.get("completed")]
        pending_tasks = [r for r in today_routines if not r.get("completed")]

        study_mins = sum(s.get("duration_mins", 0) for s in db_data["study_sessions"] if s.get("date") == today)
        coding_mins = sum(c.get("duration_mins", 0) for c in db_data["coding_sessions"] if c.get("date") == today)
        writing_mins = sum(w.get("duration_mins", 0) for w in db_data["writing_sessions"] if w.get("date") == today)

        target_mins = max(30, int(prof.get("daily_study_target_hours", 6.0) * 60))
        study_ratio = min(1.0, study_mins / target_mins)
        task_ratio = (len(completed_tasks) / len(today_routines)) if today_routines else 0.0
        productivity_score = int(((study_ratio * 0.65) + (task_ratio * 0.35)) * 100)

        root = BoxLayout(orientation="vertical")
        with root.canvas.before:
            Color(*p.bg_primary)
            bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda w, *_: setattr(bg, "pos", w.pos), size=lambda w, *_: setattr(bg, "size", w.size))

        scroll = ScrollView()
        body = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(12), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))

        body.add_widget(SectionTitle(f"{greeting}, {prof.get('name') or 'Student'}", p, font_size="22sp"))
        body.add_widget(Label(
            text=f"{datetime.now().strftime('%d %b %Y')} • {weekday} ({day_type}) • {prof.get('stream', 'Science')}",
            color=p.accent,
            font_size="12sp",
            bold=True,
            size_hint_y=None,
            height=dp(22),
        ))

        cta_card = SurfaceCard(p)
        rem_sec = self.app_ref.timer_remaining_seconds()
        self.timer_status_lbl = Label(
            text=f"Timer: {self.app_ref.timer_mode} ({self.app_ref.timer_subject}) — {format_mm_ss(rem_sec)}",
            color=p.text_primary,
            font_size="13sp",
            bold=True,
            size_hint_y=None,
            height=dp(24),
        )
        cta_card.add_widget(self.timer_status_lbl)
        cta_card.add_widget(PrimaryButton("Continue Studying", p, height=dp(46), on_press=lambda *_: self.app_ref.go_to_screen("study")))
        body.add_widget(cta_card)

        stats_card = SurfaceCard(p)
        stats_card.add_widget(SectionTitle("Today's Progress & Goals", p, font_size="16sp"))
        stats_card.add_widget(MetricBar("Daily Productivity Score", f"{productivity_score}%", productivity_score / 100.0, p))
        stats_card.add_widget(MetricBar("Study Goal", f"{study_mins} / {target_mins} mins", study_ratio, p))
        stats_card.add_widget(MetricBar(
            "Routine Completion",
            f"{len(completed_tasks)} done • {len(pending_tasks)} pending",
            task_ratio,
            p,
        ))
        stats_card.add_widget(Label(
            text=f"Coding: {coding_mins}m  |  Writing: {writing_mins}m  |  Goal: {prof.get('academic_goals') or 'Stay consistent'}",
            color=p.text_secondary,
            font_size="12sp",
            size_hint_y=None,
            height=dp(24),
        ))
        body.add_widget(stats_card)

        open_items = [x for x in db_data["exams_assignments"] if not x.get("completed")]
        open_items.sort(key=lambda x: x.get("due_date", "9999-12-31"))
        exams = [x for x in open_items if x.get("item_type") == "Exam"][:2]
        assignments = [x for x in open_items if x.get("item_type") == "Assignment"][:2]

        if exams or assignments:
            due_card = SurfaceCard(p)
            due_card.add_widget(SectionTitle("Upcoming Deadlines", p, font_size="16sp"))
            for item in exams + assignments:
                due_dt = parse_iso_date(item.get("due_date", ""))
                days_text = f"in {(due_dt - datetime.now().date()).days}d" if due_dt else item.get("due_date", "")
                due_card.add_widget(Label(
                    text=f"[{item.get('item_type')}] {item.get('title')} ({item.get('subject')}) — {days_text}",
                    color=p.warning if item.get("item_type") == "Exam" else p.accent,
                    font_size="13sp",
                    size_hint_y=None,
                    height=dp(24),
                ))
            body.add_widget(due_card)

        rout_card = SurfaceCard(p)
        rout_card.add_widget(SectionTitle(f"Today's Routine ({weekday})", p, font_size="16sp"))
        if not today_routines:
            rout_card.add_widget(Label(text="No routine items for today yet.", color=p.text_secondary, font_size="13sp", size_hint_y=None, height=dp(24)))
        else:
            for r in today_routines[:6]:
                mark = "[DONE]" if r.get("completed") else "[PENDING]"
                rout_card.add_widget(Label(
                    text=f"{mark} {r.get('start_time')}-{r.get('end_time')}  {r.get('title')} ({r.get('actual_mins', 0)}/{r.get('duration_mins', 0)}m)",
                    color=p.success if r.get("completed") else p.text_primary,
                    font_size="12sp",
                    size_hint_y=None,
                    height=dp(22),
                ))
        rout_card.add_widget(AccentButton("Manage Weekly Routine", p, on_press=lambda *_: self.app_ref.go_to_screen("routine")))
        body.add_widget(rout_card)

        scroll.add_widget(body)
        root.add_widget(scroll)
        root.add_widget(BottomNavBar("dashboard", self.app_ref.go_to_screen, p))
        self.add_widget(root)

    def refresh_timer_label(self):
        if self.timer_status_lbl:
            rem_sec = self.app_ref.timer_remaining_seconds()
            self.timer_status_lbl.text = (
                f"Timer: {self.app_ref.timer_mode} ({self.app_ref.timer_subject}) — {format_mm_ss(rem_sec)}"
            )
