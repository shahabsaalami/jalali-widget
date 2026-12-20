import datetime
from functools import lru_cache
import json
import math
import msvcrt
import os
import subprocess
import sys
import threading
import urllib.request
import winreg

import jdatetime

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
    "window": "#081522",
    "surface": "#101f31",
    "surface_alt": "#182b40",
    "surface_high": "#213a54",
    "day": "#101f31",
    "day_adjacent": "#101f31",
    "grid": "#344d66",
    "outline": "#263d55",
    "text": "#f2f6fb",
    "muted": "#9db0c4",
    "accent": "#6da9f7",
    "accent_border": "#6da9f7",
    "today": "#f4c96b",
    "holiday": "#f08c9c",
    "event": "#72d3b1",
}
CALENDAR_WINDOW_WIDTH = 412
CALENDAR_WEEK_COUNT = 6
CALENDAR_CELL_HEIGHT = 40

def to_persian_digits(value):
    return str(value).translate(PERSIAN_DIGIT_MAP)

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


import datetime
import json
import msvcrt
import os
import subprocess
import sys
import threading
import urllib.request
import winreg

from PySide6.QtCore import QPoint, QRect, QRectF, Qt, QTimer, QObject, Signal
from PySide6.QtGui import (
    QAction, QColor, QFont, QFontDatabase, QIcon, QLinearGradient, QPainter, QPen
)
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon, QWidget


CALENDAR_COLORS.update({
    "window": "#07111d",
    "surface": "#101f31",
    "surface_alt": "#172b40",
    "surface_high": "#203a54",
    "outline": "#2b425b",
    "text": "#f3f6fb",
    "muted": "#9badc1",
    "accent": "#66a8f5",
    "accent_border": "#86bdff",
    "today": "#edc66e",
    "holiday": "#ef8395",
    "event": "#70d2b2",
})


class CalendarUpdateBridge(QObject):
    updated = Signal(object)


