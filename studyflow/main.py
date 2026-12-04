from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.screenmanager import ScreenManager, SlideTransition

from studyflow.database import StudyFlowDatabase
from studyflow.theme import ThemePalette
from studyflow.utils import today_str, safe_int
from studyflow.screens.onboarding import OnboardingScreen
from studyflow.screens.dashboard import DashboardScreen
from studyflow.screens.routine import RoutineScreen
from studyflow.screens.study import StudyScreen
from studyflow.screens.analytics import AnalyticsScreen
from studyflow.screens.profile import ProfileScreen

try:
    from plyer import notification as plyer_notification
except Exception:
    plyer_notification = None


class StudyFlowApp(App):
    def build(self):
        self.title = "StudyFlow – Smart Student Productivity"
        self.db = StudyFlowDatabase(self.user_data_dir)
        self.palette = ThemePalette(dark=bool(self.db.data["profile"].get("dark_mode", True)))
        Window.clearcolor = self.palette.bg_primary

        self.timer_mode = "Pomodoro"
        self.timer_subject = "General Study"
        self.timer_target_seconds = 25 * 60
        self.timer_elapsed_seconds = 0
        self.timer_running = False
        self._timer_clock = None

        self.write_seconds = 0
        self.write_running = False
        self.write_event = None

        self.code_seconds = 0
        self.code_running = False
        self.code_event = None

        self.sm = ScreenManager(transition=SlideTransition(duration=0.18))
        self.onboarding_screen = OnboardingScreen(self)
        self.dashboard_screen = DashboardScreen(self)
        self.routine_screen = RoutineScreen(self)
        self.study_screen = StudyScreen(self)
        self.analytics_screen = AnalyticsScreen(self)
        self.profile_screen = ProfileScreen(self)

        for scr in [
            self.onboarding_screen,
            self.dashboard_screen,
            self.routine_screen,
            self.study_screen,
            self.analytics_screen,
            self.profile_screen,
        ]:
            self.sm.add_widget(scr)

        start_screen = "dashboard" if self.db.data.get("onboarded") else "onboarding"
        self.sm.current = start_screen
        return self.sm

    def apply_theme(self):
        self.palette = ThemePalette(dark=bool(self.db.data["profile"].get("dark_mode", True)))
        Window.clearcolor = self.palette.bg_primary

    def go_to_screen(self, screen_name: str):
        if screen_name in self.sm.screen_names:
            self.sm.current = screen_name

    def notify_user(self, title: str, message: str):
        if plyer_notification is not None:
            try:
                plyer_notification.notify(title=title, message=message, app_name="StudyFlow")
            except Exception:
                pass

    def timer_remaining_seconds(self) -> int:
        return max(0, self.timer_target_seconds - self.timer_elapsed_seconds)

    def configure_timer(self, mode: str, subject: str, minutes: int):
        self._stop_timer_clock()
        self.timer_running = False
        self.timer_mode = mode
        self.timer_subject = subject
        self.timer_target_seconds = max(1, safe_int(minutes, 25, 1, 360)) * 60
        self.timer_elapsed_seconds = 0

    def toggle_study_timer(self):
        if self.timer_running:
            self.timer_running = False
            self._stop_timer_clock()
        else:
            self.timer_running = True
            self._stop_timer_clock()
            self._timer_clock = Clock.schedule_interval(self._tick_study_timer, 1.0)

    def _stop_timer_clock(self):
        if self._timer_clock is not None:
            self._timer_clock.cancel()
            self._timer_clock = None

    def _tick_study_timer(self, _dt):
        if not self.timer_running:
            return
        self.timer_elapsed_seconds += 1
        self.dashboard_screen.refresh_timer_label()
        self.study_screen.refresh_live_clocks()

        if self.timer_elapsed_seconds >= self.timer_target_seconds:
            completed_mins = max(1, self.timer_target_seconds // 60)
            self.timer_running = False
            self._stop_timer_clock()
            self._record_study_session(self.timer_mode, self.timer_subject, completed_mins)
            self.timer_elapsed_seconds = 0
            notif_cfg = self.db.data["profile"].get("notifications", {})
            if notif_cfg.get("break_reminders", True):
                self.notify_user(
                    f"{self.timer_mode} Complete",
                    f"Completed {completed_mins}m on {self.timer_subject}. Take a break!",
                )

    def reset_and_log_study_timer(self) -> int:
        self.timer_running = False
        self._stop_timer_clock()
        mins = self.timer_elapsed_seconds // 60
        self.timer_elapsed_seconds = 0
        if mins >= 1:
            self._record_study_session(self.timer_mode, self.timer_subject, mins)
            return mins
        return 0

    def _record_study_session(self, mode: str, subject: str, mins: int):
        sessions = self.db.data["study_sessions"]
        sessions.append({
            "id": self.db.next_id(sessions),
            "mode": mode,
            "subject": subject,
            "duration_mins": mins,
            "date": today_str(),
        })
        stream = self.db.data["profile"].get("stream", "Science")
        for sub in self.db.data["subjects_by_stream"].get(stream, []):
            if sub.get("name", "").lower() == subject.lower():
                sub["study_mins"] = safe_int(sub.get("study_mins"), 0) + mins
        self.db.save()

    def toggle_writing_timer(self):
        if self.write_running:
            self.write_running = False
            if self.write_event:
                self.write_event.cancel()
                self.write_event = None
        else:
            self.write_running = True
            if self.write_event:
                self.write_event.cancel()
            self.write_event = Clock.schedule_interval(self._tick_write, 1.0)

    def _tick_write(self, _dt):
        self.write_seconds += 1
        self.study_screen.refresh_live_clocks()

    def toggle_coding_timer(self):
        if self.code_running:
            self.code_running = False
            if self.code_event:
                self.code_event.cancel()
                self.code_event = None
        else:
            self.code_running = True
            if self.code_event:
                self.code_event.cancel()
            self.code_event = Clock.schedule_interval(self._tick_code, 1.0)

    def _tick_code(self, _dt):
        self.code_seconds += 1
        self.study_screen.refresh_live_clocks()


if __name__ == "__main__":
    StudyFlowApp().run()
