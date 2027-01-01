using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

namespace JalaliWidget
{
    internal sealed class DesktopWidgetController
    {
        private readonly Window _window;
        private readonly MainWindowController _mainController;
        private readonly CalendarEventCatalog _eventCatalog;
        private readonly Grid _daysGrid;
        private readonly StackPanel _dragRegion;
        private readonly TextBlock _weekdayText;
        private readonly TextBlock _dateText;
        private readonly TextBlock _gregorianText;
        private readonly TextBlock _monthText;
        private readonly Button _expandButton;
        private readonly Button _closeButton;
        private readonly Button _todayButton;
        private readonly Button _previousMonthButton;
        private readonly Button _nextMonthButton;
        private readonly DispatcherTimer _dayTimer;

        private DateTime _today;
        private DateTime _selectedDate;
        private int _displayYear;
        private int _displayMonth;

        public DesktopWidgetController(Window window, MainWindowController mainController)
        {
            _window = window;
            _mainController = mainController;
            _eventCatalog = mainController.EventCatalog;
            _today = DateTime.Today;
            _selectedDate = _today;
            JalaliDate today = CalendarEngine.FromGregorian(_selectedDate);
            _displayYear = today.Year;
            _displayMonth = today.Month;

            _daysGrid = Find<Grid>("WidgetDaysGrid");
            _dragRegion = Find<StackPanel>("WidgetDragRegion");
            _weekdayText = Find<TextBlock>("WidgetWeekdayText");
            _dateText = Find<TextBlock>("WidgetDateText");
            _gregorianText = Find<TextBlock>("WidgetGregorianText");
            _monthText = Find<TextBlock>("WidgetMonthText");
            _expandButton = Find<Button>("ExpandWidgetButton");
            _closeButton = Find<Button>("CloseWidgetButton");
            _todayButton = Find<Button>("WidgetTodayButton");
            _previousMonthButton = Find<Button>("WidgetPreviousMonthButton");
            _nextMonthButton = Find<Button>("WidgetNextMonthButton");

            _window.FontFamily = mainController.FontFamily;
            ApplyBrandImage();
            BuildCalendarGrid();
            AttachEvents();
            PlaceAtBottomRight();
            RenderAll();

            _dayTimer = new DispatcherTimer();
            _dayTimer.Interval = TimeSpan.FromMinutes(1);
            _dayTimer.Tick += OnClockTick;
            _dayTimer.Start();
        }

        public void Show(DateTime selectedDate)
        {
            _today = DateTime.Today;
            _selectedDate = selectedDate.Date;
            JalaliDate selected = CalendarEngine.FromGregorian(_selectedDate);
            _displayYear = selected.Year;
            _displayMonth = selected.Month;
            RenderAll();

            if (!_window.IsVisible)
            {
                _window.Show();
            }
            _window.Activate();
        }

        internal void Hide()
        {
            if (_window.IsVisible)
            {
                _window.Hide();
            }
        }

        private T Find<T>(string name) where T : class
        {
            T element = _window.FindName(name) as T;
            if (element == null)
            {
                throw new InvalidOperationException("عنصر رابط ویجت پیدا نشد: " + name);
            }
            return element;
        }

        private void ApplyBrandImage()
        {
            Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("Assets/khayyam-icon.png");
            if (stream == null)
            {
                return;
            }

            using (stream)
            {
                BitmapImage image = new BitmapImage();
                image.BeginInit();
                image.CacheOption = BitmapCacheOption.OnLoad;
                image.StreamSource = stream;
                image.EndInit();
                image.Freeze();
                Image brandImage = Find<Image>("WidgetBrandImage");
                brandImage.Source = image;
            }
        }

        private void PlaceAtBottomRight()
        {
            Rect workArea = SystemParameters.WorkArea;
            _window.Left = Math.Max(workArea.Left + 10, workArea.Right - _window.Width - 48);
            _window.Top = Math.Max(workArea.Top + 10, workArea.Bottom - _window.Height - 48);
        }

