using System;
using System.Globalization;

namespace JalaliWidget
{
    internal sealed class JalaliDate
    {
        public JalaliDate(int year, int month, int day)
        {
            Year = year;
            Month = month;
            Day = day;
        }

        public int Year { get; private set; }
        public int Month { get; private set; }
        public int Day { get; private set; }
    }

    internal static class CalendarEngine
    {
        private static readonly PersianCalendar PersianCalendar = new PersianCalendar();

        private static readonly string[] MonthNames = new string[]
        {
            "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
            "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"
        };

        private static readonly string[] WeekdayNames = new string[]
        {
            "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه"
        };

        public static string GetMonthName(int month)
        {
            if (month < 1 || month > MonthNames.Length)
            {
                return String.Empty;
            }

            return MonthNames[month - 1];
        }

        public static string GetWeekdayName(DateTime date)
        {
            return WeekdayNames[(int)date.DayOfWeek];
        }

        public static JalaliDate FromGregorian(DateTime date)
        {
            return new JalaliDate(
                PersianCalendar.GetYear(date),
                PersianCalendar.GetMonth(date),
                PersianCalendar.GetDayOfMonth(date));
        }

        public static DateTime ToGregorian(int year, int month, int day)
        {
            return PersianCalendar.ToDateTime(year, month, day, 0, 0, 0, 0);
        }

        public static int GetDaysInMonth(int year, int month)
        {
            return PersianCalendar.GetDaysInMonth(year, month);
        }

        public static int GetSaturdayFirstOffset(DateTime firstDay)
        {
            return ((int)firstDay.DayOfWeek + 1) % 7;
        }

        public static string FormatJalaliDate(DateTime date)
        {
            JalaliDate jalali = FromGregorian(date);
            return ToPersianDigits(jalali.Day.ToString(CultureInfo.InvariantCulture)) + " " +
                GetMonthName(jalali.Month) + " " +
                ToPersianDigits(jalali.Year.ToString(CultureInfo.InvariantCulture));
        }

        public static string FormatGregorianDate(DateTime date)
        {
            return ToPersianDigits(date.ToString("yyyy/MM/dd", CultureInfo.InvariantCulture));
        }

        public static string ToPersianDigits(string value)
        {
            if (String.IsNullOrEmpty(value))
            {
                return value;
            }

            char[] digits = value.ToCharArray();
            for (int index = 0; index < digits.Length; index++)
            {
                if (digits[index] >= '0' && digits[index] <= '9')
                {
                    digits[index] = (char)('۰' + (digits[index] - '0'));
                }
            }

            return new String(digits);
        }
    }
}
