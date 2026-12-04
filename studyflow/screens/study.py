from datetime import datetime, timedelta
from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.metrics import dp
from studyflow.components.buttons import PrimaryButton, AccentButton, GhostButton
from studyflow.components.cards import SurfaceCard, SectionTitle, StyledInput, MetricBar
from studyflow.components.dialogs import show_alert_popup
from studyflow.components.navigation import BottomNavBar
from studyflow.utils import (
    TIMER_MODES,
    CODING_LANGUAGES,
    CODING_TRACKS,
    today_str,
    format_mm_ss,
    safe_int,
    count_words,
)


class StudyScreen(Screen):
    def __init__(self, app_ref, **kwargs):
        super().__init__(name="study", **kwargs)
        self.app_ref = app_ref
        self.active_section = "Timer"
        self.timer_display_lbl = None
        self.write_clock_lbl = None
        self.code_clock_lbl = None

    def on_pre_enter(self, *_):
        self._build_ui()

    def _build_ui(self):
        self.clear_widgets()
        p = self.app_ref.palette
        stream = self.app_ref.db.data["profile"].get("stream", "Science")
        subjects = self.app_ref.db.data["subjects_by_stream"].get(stream, [])
        subj_names = [s["name"] for s in subjects] or ["General Study"]

        root = BoxLayout(orientation="vertical")
        with root.canvas.before:
            Color(*p.bg_primary)
            bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda w, *_: setattr(bg, "pos", w.pos), size=lambda w, *_: setattr(bg, "size", w.size))

        tab_bar = BoxLayout(size_hint_y=None, height=dp(44), padding=[dp(8), dp(4)], spacing=dp(4))
        for sec in ["Timer", "Subjects", "Writing", "Coding", "Exams"]:
            is_act = self.active_section == sec
            btn = PrimaryButton(sec, p, height=dp(36)) if is_act else GhostButton(sec, p, height=dp(36))
            btn.bind(on_press=lambda _, s=sec: self._switch_section(s))
            tab_bar.add_widget(btn)
        root.add_widget(tab_bar)

        scroll = ScrollView()
        body = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(12), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))

        if self.active_section == "Timer":
            self._build_timer_section(body, p, subj_names)
        elif self.active_section == "Subjects":
            self._build_subjects_section(body, p, stream, subjects)
        elif self.active_section == "Writing":
            self._build_writing_section(body, p, subj_names)
        elif self.active_section == "Coding":
            self._build_coding_section(body, p)
        elif self.active_section == "Exams":
            self._build_exams_section(body, p, subj_names)

        scroll.add_widget(body)
        root.add_widget(scroll)
        root.add_widget(BottomNavBar("study", self.app_ref.go_to_screen, p))
        self.add_widget(root)

    def _switch_section(self, sec: str):
        self.active_section = sec
        self._build_ui()

    def _build_timer_section(self, body, p, subj_names):
        body.add_widget(SectionTitle("Advanced Study Timer", p, font_size="20sp"))
        card = SurfaceCard(p)

        self.mode_sp = Spinner(
            text=self.app_ref.timer_mode,
            values=TIMER_MODES,
            size_hint_y=None,
            height=dp(42),
            background_normal="",
            background_color=p.input_bg,
            color=p.text_primary,
        )
        init_subj = self.app_ref.timer_subject if self.app_ref.timer_subject in subj_names else subj_names[0]
        self.subj_sp = Spinner(
            text=init_subj,
            values=subj_names,
            size_hint_y=None,
            height=dp(42),
            background_normal="",
            background_color=p.input_bg,
            color=p.text_primary,
        )
        self.dur_in = StyledInput(p, hint="Duration (minutes)", text=str(max(1, self.app_ref.timer_target_seconds // 60)))

        card.add_widget(self.mode_sp)
        card.add_widget(self.subj_sp)
        card.add_widget(self.dur_in)
        card.add_widget(GhostButton("Set Mode, Subject & Duration", p, on_press=self._apply_timer_config))

        self.timer_display_lbl = Label(
            text=format_mm_ss(self.app_ref.timer_remaining_seconds()),
            font_size="34sp",
            bold=True,
            color=p.accent,
            size_hint_y=None,
            height=dp(48),
        )
        card.add_widget(self.timer_display_lbl)

        btn_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        toggle_label = "Pause" if self.app_ref.timer_running else ("Resume" if self.app_ref.timer_elapsed_seconds > 0 else "Start")
        btn_row.add_widget(PrimaryButton(toggle_label, p, height=dp(42), on_press=self._toggle_timer))
        btn_row.add_widget(AccentButton("Reset & Log", p, color=p.success, height=dp(42), on_press=self._reset_and_log_timer))
        card.add_widget(btn_row)
        body.add_widget(card)

        hist_card = SurfaceCard(p)
        hist_card.add_widget(SectionTitle("Recent Study Sessions", p, font_size="16sp"))
        sessions = list(reversed(self.app_ref.db.data["study_sessions"]))[:8]
        if not sessions:
            hist_card.add_widget(Label(text="No completed timer sessions yet.", color=p.text_secondary, font_size="12sp", size_hint_y=None, height=dp(24)))
        for s in sessions:
            hist_card.add_widget(Label(
                text=f"{s.get('date')} • {s.get('mode')} • {s.get('subject')} — {s.get('duration_mins')} mins",
                color=p.text_primary,
                font_size="12sp",
                size_hint_y=None,
                height=dp(22),
            ))
        body.add_widget(hist_card)

    def _apply_timer_config(self, *_):
        mins = safe_int(self.dur_in.text, 25, 1, 360)
        self.app_ref.configure_timer(self.mode_sp.text, self.subj_sp.text, mins)
        self.refresh_live_clocks()

    def _toggle_timer(self, *_):
        self.app_ref.timer_mode = self.mode_sp.text
        self.app_ref.timer_subject = self.subj_sp.text
        self.app_ref.toggle_study_timer()
        self._build_ui()

    def _reset_and_log_timer(self, *_):
        logged = self.app_ref.reset_and_log_study_timer()
        self._build_ui()
        if logged > 0:
            show_alert_popup("Session Logged", f"Recorded {logged} minute(s) of study.", self.app_ref.palette)

    def _build_subjects_section(self, body, p, stream, subjects):
        body.add_widget(SectionTitle(f"{stream} — Subject Manager", p, font_size="20sp"))
        add_card = SurfaceCard(p)
        self.new_sub_name = StyledInput(p, hint="New Subject Name")
        self.new_sub_ch = StyledInput(p, hint="Total Chapters", text="12")
        add_card.add_widget(self.new_sub_name)
        add_card.add_widget(self.new_sub_ch)
        add_card.add_widget(PrimaryButton("Add Subject", p, on_press=self._add_subject))
        body.add_widget(add_card)

        for sub in subjects:
            tot = max(1, safe_int(sub.get("total_chapters"), 10, 1, 200))
            done = max(0, min(tot, safe_int(sub.get("completed_chapters"), 0, 0, 200)))
            pct = int((done / tot) * 100)

            sc = SurfaceCard(p)
            sc.add_widget(Label(
                text=f"{sub['name']}  ({pct}% complete)",
                color=p.text_primary,
                font_size="15sp",
                bold=True,
                size_hint_y=None,
                height=dp(24),
            ))
            sc.add_widget(MetricBar(
                f"Chapters: {done}/{tot}",
                f"Practice: {sub.get('practice_count', 0)} | Rev: {sub.get('revision_count', 0)} | Time: {sub.get('study_mins', 0)}m",
                done / tot,
                p,
            ))
            row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
            row.add_widget(AccentButton("+Chapter", p, height=dp(36), on_press=lambda _, s=sub: self._step_subject(s, "chapter")))
            row.add_widget(AccentButton("+Practice", p, color=p.success, height=dp(36), on_press=lambda _, s=sub: self._step_subject(s, "practice")))
            row.add_widget(AccentButton("+Revision", p, color=p.secondary, height=dp(36), on_press=lambda _, s=sub: self._step_subject(s, "revision")))
            row.add_widget(AccentButton("Del", p, color=p.danger, height=dp(36), on_press=lambda _, s=sub: self._delete_subject(s)))
            sc.add_widget(row)
            body.add_widget(sc)

    def _add_subject(self, *_):
        name = self.new_sub_name.text.strip()
        if not name:
            return
        stream = self.app_ref.db.data["profile"].get("stream", "Science")
        subs = self.app_ref.db.data["subjects_by_stream"].setdefault(stream, [])
        subs.append({
            "id": self.app_ref.db.next_id(subs),
            "name": name,
            "total_chapters": safe_int(self.new_sub_ch.text, 10, 1, 200),
            "completed_chapters": 0,
            "practice_count": 0,
            "revision_count": 0,
            "study_mins": 0,
        })
        self.app_ref.db.save()
        self._build_ui()

    def _step_subject(self, sub: dict, kind: str):
        if kind == "chapter":
            sub["completed_chapters"] = min(safe_int(sub.get("total_chapters"), 10, 1, 200), safe_int(sub.get("completed_chapters"), 0) + 1)
        elif kind == "practice":
            sub["practice_count"] = safe_int(sub.get("practice_count"), 0) + 1
        elif kind == "revision":
            sub["revision_count"] = safe_int(sub.get("revision_count"), 0) + 1
        self.app_ref.db.save()
        self._build_ui()

    def _delete_subject(self, sub: dict):
        stream = self.app_ref.db.data["profile"].get("stream", "Science")
        subs = self.app_ref.db.data["subjects_by_stream"].get(stream, [])
        if len(subs) > 1 and sub in subs:
            subs.remove(sub)
            self.app_ref.db.save()
            self._build_ui()

    def _build_writing_section(self, body, p, subj_names):
        body.add_widget(SectionTitle("Writing Practice Monitor", p, font_size="20sp"))
        today = today_str()
        target_mins = max(15, safe_int(self.app_ref.db.data["profile"].get("daily_writing_target_mins"), 60, 10, 720))
        today_w = [w for w in self.app_ref.db.data["writing_sessions"] if w.get("date") == today]
        done_mins = sum(w.get("duration_mins", 0) for w in today_w)
        pct = min(100, int((done_mins / target_mins) * 100))

        sum_card = SurfaceCard(p)
        sum_card.add_widget(MetricBar(f"Daily Writing Target ({pct}%)", f"{done_mins} / {target_mins} mins", done_mins / target_mins, p))
        self.write_clock_lbl = Label(
            text=f"Live Writing Timer: {format_mm_ss(self.app_ref.write_seconds)}",
            color=p.accent,
            font_size="14sp",
            bold=True,
            size_hint_y=None,
            height=dp(24),
        )
        sum_card.add_widget(self.write_clock_lbl)
        sum_card.add_widget(AccentButton(
            "Pause Writing Timer" if self.app_ref.write_running else "Start Writing Timer",
            p,
            color=p.secondary,
            on_press=self._toggle_writing_timer,
        ))
        body.add_widget(sum_card)

        log_card = SurfaceCard(p)
        log_card.add_widget(SectionTitle("Log Handwritten or Digital Session", p, font_size="15sp"))
        self.w_mode_sp = Spinner(
            text="Handwritten",
            values=["Handwritten", "Digital"],
            size_hint_y=None,
            height=dp(40),
            background_normal="",
            background_color=p.input_bg,
            color=p.text_primary,
        )
        self.w_subj_sp = Spinner(
            text=subj_names[0],
            values=subj_names,
            size_hint_y=None,
            height=dp(40),
            background_normal="",
            background_color=p.input_bg,
            color=p.text_primary,
        )
        self.w_topic_in = StyledInput(p, hint="Topic (e.g., Newton's Laws Derivation)")
        self.w_pages_in = StyledInput(p, hint="Pages Completed", text="2")
        self.w_words_in = StyledInput(p, hint="Words Written", text="250")
        self.w_manual_mins_in = StyledInput(p, hint="Manual Minutes (optional if using timer)")
        self.w_pad_in = StyledInput(p, hint="Digital Writing Pad (optional saved note)", multiline=True, height=dp(84))

        for w in [self.w_mode_sp, self.w_subj_sp, self.w_topic_in, self.w_pages_in, self.w_words_in, self.w_manual_mins_in, self.w_pad_in]:
            log_card.add_widget(w)

        log_card.add_widget(PrimaryButton("Save Writing Session", p, on_press=self._save_writing))
        body.add_widget(log_card)

    def _toggle_writing_timer(self, *_):
        self.app_ref.toggle_writing_timer()
        self._build_ui()

    def _save_writing(self, *_):
        p = self.app_ref.palette
        note_text = self.w_pad_in.text.strip()
        used_timer = self.app_ref.write_seconds >= 60 and not self.w_manual_mins_in.text.strip()
        if used_timer:
            mins = max(1, self.app_ref.write_seconds // 60)
            manual_flag = False
        else:
            mins = safe_int(self.w_manual_mins_in.text, 0, 0, 720)
            manual_flag = True

        self.app_ref.write_seconds = 0
        self.app_ref.write_running = False
        if self.app_ref.write_event:
            self.app_ref.write_event.cancel()
            self.app_ref.write_event = None

        words = safe_int(self.w_words_in.text, count_words(note_text), 0, 100000)
        pages = safe_int(self.w_pages_in.text, 0, 0, 2000)
        topic = self.w_topic_in.text.strip() or "Writing Practice"

        self.app_ref.db.data["writing_sessions"].append({
            "id": self.app_ref.db.next_id(self.app_ref.db.data["writing_sessions"]),
            "topic": topic,
            "subject": self.w_subj_sp.text,
            "mode": self.w_mode_sp.text,
            "pages": pages,
            "words": words,
            "duration_mins": mins,
            "logged_manually": manual_flag,
            "date": today_str(),
        })
        if note_text:
            self.app_ref.db.data["writing_notes"].append({
                "id": self.app_ref.db.next_id(self.app_ref.db.data["writing_notes"]),
                "title": topic,
                "subject": self.w_subj_sp.text,
                "content": note_text,
                "date": today_str(),
            })
        self.app_ref.db.save()
        self._build_ui()
        show_alert_popup("Writing Saved", f"Saved {mins}m ({pages} pages, {words} words).", p)

    def _build_coding_section(self, body, p):
        body.add_widget(SectionTitle("Programming & Coding Tracker", p, font_size="20sp"))
        today = today_str()
        goal = max(15, safe_int(self.app_ref.db.data["profile"].get("daily_coding_target_mins"), 60, 10, 720))
        today_c = sum(c.get("duration_mins", 0) for c in self.app_ref.db.data["coding_sessions"] if c.get("date") == today)

        top_card = SurfaceCard(p)
        top_card.add_widget(MetricBar("Daily Coding Goal", f"{today_c} / {goal} mins", today_c / goal, p))
        self.code_clock_lbl = Label(
            text=f"Coding Timer: {format_mm_ss(self.app_ref.code_seconds)}",
            color=p.accent,
            font_size="14sp",
            bold=True,
            size_hint_y=None,
            height=dp(24),
        )
        top_card.add_widget(self.code_clock_lbl)
        top_card.add_widget(AccentButton(
            "Pause Coding Timer" if self.app_ref.code_running else "Start Coding Timer",
            p,
            color=p.secondary,
            on_press=self._toggle_coding_timer,
        ))
        body.add_widget(top_card)

        log_card = SurfaceCard(p)
        log_card.add_widget(SectionTitle("Log Coding Session", p, font_size="15sp"))
        self.c_lang_sp = Spinner(text="Python", values=CODING_LANGUAGES, size_hint_y=None, height=dp(40), background_normal="", background_color=p.input_bg, color=p.text_primary)
        self.c_track_sp = Spinner(text=CODING_TRACKS[0], values=CODING_TRACKS, size_hint_y=None, height=dp(40), background_normal="", background_color=p.input_bg, color=p.text_primary)
        self.c_topic_in = StyledInput(p, hint="Topic / Problem / Project")
        self.c_probs_in = StyledInput(p, hint="Problems Solved", text="1")
        self.c_mins_in = StyledInput(p, hint="Minutes (optional if using timer)")

        for w in [self.c_lang_sp, self.c_track_sp, self.c_topic_in, self.c_probs_in, self.c_mins_in]:
            log_card.add_widget(w)
        log_card.add_widget(PrimaryButton("Save Coding Session", p, on_press=self._save_coding))
        body.add_widget(log_card)

        track_card = SurfaceCard(p)
        track_card.add_widget(SectionTitle("Focus Tracks & History", p, font_size="15sp"))
        for tr in CODING_TRACKS:
            t_mins = sum(c.get("duration_mins", 0) for c in self.app_ref.db.data["coding_sessions"] if c.get("track") == tr)
            track_card.add_widget(Label(text=f"• {tr}: {t_mins} mins", color=p.text_secondary, font_size="12sp", size_hint_y=None, height=dp(20)))
        body.add_widget(track_card)

    def _toggle_coding_timer(self, *_):
        self.app_ref.toggle_coding_timer()
        self._build_ui()

    def _save_coding(self, *_):
        p = self.app_ref.palette
        if self.app_ref.code_seconds >= 60 and not self.c_mins_in.text.strip():
            mins = max(1, self.app_ref.code_seconds // 60)
        else:
            mins = safe_int(self.c_mins_in.text, 30, 1, 720)
        self.app_ref.code_seconds = 0
        self.app_ref.code_running = False
        if self.app_ref.code_event:
            self.app_ref.code_event.cancel()
            self.app_ref.code_event = None

        self.app_ref.db.data["coding_sessions"].append({
            "id": self.app_ref.db.next_id(self.app_ref.db.data["coding_sessions"]),
            "language": self.c_lang_sp.text,
            "track": self.c_track_sp.text,
            "topic": self.c_topic_in.text.strip() or "Coding Practice",
            "problems_solved": safe_int(self.c_probs_in.text, 0, 0, 500),
            "duration_mins": mins,
            "date": today_str(),
        })
        self.app_ref.db.save()
        self._build_ui()
        show_alert_popup("Coding Logged", f"Logged {mins}m in {self.c_lang_sp.text}.", p)

    def _build_exams_section(self, body, p, subj_names):
        body.add_widget(SectionTitle("Exam & Assignment Manager", p, font_size="20sp"))
        add_card = SurfaceCard(p)
        self.e_type_sp = Spinner(text="Exam", values=["Exam", "Assignment"], size_hint_y=None, height=dp(40), background_normal="", background_color=p.input_bg, color=p.text_primary)
        self.e_subj_sp = Spinner(text=subj_names[0], values=subj_names, size_hint_y=None, height=dp(40), background_normal="", background_color=p.input_bg, color=p.text_primary)
        self.e_title_in = StyledInput(p, hint="Title (e.g., Physics Term Exam)")
        self.e_days_in = StyledInput(p, hint="Days Until Deadline", text="7")
        self.e_prep_in = StyledInput(p, hint="Preparation % (0-100)", text="40")

        for w in [self.e_type_sp, self.e_subj_sp, self.e_title_in, self.e_days_in, self.e_prep_in]:
            add_card.add_widget(w)
        add_card.add_widget(PrimaryButton("Add Item", p, on_press=self._add_exam_item))
        body.add_widget(add_card)

        items = sorted(self.app_ref.db.data["exams_assignments"], key=lambda x: x.get("due_date", "9999-12-31"))
        for it in items:
            card = SurfaceCard(p)
            done_tag = "[COMPLETED]" if it.get("completed") else f"Due: {it.get('due_date')}"
            card.add_widget(Label(
                text=f"[{it.get('item_type')}] {it.get('title')} — {it.get('subject')} ({done_tag})",
                color=p.success if it.get("completed") else p.text_primary,
                font_size="13sp",
                bold=True,
                size_hint_y=None,
                height=dp(24),
            ))
            prep = safe_int(it.get("preparation_pct"), 0, 0, 100)
            card.add_widget(MetricBar("Preparation Progress", f"{prep}%", prep / 100.0, p))
            card.add_widget(AccentButton(
                "Mark Completed" if not it.get("completed") else "Reopen",
                p,
                color=p.success if not it.get("completed") else p.secondary,
                height=dp(36),
                on_press=lambda _, item=it: self._toggle_exam_done(item),
            ))
            body.add_widget(card)

    def _add_exam_item(self, *_):
        p = self.app_ref.palette
        title = self.e_title_in.text.strip()
        if not title:
            show_alert_popup("Missing Title", "Please enter an exam or assignment title.", p)
            return
        days = safe_int(self.e_days_in.text, 7, 0, 3650)
        due_str = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
        self.app_ref.db.data["exams_assignments"].append({
            "id": self.app_ref.db.next_id(self.app_ref.db.data["exams_assignments"]),
            "title": title,
            "subject": self.e_subj_sp.text,
            "item_type": self.e_type_sp.text,
            "due_date": due_str,
            "preparation_pct": safe_int(self.e_prep_in.text, 0, 0, 100),
            "completed": False,
        })
        self.app_ref.db.save()
        self._build_ui()

    def _toggle_exam_done(self, item: dict):
        item["completed"] = not bool(item.get("completed"))
        self.app_ref.db.save()
        self._build_ui()

    def refresh_live_clocks(self):
        if self.timer_display_lbl:
            self.timer_display_lbl.text = format_mm_ss(self.app_ref.timer_remaining_seconds())
        if self.write_clock_lbl:
            self.write_clock_lbl.text = f"Live Writing Timer: {format_mm_ss(self.app_ref.write_seconds)}"
        if self.code_clock_lbl:
            self.code_clock_lbl.text = f"Coding Timer: {format_mm_ss(self.app_ref.code_seconds)}"