        private void AttachEvents()
        {
            _dragRegion.MouseLeftButtonDown += OnDragRegionMouseDown;
            _expandButton.Click += OnExpandClicked;
            _closeButton.Click += OnCloseClicked;
            _todayButton.Click += OnTodayClicked;
            _previousMonthButton.Click += OnPreviousMonthClicked;
            _nextMonthButton.Click += OnNextMonthClicked;
        }

        private void OnClockTick(object sender, EventArgs e)
        {
            DateTime currentDate = DateTime.Today;
            if (currentDate == _today)
            {
                return;
            }

            bool selectionWasToday = _selectedDate.Date == _today.Date;
            _today = currentDate;
            if (selectionWasToday)
            {
                _selectedDate = _today;
                JalaliDate today = CalendarEngine.FromGregorian(_today);
                _displayYear = today.Year;
                _displayMonth = today.Month;
            }
            RenderAll();
        }

        private void OnDragRegionMouseDown(object sender, MouseButtonEventArgs e)
        {
            if (e.ChangedButton == MouseButton.Left && e.ButtonState == MouseButtonState.Pressed)
            {
                _window.DragMove();
            }
        }

        private void OnExpandClicked(object sender, RoutedEventArgs e)
        {
            _mainController.ShowCalendar(_selectedDate);
        }

        private void OnCloseClicked(object sender, RoutedEventArgs e)
        {
            Hide();
        }

        private void OnTodayClicked(object sender, RoutedEventArgs e)
        {
            Show(DateTime.Today);
        }

        private void OnPreviousMonthClicked(object sender, RoutedEventArgs e)
        {
            ShiftMonth(-1);
        }

        private void OnNextMonthClicked(object sender, RoutedEventArgs e)
        {
            ShiftMonth(1);
        }

        private void ShiftMonth(int offset)
        {
            int monthIndex = (_displayYear * 12) + (_displayMonth - 1) + offset;
            int year = monthIndex / 12;
            int month = monthIndex % 12 + 1;
            if (month <= 0)
            {
                month += 12;
                year--;
            }
            if (year < 1)
            {
                return;
            }

            JalaliDate selected = CalendarEngine.FromGregorian(_selectedDate);
            int day = Math.Min(selected.Day, CalendarEngine.GetDaysInMonth(year, month));
            _displayYear = year;
            _displayMonth = month;
            _selectedDate = CalendarEngine.ToGregorian(year, month, day);
            RenderAll();
        }

        private void BuildCalendarGrid()
        {
            _daysGrid.ColumnDefinitions.Clear();
            _daysGrid.RowDefinitions.Clear();
            for (int column = 0; column < 7; column++)
            {
                _daysGrid.ColumnDefinitions.Add(new ColumnDefinition());
            }
            for (int row = 0; row < 6; row++)
            {
                _daysGrid.RowDefinitions.Add(new RowDefinition());
            }
        }

        private void RenderAll()
        {
            RenderHeader();
            RenderCalendar();
        }

        private void RenderHeader()
        {
            _weekdayText.Text = _selectedDate.Date == _today.Date
                ? "امروز · " + CalendarEngine.GetWeekdayName(_selectedDate)
                : CalendarEngine.GetWeekdayName(_selectedDate);
            _dateText.Text = CalendarEngine.FormatJalaliDate(_selectedDate);
            _gregorianText.Text = "میلادی · " + CalendarEngine.FormatGregorianDate(_selectedDate);
            _monthText.Text = CalendarEngine.GetMonthName(_displayMonth) + " " +
                CalendarEngine.ToPersianDigits(_displayYear.ToString(CultureInfo.InvariantCulture));
        }

