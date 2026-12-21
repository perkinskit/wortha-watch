"""College football (FBS): schedule (groups=80) and per-play win probability from ESPN."""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from common import ET
from leagues.base import League

CFP_BONUS = [("championship", 40), ("semifinal", 35), ("quarterfinal", 30), ("first round", 25)]


class CFB(League):
    slug = "cfb"
    name = "College Football"
    short = "CFB"
    cadence = "weekly"
    reg_seconds = 3600.0
    espn_path = "football/college-football"
    season = "2026"
    season_start = date(2026, 8, 23)
    youtube_channel = None          # highlights column intentionally empty for now
    espn_scoreboard_params = {"groups": 80}
    week_count = 16

    def wp_series(self, g):
        return self.espn_wp_series(g, period_seconds=900.0, regulation_periods=4)

    def postseason_weeks(self, current):
        return [1]          # ESPN files every bowl and CFP game under postseason week 1

    def postseason_period(self, ev, wk, start):
        """Bowl season runs six weeks, so group by calendar week (Mon-Sun, ET) instead of ESPN's single week."""
        d = start.astimezone(ET).date()
        monday = d - timedelta(days=d.weekday())
        sunday = monday + timedelta(days=6)
        label = f"Bowls {monday.strftime('%b %-d')}–{sunday.strftime('%-d') if monday.month == sunday.month else sunday.strftime('%b %-d')}"
        first_monday = self.season_start - timedelta(days=self.season_start.weekday())
        return 100 + (monday - first_monday).days // 7, f"bowls-{monday.isoformat()}", label

    def extra_stakes(self, g):
        e = g.get("espn", {})
        hr, ar = e.get("home_rank") or 99, e.get("away_rank") or 99
        bonus = 0.0
        for r in (hr, ar):
            if r <= 5:
                bonus += 14
            elif r <= 10:
                bonus += 10
            elif r <= 25:
                bonus += 6
        headline = (e.get("headline") or "").lower()
        postseason = e.get("season_type") == 3
        if postseason:
            bonus += 10                                   # any bowl
            if "playoff" in headline:
                bonus += next((b for key, b in CFP_BONUS if key in headline), 25)
        return dict(conference=bool(e.get("conference")), division=bool(e.get("conference")) and not postseason,
                    ranked=[r for r in (hr, ar) if r <= 25], ranked_bonus=bonus, postseason=postseason,
                    playoff="playoff" in headline)
