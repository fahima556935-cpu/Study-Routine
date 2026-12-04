from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.metrics import dp
from studyflow.components.buttons import PrimaryButton, AccentButton
from studyflow.components.cards import SurfaceCard, SectionTitle, StyledInput
from studyflow.components.dialogs import show_alert_popup
from studyflow.utils import STREAM_SUBJECTS, safe_float


class OnboardingScreen(Screen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(name="onboarding", **kwargs)
        self.app_ref = app_ref
        self.selected_subjects = list(STREAM_SUBJECTS["Science"])
        self._build_ui()

    def _build_ui(self):
        self.clear_widgets()
        p = self.app_ref.palette
        root = BoxLayout(orientation="vertical")
        with root.canvas.before:
            Color(*p.bg_primary)
            bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda w, *_: setattr(bg, "pos", w.pos), size=lambda w, *_: setattr(bg, "size", w.size))

        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12), size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))

        box.add_widget(SectionTitle("Welcome to StudyFlow", p, font_size="24sp"))
        box.add_widget(Label(
            text="Set up your academic profile and subjects. Everything stays saved offline.",
            color=p.text_secondary,
            font_size="13sp",
            size_hint_y=None,
            height=dp(24),
        ))

        card = SurfaceCard(p)
        self.name_input = StyledInput(p, hint="Student Full Name *")
        self.grade_input = StyledInput(p, hint="Class / Grade", text="Class 11")
        self.inst_input = StyledInput(p, hint="Educational Institution")

        self.stream_spinner = Spinner(
            text="Science",
            values=list(STREAM_SUBJECTS.keys()),
            size_hint_y=None,
            height=dp(44),
            background_normal="",
            background_color=p.input_bg,
            color=p.text_primary,
        )
        self.stream_spinner.bind(text=self._on_stream_changed)

        self.target_input = StyledInput(p, hint="Daily Study Target (Hours, e.g., 6)", text="6")
        self.college_input = StyledInput(p, hint="College Schedule", text="09:00 AM - 02:30 PM")
        self.sleep_input = StyledInput(p, hint="Sleep Schedule", text="11:30 PM - 06:30 AM")
        self.pref_time_input = StyledInput(p, hint="Preferred Study Time", text="Evening & Night")
        self.coding_spinner = Spinner(
            text="Intermediate",
            values=["Beginner", "Intermediate", "Advanced"],
            size_hint_y=None,
            height=dp(44),
            background_normal="",
            background_color=p.input_bg,
            color=p.text_primary,
        )
        self.goals_input = StyledInput(p, hint="Academic Goals", multiline=True, height=dp(68))

        for w in [
            self.name_input, self.grade_input, self.inst_input, self.stream_spinner,
            self.target_input, self.college_input, self.sleep_input, self.pref_time_input,
            self.coding_spinner, self.goals_input
        ]:
            card.add_widget(w)
        box.add_widget(card)

        self.subj_card = SurfaceCard(p)
        self.subj_card.add_widget(SectionTitle("Customize Stream Subjects", p, font_size="16sp"))
        self.custom_subj_input = StyledInput(p, hint="Add custom subject...")
        self.subj_card.add_widget(self.custom_subj_input)
        self.subj_card.add_widget(AccentButton("Add Subject", p, on_press=self._add_custom_subject))
        self.subj_list_box = BoxLayout(orientation="vertical", spacing=dp(6), size_hint_y=None)
        self.subj_list_box.bind(minimum_height=self.subj_list_box.setter("height"))
        self.subj_card.add_widget(self.subj_list_box)
        box.add_widget(self.subj_card)
        self._refresh_subject_chips()

        box.add_widget(PrimaryButton("Save Profile & Launch StudyFlow", p, height=dp(48), on_press=self._submit))
        scroll.add_widget(box)
        root.add_widget(scroll)
        self.add_widget(root)

    def _on_stream_changed(self, _spinner, stream_name: str):
        self.selected_subjects = list(STREAM_SUBJECTS.get(stream_name, STREAM_SUBJECTS["Science"]))
        self._refresh_subject_chips()

    def _add_custom_subject(self, *_):
        name = self.custom_subj_input.text.strip()
        if name and name not in self.selected_subjects:
            self.selected_subjects.append(name)
            self.custom_subj_input.text = ""
            self._refresh_subject_chips()

    def _refresh_subject_chips(self):
        p = self.app_ref.palette
        self.subj_list_box.clear_widgets()
        for subj in self.selected_subjects:
            row = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(8))
            row.add_widget(Label(text=f"• {subj}", color=p.text_primary, font_size="13sp", halign="left"))
            row.children[0].bind(size=lambda w, *_: setattr(w, "text_size", (w.width, None)))
            rem_btn = Button(
                text="Remove",
                size_hint_x=None,
                width=dp(76),
                background_normal="",
                background_color=p.danger,
                color=(1, 1, 1, 1),
                font_size="11sp",
            )
            rem_btn.bind(on_press=lambda _, s=subj: self._remove_subject(s))
            row.add_widget(rem_btn)
            self.subj_list_box.add_widget(row)

    def _remove_subject(self, subj: str):
        if len(self.selected_subjects) > 1 and subj in self.selected_subjects:
            self.selected_subjects.remove(subj)
            self._refresh_subject_chips()

    def _submit(self, *_):
        p = self.app_ref.palette
        name = self.name_input.text.strip()
        if not name:
            show_alert_popup("Missing Name", "Please enter your name to continue.", p)
            return

        stream = self.stream_spinner.text
        prof = self.app_ref.db.data["profile"]
        prof.update({
            "name": name,
            "grade": self.grade_input.text.strip() or "Class 11",
            "institution": self.inst_input.text.strip(),
            "stream": stream,
            "daily_study_target_hours": safe_float(self.target_input.text, 6.0, 1.0, 18.0),
            "college_schedule": self.college_input.text.strip(),
            "sleep_schedule": self.sleep_input.text.strip(),
            "preferred_study_time": self.pref_time_input.text.strip(),
            "programming_skill_level": self.coding_spinner.text,
            "academic_goals": self.goals_input.text.strip(),
        })

        subjects_list = self.selected_subjects if self.selected_subjects else STREAM_SUBJECTS.get(stream, [])
        self.app_ref.db.data["subjects_by_stream"][stream] = [
            {
                "id": idx + 1,
                "name": s,
                "total_chapters": 10,
                "completed_chapters": 0,
                "practice_count": 0,
                "revision_count": 0,
                "study_mins": 0,
            }
            for idx, s in enumerate(subjects_list)
        ]
        self.app_ref.db.data["onboarded"] = True
        self.app_ref.db.save()
        self.app_ref.go_to_screen("dashboard")
