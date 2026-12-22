using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Web.Script.Serialization;

namespace JalaliWidget
{
    internal sealed class CalendarEventItem
    {
        public string Title { get; set; }
        public bool IsHoliday { get; set; }
        public string Calendar { get; set; }
        public int Month { get; set; }
        public int Day { get; set; }
    }

    internal sealed class CalendarEventCatalog
    {
        private readonly List<CalendarEventItem> _events;
        private readonly HijriCalendar _hijriCalendar;

        public CalendarEventCatalog(Stream dataStream)
        {
            _events = Load(dataStream);
            _hijriCalendar = new HijriCalendar();
        }

        public IList<CalendarEventItem> GetEvents(DateTime date)
        {
            JalaliDate jalali = CalendarEngine.FromGregorian(date);
            int hijriMonth = _hijriCalendar.GetMonth(date);
            int hijriDay = _hijriCalendar.GetDayOfMonth(date);

            return _events.Where(delegate(CalendarEventItem item)
            {
                if (item.Calendar == "jalali")
                {
                    return item.Month == jalali.Month && item.Day == jalali.Day;
                }
                if (item.Calendar == "gregorian")
                {
                    return item.Month == date.Month && item.Day == date.Day;
                }
                if (item.Calendar == "hijri_qamari")
                {
                    return item.Month == hijriMonth && item.Day == hijriDay;
                }
                return false;
            })
            .GroupBy(delegate(CalendarEventItem item) { return item.Title + "|" + item.IsHoliday; })
            .Select(delegate(IGrouping<string, CalendarEventItem> group) { return group.First(); })
            .ToList();
        }

        private static List<CalendarEventItem> Load(Stream dataStream)
        {
            if (dataStream == null)
            {
                return new List<CalendarEventItem>();
            }

            try
            {
                JavaScriptSerializer serializer = new JavaScriptSerializer();
                string json;
                using (dataStream)
                using (StreamReader reader = new StreamReader(dataStream, System.Text.Encoding.UTF8))
                {
                    json = reader.ReadToEnd();
                }
                Dictionary<string, object> root = serializer.DeserializeObject(json) as Dictionary<string, object>;
                if (root == null || !root.ContainsKey("events"))
                {
                    return new List<CalendarEventItem>();
                }

                IEnumerable records = root["events"] as IEnumerable;
                if (records == null)
                {
                    return new List<CalendarEventItem>();
                }

                List<CalendarEventItem> result = new List<CalendarEventItem>();
                foreach (object value in records)
                {
                    Dictionary<string, object> record = value as Dictionary<string, object>;
                    if (record == null)
                    {
                        continue;
                    }

                    Dictionary<string, object> rule = record.ContainsKey("date_rule")
                        ? record["date_rule"] as Dictionary<string, object>
                        : null;
                    if (rule == null || !rule.ContainsKey("calendar") || !rule.ContainsKey("month") || !rule.ContainsKey("day"))
                    {
                        continue;
                    }

                    result.Add(new CalendarEventItem
                    {
                        Title = record.ContainsKey("title") ? Convert.ToString(record["title"], CultureInfo.InvariantCulture) : String.Empty,
                        IsHoliday = record.ContainsKey("is_holiday") && Convert.ToBoolean(record["is_holiday"], CultureInfo.InvariantCulture),
                        Calendar = Convert.ToString(rule["calendar"], CultureInfo.InvariantCulture),
                        Month = Convert.ToInt32(rule["month"], CultureInfo.InvariantCulture),
                        Day = Convert.ToInt32(rule["day"], CultureInfo.InvariantCulture)
                    });
                }

                return result;
            }
            catch
            {
                return new List<CalendarEventItem>();
            }
        }
    }
}
