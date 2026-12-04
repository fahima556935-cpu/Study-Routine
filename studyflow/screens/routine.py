from datetime import datetime, timedelta
from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.metrics import dp
from studyflow.components.buttons import PrimaryButton, AccentButton, GhostButton
from studyflow.components.cards import SurfaceCard, SectionTitle, StyledInput
from studyflow.components.dialogs import show_alert_popup, show_confirm_popup
from studyflow.components.navigation import BottomNavBar
from studyflow.utils import WEEKDAYS_ORDER, ROUTINE_CATEGORIES, current_weekday_name, is_weekend_holiday, safe_int


class RoutineScreen(Screen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(name="routine", **kwargs)
        self.app_ref = app_ref
        self.selected_day = current_weekday_name()
        self.copy_target_spinner = None

    def on_pre_enter(self, *_):
        self._build_ui()

    def _build_ui(self):
        self.clear_widgets()
        p = self.app_ref.palette
        day_type = "Holiday Routine" if is_weekend_holiday(self.selected_day) else "College Day Routine"
        items = self.app_ref.db.data["weekly_routines"].setdefault(self.selected_day, [])

        root = BoxLayout(orientation="vertical")
        with root.canvas.before:
            Color(*p.bg_primary)
            bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda w, *_: setattr(bg, "pos", w.pos), size=lambda w, *_: setattr(bg, "size", w.size))

        scroll = ScrollView()
        body = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(12), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))

        body.add_widget(SectionTitle("Weekly Routine Manager", p, font_size="22sp"))
        body.add_widget(Label(
            text=f"Selected: {self.selected_day} ({day_type}) • Sun-Thu College | Fri-Sat Holiday",
            color=p.accent,
            font_size="12sp",
            bold=True,
            size_hint_y=None,
            height=dp(22),
        ))

        cal_card = SurfaceCard(p)
        cal_card.add_widget(SectionTitle("Weekly Calendar View", p, font_size="15sp"))
        day_grid = GridLayout(cols=4, spacing=dp(6), size_hint_y=None, height=dp(84))
        for d in WEEKDAYS_ORDER:
            is_sel = d == self.selected_day
            tag = " [H]" if is_weekend_holiday(d) else ""
            btn = PrimaryButton(f"{d[:3]}{tag}", p, height=dp(38)) if is_sel else GhostButton(f"{d[:3]}{tag}", p, height=dp(38))
            btn.bind(on_press=lambda _, day=d: self._select_day(day))
            day_grid.add_widget(btn)
        cal_card.add_widget(day_grid)

        copy_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        other_days = [d for d in WEEKDAYS_ORDER if d != self.selected_day]
        self.copy_target_spinner = Spinner(
            text=other_days[0],
            values=other_days,
            background_normal="",
            background_color=p.input_bg,
            color=p.text_primary,
        )
        copy_row.add_widget(self.copy_target_spinner)
        copy_row.add_widget(AccentButton("Copy Day", p, height=dp(40), on_press=self._copy_day_routine))
        cal_card.add_widget(copy_row)
        cal_card.add_widget(GhostButton(
            "Reset All Daily Completion Status",
            p,
            height=dp(38),
            on_press=lambda *_: show_confirm_popup(
                "Reset Completion",
                "Reset completed flags and actual tracked minutes for all days without deleting routines?",
                self._reset_completion,
                p,
            ),
        ))
        body.add_widget(cal_card)

        add_card = SurfaceCard(p)
        add_card.add_widget(SectionTitle(f"Add Task to {self.selected_day}", p, font_size="15sp"))
        self.title_in = StyledInput(p, hint="Task Title (e.g., Physics Lab Notes)")
        self.cat_sp = Spinner(
            text="Academic study",
            values=ROUTINE_CATEGORIES,
            size_hint_y=None,
            height=dp(42),
            background_normal="",
            background_color=p.input_bg,
            color=p.text_primary,
        )
        time_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        self.start_in = StyledInput(p, hint="Start", text="18:00")
        self.end_in = StyledInput(p, hint="End", text="19:00")
        time_row.add_widget(self.start_in)
        time_row.add_widget(self.end_in)
        self.dur_in = StyledInput(p, hint="Planned Duration (minutes)", text="60")

        add_card.add_widget(self.title_in)
        add_card.add_widget(self.cat_sp)
        add_card.add_widget(time_row)
        add_card.add_widget(self.dur_in)
        add_card.add_widget(PrimaryButton("Add Routine Task", p, on_press=self._add_task))
        body.add_widget(add_card)

        for item in items:
            card = SurfaceCard(p)
            status_lbl = "COMPLETED" if item.get("completed") else "PENDING"
            card.add_widget(Label(
                text=f"{item.get('title')}  •  [{status_lbl}]",
                color=p.success if item.get("completed") else p.text_primary,
                font_size="14sp",
                bold=True,
                size_hint_y=None,
                height=dp(24),
            ))
            card.add_widget(Label(
                text=f"{item.get('category')}  |  {item.get('start_time')} - {item.get('end_time')}  |  Planned: {item.get('duration_mins', 0)}m vs Actual: {item.get('actual_mins', 0)}m",
                color=p.text_secondary,
                font_size="12sp",
                size_hint_y=None,
                height=dp(22),
            ))

            actual_in = StyledInput(p, hint="Actual mins", text=str(item.get("actual_mins", item.get("duration_mins", 30))), height=dp(38))
            card.add_widget(actual_in)

            act_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
            act_row.add_widget(AccentButton(
                "Toggle Done",
                p,
                color=p.success if not item.get("completed") else p.secondary,
                height=dp(38),
                on_press=lambda _, r=item, inp=actual_in: self._toggle_done(r, inp.text),
            ))
            act_row.add_widget(AccentButton(
                "+1h Reschedule",
                p,
                color=p.warning,
                height=dp(38),
                on_press=lambda _, r=item: self._reschedule_plus_hour(r),
            ))
            act_row.add_widget(AccentButton(
                "Delete",
                p,
                color=p.danger,
                height=dp(38),
                on_press=lambda _, r=item: self._delete_task(r),
            ))
            card.add_widget(act_row)
            body.add_widget(card)

        scroll.add_widget(body)
        root.add_widget(scroll)
        root.add_widget(BottomNavBar("routine", self.app_ref.go_to_screen, p))
        self.add_widget(root)

    def _select_day(self, day: str):
        self.selected_day = day
        self._build_ui()

    def _add_task(self, *_):
        p = self.app_ref.palette
        title = self.title_in.text.strip()
        if not title:
            show_alert_popup("Missing Title", "Please enter a routine task title.", p)
            return

        day_list = self.app_ref.db.data["weekly_routines"].setdefault(self.selected_day, [])
        start_val = self.start_in.text.strip() or "08:00"
        if any(x.get("title", "").lower() == title.lower() and x.get("start_time") == start_val for x in day_list):
            show_alert_popup("Duplicate Task", "A routine task with this title and start time already exists on this day.", p)
            return

        new_item = {
            "id": self.app_ref.db.next_id([row for d in WEEKDAYS_ORDER for row in self.app_ref.db.data["weekly_routines"].get(d, [])]),
            "weekday": self.selected_day,
            "title": title,
            "category": self.cat_sp.text,
            "start_time": start_val,
            "end_time": self.end_in.text.strip() or "09:00",
            "duration_mins": safe_int(self.dur_in.text, 60, 5, 1440),
            "actual_mins": 0,
            "completed": False,
            "recurring": True,
            "order": len(day_list),
        }
        day_list.append(new_item)
        self.app_ref.db.save()
        self._build_ui()

    def _toggle_done(self, item: dict, actual_text: str):
        now_done = not bool(item.get("completed"))
        item["completed"] = now_done
        if now_done:
            item["actual_mins"] = safe_int(actual_text, item.get("duration_mins", 30), 0, 1440)
        self.app_ref.db.save()
        self._build_ui()

    def _reschedule_plus_hour(self, item: dict):
        try:
            dt = datetime.strptime(item.get("start_time", "08:00"), "%H:%M") + timedelta(hours=1)
            item["start_time"] = dt.strftime("%H:%M")
        except Exception:
            item["start_time"] = "19:00"
        item["completed"] = False
        self.app_ref.db.save()
        self._build_ui()

    def _delete_task(self, item: dict):
        day_list = self.app_ref.db.data["weekly_routines"].get(self.selected_day, [])
        if item in day_list:
            day_list.remove(item)
            self.app_ref.db.save()
            self._build_ui()

    def _copy_day_routine(self, *_):
        p = self.app_ref.palette
        target_day = self.copy_target_spinner.text if self.copy_target_spinner else None
        if not target_day or target_day == self.selected_day:
            return
        source_items = self.app_ref.db.data["weekly_routines"].get(self.selected_day, [])
        dest_items = self.app_ref.db.data["weekly_routines"].setdefault(target_day, [])
        all_existing = [row for d in WEEKDAYS_ORDER for row in self.app_ref.db.data["weekly_routines"].get(d, [])]
        next_id = self.app_ref.db.next_id(all_existing)

        copied_count = 0
        for src in source_items:
            if any(d.get("title", "").lower() == src.get("title", "").lower() and d.get("start_time") == src.get("start_time") for d in dest_items):
                continue
            dest_items.append({
                "id": next_id,
                "weekday": target_day,
                "title": src.get("title"),
                "category": src.get("category"),
                "start_time": src.get("start_time"),
                "end_time": src.get("end_time"),
                "duration_mins": src.get("duration_mins", 60),
                "actual_mins": 0,
                "completed": False,
                "recurring": src.get("recurring", True),
                "order": len(dest_items),
            })
            next_id += 1
            copied_count += 1

        self.app_ref.db.save()
        show_alert_popup("Routine Copied", f"Copied {copied_count} task(s) from {self.selected_day} to {target_day}.", p)

    def _reset_completion(self):
        self.app_ref.db.reset_daily_routine_completion(save_now=True)
        self._build_ui()