        private void RenderCalendar()
        {
            _daysGrid.Children.Clear();
            DateTime firstDay = CalendarEngine.ToGregorian(_displayYear, _displayMonth, 1);
            int offset = CalendarEngine.GetSaturdayFirstOffset(firstDay);

            for (int index = 0; index < 42; index++)
            {
                DateTime date = firstDay.AddDays(index - offset);
                JalaliDate jalali = CalendarEngine.FromGregorian(date);
                bool inDisplayedMonth = jalali.Year == _displayYear && jalali.Month == _displayMonth;
                bool isToday = date.Date == _today.Date;
                bool isSelected = date.Date == _selectedDate.Date;
                IList<CalendarEventItem> events = _eventCatalog.GetEvents(date);
                bool isHoliday = events.Any(delegate(CalendarEventItem item) { return item.IsHoliday; });

                Button dayButton = new Button();
                dayButton.Style = (Style)_window.FindResource("WidgetDayButtonStyle");
                dayButton.HorizontalContentAlignment = HorizontalAlignment.Stretch;
                dayButton.VerticalContentAlignment = VerticalAlignment.Stretch;
                dayButton.Background = isSelected
                    ? new SolidColorBrush(Color.FromRgb(232, 243, 240))
                    : new SolidColorBrush(Colors.Transparent);
                dayButton.BorderBrush = isToday
                    ? new SolidColorBrush(Color.FromRgb(213, 156, 53))
                    : isSelected
                        ? new SolidColorBrush(Color.FromRgb(24, 121, 111))
                        : new SolidColorBrush(Colors.Transparent);
                dayButton.BorderThickness = new Thickness(isToday || isSelected ? 1 : 0);
                dayButton.Content = CreateDayContent(jalali.Day, inDisplayedMonth, isSelected, isHoliday, events.Count > 0);
                dayButton.ToolTip = CalendarEngine.GetWeekdayName(date) + "، " + CalendarEngine.FormatJalaliDate(date);
                AutomationProperties.SetName(dayButton, Convert.ToString(dayButton.ToolTip, CultureInfo.CurrentCulture));
                dayButton.Click += delegate(object sender, RoutedEventArgs e) { SelectDate(date); };

                Grid.SetRow(dayButton, index / 7);
                Grid.SetColumn(dayButton, index % 7);
                _daysGrid.Children.Add(dayButton);
            }
        }

        private FrameworkElement CreateDayContent(int day, bool inDisplayedMonth, bool isSelected, bool isHoliday, bool hasEvents)
        {
            StackPanel content = new StackPanel();
            content.HorizontalAlignment = HorizontalAlignment.Center;
            content.VerticalAlignment = VerticalAlignment.Center;

            TextBlock dayText = new TextBlock();
            dayText.Text = CalendarEngine.ToPersianDigits(day.ToString(CultureInfo.InvariantCulture));
            dayText.FontSize = 12;
            dayText.FontWeight = isSelected ? FontWeights.SemiBold : FontWeights.Normal;
            dayText.HorizontalAlignment = HorizontalAlignment.Center;
            dayText.Foreground = isSelected
                ? new SolidColorBrush(Color.FromRgb(24, 121, 111))
                : !inDisplayedMonth
                    ? new SolidColorBrush(Color.FromRgb(170, 179, 185))
                    : isHoliday
                        ? new SolidColorBrush(Color.FromRgb(183, 78, 95))
                        : new SolidColorBrush(Color.FromRgb(33, 48, 59));
            content.Children.Add(dayText);

            if (hasEvents)
            {
                Border marker = new Border();
                marker.Width = 4;
                marker.Height = 4;
                marker.CornerRadius = new CornerRadius(2);
                marker.Margin = new Thickness(0, 1, 0, 0);
                marker.HorizontalAlignment = HorizontalAlignment.Center;
                marker.Background = isHoliday
                    ? new SolidColorBrush(Color.FromRgb(183, 78, 95))
                    : new SolidColorBrush(Color.FromRgb(24, 121, 111));
                content.Children.Add(marker);
            }

            return content;
        }

        private void SelectDate(DateTime date)
        {
            _selectedDate = date.Date;
            JalaliDate selected = CalendarEngine.FromGregorian(_selectedDate);
            _displayYear = selected.Year;
            _displayMonth = selected.Month;
            RenderAll();
        }
    }
}
