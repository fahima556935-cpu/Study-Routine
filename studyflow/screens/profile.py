import os
from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.metrics import dp
from studyflow.components.buttons import PrimaryButton, AccentButton, GhostButton
from studyflow.components.cards import SurfaceCard, SectionTitle, StyledInput
from studyflow.components.dialogs import show_alert_popup, show_confirm_popup
from studyflow.components.navigation import BottomNavBar
from studyflow.models import build_default_subjects
from studyflow.utils import STREAM_SUBJECTS, safe_float, safe_int


class ProfileScreen(Screen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(name="profile", **kwargs)
        self.app_ref = app_ref

    def on_pre_enter(self, *_):
        self._build_ui()

    def _build_ui(self):
        self.clear_widgets()
        p = self.app_ref.palette
        prof = self.app_ref.db.data["profile"]
        notif = prof.get("notifications", {})

        root = BoxLayout(orientation="vertical")
        with root.canvas.before:
            Color(*p.bg_primary)
            bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda w, *_: setattr(bg, "pos", w.pos), size=lambda w, *_: setattr(bg, "size", w.size))

        scroll = ScrollView()
        body = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(12), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))

        body.add_widget(SectionTitle("Profile & Settings", p, font_size="22sp"))

        p_card = SurfaceCard(p)
        p_card.add_widget(SectionTitle("Student Profile", p, font_size="16sp"))
        self.name_in = StyledInput(p, hint="Full Name", text=prof.get("name", ""))
        self.grade_in = StyledInput(p, hint="Class / Grade", text=prof.get("grade", ""))
        self.inst_in = StyledInput(p, hint="Institution", text=prof.get("institution", ""))
        self.stream_sp = Spinner(
            text=prof.get("stream", "Science"),
            values=list(STREAM_SUBJECTS.keys()),
            size_hint_y=None,
            height=dp(42),
            background_normal="",
            background_color=p.input_bg,
            color=p.text_primary,
        )
        self.study_target_in = StyledInput(p, hint="Daily Study Target (Hours)", text=str(prof.get("daily_study_target_hours", 6.0)))
        self.write_target_in = StyledInput(p, hint="Daily Writing Target (Mins)", text=str(prof.get("daily_writing_target_mins", 60)))
        self.code_target_in = StyledInput(p, hint="Daily Coding Target (Mins)", text=str(prof.get("daily_coding_target_mins", 60)))
        self.goals_in = StyledInput(p, hint="Academic Goals", text=prof.get("academic_goals", ""), multiline=True, height=dp(60))

        for w in [self.name_in, self.grade_in, self.inst_in, self.stream_sp, self.study_target_in, self.write_target_in, self.code_target_in, self.goals_in]:
            p_card.add_widget(w)
        p_card.add_widget(PrimaryButton("Save Profile Settings", p, on_press=self._save_profile))
        body.add_widget(p_card)

        t_card = SurfaceCard(p)
        t_card.add_widget(SectionTitle("Theme & Offline Reminders", p, font_size="16sp"))
        t_card.add_widget(AccentButton(
            "Switch to Light Mode" if prof.get("dark_mode", True) else "Switch to Dark Mode",
            p,
            color=p.secondary,
            on_press=self._toggle_theme,
        ))

        for key, label_txt in [
            ("study_reminders", "Study Reminders"),
            ("routine_reminders", "Routine Reminders"),
            ("exam_reminders", "Exam Reminders"),
            ("break_reminders", "Break Reminders"),
            ("daily_goal_reminders", "Daily Goal Reminders"),
            ("assignment_reminders", "Assignment Reminders"),
        ]:
            state = bool(notif.get(key, True))
            t_card.add_widget(GhostButton(
                f"{label_txt}: {'ON' if state else 'OFF'}",
                p,
                height=dp(36),
                on_press=lambda _, k=key: self._toggle_notif(k),
            ))
        body.add_widget(t_card)

        d_card = SurfaceCard(p)
        d_card.add_widget(SectionTitle("Data Management & Backup", p, font_size="16sp"))
        d_card.add_widget(AccentButton("Export JSON Backup", p, color=p.success, on_press=self._export_data))
        d_card.add_widget(AccentButton("Import Backup File", p, color=p.accent, on_press=self._import_data))
        d_card.add_widget(AccentButton(
            "Reset All App Data",
            p,
            color=p.danger,
            on_press=lambda *_: show_confirm_popup(
                "Reset All Data",
                "This will erase all routines, logs, and settings and restart onboarding.",
                self._reset_data,
                p,
            ),
        ))
        body.add_widget(d_card)

        scroll.add_widget(body)
        root.add_widget(scroll)
        root.add_widget(BottomNavBar("profile", self.app_ref.go_to_screen, p))
        self.add_widget(root)

    def _save_profile(self, *_):
        p = self.app_ref.palette
        prof = self.app_ref.db.data["profile"]
        new_stream = self.stream_sp.text
        prof["name"] = self.name_in.text.strip() or prof.get("name", "Student")
        prof["grade"] = self.grade_in.text.strip() or "Class 11"
        prof["institution"] = self.inst_in.text.strip()
        prof["stream"] = new_stream
        prof["daily_study_target_hours"] = safe_float(self.study_target_in.text, 6.0, 0.5, 18.0)
        prof["daily_writing_target_mins"] = safe_int(self.write_target_in.text, 60, 5, 720)
        prof["daily_coding_target_mins"] = safe_int(self.code_target_in.text, 60, 5, 720)
        prof["academic_goals"] = self.goals_in.text.strip()

        if not self.app_ref.db.data["subjects_by_stream"].get(new_stream):
            self.app_ref.db.data["subjects_by_stream"][new_stream] = build_default_subjects(new_stream)

        self.app_ref.db.save()
        show_alert_popup("Saved", "Student profile and goals updated.", p)

    def _toggle_theme(self, *_):
        prof = self.app_ref.db.data["profile"]
        prof["dark_mode"] = not bool(prof.get("dark_mode", True))
        self.app_ref.db.save()
        self.app_ref.apply_theme()
        self._build_ui()

    def _toggle_notif(self, key: str):
        notif = self.app_ref.db.data["profile"].setdefault("notifications", {})
        notif[key] = not bool(notif.get(key, True))
        self.app_ref.db.save()
        self._build_ui()

    def _export_data(self, *_):
        p = self.app_ref.palette
        export_path = os.path.join(self.app_ref.db.base_dir, "studyflow_export.json")
        ok = self.app_ref.db.export_backup(export_path)
        show_alert_popup("Export Status" if ok else "Export Failed", f"Saved to:\n{export_path}" if ok else "Could not export backup.", p)

    def _import_data(self, *_):
        p = self.app_ref.palette
        candidate = os.path.join(self.app_ref.db.base_dir, "studyflow_export.json")
        if not os.path.exists(candidate):
            candidate = self.app_ref.db.backup_path
        ok = self.app_ref.db.import_backup(candidate)
        if ok:
            self.app_ref.apply_theme()
            self._build_ui()
            show_alert_popup("Imported", f"Restored data from:\n{candidate}", p)
        else:
            show_alert_popup("Import Failed", "No valid backup file found to import.", p)

    def _reset_data(self):
        self.app_ref.db.reset_all_data()
        self.app_ref.go_to_screen("onboarding")
