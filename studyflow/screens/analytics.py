from datetime import datetime, timedelta
from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.metrics import dp
from studyflow.components.cards import SurfaceCard, SectionTitle, MetricBar
from studyflow.components.navigation import BottomNavBar
from studyflow.utils import today_str, parse_iso_date, WEEKDAYS_ORDER


class AnalyticsScreen(Screen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(name="analytics", **kwargs)
        self.app_ref = app_ref

    def on_pre_enter(self, *_):
        self._build_ui()

    def _build_ui(self):
        self.clear_widgets()
        p = self.app_ref.palette
        data = self.app_ref.db.data

        now_dt = datetime.now().date()
        week_cutoff = now_dt - timedelta(days=6)
        month_cutoff = now_dt - timedelta(days=29)
        today = today_str()

        daily_mins = 0
        weekly_mins = 0
        monthly_mins = 0
        by_subject = {}

        for s in data["study_sessions"]:
            mins = int(s.get("duration_mins", 0))
            d_str = s.get("date", "")
            d_obj = parse_iso_date(d_str)
            if d_str == today:
                daily_mins += mins
            if d_obj and d_obj >= week_cutoff:
                weekly_mins += mins
            if d_obj and d_obj >= month_cutoff:
                monthly_mins += mins
            subj = s.get("subject", "General")
            by_subject[subj] = by_subject.get(subj, 0) + mins

        coding_total_hrs = sum(c.get("duration_mins", 0) for c in data["coding_sessions"]) / 60.0
        writing_total_hrs = sum(w.get("duration_mins", 0) for w in data["writing_sessions"]) / 60.0

        all_routine_items = [r for d in WEEKDAYS_ORDER for r in data["weekly_routines"].get(d, [])]
        done_routines = sum(1 for r in all_routine_items if r.get("completed"))
        routine_rate = (done_routines / len(all_routine_items)) if all_routine_items else 0.0

        root = BoxLayout(orientation="vertical")
        with root.canvas.before:
            Color(*p.bg_primary)
            bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda w, *_: setattr(bg, "pos", w.pos), size=lambda w, *_: setattr(bg, "size", w.size))

        scroll = ScrollView()
        body = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(12), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))

        body.add_widget(SectionTitle("Analytics & Productivity Reports", p, font_size="22sp"))

        ov_card = SurfaceCard(p)
        ov_card.add_widget(SectionTitle("Study Time Summary", p, font_size="16sp"))
        ov_card.add_widget(Label(
            text=f"Today: {daily_mins}m  •  Last 7 Days: {weekly_mins}m  •  Last 30 Days: {monthly_mins}m",
            color=p.accent,
            font_size="13sp",
            bold=True,
            size_hint_y=None,
            height=dp(24),
        ))
        ov_card.add_widget(Label(
            text=f"Total Coding: {coding_total_hrs:.1f} hrs  •  Total Writing: {writing_total_hrs:.1f} hrs",
            color=p.text_primary,
            font_size="13sp",
            size_hint_y=None,
            height=dp(24),
        ))
        ov_card.add_widget(MetricBar("Routine Completion Rate", f"{int(routine_rate * 100)}%", routine_rate, p))
        body.add_widget(ov_card)

        trend_card = SurfaceCard(p)
        trend_card.add_widget(SectionTitle("Weekly Productivity Trend (7 Days)", p, font_size="16sp"))
        max_day_mins = 1
        day_series = []
        for offset in range(6, -1, -1):
            d_obj = now_dt - timedelta(days=offset)
            d_key = d_obj.isoformat()
            m_val = sum(s.get("duration_mins", 0) for s in data["study_sessions"] if s.get("date") == d_key)
            max_day_mins = max(max_day_mins, m_val)
            day_series.append((d_obj.strftime("%a %d"), m_val))
        for lbl_txt, m_val in day_series:
            trend_card.add_widget(MetricBar(lbl_txt, f"{m_val} mins", m_val / max_day_mins, p))
        body.add_widget(trend_card)

        subj_card = SurfaceCard(p)
        subj_card.add_widget(SectionTitle("Subject-Wise Study Time", p, font_size="16sp"))
        if not by_subject:
            subj_card.add_widget(Label(text="Complete study sessions to populate subject breakdown.", color=p.text_secondary, font_size="12sp", size_hint_y=None, height=dp(24)))
        else:
            top_val = max(by_subject.values()) or 1
            for s_name, s_mins in sorted(by_subject.items(), key=lambda x: x[1], reverse=True):
                subj_card.add_widget(MetricBar(s_name, f"{s_mins} mins", s_mins / top_val, p))
        body.add_widget(subj_card)

        scroll.add_widget(body)
        root.add_widget(scroll)
        root.add_widget(BottomNavBar("analytics", self.app_ref.go_to_screen, p))
        self.add_widget(root)
