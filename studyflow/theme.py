from kivy.utils import get_color_from_hex


class ThemePalette:
    def __init__(self, dark: bool = True):
        self.dark = dark
        if dark:
            self.bg_primary = get_color_from_hex("#0B1120")
            self.bg_secondary = get_color_from_hex("#111827")
            self.card_bg = get_color_from_hex("#1E293B")
            self.card_border = get_color_from_hex("#334155")
            self.input_bg = get_color_from_hex("#0F172A")
            self.text_primary = get_color_from_hex("#F8FAFC")
            self.text_secondary = get_color_from_hex("#94A3B8")
            self.text_muted = get_color_from_hex("#64748B")
            self.primary = get_color_from_hex("#6366F1")
            self.secondary = get_color_from_hex("#8B5CF6")
            self.accent = get_color_from_hex("#06B6D4")
            self.success = get_color_from_hex("#10B981")
            self.warning = get_color_from_hex("#F59E0B")
            self.danger = get_color_from_hex("#EF4444")
        else:
            self.bg_primary = get_color_from_hex("#F1F5F9")
            self.bg_secondary = get_color_from_hex("#E2E8F0")
            self.card_bg = get_color_from_hex("#FFFFFF")
            self.card_border = get_color_from_hex("#CBD5E1")
            self.input_bg = get_color_from_hex("#F8FAFC")
            self.text_primary = get_color_from_hex("#0F172A")
            self.text_secondary = get_color_from_hex("#475569")
            self.text_muted = get_color_from_hex("#64748B")
            self.primary = get_color_from_hex("#4F46E5")
            self.secondary = get_color_from_hex("#7C3AED")
            self.accent = get_color_from_hex("#0891B2")
            self.success = get_color_from_hex("#059669")
            self.warning = get_color_from_hex("#D97706")
            self.danger = get_color_from_hex("#DC2626")
