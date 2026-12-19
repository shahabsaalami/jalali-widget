import ctypes
import datetime
from functools import lru_cache
import json
import math
import msvcrt
import os
import queue
import subprocess
import sys
import threading
import traceback
import tkinter as tk
import urllib.request
import winreg
from tkinter import font, messagebox

import jdatetime
from PIL import Image
import pystray

try:
    weekdays_fa = {
        'Saturday': 'شنبه',
        'Sunday': 'یک‌شنبه',
        'Monday': 'دوشنبه',
        'Tuesday': 'سه‌شنبه',
        'Wednesday': 'چهارشنبه',
        'Thursday': 'پنج‌شنبه',
        'Friday': 'جمعه'
    }

    months_fa = {
        1: 'فروردین', 2: 'اردیبهشت', 3: 'خرداد',
        4: 'تیر', 5: 'مرداد', 6: 'شهریور',
        7: 'مهر', 8: 'آبان', 9: 'آذر',
        10: 'دی', 11: 'بهمن', 12: 'اسفند'
    }

    gregorian_months = {
        1: 'January', 2: 'February', 3: 'March',
        4: 'April', 5: 'May', 6: 'June',
        7: 'July', 8: 'August', 9: 'September',
        10: 'October', 11: 'November', 12: 'December'
    }

    calendar_weekdays = [
        'شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه',
        'چهارشنبه', 'پنجشنبه', 'جمعه'
    ]
    weekday_columns = {
        'Saturday': 0,
        'Sunday': 1,
        'Monday': 2,
        'Tuesday': 3,
        'Wednesday': 4,
        'Thursday': 5,
        'Friday': 6
    }

    PERSIAN_DIGIT_MAP = str.maketrans(
        "0123456789",
        "۰۱۲۳۴۵۶۷۸۹"
    )
    CALENDAR_COLORS = {
        "window": "#0a1929",
        "surface": "#10243a",
        "surface_alt": "#1a3049",
        "surface_high": "#223d5a",
        "day": "#10243a",
        "day_adjacent": "#10243a",
        "grid": "#334d67",
        "outline": "#2b4561",
        "text": "#e8f0f8",
        "muted": "#a4b8cc",
        "accent": "#5b95d6",
        "accent_border": "#5b95d6",
        "today": "#f2ca78",
        "holiday": "#ef98a1",
        "event": "#81cdb3",
    }
    CALENDAR_WINDOW_WIDTH = 340
    CALENDAR_WINDOW_HEIGHT = 432
    CALENDAR_WEEK_COUNT = 6
    CALENDAR_CELL_HEIGHT = 34
    CALENDAR_DETAIL_HEIGHT = 88

    def to_persian_digits(value):
        return str(value).translate(PERSIAN_DIGIT_MAP)

    def draw_rounded_rectangle(
        canvas,
        x1,
        y1,
        x2,
        y2,
        radius,
        fill,
        outline="",
        width=1
    ):
        radius = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
        corners = (
            (x2 - radius, y1 + radius, -90),
            (x2 - radius, y2 - radius, 0),
            (x1 + radius, y2 - radius, 90),
            (x1 + radius, y1 + radius, 180)
        )
        points = []
        for center_x, center_y, start_angle in corners:
            for step in range(9):
                angle = math.radians(start_angle + step * 90 / 8)
                points.extend((
                    center_x + radius * math.cos(angle),
                    center_y + radius * math.sin(angle)
                ))
        return canvas.create_polygon(
            *points,
            fill=fill,
            outline=outline,
            width=width,
            smooth=True,
            splinesteps=12
        )

    AUTOSTART_REGISTRY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
    AUTOSTART_VALUE_NAME = "JalaliDateWidget"
    CALENDAR_DATA_FILENAME = "iran-calendar-events.json"
    CALENDAR_DATA_URL = (
        "https://gist.githubusercontent.com/shahabsaalami/"
        "b8d0cde44f86ee1c17ab32aa000e3e91/raw/"
        "iran-calendar-events.json"
    )

    def get_asset_path(filename):
        base_path = getattr(
            sys,
            "_MEIPASS",
            os.path.dirname(os.path.abspath(__file__))
        )
        return os.path.join(base_path, filename)

    def get_persian_date():
        today = jdatetime.date.today()
        weekday = weekdays_fa.get(today.strftime("%A"), today.strftime("%A"))
        day = today.day
        month = months_fa.get(today.month, today.month)
        year = today.year
        return to_persian_digits(f"{weekday} {day} {month} {year}")

    ISLAMIC_EPOCH_JDN = 1948440
    ISLAMIC_CYCLE_DAYS = 10631
    TEHRAN_LATITUDE = 35.6892
    TEHRAN_LONGITUDE = 51.3890
    TEHRAN_TIMEZONE = datetime.timezone(
        datetime.timedelta(hours=3, minutes=30)
    )
    UTC_TIMEZONE = datetime.timezone.utc
    UNIX_EPOCH_JULIAN_DATE = 2440587.5
    NEW_MOON_EPOCH_JULIAN_DATE = 2451550.09766
    SYNODIC_MONTH_DAYS = 29.530588861

    def islamic_year_start_jdn(year):
        return (
            ISLAMIC_EPOCH_JDN +
            (year - 1) * 354 +
            (3 + 11 * year) // 30
        )

    def islamic_month_start_jdn(year, month):
        month_offset = (59 * (month - 1) + 1) // 2
        return islamic_year_start_jdn(year) + month_offset

    def gregorian_to_hijri_civil(gregorian_date):
        """Return a tabular date used to label an astronomical lunar month."""
        # Iranian month starts can differ from the arithmetic cycle; apply
        # the astronomical month start separately when calculating its day.
        julian_day = gregorian_date.toordinal() + 1721425
        hijri_year = max(
            1,
            ((julian_day - ISLAMIC_EPOCH_JDN) * 30) //
            ISLAMIC_CYCLE_DAYS + 1
        )

        while islamic_year_start_jdn(hijri_year + 1) <= julian_day:
            hijri_year += 1
        while islamic_year_start_jdn(hijri_year) > julian_day:
            hijri_year -= 1

        hijri_month = 1
        for month in range(2, 13):
            if islamic_month_start_jdn(hijri_year, month) > julian_day:
                break
            hijri_month = month

        hijri_day = (
            julian_day -
            islamic_month_start_jdn(hijri_year, hijri_month) +
            1
        )
        return hijri_year, hijri_month, hijri_day

    def delta_t_seconds(year):
        """Estimate TT-UT from the standard Espenak-Meeus polynomials."""
        if year < -500:
            u = (year - 1820) / 100
            return -20 + 32 * u * u
        if year < 500:
            u = year / 100
            return (
                10583.6 - 1014.41 * u + 33.78311 * u ** 2
                - 5.952053 * u ** 3 - 0.1798452 * u ** 4
                + 0.022174192 * u ** 5 + 0.0090316521 * u ** 6
            )
        if year < 1600:
            u = (year - 1000) / 100
            return (
                1574.2 - 556.01 * u + 71.23472 * u ** 2
                + 0.319781 * u ** 3 - 0.8503463 * u ** 4
                - 0.005050998 * u ** 5 + 0.0083572073 * u ** 6
            )
        if year < 1700:
            t = year - 1600
            return 120 - 0.9808 * t - 0.01532 * t ** 2 + t ** 3 / 7129
        if year < 1800:
            t = year - 1700
            return (
                8.83 + 0.1603 * t - 0.0059285 * t ** 2
                + 0.00013336 * t ** 3 - t ** 4 / 1174000
            )
        if year < 1860:
            t = year - 1800
            return (
                13.72 - 0.332447 * t + 0.0068612 * t ** 2
                + 0.0041116 * t ** 3 - 0.00037436 * t ** 4
                + 0.0000121272 * t ** 5 - 0.0000001699 * t ** 6
                + 0.000000000875 * t ** 7
            )
        if year < 1900:
            t = year - 1860
            return (
                7.62 + 0.5737 * t - 0.251754 * t ** 2
                + 0.01680668 * t ** 3 - 0.0004473624 * t ** 4
                + t ** 5 / 233174
            )
        if year < 1920:
            t = year - 1900
            return (
                -2.79 + 1.494119 * t - 0.0598939 * t ** 2
                + 0.0061966 * t ** 3 - 0.000197 * t ** 4
            )
        if year < 1941:
            t = year - 1920
            return 21.20 + 0.84493 * t - 0.0761 * t ** 2 + 0.0020936 * t ** 3
        if year < 1961:
            t = year - 1950
            return 29.07 + 0.407 * t - t ** 2 / 233 + t ** 3 / 2547
        if year < 1986:
            t = year - 1975
            return 45.45 + 1.067 * t - t ** 2 / 260 - t ** 3 / 718
        if year < 2005:
            t = year - 2000
            return (
                63.86 + 0.3345 * t - 0.060374 * t ** 2
                + 0.0017275 * t ** 3 + 0.000651814 * t ** 4
                + 0.00002373599 * t ** 5
            )
        if year < 2050:
            t = year - 2000
            return 62.92 + 0.32217 * t + 0.005589 * t ** 2
        u = (year - 1820) / 100
        future_estimate = -20 + 32 * u * u
        if year < 2150:
            future_estimate -= 0.5628 * (2150 - year)
        return future_estimate

    def sine_degrees(angle):
        return math.sin(math.radians(angle % 360))

    @lru_cache(maxsize=4096)
    def meeus_new_moon_jde(lunation):
        """Return the Meeus true-new-moon time in Julian Ephemeris Days."""
        k = float(lunation)
        t = k / 1236.85
        t2 = t * t
        t3 = t2 * t
        jde = (
            NEW_MOON_EPOCH_JULIAN_DATE + SYNODIC_MONTH_DAYS * k
            + 0.00015437 * t2 - 0.00000015 * t3
            + 0.00000000073 * t2 * t2
        )

        eccentricity = 1 - 0.002516 * t - 0.0000074 * t2
        sun_anomaly = (
            2.5534 + 29.10535670 * k - 0.0000014 * t2
            - 0.00000011 * t3
        )
        moon_anomaly = (
            201.5643 + 385.81693528 * k + 0.0107582 * t2
            + 0.00001238 * t3 - 0.000000058 * t2 * t2
        )
        latitude_argument = (
            160.7108 + 390.67050284 * k - 0.0016118 * t2
            - 0.00000227 * t3 + 0.000000011 * t2 * t2
        )
        ascending_node = (
            124.7746 - 1.56375588 * k + 0.0020672 * t2
            + 0.00000215 * t3
        )

        m = math.radians(sun_anomaly % 360)
        m_prime = math.radians(moon_anomaly % 360)
        f = math.radians(latitude_argument % 360)
        omega = math.radians(ascending_node % 360)
        correction = math.fsum((
            -0.4072 * math.sin(m_prime),
            0.17241 * eccentricity * math.sin(m),
            0.01608 * math.sin(2 * m_prime),
            0.01039 * math.sin(2 * f),
            0.00739 * eccentricity * math.sin(m_prime - m),
            -0.00514 * eccentricity * math.sin(m_prime + m),
            0.00208 * eccentricity ** 2 * math.sin(2 * m),
            -0.00111 * math.sin(m_prime - 2 * f),
            -0.00057 * math.sin(m_prime + 2 * f),
            0.00056 * eccentricity * math.sin(2 * m_prime + m),
            -0.00042 * math.sin(3 * m_prime),
            0.00042 * eccentricity * math.sin(m + 2 * f),
            0.00038 * eccentricity * math.sin(m - 2 * f),
            -0.00024 * eccentricity * math.sin(2 * m_prime - m),
            -0.00017 * math.sin(omega),
            -0.00007 * math.sin(m_prime + 2 * m),
            0.00004 * math.sin(2 * (m_prime - f)),
            0.00004 * math.sin(3 * m),
            0.00003 * math.sin(m_prime + m - 2 * f),
            0.00003 * math.sin(2 * (m_prime + f)),
            -0.00003 * math.sin(m_prime + m + 2 * f),
            0.00003 * math.sin(m_prime - m + 2 * f),
            -0.00002 * math.sin(m_prime - m - 2 * f),
            -0.00002 * math.sin(3 * m_prime + m),
            0.00002 * math.sin(4 * m_prime),
        ))

        planetary_arguments = (
            (0.000325, 299.77 + 0.107408 * k - 0.009173 * t2),
            (0.000165, 251.88 + 0.016321 * k),
            (0.000164, 251.83 + 26.651886 * k),
            (0.000126, 349.42 + 36.412478 * k),
            (0.000110, 84.66 + 18.206239 * k),
            (0.000062, 141.74 + 53.303771 * k),
            (0.000060, 207.14 + 2.453732 * k),
            (0.000056, 154.84 + 7.306860 * k),
            (0.000047, 34.52 + 27.261239 * k),
            (0.000042, 207.19 + 0.121824 * k),
            (0.000040, 291.34 + 1.844379 * k),
            (0.000037, 161.72 + 24.198154 * k),
            (0.000035, 239.56 + 25.513099 * k),
            (0.000023, 331.55 + 3.592518 * k),
        )
        planetary_correction = math.fsum(
            coefficient * sine_degrees(argument)
            for coefficient, argument in planetary_arguments
        )
        return jde + correction + planetary_correction

    def julian_date_to_utc_datetime(julian_date):
        unix_epoch = datetime.datetime(1970, 1, 1, tzinfo=UTC_TIMEZONE)
        return unix_epoch + datetime.timedelta(
            days=julian_date - UNIX_EPOCH_JULIAN_DATE
        )

    @lru_cache(maxsize=4096)
    def meeus_new_moon_utc(lunation):
        jde = meeus_new_moon_jde(lunation)
        approximate_utc = julian_date_to_utc_datetime(jde)
        delta_t = delta_t_seconds(approximate_utc.year)
        return approximate_utc - datetime.timedelta(seconds=delta_t)

    @lru_cache(maxsize=4096)
    def tehran_sunset_utc(local_date):
        """Estimate Tehran sunset with the NOAA sunrise/sunset equations."""
        day_of_year = local_date.timetuple().tm_yday
        longitude_hour = TEHRAN_LONGITUDE / 15
        approximate_day = day_of_year + (18 - longitude_hour) / 24
        mean_anomaly = 0.9856 * approximate_day - 3.289
        true_longitude = (
            mean_anomaly
            + 1.916 * sine_degrees(mean_anomaly)
            + 0.020 * sine_degrees(2 * mean_anomaly)
            + 282.634
        ) % 360

        right_ascension = math.degrees(math.atan(
            0.91764 * math.tan(math.radians(true_longitude))
        )) % 360
        right_ascension += (
            math.floor(true_longitude / 90) * 90
            - math.floor(right_ascension / 90) * 90
        )
        right_ascension /= 15

        sin_declination = 0.39782 * sine_degrees(true_longitude)
        cos_declination = math.cos(math.asin(sin_declination))
        cos_hour_angle = (
            math.cos(math.radians(90.833))
            - sin_declination * math.sin(math.radians(TEHRAN_LATITUDE))
        ) / (
            cos_declination * math.cos(math.radians(TEHRAN_LATITUDE))
        )
        hour_angle = math.degrees(math.acos(cos_hour_angle)) / 15
        local_mean_time = (
            hour_angle + right_ascension - 0.06571 * approximate_day - 6.622
        )
        universal_time = (local_mean_time - longitude_hour) % 24
        return datetime.datetime.combine(
            local_date,
            datetime.time.min,
            tzinfo=UTC_TIMEZONE
        ) + datetime.timedelta(hours=universal_time)

    @lru_cache(maxsize=4096)
    def hijri_month_start_for_lunation(lunation):
        """Start at the first day after the moon is 18h old at Tehran sunset."""
        new_moon = meeus_new_moon_utc(lunation)
        first_evening = new_moon.astimezone(TEHRAN_TIMEZONE).date()
        for day_offset in range(4):
            evening = first_evening + datetime.timedelta(days=day_offset)
            moon_age_hours = (
                tehran_sunset_utc(evening) - new_moon
            ).total_seconds() / 3600
            if moon_age_hours >= 18:
                return evening + datetime.timedelta(days=1)
        raise ValueError("Could not find the first estimated Hijri day")

    def datetime_to_julian_date(value):
        value_utc = value.astimezone(UTC_TIMEZONE)
        unix_epoch = datetime.datetime(1970, 1, 1, tzinfo=UTC_TIMEZONE)
        return (
            UNIX_EPOCH_JULIAN_DATE
            + (value_utc - unix_epoch).total_seconds() / 86400
        )

    @lru_cache(maxsize=4096)
    def gregorian_to_hijri(gregorian_date):
        """Estimate an Iranian Hijri date using Tehran's 18-hour rule."""
        local_noon = datetime.datetime.combine(
            gregorian_date,
            datetime.time(hour=12),
            tzinfo=TEHRAN_TIMEZONE
        )
        target_julian_date = datetime_to_julian_date(local_noon)
        lunation = math.floor(
            (target_julian_date - NEW_MOON_EPOCH_JULIAN_DATE)
            / SYNODIC_MONTH_DAYS + 0.5
        )
        if meeus_new_moon_utc(lunation) > local_noon.astimezone(UTC_TIMEZONE):
            lunation -= 1

        month_start = hijri_month_start_for_lunation(lunation)
        if month_start > gregorian_date:
            lunation -= 1
            month_start = hijri_month_start_for_lunation(lunation)

        label_date = month_start + datetime.timedelta(days=14)
        hijri_year, hijri_month, _ = gregorian_to_hijri_civil(label_date)
        hijri_day = (gregorian_date - month_start).days + 1
        return hijri_year, hijri_month, hijri_day

    class PersianDateWidget:
        def __init__(self):
            self.bundled_font_path = None
            self.load_bundled_font()
            self.root = tk.Tk()
            self.root.title("تاریخ امروز")
            self.root.overrideredirect(True)
            self.root.attributes("-topmost", False)
            self.root.wm_attributes("-alpha", 1.0)
            self.root.configure(bg=CALENDAR_COLORS["window"])
            self.calendar_window = None
            self.displayed_year = None
            self.displayed_month = None
            self.selected_date = None
            self.calendar_data = self.load_calendar_data()
            self.show_gregorian = tk.BooleanVar(value=False)
            self.start_with_windows = tk.BooleanVar(
                value=self.is_autostart_enabled()
            )
            self.has_moved = False
            self.tray_actions = queue.SimpleQueue()

            all_fonts = list(font.families())

            font_name = "Vazirmatn FD Medium"
            if font_name not in all_fonts:
                print(f"Font '{font_name}' not found, using default font.")
                self.vazirmatn_font = font.Font(size=13)
            else:
                self.vazirmatn_font = font.Font(family=font_name, size=13)

            self.frame = tk.Frame(
                self.root,
                bg=CALENDAR_COLORS["surface"],
                bd=0,
                highlightbackground=CALENDAR_COLORS["outline"],
                highlightthickness=1
            )
            self.frame.pack(fill="both", expand=True)

            self.label = tk.Label(self.frame, text=get_persian_date(),
                                  font=self.vazirmatn_font,
                                  fg=CALENDAR_COLORS["text"],
                                  bg=CALENDAR_COLORS["surface"],
                                  padx=10,
                                  pady=5)
            self.label.pack(side="left")

            # بدست آوردن عرض و ارتفاع پنجره پس از pack کردن
            self.root.update_idletasks()
            window_width = self.root.winfo_width()
            window_height = self.root.winfo_height()

            # ابعاد صفحه نمایش
            screen_width = self.root.winfo_screenwidth()
            screen_height = self.root.winfo_screenheight()

            # موقعیت پایین سمت راست با 20 پیکسل فاصله از لبه‌ها
            x = screen_width - window_width - 20
            y = screen_height - window_height - 50  # 50 برای پایین‌تر از نوار taskbar

            self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")

            # فعال کردن حرکت پنجره با موس
            self.frame.bind("<Button-1>", self.start_move)
            self.frame.bind("<B1-Motion>", self.do_move)
            self.frame.bind("<ButtonRelease-1>", self.finish_click)
            self.label.bind("<Button-1>", self.start_move)
            self.label.bind("<B1-Motion>", self.do_move)
            self.label.bind("<ButtonRelease-1>", self.finish_click)
            
            # اضافه کردن راست کلیک برای بستن ویجت
            self.frame.bind("<Button-3>", self.hide_widget)
            self.label.bind("<Button-3>", self.hide_widget)

            self.offset_x = 0
            self.offset_y = 0

            self.start_tray_icon()
            self.root.after(100, self.process_tray_actions)
            self.refresh_calendar_data_async()
            self.schedule_daily_calendar_refresh()
            self.root.mainloop()

        @staticmethod
        def is_valid_calendar_data(data):
            if (not isinstance(data, dict) or
                    data.get("schema_version") != 3 or
                    not isinstance(data.get("events"), list) or
                    not data.get("events")):
                return False
            return all(
                isinstance(event, dict) and
                isinstance(event.get("title"), str) and
                bool(event.get("title")) and
                isinstance(event.get("is_holiday"), bool) and
                isinstance(event.get("date_rule"), dict) and
                event["date_rule"].get("calendar") in {
                    "jalali", "gregorian", "hijri_qamari"
                } and
                isinstance(event["date_rule"].get("month"), int) and
                1 <= event["date_rule"]["month"] <= 12 and
                isinstance(event["date_rule"].get("day"), int) and
                1 <= event["date_rule"]["day"] <= 31
                for event in data["events"]
            )

        @staticmethod
        def get_calendar_cache_path():
            local_app_data = os.environ.get("LOCALAPPDATA")
            if not local_app_data:
                local_app_data = os.path.expanduser("~")
            return os.path.join(
                local_app_data,
                "JalaliDateWidget",
                CALENDAR_DATA_FILENAME
            )

        def load_calendar_data(self):
            paths = [
                self.get_calendar_cache_path(),
                get_asset_path(CALENDAR_DATA_FILENAME)
            ]
            for path in paths:
                try:
                    with open(path, "r", encoding="utf-8") as data_file:
                        data = json.load(data_file)
                    if self.is_valid_calendar_data(data):
                        return data
                except (OSError, ValueError):
                    continue
            return {"schema_version": 3, "events": []}

        def refresh_calendar_data_async(self):
            if not self.claim_calendar_refresh_for_today():
                return

            def fetch_calendar_data():
                try:
                    request = urllib.request.Request(
                        CALENDAR_DATA_URL,
                        headers={"User-Agent": "JalaliDateWidget/1.0"}
                    )
                    with urllib.request.urlopen(request, timeout=8) as response:
                        raw_data = response.read(4_000_001)
                    if len(raw_data) > 4_000_000:
                        return
                    remote_data = json.loads(raw_data.decode("utf-8"))
                    if not self.is_valid_calendar_data(remote_data):
                        return
                    current_date = self.calendar_data.get(
                        "source_checked_on", ""
                    )
                    remote_date = remote_data.get("source_checked_on", "")
                    if remote_date < current_date:
                        return
                    self.save_calendar_cache(remote_data)
                    self.tray_actions.put(("calendar-data", remote_data))
                except Exception:
                    # The bundled and cached data keep the calendar usable offline.
                    return

            threading.Thread(
                target=fetch_calendar_data,
                name="calendar-data-refresh",
                daemon=True
            ).start()

        def claim_calendar_refresh_for_today(self):
            marker_path = f"{self.get_calendar_cache_path()}.refresh-date"
            lock_path = f"{marker_path}.lock"
            today = datetime.date.today().isoformat()
            try:
                os.makedirs(os.path.dirname(marker_path), exist_ok=True)
                with open(lock_path, "a+b") as lock_file:
                    if os.path.getsize(lock_path) == 0:
                        lock_file.write(b"\0")
                        lock_file.flush()
                    lock_file.seek(0)
                    try:
                        msvcrt.locking(
                            lock_file.fileno(), msvcrt.LK_NBLCK, 1
                        )
                    except OSError:
                        return False

                    try:
                        try:
                            with open(
                                marker_path, "r", encoding="utf-8"
                            ) as marker_file:
                                if marker_file.read().strip() == today:
                                    return False
                        except OSError:
                            pass

                        temporary_path = f"{marker_path}.tmp"
                        with open(
                            temporary_path, "w", encoding="utf-8"
                        ) as marker_file:
                            marker_file.write(today)
                        os.replace(temporary_path, marker_path)
                        return True
                    finally:
                        lock_file.seek(0)
                        msvcrt.locking(
                            lock_file.fileno(), msvcrt.LK_UNLCK, 1
                        )
            except OSError:
                return False

        def schedule_daily_calendar_refresh(self):
            now = datetime.datetime.now()
            tomorrow = now.date() + datetime.timedelta(days=1)
            next_midnight = datetime.datetime.combine(
                tomorrow,
                datetime.time.min
            )
            delay_ms = max(
                1000,
                int((next_midnight - now).total_seconds() * 1000)
            )
            self.root.after(delay_ms, self.run_scheduled_calendar_refresh)

        def run_scheduled_calendar_refresh(self):
            self.refresh_calendar_data_async()
            self.schedule_daily_calendar_refresh()

        def save_calendar_cache(self, data):
            cache_path = self.get_calendar_cache_path()
            temporary_path = f"{cache_path}.tmp"
            try:
                os.makedirs(os.path.dirname(cache_path), exist_ok=True)
                with open(temporary_path, "w", encoding="utf-8") as cache_file:
                    json.dump(data, cache_file, ensure_ascii=False)
                os.replace(temporary_path, cache_path)
            except OSError:
                return

        def get_events_for_date(self, selected_date):
            gregorian_date = selected_date.togregorian()
            hijri_year, hijri_month, hijri_day = gregorian_to_hijri(
                gregorian_date
            )
            matching_events = []
            for event in self.calendar_data.get("events", []):
                rule = event.get("date_rule", {})
                calendar = rule.get("calendar")
                if calendar == "jalali":
                    matches = (
                        selected_date.month == rule.get("month") and
                        selected_date.day == rule.get("day")
                    )
                elif calendar == "gregorian":
                    matches = (
                        gregorian_date.month == rule.get("month") and
                        gregorian_date.day == rule.get("day")
                    )
                elif calendar == "hijri_qamari":
                    matches = (
                        hijri_month == rule.get("month") and
                        hijri_day == rule.get("day")
                    )
                else:
                    matches = False

                if matches:
                    matching_events.append({
                        "title": event["title"],
                        "is_holiday": event["is_holiday"],
                        "is_recurring": True,
                        "is_lunar_calculated": calendar == "hijri_qamari"
                    })
            return matching_events

        def load_bundled_font(self):
            """Register the packaged font for this process before Tk starts."""
            font_path = get_asset_path(
                os.path.join("assets", "fonts", "Vazirmatn-FD-Medium.ttf")
            )
            if not os.path.isfile(font_path):
                return
            add_font = ctypes.windll.gdi32.AddFontResourceExW
            add_font.argtypes = (ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p)
            add_font.restype = ctypes.c_int
            if add_font(font_path, 0x10, None):  # FR_PRIVATE
                self.bundled_font_path = font_path

        def unload_bundled_font(self):
            if self.bundled_font_path is None:
                return
            remove_font = ctypes.windll.gdi32.RemoveFontResourceExW
            remove_font.argtypes = (
                ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p
            )
            remove_font.restype = ctypes.c_bool
            remove_font(self.bundled_font_path, 0x10, None)
            self.bundled_font_path = None

        def apply_acrylic_backdrop(self, window=None):
            """Enable a dark tinted, blurred acrylic window backdrop."""
            if window is None:
                window = self.root
            if not window.winfo_exists():
                return
            user32 = ctypes.windll.user32
            user32.GetAncestor.argtypes = (ctypes.c_void_p, ctypes.c_uint)
            user32.GetAncestor.restype = ctypes.c_void_p
            hwnd = user32.GetAncestor(window.winfo_id(), 2)

            class AccentPolicy(ctypes.Structure):
                _fields_ = [
                    ("state", ctypes.c_int),
                    ("flags", ctypes.c_int),
                    ("gradient_color", ctypes.c_uint),
                    ("animation_id", ctypes.c_int)
                ]

            class WindowCompositionAttributeData(ctypes.Structure):
                _fields_ = [
                    ("attribute", ctypes.c_int),
                    ("data", ctypes.POINTER(AccentPolicy)),
                    ("size", ctypes.c_size_t)
                ]

            accent_policy = AccentPolicy(
                4,  # ACCENT_ENABLE_ACRYLICBLURBEHIND
                0,  # No accent borders.
                0xAA512710,  # AABBGGRR: deep blue tint over the blurred backdrop.
                0
            )
            composition_data = WindowCompositionAttributeData(
                19,  # WCA_ACCENT_POLICY
                ctypes.pointer(accent_policy),
                ctypes.sizeof(accent_policy)
            )
            set_composition = getattr(
                user32, "SetWindowCompositionAttribute", None
            )
            if set_composition is None:
                window.wm_attributes("-alpha", 1.0)
                return
            set_composition.argtypes = (
                ctypes.c_void_p,
                ctypes.POINTER(WindowCompositionAttributeData)
            )
            set_composition.restype = ctypes.c_bool
            if not set_composition(
                hwnd, ctypes.byref(composition_data)
            ):
                # Keep the dark Tk background readable if acrylic is unavailable.
                window.wm_attributes("-alpha", 1.0)

        def start_tray_icon(self):
            icon_path = get_asset_path(
                os.path.join("assets", "khayyam-icon.png")
            )
            with Image.open(icon_path) as icon_image:
                image = icon_image.convert("RGBA")
            image.thumbnail((64, 64), Image.Resampling.LANCZOS)

            menu = pystray.Menu(
                pystray.MenuItem(
                    "نمایش ویجت",
                    lambda icon, item: self.tray_actions.put("show"),
                    default=True
                ),
                pystray.MenuItem(
                    "خروج",
                    lambda icon, item: self.tray_actions.put("exit")
                )
            )
            self.tray_icon = pystray.Icon(
                "JalaliDateWidget",
                image,
                "تاریخ امروز",
                menu
            )
            self.tray_icon.run_detached()

        def process_tray_actions(self):
            while not self.tray_actions.empty():
                action = self.tray_actions.get()
                if action == "show":
                    self.show_widget()
                elif action == "exit":
                    self.close_widget()
                    return
                elif (isinstance(action, tuple) and
                      action[0] == "calendar-data"):
                    self.calendar_data = action[1]
                    if (self.calendar_window is not None and
                            self.calendar_window.winfo_exists()):
                        self.render_calendar()
            self.root.after(100, self.process_tray_actions)

        def show_widget(self):
            self.root.deiconify()
            self.root.attributes("-topmost", True)
            self.root.lift()
            self.root.focus_force()
            self.root.after(
                300,
                lambda: self.root.attributes("-topmost", False)
            )

        def start_move(self, event):
            self.offset_x = event.x
            self.offset_y = event.y
            self.start_pointer_x = self.root.winfo_pointerx()
            self.start_pointer_y = self.root.winfo_pointery()
            self.has_moved = False

        def do_move(self, event):
            pointer_x = self.root.winfo_pointerx()
            pointer_y = self.root.winfo_pointery()
            if (abs(pointer_x - self.start_pointer_x) > 3 or
                    abs(pointer_y - self.start_pointer_y) > 3):
                self.has_moved = True
            x = self.root.winfo_pointerx() - self.offset_x
            y = self.root.winfo_pointery() - self.offset_y
            self.root.geometry(f"+{x}+{y}")

        def finish_click(self, event):
            if not self.has_moved:
                self.toggle_calendar()

        def toggle_calendar(self):
            if (self.calendar_window is not None and
                    self.calendar_window.winfo_exists()):
                self.close_calendar()
                return

            today = jdatetime.date.today()
            self.displayed_year = today.year
            self.displayed_month = today.month
            self.selected_date = today
            self.calendar_window = tk.Toplevel(self.root)
            self.calendar_window.overrideredirect(True)
            self.calendar_window.attributes("-topmost", False)
            self.calendar_window.wm_attributes("-alpha", 1.0)
            self.calendar_window.configure(bg=CALENDAR_COLORS["window"])
            self.calendar_window.bind("<Escape>", self.close_calendar)
            self.calendar_window.bind("<Button-3>", self.close_calendar)
            self.render_calendar()
            self.calendar_window.focus_force()

        def render_calendar(self):
            for child in self.calendar_window.winfo_children():
                child.destroy()

            today = jdatetime.date.today()
            if self.selected_date is None:
                self.selected_date = jdatetime.date(
                    self.displayed_year,
                    self.displayed_month,
                    1
                )
            colors = CALENDAR_COLORS
            font_family = self.vazirmatn_font.actual("family")

            def calendar_font(size, weight="normal"):
                return (font_family, size, weight)

            backdrop = tk.Canvas(
                self.calendar_window,
                bg=colors["window"],
                highlightthickness=0,
                bd=0
            )
            backdrop.place(x=0, y=0, relwidth=1, relheight=1)
            draw_rounded_rectangle(
                backdrop,
                2,
                2,
                CALENDAR_WINDOW_WIDTH - 2,
                CALENDAR_WINDOW_HEIGHT - 2,
                radius=20,
                fill=colors["surface"],
                outline=colors["outline"]
            )

            panel = tk.Frame(
                self.calendar_window,
                bg=colors["surface"],
                highlightthickness=0,
                padx=10,
                pady=8
            )
            panel.pack(fill="both", expand=True, padx=10, pady=8)

            header = tk.Frame(panel, bg=colors["surface"])
            header.pack(fill="x")
            header.grid_columnconfigure(2, weight=1)

            button_style = {
                "font": calendar_font(13),
                "fg": colors["muted"],
                "bg": colors["surface"],
                "activeforeground": colors["text"],
                "activebackground": colors["surface_alt"],
                "bd": 0,
                "highlightthickness": 0,
                "padx": 6,
                "pady": 2,
                "cursor": "hand2"
            }
            tk.Button(
                header,
                text="×",
                command=self.close_calendar,
                font=calendar_font(16),
                fg=colors["muted"],
                bg=colors["surface"],
                activeforeground=colors["holiday"],
                activebackground=colors["surface"],
                bd=0,
                cursor="hand2"
            ).grid(row=0, column=0, padx=(0, 3))
            tk.Button(
                header,
                text="‹",
                command=lambda: self.change_month(-1),
                **button_style
            ).grid(row=0, column=1, padx=3)

            year_button = tk.Button(
                header,
                text=(
                    f"{months_fa[self.displayed_month]} "
                    f"{to_persian_digits(self.displayed_year)}"
                ),
                command=self.show_year_selector,
                font=calendar_font(16, "bold"),
                fg=colors["text"],
                bg=colors["surface"],
                activeforeground=colors["accent_border"],
                activebackground=colors["surface"],
                bd=0,
                padx=4,
                pady=3,
                cursor="hand2"
            )
            year_button.grid(row=0, column=2, sticky="ew", padx=4)

            tk.Button(
                header,
                text="›",
                command=lambda: self.change_month(1),
                **button_style
            ).grid(row=0, column=3, padx=3)

            settings_button = tk.Button(
                header,
                text="⚙",
                command=lambda: self.show_settings_menu(settings_button),
                font=calendar_font(14),
                fg=colors["muted"],
                bg=colors["surface"],
                activeforeground=colors["text"],
                activebackground=colors["surface_alt"],
                bd=0,
                padx=5,
                cursor="hand2"
            )
            settings_button.grid(row=0, column=4, padx=(4, 0))

            if self.show_gregorian.get():
                gregorian_range = self.get_gregorian_month_range(
                    self.displayed_year,
                    self.displayed_month
                )
                tk.Label(
                    panel,
                    text=to_persian_digits(gregorian_range),
                    font=calendar_font(9),
                    fg=colors["muted"],
                    bg=colors["surface"],
                    pady=1
                ).pack(fill="x")

            weekday_frame = tk.Frame(panel, bg=colors["surface"])
            weekday_frame.pack(fill="x", pady=(6, 0))
            for column in range(7):
                weekday_frame.grid_columnconfigure(
                    column,
                    weight=1,
                    uniform="calendar-weekdays"
                )
            weekday_short_names = ["ش", "ی", "د", "س", "چ", "پ", "ج"]
            for index, weekday in enumerate(calendar_weekdays):
                is_friday_header = weekday == "جمعه"
                tk.Label(
                    weekday_frame,
                    text=weekday_short_names[index],
                    font=calendar_font(10, "bold"),
                    fg=(
                        colors["holiday"] if is_friday_header else
                        colors["text"]
                    ),
                    bg=colors["surface"],
                    pady=2
                ).grid(
                    row=0,
                    column=6 - index,
                    sticky="ew",
                    padx=1
                )

            first_day = jdatetime.date(
                self.displayed_year,
                self.displayed_month,
                1
            )
            start_column = weekday_columns[first_day.strftime("%A")]
            month_length = self.get_month_length(
                self.displayed_year,
                self.displayed_month
            )
            previous_year, previous_month = self.shift_month(
                self.displayed_year,
                self.displayed_month,
                -1
            )
            next_year, next_month = self.shift_month(
                self.displayed_year,
                self.displayed_month,
                1
            )
            previous_month_length = (
                self.get_month_length(previous_year, previous_month)
                if previous_year > 0 else 0
            )
            week_count = CALENDAR_WEEK_COUNT
            cell_count = week_count * 7

            calendar_grid = tk.Frame(panel, bg=colors["surface"])
            calendar_grid.pack(fill="x", pady=(2, 0))
            for column in range(7):
                calendar_grid.grid_columnconfigure(
                    column,
                    weight=1,
                    uniform="calendar-days"
                )
            for row in range(week_count):
                calendar_grid.grid_rowconfigure(
                    row,
                    minsize=CALENDAR_CELL_HEIGHT + 2
                )

            for position in range(cell_count):
                day = position - start_column + 1
                is_current_month = 1 <= day <= month_length
                if day < 1:
                    if previous_year < 1:
                        continue
                    current_date = jdatetime.date(
                        previous_year,
                        previous_month,
                        previous_month_length + day
                    )
                elif day > month_length:
                    current_date = jdatetime.date(
                        next_year,
                        next_month,
                        day - month_length
                    )
                else:
                    current_date = jdatetime.date(
                        self.displayed_year,
                        self.displayed_month,
                        day
                    )

                day_events = self.get_events_for_date(current_date)
                is_holiday = any(
                    event.get("is_holiday") for event in day_events
                )
                row = position // 7
                column = 6 - (position % 7)
                is_today = (
                    current_date == today
                )
                is_selected = current_date == self.selected_date
                is_friday = current_date.strftime("%A") == "Friday"
                foreground = (
                    colors["muted"] if not is_current_month else
                    colors["text"] if is_selected else
                    colors["today"] if is_today else
                    colors["holiday"] if is_holiday or is_friday else
                    colors["text"]
                )

                day_cell = tk.Canvas(
                    calendar_grid,
                    bg=colors["surface"],
                    highlightthickness=0,
                    bd=0,
                    width=44,
                    height=CALENDAR_CELL_HEIGHT,
                    cursor="hand2" if is_current_month else "arrow"
                )
                day_cell.grid(
                    row=row,
                    column=column,
                    sticky="nsew",
                    padx=1,
                    pady=1
                )
                center_x = 22
                circle_color = (
                    colors["accent"] if is_selected else colors["surface"]
                )
                circle_outline = (
                    colors["today"] if is_today and not is_selected else
                    circle_color
                )
                day_cell.create_oval(
                    center_x - 13,
                    1,
                    center_x + 13,
                    27,
                    fill=circle_color,
                    outline=circle_outline,
                    width=1 if is_today and not is_selected else 0
                )
                show_gregorian = self.show_gregorian.get()
                day_y = 9 if show_gregorian else 14
                day_cell.create_text(
                    center_x,
                    day_y,
                    text=to_persian_digits(current_date.day),
                    font=calendar_font(
                        11 if show_gregorian else 12,
                        "bold"
                    ),
                    fill=foreground,
                    anchor="center"
                )

                if show_gregorian:
                    gregorian_day = current_date.togregorian().day
                    day_cell.create_text(
                        center_x,
                        22,
                        text=to_persian_digits(gregorian_day),
                        font=calendar_font(7),
                        fill=(
                            colors["muted"] if is_current_month else
                            colors["grid"]
                        ),
                        anchor="center"
                    )

                if day_events and is_current_month:
                    marker_color = (
                        colors["holiday"] if is_holiday else colors["event"]
                    )
                    day_cell.create_oval(
                        center_x - 3,
                        27,
                        center_x + 3,
                        33,
                        fill=marker_color,
                        outline=""
                    )
                day_cell.bind(
                    "<Button-1>",
                    lambda event, selected_date=current_date: self.select_calendar_date(
                        selected_date
                    )
                )

            details_width = CALENDAR_WINDOW_WIDTH - 20
            details = tk.Canvas(
                panel,
                bg=colors["surface"],
                highlightthickness=0,
                bd=0,
                width=details_width,
                height=CALENDAR_DETAIL_HEIGHT
            )
            details.pack(fill="x", pady=(8, 0))
            details.create_rectangle(
                1,
                1,
                details_width - 1,
                CALENDAR_DETAIL_HEIGHT - 1,
                fill=colors["surface_alt"],
                outline=colors["surface_alt"],
                width=0
            )

            selected_date_parts = self.format_selected_date(
                self.selected_date
            ).splitlines()
            details.create_text(
                details_width - 15,
                17,
                text=selected_date_parts[0],
                font=calendar_font(14, "bold"),
                fill=colors["text"],
                anchor="e"
            )
            event_top = 43
            if self.show_gregorian.get() and len(selected_date_parts) > 1:
                details.create_text(
                    details_width - 15,
                    33,
                    text=selected_date_parts[1],
                    font=calendar_font(9),
                    fill=colors["muted"],
                    anchor="e"
                )
                event_top = 48

            selected_events = self.get_events_for_date(self.selected_date)
            if selected_events:
                is_event_holiday = any(
                    event.get("is_holiday", False)
                    for event in selected_events
                )
                event_color = (
                    colors["holiday"] if is_event_holiday else
                    colors["event"]
                )
                status = "تعطیل رسمی" if is_event_holiday else "مناسبت"
                details.create_oval(
                    details_width - 21,
                    event_top + 4,
                    details_width - 15,
                    event_top + 10,
                    fill=event_color,
                    outline=""
                )
                details.create_text(
                    details_width - 27,
                    event_top + 7,
                    text=status,
                    font=calendar_font(9),
                    fill=event_color,
                    anchor="e"
                )
                event_titles = "\n".join(
                    event.get("title", "") for event in selected_events
                )
                details.create_text(
                    details_width - 103,
                    event_top,
                    text=event_titles,
                    font=calendar_font(9),
                    fill=colors["text"],
                    anchor="ne",
                    justify="right",
                    width=205
                )
            else:
                details.create_text(
                    details_width - 15,
                    event_top + 7,
                    text="بدون مناسبت",
                    font=calendar_font(9),
                    fill=colors["muted"],
                    anchor="e"
                )

            self.calendar_window.update_idletasks()
            calendar_width = CALENDAR_WINDOW_WIDTH
            calendar_height = CALENDAR_WINDOW_HEIGHT
            screen_width = self.root.winfo_screenwidth()
            screen_height = self.root.winfo_screenheight()
            root_right = self.root.winfo_rootx() + self.root.winfo_width()
            x = max(
                8,
                min(
                    root_right - calendar_width,
                    screen_width - calendar_width - 8
                )
            )
            root_top = self.root.winfo_rooty()
            y = root_top - calendar_height - 6
            if y < 8:
                y = self.root.winfo_rooty() + self.root.winfo_height() + 6
            if y + calendar_height > screen_height - 8:
                y = max(8, screen_height - calendar_height - 8)
            self.calendar_window.resizable(False, False)
            self.calendar_window.minsize(calendar_width, calendar_height)
            self.calendar_window.maxsize(calendar_width, calendar_height)
            self.calendar_window.geometry(
                f"{calendar_width}x{calendar_height}+{x}+{y}"
            )

        def show_settings_menu(self, button):
            menu = tk.Menu(
                self.calendar_window,
                tearoff=False,
                font=self.vazirmatn_font,
                bg=CALENDAR_COLORS["surface_alt"],
                fg=CALENDAR_COLORS["text"],
                activebackground=CALENDAR_COLORS["grid"],
                activeforeground=CALENDAR_COLORS["text"]
            )
            menu.add_checkbutton(
                label="نمایش ماه میلادی",
                variable=self.show_gregorian,
                command=self.render_calendar
            )
            menu.add_separator()
            menu.add_checkbutton(
                label="اجرا با شروع ویندوز",
                variable=self.start_with_windows,
                command=self.set_autostart
            )
            menu.tk_popup(
                button.winfo_rootx(),
                button.winfo_rooty() + button.winfo_height()
            )

        @staticmethod
        def get_startup_command():
            if getattr(sys, "frozen", False):
                command_parts = [sys.executable]
            else:
                command_parts = [sys.executable, os.path.abspath(__file__)]
            return subprocess.list2cmdline(command_parts)

        @staticmethod
        def is_autostart_enabled():
            try:
                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    AUTOSTART_REGISTRY_PATH
                ) as key:
                    winreg.QueryValueEx(key, AUTOSTART_VALUE_NAME)
                return True
            except FileNotFoundError:
                return False

        def set_autostart(self):
            try:
                with winreg.CreateKey(
                    winreg.HKEY_CURRENT_USER,
                    AUTOSTART_REGISTRY_PATH
                ) as key:
                    if self.start_with_windows.get():
                        winreg.SetValueEx(
                            key,
                            AUTOSTART_VALUE_NAME,
                            0,
                            winreg.REG_SZ,
                            self.get_startup_command()
                        )
                    else:
                        try:
                            winreg.DeleteValue(key, AUTOSTART_VALUE_NAME)
                        except FileNotFoundError:
                            pass
            except OSError as error:
                self.start_with_windows.set(
                    self.is_autostart_enabled()
                )
                messagebox.showerror(
                    "خطا",
                    f"تنظیم اجرای خودکار ذخیره نشد:\n{error}"
                )

        def change_month(self, offset):
            selected_day = (
                self.selected_date.day
                if self.selected_date is not None else 1
            )
            self.displayed_year, self.displayed_month = self.shift_month(
                self.displayed_year,
                self.displayed_month,
                offset
            )
            selected_day = min(
                selected_day,
                self.get_month_length(
                    self.displayed_year,
                    self.displayed_month
                )
            )
            self.selected_date = jdatetime.date(
                self.displayed_year,
                self.displayed_month,
                selected_day
            )
            self.render_calendar()

        def show_year_selector(self):
            first_year = max(1, self.displayed_year - 10)
            last_year = min(3000, self.displayed_year + 10)
            years = list(range(first_year, last_year + 1))
            picker = tk.Frame(
                self.calendar_window,
                bg=CALENDAR_COLORS["surface_alt"],
                highlightbackground=CALENDAR_COLORS["outline"],
                highlightthickness=1,
                padx=10,
                pady=8
            )
            picker.place(relx=0.5, rely=0.5, anchor="center")
            picker.lift()
            picker.bind("<Escape>", lambda event: picker.destroy())

            header = tk.Frame(picker, bg=CALENDAR_COLORS["surface_alt"])
            header.pack(fill="x", pady=(0, 3))

            tk.Label(
                header,
                text="انتخاب سال",
                font=(self.vazirmatn_font.actual("family"), 11),
                fg=CALENDAR_COLORS["text"],
                bg=CALENDAR_COLORS["surface_alt"]
            ).pack(side="right", padx=4)

            tk.Button(
                header,
                text="×",
                command=picker.destroy,
                font=self.vazirmatn_font,
                fg=CALENDAR_COLORS["muted"],
                bg=CALENDAR_COLORS["surface_alt"],
                activeforeground=CALENDAR_COLORS["holiday"],
                activebackground=CALENDAR_COLORS["surface_alt"],
                bd=0,
                cursor="hand2"
            ).pack(side="left", padx=2)

            tk.Label(
                picker,
                text=(
                    f"{to_persian_digits(first_year)} تا "
                    f"{to_persian_digits(last_year)}"
                ),
                font=(self.vazirmatn_font.actual("family"), 8),
                fg=CALENDAR_COLORS["muted"],
                bg=CALENDAR_COLORS["surface_alt"]
            ).pack(pady=(0, 7))

            years_grid = tk.Frame(picker, bg=CALENDAR_COLORS["surface_alt"])
            years_grid.pack()

            def choose_year(year):
                picker.destroy()
                if year == self.displayed_year:
                    return

                selected_day = (
                    self.selected_date.day
                    if self.selected_date is not None else 1
                )
                self.displayed_year = year
                selected_day = min(
                    selected_day,
                    self.get_month_length(year, self.displayed_month)
                )
                self.selected_date = jdatetime.date(
                    year,
                    self.displayed_month,
                    selected_day
                )
                self.render_calendar()

            for index, year in enumerate(years):
                is_current = year == self.displayed_year
                year_button = tk.Button(
                    years_grid,
                    text=to_persian_digits(year),
                    command=lambda selected=year: choose_year(selected),
                    font=(self.vazirmatn_font.actual("family"), 9),
                    width=5,
                    fg=(
                        CALENDAR_COLORS["text"] if is_current else
                        CALENDAR_COLORS["text"]
                    ),
                    bg=(
                        CALENDAR_COLORS["accent"] if is_current else
                        CALENDAR_COLORS["surface_high"]
                    ),
                    activeforeground=CALENDAR_COLORS["text"],
                    activebackground=CALENDAR_COLORS["accent_border"] if is_current else CALENDAR_COLORS["grid"],
                    bd=0,
                    padx=5,
                    pady=5,
                    cursor="hand2"
                )
                row = index // 3
                column = 2 - (index % 3)
                year_button.grid(
                    row=row,
                    column=column,
                    padx=3,
                    pady=3,
                    sticky="ew"
                )


        def select_calendar_date(self, selected_date):
            self.displayed_year = selected_date.year
            self.displayed_month = selected_date.month
            self.selected_date = selected_date
            self.render_calendar()

        def select_day(self, day):
            self.select_calendar_date(jdatetime.date(
                self.displayed_year,
                self.displayed_month,
                day
            ))

        @staticmethod
        def format_selected_date(selected_date):
            weekday = weekdays_fa[selected_date.strftime("%A")]
            persian_date = to_persian_digits(
                f"{weekday} {selected_date.day} "
                f"{months_fa[selected_date.month]} {selected_date.year}"
            )
            gregorian_date = selected_date.togregorian()
            gregorian_text = to_persian_digits(
                f"{gregorian_date.day} "
                f"{gregorian_months[gregorian_date.month]} "
                f"{gregorian_date.year}"
            )
            return f"{persian_date}\n{gregorian_text}"

        @staticmethod
        def shift_month(year, month, offset):
            month_index = year * 12 + month - 1 + offset
            return divmod(month_index, 12)[0], divmod(month_index, 12)[1] + 1

        @staticmethod
        def get_gregorian_month_range(year, month):
            first_day = jdatetime.date(year, month, 1).togregorian()
            last_day = jdatetime.date(
                year,
                month,
                PersianDateWidget.get_month_length(year, month)
            ).togregorian()
            first_name = gregorian_months[first_day.month]
            last_name = gregorian_months[last_day.month]

            if first_day.month == last_day.month:
                return f"{first_name} {first_day.year}"
            if first_day.year == last_day.year:
                return f"{first_name} - {last_name} {first_day.year}"
            return (
                f"{first_name} {first_day.year} - "
                f"{last_name} {last_day.year}"
            )

        @staticmethod
        def get_month_length(year, month):
            for day in (31, 30, 29):
                try:
                    jdatetime.date(year, month, day)
                    return day
                except ValueError:
                    continue
            return 29

        def close_calendar(self, event=None):
            if (self.calendar_window is not None and
                    self.calendar_window.winfo_exists()):
                self.calendar_window.destroy()
            self.calendar_window = None
            
        def close_widget(self, event=None):
            self.close_calendar()
            if hasattr(self, "tray_icon"):
                self.tray_icon.stop()
            self.root.destroy()
            self.unload_bundled_font()

        def hide_widget(self, event=None):
            self.close_calendar()
            self.root.withdraw()

    if __name__ == "__main__":
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        PersianDateWidget()

except Exception as e:
    print("Error:", e)
    traceback.print_exc()
    input("Press Enter to exit...")