class FloatingDateWindow(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.setWindowTitle("تاریخ امروز")
        self.setWindowFlags(
            Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._drag_offset = None
        self._drag_start = None
        self._did_drag = False
        self.resize(176, 44)
        self.setToolTip("برای باز کردن تقویم کلیک کنید")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        bounds = QRectF(2, 2, self.width() - 4, self.height() - 4)
        for inset, alpha in ((0, 42), (1, 25), (2, 12)):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, alpha))
            painter.drawRoundedRect(
                bounds.adjusted(-inset, -inset, inset, inset), 12 + inset, 12 + inset
            )
        painter.setPen(QPen(QColor(CALENDAR_COLORS["outline"]), 1))
        painter.setBrush(QColor(CALENDAR_COLORS["surface"]))
        painter.drawRoundedRect(bounds, 11, 11)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(CALENDAR_COLORS["event"]))
        painter.drawEllipse(QRectF(self.width() - 19, 18, 6, 6))
        painter.setFont(self.owner.ui_font(10.5, QFont.Weight.DemiBold))
        painter.setPen(QColor(CALENDAR_COLORS["text"]))
        painter.drawText(
            QRectF(12, 4, self.width() - 35, self.height() - 8),
            int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
            get_persian_date(),
        )

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.owner.hide_widget()
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start = event.globalPosition().toPoint()
            self._drag_offset = self._drag_start - self.frameGeometry().topLeft()
            self._did_drag = False
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None:
            current = event.globalPosition().toPoint()
            if (current - self._drag_start).manhattanLength() > QApplication.startDragDistance():
                self._did_drag = True
            self.move(current - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if not self._did_drag:
                self.owner.toggle_calendar()
            self._drag_offset = None
            self._drag_start = None
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def closeEvent(self, event):
        event.ignore()
        self.owner.hide_widget()


class PersianDateWidget(QObject):
    def __init__(self):
        super().__init__()
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        self.app = QApplication.instance() or QApplication(sys.argv)
        self.app.setApplicationName("Jalali Date Widget")
        self.app.setQuitOnLastWindowClosed(False)
        self.app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.font_family = self.load_font()
        self._font_family = self.font_family
        self.app.setFont(self.ui_font(10))
        self.calendar_data = self.load_calendar_data()
        self.show_gregorian = False
        self.start_with_windows = self.is_autostart_enabled()
        self.calendar_window = None
        self._updates = CalendarUpdateBridge()
        self._updates.updated.connect(self.on_calendar_data_updated)
        self.main_window = FloatingDateWindow(self)
        screen = QApplication.primaryScreen().availableGeometry()
        self.main_window.move(
            screen.right() - self.main_window.width() - 20,
            screen.bottom() - self.main_window.height() - 18,
        )
        self.create_tray_icon()
        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(self.main_window.update)
        self._clock_timer.start(60_000)
        self._midnight_timer = QTimer(self)
        self._midnight_timer.setSingleShot(True)
        self._midnight_timer.timeout.connect(self.run_scheduled_calendar_refresh)
        self.schedule_daily_calendar_refresh()
        self.main_window.show()
        self.refresh_calendar_data_async()

    def run(self):
        return self.app.exec()

    def ui_font(self, size=10, weight=QFont.Weight.Normal):
        font = QFont(self.font_family)
        font.setPointSizeF(size)
        font.setWeight(weight)
        return font

    def load_font(self):
        path = get_asset_path(os.path.join("assets", "fonts", "Vazirmatn-FD-Medium.ttf"))
        if os.path.isfile(path):
            font_id = QFontDatabase.addApplicationFont(path)
            families = QFontDatabase.applicationFontFamilies(font_id)
            if families:
                return families[0]
        return "Segoe UI"

    @staticmethod
    def is_valid_calendar_data(data):
        if (not isinstance(data, dict) or data.get("schema_version") != 3
                or not isinstance(data.get("events"), list) or not data["events"]):
            return False
        return all(
            isinstance(event, dict) and isinstance(event.get("title"), str)
            and bool(event.get("title")) and isinstance(event.get("is_holiday"), bool)
            and isinstance(event.get("date_rule"), dict)
            and event["date_rule"].get("calendar") in {"jalali", "gregorian", "hijri_qamari"}
            and isinstance(event["date_rule"].get("month"), int)
            and 1 <= event["date_rule"]["month"] <= 12
            and isinstance(event["date_rule"].get("day"), int)
            and 1 <= event["date_rule"]["day"] <= 31
            for event in data["events"]
        )

    @staticmethod
    def get_calendar_cache_path():
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "JalaliDateWidget", CALENDAR_DATA_FILENAME)

    def load_calendar_data(self):
        for path in (self.get_calendar_cache_path(), get_asset_path(CALENDAR_DATA_FILENAME)):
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

        def fetch():
            try:
                request = urllib.request.Request(
                    CALENDAR_DATA_URL, headers={"User-Agent": "JalaliDateWidget/2.0"}
                )
                with urllib.request.urlopen(request, timeout=8) as response:
                    raw = response.read(4_000_001)
                if len(raw) > 4_000_000:
                    return
                data = json.loads(raw.decode("utf-8"))
                if not self.is_valid_calendar_data(data):
                    return
                if data.get("source_checked_on", "") < self.calendar_data.get("source_checked_on", ""):
                    return
                self.save_calendar_cache(data)
                self._updates.updated.emit(data)
            except Exception:
                return

        threading.Thread(target=fetch, name="calendar-data-refresh", daemon=True).start()

    def claim_calendar_refresh_for_today(self):
        marker = f"{self.get_calendar_cache_path()}.refresh-date"
        lock_path = f"{marker}.lock"
        today = datetime.date.today().isoformat()
        try:
            os.makedirs(os.path.dirname(marker), exist_ok=True)
            with open(lock_path, "a+b") as lock_file:
                if os.path.getsize(lock_path) == 0:
                    lock_file.write(b"\0")
                    lock_file.flush()
                lock_file.seek(0)
                try:
                    msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
                except OSError:
                    return False
                try:
                    try:
                        with open(marker, "r", encoding="utf-8") as marker_file:
                            if marker_file.read().strip() == today:
                                return False
                    except OSError:
                        pass
                    temporary = f"{marker}.tmp"
                    with open(temporary, "w", encoding="utf-8") as marker_file:
                        marker_file.write(today)
                    os.replace(temporary, marker)
                    return True
                finally:
                    lock_file.seek(0)
                    msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            return False

    def schedule_daily_calendar_refresh(self):
        now = datetime.datetime.now()
        tomorrow = now.date() + datetime.timedelta(days=1)
        midnight = datetime.datetime.combine(tomorrow, datetime.time.min)
        delay = max(1000, int((midnight - now).total_seconds() * 1000))
        self._midnight_timer.start(delay)

    def run_scheduled_calendar_refresh(self):
        self.refresh_calendar_data_async()
        self.schedule_daily_calendar_refresh()

    def save_calendar_cache(self, data):
        path = self.get_calendar_cache_path()
        temporary = f"{path}.tmp"
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(temporary, "w", encoding="utf-8") as cache_file:
                json.dump(data, cache_file, ensure_ascii=False)
            os.replace(temporary, path)
        except OSError:
            return

    def on_calendar_data_updated(self, data):
        self.calendar_data = data
        if self.calendar_window is not None:
            self.calendar_window.refresh_layout()

    def get_events_for_date(self, selected_date):
        gregorian = selected_date.togregorian()
        _, hijri_month, hijri_day = gregorian_to_hijri(gregorian)
        matches = []
        for event in self.calendar_data.get("events", []):
            rule = event.get("date_rule", {})
            calendar = rule.get("calendar")
            if calendar == "jalali":
                matched = selected_date.month == rule.get("month") and selected_date.day == rule.get("day")
            elif calendar == "gregorian":
                matched = gregorian.month == rule.get("month") and gregorian.day == rule.get("day")
            elif calendar == "hijri_qamari":
                matched = hijri_month == rule.get("month") and hijri_day == rule.get("day")
            else:
                matched = False
            if matched:
                matches.append({
                    "title": event["title"],
                    "is_holiday": event["is_holiday"],
                    "is_recurring": True,
                    "is_lunar_calculated": calendar == "hijri_qamari",
                })
        return matches

    def create_tray_icon(self):
        icon_path = get_asset_path(os.path.join("assets", "khayyam-icon.png"))
        self.tray = QSystemTrayIcon(QIcon(icon_path), self.app)
        self.tray.setToolTip("تاریخ امروز")
        menu = QMenu()
        menu.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        menu.setFont(self.ui_font(10))
        menu.setStyleSheet(
            "QMenu { background:#172b40; color:#f3f6fb; border:1px solid #2b425b; padding:6px; }"
            "QMenu::item { padding:7px 22px; border-radius:6px; }"
            "QMenu::item:selected { background:#203a54; }"
        )
        show_action = QAction("نمایش ویجت", menu)
        show_action.triggered.connect(self.show_widget)
        menu.addAction(show_action)
        quit_action = QAction("خروج", menu)
        quit_action.triggered.connect(self.close_widget)
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.on_tray_activated)
        self.tray.show()

    def on_tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger,
                      QSystemTrayIcon.ActivationReason.DoubleClick):
            self.show_widget()

    def show_widget(self, checked=False):
        self.main_window.show()
        self.main_window.raise_()
        self.main_window.activateWindow()

    def hide_widget(self):
        self.close_calendar()
        self.main_window.hide()

    def close_widget(self, checked=False):
        self.close_calendar()
        self.tray.hide()
        self.app.quit()

    def toggle_calendar(self):
        if self.calendar_window is not None:
            self.close_calendar()
            return
        self.calendar_window = CalendarWindow(self, jdatetime.date.today())
        self.calendar_window.show()
        self.calendar_window.raise_()
        self.calendar_window.activateWindow()

    def close_calendar(self):
        if self.calendar_window is not None:
            window = self.calendar_window
            self.calendar_window = None
            window.close()

    @staticmethod
    def get_startup_command():
        parts = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, os.path.abspath(__file__)]
        return subprocess.list2cmdline(parts)

    @staticmethod
    def is_autostart_enabled():
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTOSTART_REGISTRY_PATH) as key:
                winreg.QueryValueEx(key, AUTOSTART_VALUE_NAME)
            return True
        except FileNotFoundError:
            return False

    def set_autostart(self, enabled):
        try:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, AUTOSTART_REGISTRY_PATH) as key:
                if enabled:
                    winreg.SetValueEx(key, AUTOSTART_VALUE_NAME, 0, winreg.REG_SZ, self.get_startup_command())
                else:
                    try:
                        winreg.DeleteValue(key, AUTOSTART_VALUE_NAME)
                    except FileNotFoundError:
                        pass
                self.start_with_windows = bool(enabled)
        except OSError as error:
            self.start_with_windows = self.is_autostart_enabled()
            QMessageBox.critical(
                self.calendar_window, "خطا", f"تنظیم اجرای خودکار ذخیره نشد:\n{error}"
            )
        if self.calendar_window is not None:
            self.calendar_window.update()


    @staticmethod
    def format_selected_date(date):
        weekday = weekdays_fa[date.strftime("%A")]
        persian = to_persian_digits(
            f"{weekday} {date.day} {months_fa[date.month]} {date.year}"
        )
        gregorian = date.togregorian()
        gregorian_text = to_persian_digits(
            f"{gregorian.day} {gregorian_months[gregorian.month]} {gregorian.year}"
        )
        return f"{persian}\n{gregorian_text}"

    @staticmethod
    def shift_month(year, month, offset):
        index = year * 12 + month - 1 + offset
        return divmod(index, 12)[0], divmod(index, 12)[1] + 1

    @staticmethod
    def get_gregorian_month_range(year, month):
        first = jdatetime.date(year, month, 1).togregorian()
        last = jdatetime.date(
            year, month, PersianDateWidget.get_month_length(year, month)
        ).togregorian()
        first_name, last_name = gregorian_months[first.month], gregorian_months[last.month]
        if first.month == last.month:
            return f"{first_name} {first.year}"
        if first.year == last.year:
            return f"{first_name} - {last_name} {first.year}"
        return f"{first_name} {first.year} - {last_name} {last.year}"

    @staticmethod
    def get_month_length(year, month):
        for day in (31, 30, 29):
            try:
                jdatetime.date(year, month, day)
                return day
            except ValueError:
                continue
        return 29

