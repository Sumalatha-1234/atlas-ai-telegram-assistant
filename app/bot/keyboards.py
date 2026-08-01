"""
Inline keyboard builders — requirement 7 (Telegram UX). Kept as small
pure functions returning Telegram's reply_markup dict shape so handlers
stay readable.
"""


def options_keyboard(options: list[str], columns: int = 2) -> dict:
    rows = []
    row = []
    for opt in options:
        row.append({"text": opt, "callback_data": f"opt:{opt}"})
        if len(row) == columns:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([{"text": "⏭ Skip", "callback_data": "onboarding:skip"}])
    return {"inline_keyboard": rows}


def skip_keyboard() -> dict:
    return {"inline_keyboard": [[{"text": "⏭ Skip onboarding", "callback_data": "onboarding:skip_all"}]]}


def briefing_quick_actions() -> dict:
    return {
        "inline_keyboard": [
            [
                {"text": "🌅 Morning", "callback_data": "briefing:morning"},
                {"text": "🌆 Evening", "callback_data": "briefing:evening"},
                {"text": "📆 Weekly", "callback_data": "briefing:weekly"},
            ]
        ]
    }


def settings_keyboard(preference) -> dict:
    def toggle_label(label: str, enabled: bool) -> str:
        return f"{'✅' if enabled else '⬜️'} {label}"

    return {
        "inline_keyboard": [
            [{"text": toggle_label("Morning briefing", preference.morning_briefing_enabled),
              "callback_data": "settings:toggle_morning"}],
            [{"text": toggle_label("Evening briefing", preference.evening_briefing_enabled),
              "callback_data": "settings:toggle_evening"}],
            [{"text": toggle_label("Weekly briefing", preference.weekly_briefing_enabled),
              "callback_data": "settings:toggle_weekly"}],
            [{"text": toggle_label("Breaking news alerts", preference.notifications_enabled),
              "callback_data": "settings:toggle_notifications"}],
        ]
    }