class CalendarWindow(QWidget):
    WIDTH = 412
    GRID_TOP = 150
    GRID_LEFT = 18
    GRID_WIDTH = 376
    ROW_HEIGHT = 40
    DETAILS_TOP = 398

    def __init__(self, owner, initial_date):
        super().__init__()
        self.owner = owner
        self.displayed_year = initial_date.year
        self.displayed_month = initial_date.month
        self.selected_date = initial_date
        self.year_picker_open = False
        self.hover_position = QPoint(-1, -1)
        self._day_targets = []
        self._event_rows = []
        self._details_height = 92
        self.setWindowTitle("تقویم شمسی")
        self.setWindowFlags(
            Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setMouseTracking(True)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.refresh_layout()

    def ui_font(self, size=10, weight=QFont.Weight.Normal):
        return self.owner.ui_font(size, weight)

    def refresh_layout(self):
        self._calculate_day_items()
        self._calculate_event_rows()
        self.setFixedSize(self.WIDTH, self.DETAILS_TOP + self._details_height + 12)
        self.reposition()
        self.update()

    def reposition(self):
        screen = QApplication.screenAt(self.owner.main_window.frameGeometry().center())
        screen = screen or QApplication.primaryScreen()
        available = screen.availableGeometry()
        anchor = self.owner.main_window.frameGeometry()
        x = max(
            available.left() + 8,
            min(anchor.right() - self.width() + 1, available.right() - self.width() - 7),
        )
        y = anchor.top() - self.height() - 8
        if y < available.top() + 8:
            y = anchor.bottom() + 8
        y = max(available.top() + 8, min(y, available.bottom() - self.height() - 7))
        self.move(x, y)

    @staticmethod
    def month_length(year, month):
        return PersianDateWidget.get_month_length(year, month)

    def _calculate_day_items(self):
        today = jdatetime.date.today()
        first = jdatetime.date(self.displayed_year, self.displayed_month, 1)
        start_column = weekday_columns[first.strftime("%A")]
        length = self.month_length(self.displayed_year, self.displayed_month)
        py, pm = PersianDateWidget.shift_month(self.displayed_year, self.displayed_month, -1)
        ny, nm = PersianDateWidget.shift_month(self.displayed_year, self.displayed_month, 1)
        prev_length = self.month_length(py, pm) if py > 0 else 0
        cell_width = self.GRID_WIDTH / 7
        self._day_targets = []
        for pos in range(CALENDAR_WEEK_COUNT * 7):
            day = pos - start_column + 1
            current = 1 <= day <= length
            if day < 1:
                if py < 1:
                    continue
                date = jdatetime.date(py, pm, prev_length + day)
            elif day > length:
                date = jdatetime.date(ny, nm, day - length)
            else:
                date = jdatetime.date(self.displayed_year, self.displayed_month, day)
            row = pos // 7
            col = 6 - (pos % 7)
            cell = QRectF(
                self.GRID_LEFT + col * cell_width,
                self.GRID_TOP + row * self.ROW_HEIGHT,
                cell_width,
                self.ROW_HEIGHT,
            )
            events = self.owner.get_events_for_date(date)
            self._day_targets.append({
                "date": date,
                "cell": cell,
                "current": current,
                "today": date == today,
                "selected": date == self.selected_date,
                "friday": date.strftime("%A") == "Friday",
                "events": events,
                "holiday": any(item.get("is_holiday") for item in events),
            })

    def _calculate_event_rows(self):
        from PySide6.QtGui import QFontMetrics

        events = self.owner.get_events_for_date(self.selected_date)
        metrics = QFontMetrics(self.ui_font(9))
        available = self.GRID_WIDTH - 34
        self._event_rows = []
        for item in events:
            bounds = metrics.boundingRect(
                QRect(0, 0, available, 400),
                int(Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignRight),
                item.get("title", ""),
            )
            self._event_rows.append((item, max(22, min(58, bounds.height() + 4))))
        if self._event_rows:
            self._details_height = 16 + 24 + (18 if self.owner.show_gregorian else 0) + 6
            self._details_height += 22 + sum(height for _, height in self._event_rows) + 10
        else:
            self._details_height = 16 + 26 + (18 if self.owner.show_gregorian else 0) + 8 + 22 + 12

    def _header_rects(self):
        return {
            "close": QRectF(18, 18, 36, 36),
            "forward": QRectF(60, 18, 36, 36),
            "title": QRectF(101, 18, 207, 36),
            "back": QRectF(314, 18, 36, 36),
            "settings": QRectF(358, 18, 36, 36),
        }

    def _year_picker_rects(self):
        panel = QRectF(66, 104, 280, 318)
        close = QRectF(panel.left() + 10, panel.top() + 10, 30, 30)
        grid_left = panel.left() + 16
        grid_top = panel.top() + 82
        buttons = []
        first = max(1, self.displayed_year - 10)
        last = min(3000, self.displayed_year + 10)
        for index, year in enumerate(range(first, last + 1)):
            row = index // 3
            col = 2 - (index % 3)
            buttons.append((
                year,
                QRectF(grid_left + col * 83, grid_top + row * 36, 76, 30),
            ))
        return panel, close, buttons, first, last

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        outer = QRectF(3, 3, self.width() - 6, self.height() - 6)
        for inset, alpha in ((0, 40), (1, 25), (2, 13), (3, 7)):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, alpha))
            painter.drawRoundedRect(
                outer.adjusted(-inset, -inset, inset, inset), 23 + inset, 23 + inset
            )
        gradient = QLinearGradient(0, 2, self.width(), self.height())
        gradient.setColorAt(0, QColor("#12243a"))
        gradient.setColorAt(1, QColor(CALENDAR_COLORS["surface"]))
        painter.setPen(QPen(QColor(CALENDAR_COLORS["outline"]), 1))
        painter.setBrush(gradient)
        painter.drawRoundedRect(outer, 22, 22)
        self._paint_header(painter)
        self._paint_meta(painter)
        self._paint_weekdays(painter)
        self._paint_days(painter)
        self._paint_details(painter)
        if self.year_picker_open:
            self._paint_year_picker(painter)

    def _draw_text(self, painter, rect, text, color, size=10, weight=QFont.Weight.Normal,
                   alignment=None, wrap=False):
        painter.setFont(self.ui_font(size, weight))
        painter.setPen(QColor(color))
        if alignment is None:
            alignment = (
                Qt.AlignmentFlag.AlignRight
                | Qt.AlignmentFlag.AlignVCenter
                | Qt.AlignmentFlag.AlignAbsolute
            )
        if wrap:
            alignment |= Qt.TextFlag.TextWordWrap
        painter.drawText(rect, int(alignment), str(text))

    def _draw_control(self, painter, rect, icon, close=False):
        if rect.contains(self.hover_position):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(CALENDAR_COLORS["surface_high"]))
            painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 10, 10)
        color = CALENDAR_COLORS["muted"] if close else CALENDAR_COLORS["text"]
        painter.setPen(QPen(
            QColor(color), 1.8, Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin,
        ))
        x, y = rect.center().x(), rect.center().y()
        if icon == "close":
            painter.drawLine(QPoint(int(x - 3), int(y - 3)), QPoint(int(x + 3), int(y + 3)))
            painter.drawLine(QPoint(int(x + 3), int(y - 3)), QPoint(int(x - 3), int(y + 3)))
        elif icon in ("left", "right"):
            direction = -1 if icon == "left" else 1
            painter.drawLine(QPoint(int(x + direction * 3), int(y - 5)), QPoint(int(x - direction * 3), int(y)))
            painter.drawLine(QPoint(int(x - direction * 3), int(y)), QPoint(int(x + direction * 3), int(y + 5)))
        elif icon == "gear":
            from math import cos, radians, sin
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QRectF(x - 6, y - 6, 12, 12))
            painter.drawEllipse(QRectF(x - 2, y - 2, 4, 4))
            for angle in range(0, 360, 45):
                a = radians(angle)
                painter.drawLine(
                    QPoint(int(x + cos(a) * 7), int(y + sin(a) * 7)),
                    QPoint(int(x + cos(a) * 9), int(y + sin(a) * 9)),
                )

    def _paint_header(self, painter):
        rects = self._header_rects()
        self._draw_control(painter, rects["close"], "close", close=True)
        self._draw_control(painter, rects["forward"], "left")
        self._draw_control(painter, rects["back"], "right")
        self._draw_control(painter, rects["settings"], "gear")
        title = f"{months_fa[self.displayed_month]} {to_persian_digits(self.displayed_year)}"
        self._draw_text(
            painter, rects["title"], title, CALENDAR_COLORS["text"], 14,
            QFont.Weight.DemiBold, Qt.AlignmentFlag.AlignCenter,
        )
        x = rects["title"].right() - 18
        painter.setPen(QPen(QColor(CALENDAR_COLORS["muted"]), 1.4))
        painter.drawLine(QPoint(int(x - 3), 34), QPoint(int(x), 37))
        painter.drawLine(QPoint(int(x), 37), QPoint(int(x + 3), 34))

    def _paint_meta(self, painter):
        today = QRectF(18, 68, 72, 27)
        fill = CALENDAR_COLORS["surface_high"] if today.contains(self.hover_position) else CALENDAR_COLORS["surface_alt"]
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(fill))
        painter.drawRoundedRect(today, 8, 8)
        self._draw_text(
            painter, today, "امروز", CALENDAR_COLORS["accent_border"], 9,
            QFont.Weight.DemiBold, Qt.AlignmentFlag.AlignCenter,
        )
        if self.owner.show_gregorian:
            text = self.owner.get_gregorian_month_range(self.displayed_year, self.displayed_month)
            self._draw_text(
                painter, QRectF(105, 68, 273, 27), to_persian_digits(text),
                CALENDAR_COLORS["muted"], 9,
            )
        painter.setPen(QPen(QColor(CALENDAR_COLORS["outline"]), 1))
        painter.drawLine(QPoint(18, 109), QPoint(self.WIDTH - 18, 109))

    def _paint_weekdays(self, painter):
        labels = ["ش", "ی", "د", "س", "چ", "پ", "ج"]
        width = self.GRID_WIDTH / 7
        for index, label in enumerate(labels):
            col = 6 - index
            rect = QRectF(self.GRID_LEFT + col * width, 118, width, 28)
            color = CALENDAR_COLORS["holiday"] if index == 6 else CALENDAR_COLORS["text"]
            self._draw_text(
                painter, rect, label, color, 10, QFont.Weight.DemiBold,
                Qt.AlignmentFlag.AlignCenter,
            )

    def _paint_days(self, painter):
        show_gregorian = self.owner.show_gregorian
        for item in self._day_targets:
            date = item["date"]
            cell = item["cell"]
            current = item["current"]
            selected = item["selected"]
            today = item["today"]
            events = item["events"]
            center_x = cell.center().x()

            if current and cell.contains(self.hover_position):
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(CALENDAR_COLORS["surface_high"]))
                painter.drawRoundedRect(cell.adjusted(3, 2, -3, -2), 11, 11)

            circle_y = cell.top() + (3 if show_gregorian else 7)
            circle = QRectF(center_x - 13, circle_y, 26, 26)
            if selected:
                fill = QLinearGradient(circle.topLeft(), circle.bottomRight())
                fill.setColorAt(0, QColor("#7db7ff"))
                fill.setColorAt(1, QColor("#4f91e9"))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(fill)
                painter.drawEllipse(circle)
            elif today:
                painter.setPen(QPen(QColor(CALENDAR_COLORS["today"]), 1.2))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(circle)

            foreground = (
                CALENDAR_COLORS["muted"] if not current
                else CALENDAR_COLORS["text"] if selected
                else CALENDAR_COLORS["today"] if today
                else CALENDAR_COLORS["holiday"] if item["holiday"] or item["friday"]
                else CALENDAR_COLORS["text"]
            )
            self._draw_text(
                painter,
                QRectF(center_x - 22, cell.top() + (4 if show_gregorian else 7), 44, 24),
                to_persian_digits(date.day),
                foreground,
                11.5 if show_gregorian else 12,
                QFont.Weight.DemiBold,
                Qt.AlignmentFlag.AlignCenter,
            )
            if show_gregorian:
                self._draw_text(
                    painter,
                    QRectF(center_x - 20, cell.top() + 23, 40, 12),
                    to_persian_digits(date.togregorian().day),
                    CALENDAR_COLORS["muted"] if current else "#59718a",
                    7.2,
                    alignment=Qt.AlignmentFlag.AlignCenter,
                )
            if events and current:
                color = CALENDAR_COLORS["holiday"] if item["holiday"] else CALENDAR_COLORS["event"]
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(color))
                painter.drawEllipse(QRectF(center_x - 2.5, cell.bottom() - 8, 5, 5))

    def _paint_details(self, painter):
        box = QRectF(18, self.DETAILS_TOP, self.GRID_WIDTH, self._details_height)
        gradient = QLinearGradient(box.topLeft(), box.bottomRight())
        gradient.setColorAt(0, QColor("#192e44"))
        gradient.setColorAt(1, QColor(CALENDAR_COLORS["surface_alt"]))
        painter.setPen(QPen(QColor(CALENDAR_COLORS["outline"]), 1))
        painter.setBrush(gradient)
        painter.drawRoundedRect(box, 13, 13)

        parts = self.owner.format_selected_date(self.selected_date).splitlines()
        y = box.top() + 9
        self._draw_text(
            painter, QRectF(box.left() + 12, y, box.width() - 24, 24), parts[0],
            CALENDAR_COLORS["text"], 11.5, QFont.Weight.DemiBold,
        )
        y += 24
        if self.owner.show_gregorian and len(parts) > 1:
            self._draw_text(
                painter, QRectF(box.left() + 12, y, box.width() - 24, 18), parts[1],
                CALENDAR_COLORS["muted"], 8.5,
            )
            y += 18

        right = box.right() - 13
        if not self._event_rows:
            y += 7
            self._draw_text(
                painter, QRectF(box.left() + 12, y, box.width() - 24, 22),
                "برای این روز مناسبتی ثبت نشده", CALENDAR_COLORS["muted"], 8.8,
            )
            return

        y += 4
        holiday = any(event.get("is_holiday") for event, _ in self._event_rows)
        status_color = CALENDAR_COLORS["holiday"] if holiday else CALENDAR_COLORS["event"]
        badge = QRectF(right - 74, y, 74, 22)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#102235"))
        painter.drawRoundedRect(badge, 6, 6)
        self._draw_text(
            painter, badge, "تعطیل رسمی" if holiday else "مناسبت",
            status_color, 8.5, QFont.Weight.DemiBold, Qt.AlignmentFlag.AlignCenter,
        )
        y += 24
        for event, row_height in self._event_rows:
            color = CALENDAR_COLORS["holiday"] if event.get("is_holiday") else CALENDAR_COLORS["event"]
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))
            painter.drawEllipse(QRectF(right - 5, y + row_height / 2 - 2.5, 5, 5))
            self._draw_text(
                painter,
                QRectF(box.left() + 12, y, box.width() - 31, row_height),
                event.get("title", ""),
                CALENDAR_COLORS["text"],
                8.8,
                alignment=(
                    Qt.AlignmentFlag.AlignRight
                    | Qt.AlignmentFlag.AlignVCenter
                    | Qt.AlignmentFlag.AlignAbsolute
                ),
                wrap=True,
            )
            y += row_height

    def _paint_year_picker(self, painter):
        card = QRectF(3, 3, self.width() - 6, self.height() - 6)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(4, 9, 16, 196))
        painter.drawRoundedRect(card, 22, 22)
        panel, close, buttons, first, last = self._year_picker_rects()
        gradient = QLinearGradient(panel.topLeft(), panel.bottomRight())
        gradient.setColorAt(0, QColor("#1a3048"))
        gradient.setColorAt(1, QColor("#14263a"))
        painter.setPen(QPen(QColor("#3a536f"), 1))
        painter.setBrush(gradient)
        painter.drawRoundedRect(panel, 15, 15)
        self._draw_text(
            painter, QRectF(panel.left() + 46, panel.top() + 8, panel.width() - 60, 34),
            "انتخاب سال", CALENDAR_COLORS["text"], 11, QFont.Weight.DemiBold,
        )
        self._draw_text(
            painter, QRectF(panel.left() + 15, panel.top() + 42, panel.width() - 30, 24),
            f"{to_persian_digits(first)} تا {to_persian_digits(last)}",
            CALENDAR_COLORS["muted"], 8.5,
        )
        painter.setPen(QPen(QColor(CALENDAR_COLORS["muted"]), 1.6))
        painter.drawLine(
            QPoint(int(close.center().x() - 3), int(close.center().y() - 3)),
            QPoint(int(close.center().x() + 3), int(close.center().y() + 3)),
        )
        painter.drawLine(
            QPoint(int(close.center().x() + 3), int(close.center().y() - 3)),
            QPoint(int(close.center().x() - 3), int(close.center().y() + 3)),
        )
        for year, rect in buttons:
            current = year == self.displayed_year
            hovered = rect.contains(self.hover_position)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(
                CALENDAR_COLORS["accent"] if current
                else CALENDAR_COLORS["surface_high"] if hovered
                else "#20364c"
            ))
            painter.drawRoundedRect(rect, 7, 7)
            self._draw_text(
                painter, rect, to_persian_digits(year), CALENDAR_COLORS["text"],
                9, QFont.Weight.DemiBold if current else QFont.Weight.Normal,
                Qt.AlignmentFlag.AlignCenter,
            )
    def mouseMoveEvent(self, event):
        self.hover_position = event.position().toPoint()
        self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self.hover_position = QPoint(-1, -1)
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        point = event.position().toPoint()
        if event.button() == Qt.MouseButton.RightButton:
            self.owner.close_calendar()
            event.accept()
            return
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        if self.year_picker_open:
            panel, close, buttons, _, _ = self._year_picker_rects()
            if close.contains(point) or not panel.contains(point):
                self.year_picker_open = False
                self.update()
                event.accept()
                return
            for year, rect in buttons:
                if rect.contains(point):
                    self.choose_year(year)
                    event.accept()
                    return
            event.accept()
            return

        rects = self._header_rects()
        if rects["close"].contains(point):
            self.owner.close_calendar()
        elif rects["forward"].contains(point):
            self.change_month(1)
        elif rects["back"].contains(point):
            self.change_month(-1)
        elif rects["title"].contains(point):
            self.year_picker_open = True
            self.update()
        elif rects["settings"].contains(point):
            self.show_settings_menu()
        elif QRectF(18, 68, 72, 27).contains(point):
            self.go_to_today()
        else:
            for item in self._day_targets:
                if item["cell"].contains(point) and item["current"]:
                    self.select_calendar_date(item["date"])
                    break
        event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if self.year_picker_open:
                self.year_picker_open = False
                self.update()
            else:
                self.owner.close_calendar()
            event.accept()
            return
        super().keyPressEvent(event)

    def show_settings_menu(self):
        menu = QMenu(self)
        menu.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        menu.setFont(self.ui_font(9.5))
        menu.setStyleSheet(
            "QMenu { background:#172b40; color:#f3f6fb; border:1px solid #2b425b; padding:6px; }"
            "QMenu::item { padding:8px 26px; border-radius:7px; }"
            "QMenu::item:selected { background:#203a54; }"
            "QMenu::separator { height:1px; background:#304961; margin:4px 8px; }"
        )
        gregorian = QAction("نمایش تاریخ میلادی", menu)
        gregorian.setCheckable(True)
        gregorian.setChecked(self.owner.show_gregorian)
        gregorian.toggled.connect(self.set_gregorian_display)
        menu.addAction(gregorian)
        startup = QAction("اجرا با شروع ویندوز", menu)
        startup.setCheckable(True)
        startup.setChecked(self.owner.start_with_windows)
        startup.toggled.connect(self.owner.set_autostart)
        menu.addAction(startup)
        point = self.mapToGlobal(self._header_rects()["settings"].bottomRight().toPoint())
        menu.exec(point)
    def set_gregorian_display(self, enabled):
        self.owner.show_gregorian = bool(enabled)
        self.refresh_layout()

    def go_to_today(self):
        today = jdatetime.date.today()
        self.displayed_year, self.displayed_month = today.year, today.month
        self.selected_date = today
        self.year_picker_open = False
        self.refresh_layout()

    def change_month(self, offset):
        day = self.selected_date.day if self.selected_date else 1
        self.displayed_year, self.displayed_month = PersianDateWidget.shift_month(
            self.displayed_year, self.displayed_month, offset
        )
        day = min(day, self.month_length(self.displayed_year, self.displayed_month))
        self.selected_date = jdatetime.date(self.displayed_year, self.displayed_month, day)
        self.year_picker_open = False
        self.refresh_layout()

    def choose_year(self, year):
        self.year_picker_open = False
        if year == self.displayed_year:
            self.update()
            return
        day = min(
            self.selected_date.day if self.selected_date else 1,
            self.month_length(year, self.displayed_month),
        )
        self.displayed_year = year
        self.selected_date = jdatetime.date(year, self.displayed_month, day)
        self.refresh_layout()

    def select_calendar_date(self, date):
        self.displayed_year, self.displayed_month = date.year, date.month
        self.selected_date = date
        self.year_picker_open = False
        self.refresh_layout()

    def closeEvent(self, event):
        if self.owner.calendar_window is self:
            self.owner.calendar_window = None
        event.accept()


def main():
    widget = PersianDateWidget()
    return widget.run()


if __name__ == "__main__":
    main()
