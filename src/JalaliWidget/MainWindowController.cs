using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Microsoft.Win32;

namespace JalaliWidget
{
    internal sealed class MainWindowController
    {
        private readonly Window _window;
        private readonly CalendarEventCatalog _eventCatalog;
        private readonly DispatcherTimer _midnightTimer;
        private readonly string _settingsPath;
        private readonly Grid _daysGrid;
        private readonly StackPanel _eventsPanel;
        private readonly Grid _yearPickerGrid;
        private readonly Grid _mainPage;
        private readonly Grid _settingsPage;
        private readonly Grid _yearPickerLayer;
        private readonly Border _yearPickerCard;
        private readonly CheckBox _gregorianToggle;
        private readonly CheckBox _autoStartToggle;
        private readonly RadioButton _taskbarDateDayOption;
        private readonly RadioButton _taskbarDateMonthOption;
        private readonly RadioButton _taskbarDateDayMonthOption;
        private readonly RadioButton _taskbarDateFullOption;
        private readonly TextBlock _taskbarDateDayPreviewText;
        private readonly TextBlock _taskbarDateMonthPreviewText;
        private readonly TextBlock _taskbarDateDayMonthPreviewText;
        private readonly TextBlock _taskbarDateFullPreviewText;
        private readonly TextBlock _monthNameText;
        private readonly TextBlock _yearNumberText;
        private readonly TextBlock _heroWeekdayText;
        private readonly TextBlock _heroDateText;
        private readonly TextBlock _heroGregorianText;
        private readonly TextBlock _currentMonthSummaryText;
        private readonly TextBlock _monthRangeText;
        private readonly TextBlock _selectedDateTitleText;
        private readonly TextBlock _selectedGregorianText;
        private readonly TextBlock _selectedHijriText;
        private readonly TextBlock _eventCountText;
        private readonly TextBlock _yearPickerRangeText;
        private readonly Button _previousMonthButton;
        private readonly Button _nextMonthButton;
        private readonly Button _todayButton;
        private readonly Button _widgetModeButton;
        private readonly Button _monthYearButton;
        private readonly Button _settingsButton;
        private readonly Button _settingsBackButton;
        private readonly Button _githubButton;
        private readonly Button _updateButton;
        private readonly TextBlock _currentVersionText;
        private readonly TextBlock _updateStatusText;
        private readonly Button _closeYearPickerButton;
        private readonly Image _brandImage;
        private DesktopWidgetController _widgetController;
        private TaskbarDateController _taskbarDateController;

        private DateTime _today;
        private DateTime _selectedDate;
        private int _displayYear;
        private int _displayMonth;
        private bool _showGregorianDays;
        private bool _isUpdatingSettings;
        private string _taskbarDateFormat = "full";
        private ReleaseUpdate _availableUpdate;

        public MainWindowController(Window window)
        {
            _window = window;
            _today = DateTime.Today;
            _selectedDate = _today;
            JalaliDate todayJalali = CalendarEngine.FromGregorian(_today);
            _displayYear = todayJalali.Year;
            _displayMonth = todayJalali.Month;

            _daysGrid = Find<Grid>("DaysGrid");
            _eventsPanel = Find<StackPanel>("EventsPanel");
            _yearPickerGrid = Find<Grid>("YearPickerGrid");
            _mainPage = Find<Grid>("MainPage");
            _settingsPage = Find<Grid>("SettingsPage");
            _yearPickerLayer = Find<Grid>("YearPickerLayer");
            _yearPickerCard = Find<Border>("YearPickerCard");
            _gregorianToggle = Find<CheckBox>("GregorianToggle");
            _autoStartToggle = Find<CheckBox>("AutoStartToggle");
            _taskbarDateDayOption = Find<RadioButton>("TaskbarDateDayOption");
            _taskbarDateMonthOption = Find<RadioButton>("TaskbarDateMonthOption");
            _taskbarDateDayMonthOption = Find<RadioButton>("TaskbarDateDayMonthOption");
            _taskbarDateFullOption = Find<RadioButton>("TaskbarDateFullOption");
            _taskbarDateDayPreviewText = Find<TextBlock>("TaskbarDateDayPreview");
            _taskbarDateMonthPreviewText = Find<TextBlock>("TaskbarDateMonthPreview");
            _taskbarDateDayMonthPreviewText = Find<TextBlock>("TaskbarDateDayMonthPreview");
            _taskbarDateFullPreviewText = Find<TextBlock>("TaskbarDateFullPreview");
            _monthNameText = Find<TextBlock>("MonthNameText");
            _yearNumberText = Find<TextBlock>("YearNumberText");
            _heroWeekdayText = Find<TextBlock>("HeroWeekdayText");
            _heroDateText = Find<TextBlock>("HeroDateText");
            _heroGregorianText = Find<TextBlock>("HeroGregorianText");
            _currentMonthSummaryText = Find<TextBlock>("CurrentMonthSummaryText");
            _monthRangeText = Find<TextBlock>("MonthRangeText");
            _selectedDateTitleText = Find<TextBlock>("SelectedDateTitleText");
            _selectedGregorianText = Find<TextBlock>("SelectedGregorianText");
            _selectedHijriText = Find<TextBlock>("SelectedHijriText");
            _eventCountText = Find<TextBlock>("EventCountText");
            _yearPickerRangeText = Find<TextBlock>("YearPickerRangeText");
            _previousMonthButton = Find<Button>("PreviousMonthButton");
            _nextMonthButton = Find<Button>("NextMonthButton");
            _todayButton = Find<Button>("TodayButton");
            _widgetModeButton = Find<Button>("WidgetModeButton");
            _monthYearButton = Find<Button>("MonthYearButton");
            _settingsButton = Find<Button>("SettingsButton");
            _settingsBackButton = Find<Button>("SettingsBackButton");
            _githubButton = Find<Button>("GithubButton");
            _updateButton = Find<Button>("UpdateButton");
            _currentVersionText = Find<TextBlock>("CurrentVersionText");
            _updateStatusText = Find<TextBlock>("UpdateStatusText");
            _closeYearPickerButton = Find<Button>("CloseYearPickerButton");
            _brandImage = Find<Image>("BrandImage");

            _currentVersionText.Text = "نسخهٔ فعلی: " + CalendarEngine.ToPersianDigits(ReleaseUpdateService.CurrentVersionText);
            _updateStatusText.Text = "برای بررسی نسخهٔ تازه به اینترنت نیاز است.";

            _settingsPath = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                "JalaliWidget",
                "settings.json");
            _eventCatalog = new CalendarEventCatalog(Assembly.GetExecutingAssembly().GetManifestResourceStream("iran-calendar-events.json"));

            ApplyFont();
            ApplyBrandImage();
            LoadSettings();
            AttachEvents();
            BuildYearPicker();
            RenderAll();

            _midnightTimer = new DispatcherTimer();
            _midnightTimer.Interval = TimeSpan.FromMinutes(1);
            _midnightTimer.Tick += OnClockTick;
            _midnightTimer.Start();
        }

        internal CalendarEventCatalog EventCatalog
        {
            get { return _eventCatalog; }
        }

        internal FontFamily FontFamily
        {
            get { return _window.FontFamily; }
        }

        internal void AttachWidgetController(DesktopWidgetController widgetController)
        {
            _widgetController = widgetController;
        }

        internal void AttachTaskbarDateController(TaskbarDateController taskbarDateController)
        {
            _taskbarDateController = taskbarDateController;
            _taskbarDateController.SetFormat(_taskbarDateFormat);
            _taskbarDateController.UpdateDate(_today);
        }

        internal void ShowCalendar(DateTime date)
        {
            _today = DateTime.Today;
            _selectedDate = date.Date;
            JalaliDate selected = CalendarEngine.FromGregorian(_selectedDate);
            _displayYear = selected.Year;
            _displayMonth = selected.Month;
            _yearPickerLayer.Visibility = Visibility.Collapsed;
            _settingsPage.Visibility = Visibility.Collapsed;
            _mainPage.Visibility = Visibility.Visible;
            _window.WindowStartupLocation = WindowStartupLocation.CenterScreen;
            _window.WindowState = WindowState.Normal;
            _window.Topmost = false;
            _window.ShowInTaskbar = true;
            RenderAll();
            _window.Show();
            _window.Activate();
        }

        private void OnWidgetModeClicked(object sender, RoutedEventArgs e)
        {
            ShowWidgetView();
        }

        internal void ShowWidgetView()
        {
            if (_widgetController == null)
            {
                return;
            }

            _mainPage.Visibility = Visibility.Visible;
            _settingsPage.Visibility = Visibility.Collapsed;
            _yearPickerLayer.Visibility = Visibility.Collapsed;
            _window.ShowInTaskbar = true;
            _window.WindowState = WindowState.Minimized;
            if (!_window.IsVisible)
            {
                _window.Show();
            }
            _widgetController.Show(_selectedDate);
        }

        internal void ShowTodayWidget()
        {
            _selectedDate = DateTime.Today;
            ShowWidgetView();
        }

        private T Find<T>(string name) where T : class
        {
            T element = _window.FindName(name) as T;
            if (element == null)
            {
                throw new InvalidOperationException("عنصر رابط پیدا نشد: " + name);
            }
            return element;
        }

        private void ApplyFont()
        {
            try
            {
                string fontDirectory = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "JalaliWidget",
                    "Fonts");
                string fontPath = Path.Combine(fontDirectory, "Vazirmatn-Regular.ttf");
                if (!File.Exists(fontPath))
                {
                    Directory.CreateDirectory(fontDirectory);
                    using (Stream fontStream = Assembly.GetExecutingAssembly().GetManifestResourceStream("Assets/Fonts/Vazirmatn-Regular.ttf"))
                    {
                        if (fontStream == null)
                        {
                            throw new InvalidOperationException("فونت همراه برنامه پیدا نشد.");
                        }

                        using (FileStream output = new FileStream(fontPath, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                        {
                            fontStream.CopyTo(output);
                        }
                    }
                }

                FontFamily embeddedFont = Fonts.GetFontFamilies(fontPath).FirstOrDefault();
                if (embeddedFont != null)
                {
                    _window.FontFamily = embeddedFont;
                    return;
                }
            }
            catch
            {
            }

            _window.FontFamily = new FontFamily("Segoe UI");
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
                _brandImage.Source = image;
            }
        }

        private void LoadSettings()
        {
            SettingsData settings = new SettingsData();
            try
            {
                if (File.Exists(_settingsPath))
                {
                    JavaScriptSerializer serializer = new JavaScriptSerializer();
                    SettingsData loaded = serializer.Deserialize<SettingsData>(File.ReadAllText(_settingsPath));
                    if (loaded != null)
                    {
                        settings = loaded;
                    }
                }
            }
            catch
            {
            }

            _showGregorianDays = settings.ShowGregorianDays;
            _taskbarDateFormat = NormalizeTaskbarDateFormat(settings.TaskbarDateFormat);
            _isUpdatingSettings = true;
            _gregorianToggle.IsChecked = _showGregorianDays;
            _autoStartToggle.IsChecked = IsAutoStartEnabled();
            _taskbarDateDayOption.IsChecked = _taskbarDateFormat == "day";
            _taskbarDateMonthOption.IsChecked = _taskbarDateFormat == "month";
            _taskbarDateDayMonthOption.IsChecked = _taskbarDateFormat == "day-month";
            _taskbarDateFullOption.IsChecked = _taskbarDateFormat == "full";
            _isUpdatingSettings = false;
        }

        private void AttachEvents()
        {
            _todayButton.Click += OnTodayClicked;
            _widgetModeButton.Click += OnWidgetModeClicked;
            _previousMonthButton.Click += OnPreviousMonthClicked;
            _nextMonthButton.Click += OnNextMonthClicked;
            _monthYearButton.Click += OnYearPickerOpened;
            _settingsButton.Click += OnSettingsClicked;
            _settingsBackButton.Click += OnSettingsBackClicked;
            _githubButton.Click += OnGithubClicked;
            _updateButton.Click += OnUpdateButtonClicked;
            _closeYearPickerButton.Click += OnYearPickerDismissed;
            _gregorianToggle.Checked += OnGregorianToggleChanged;
            _gregorianToggle.Unchecked += OnGregorianToggleChanged;
            _taskbarDateDayOption.Checked += OnTaskbarDateFormatChanged;
            _taskbarDateMonthOption.Checked += OnTaskbarDateFormatChanged;
            _taskbarDateDayMonthOption.Checked += OnTaskbarDateFormatChanged;
            _taskbarDateFullOption.Checked += OnTaskbarDateFormatChanged;
            _autoStartToggle.Checked += OnAutoStartToggleChanged;
            _autoStartToggle.Unchecked += OnAutoStartToggleChanged;
            _yearPickerLayer.MouseLeftButtonDown += OnYearPickerBackdropClicked;
            _yearPickerCard.MouseLeftButtonDown += OnYearPickerCardClicked;
        }

        private void OnClockTick(object sender, EventArgs e)
        {
            DateTime currentDate = DateTime.Today;
            if (_taskbarDateController != null)
            {
                _taskbarDateController.UpdateDate(currentDate);
            }
            if (currentDate == _today)
            {
                return;
            }

            bool selectionWasToday = _selectedDate.Date == _today.Date;
            _today = currentDate;
            if (selectionWasToday)
            {
                _selectedDate = _today;
                JalaliDate jalali = CalendarEngine.FromGregorian(_today);
                _displayYear = jalali.Year;
                _displayMonth = jalali.Month;
            }
            RenderAll();
        }

        private void OnTodayClicked(object sender, RoutedEventArgs e)
        {
            _selectedDate = _today;
            JalaliDate jalali = CalendarEngine.FromGregorian(_today);
            _displayYear = jalali.Year;
            _displayMonth = jalali.Month;
            _mainPage.Visibility = Visibility.Visible;
            _settingsPage.Visibility = Visibility.Collapsed;
            _yearPickerLayer.Visibility = Visibility.Collapsed;
            RenderAll();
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

            int day = Math.Min(CalendarEngine.FromGregorian(_selectedDate).Day, CalendarEngine.GetDaysInMonth(year, month));
            _displayYear = year;
            _displayMonth = month;
            _selectedDate = CalendarEngine.ToGregorian(year, month, day);
            _yearPickerLayer.Visibility = Visibility.Collapsed;
            RenderAll();
        }

        private void OnYearPickerOpened(object sender, RoutedEventArgs e)
        {
            BuildYearPicker();
            _mainPage.Visibility = Visibility.Visible;
            _settingsPage.Visibility = Visibility.Collapsed;
            _yearPickerLayer.Visibility = Visibility.Visible;
        }

        private void OnYearPickerDismissed(object sender, RoutedEventArgs e)
        {
            _yearPickerLayer.Visibility = Visibility.Collapsed;
        }

        private void OnYearPickerBackdropClicked(object sender, System.Windows.Input.MouseButtonEventArgs e)
        {
            if (!_yearPickerCard.IsMouseOver)
            {
                _yearPickerLayer.Visibility = Visibility.Collapsed;
            }
        }

        private static void OnYearPickerCardClicked(object sender, System.Windows.Input.MouseButtonEventArgs e)
        {
            e.Handled = true;
        }

        private void BuildYearPicker()
        {
            _yearPickerGrid.Children.Clear();
            _yearPickerGrid.RowDefinitions.Clear();
            _yearPickerGrid.ColumnDefinitions.Clear();

            for (int column = 0; column < 3; column++)
            {
                _yearPickerGrid.ColumnDefinitions.Add(new ColumnDefinition());
            }
            for (int row = 0; row < 7; row++)
            {
                _yearPickerGrid.RowDefinitions.Add(new RowDefinition());
            }

            int firstYear = Math.Max(1, _displayYear - 10);
            int lastYear = _displayYear + 10;
            _yearPickerRangeText.Text = CalendarEngine.ToPersianDigits(firstYear.ToString(CultureInfo.InvariantCulture)) +
                " تا " + CalendarEngine.ToPersianDigits(lastYear.ToString(CultureInfo.InvariantCulture));

            for (int year = firstYear; year <= lastYear; year++)
            {
                int index = year - firstYear;
                Button button = new Button();
                button.Style = (Style)_window.FindResource("SoftButtonStyle");
                button.Content = CalendarEngine.ToPersianDigits(year.ToString(CultureInfo.InvariantCulture));
                button.Height = 42;
                button.Margin = new Thickness(3);
                button.FontSize = 14;
                if (year == _displayYear)
                {
                    button.Background = new SolidColorBrush(Color.FromRgb(232, 243, 240));
                    button.BorderBrush = new SolidColorBrush(Color.FromRgb(24, 121, 111));
                    button.Foreground = new SolidColorBrush(Color.FromRgb(24, 121, 111));
                    button.FontWeight = FontWeights.SemiBold;
                }
                int selectedYear = year;
                button.Click += delegate(object sender, RoutedEventArgs e) { ChooseYear(selectedYear); };
                AutomationProperties.SetName(button, "سال " + year.ToString(CultureInfo.InvariantCulture));
                Grid.SetRow(button, index / 3);
                Grid.SetColumn(button, index % 3);
                _yearPickerGrid.Children.Add(button);
            }
        }

        private void ChooseYear(int year)
        {
            int day = Math.Min(CalendarEngine.FromGregorian(_selectedDate).Day, CalendarEngine.GetDaysInMonth(year, _displayMonth));
            _displayYear = year;
            _selectedDate = CalendarEngine.ToGregorian(year, _displayMonth, day);
            _yearPickerLayer.Visibility = Visibility.Collapsed;
            RenderAll();
        }

        private void OnSettingsClicked(object sender, RoutedEventArgs e)
        {
            _yearPickerLayer.Visibility = Visibility.Collapsed;
            _mainPage.Visibility = Visibility.Collapsed;
            _settingsPage.Visibility = Visibility.Visible;
        }

        private void OnSettingsBackClicked(object sender, RoutedEventArgs e)
        {
            _settingsPage.Visibility = Visibility.Collapsed;
            _mainPage.Visibility = Visibility.Visible;
        }

        private void OnGithubClicked(object sender, RoutedEventArgs e)
        {
            try
            {
                Process.Start(new ProcessStartInfo("https://github.com/shahabsaalami/jalali-widget")
                {
                    UseShellExecute = true
                });
            }
            catch
            {
                MessageBox.Show(_window, "باز کردن لینک در مرورگر پیش‌فرض ممکن نشد.", "درباره خیام‌نما", MessageBoxButton.OK, MessageBoxImage.Information);
            }
        }

        private async void OnUpdateButtonClicked(object sender, RoutedEventArgs e)
        {
            if (_availableUpdate != null)
            {
                await DownloadAvailableUpdateAsync();
                return;
            }

            _updateButton.IsEnabled = false;
            _updateButton.Content = "در حال بررسی…";
            _updateStatusText.Text = "در حال بررسی نسخه‌های منتشرشده…";

            try
            {
                ReleaseUpdate latest = await ReleaseUpdateService.GetLatestReleaseAsync();
                if (latest.Version.CompareTo(ReleaseUpdateService.CurrentVersion) <= 0)
                {
                    _updateStatusText.Text = "برنامهٔ شما به‌روز است.";
                    return;
                }

                _availableUpdate = latest;
                _updateStatusText.Text = "نسخهٔ جدید " + CalendarEngine.ToPersianDigits(latest.VersionText) + " آمادهٔ دانلود است.";
                _updateButton.Content = "دانلود نسخه " + CalendarEngine.ToPersianDigits(latest.VersionText);
            }
            catch
            {
                _updateStatusText.Text = "بررسی نسخه انجام نشد. کمی بعد دوباره تلاش کنید.";
            }
            finally
            {
                _updateButton.IsEnabled = true;
                if (_availableUpdate == null)
                {
                    _updateButton.Content = "بررسی مجدد";
                }
            }
        }

        private async Task DownloadAvailableUpdateAsync()
        {
            ReleaseUpdate update = _availableUpdate;
            _updateButton.IsEnabled = false;
            _updateButton.Content = "در حال دانلود…";
            _updateStatusText.Text = "فایل نسخهٔ جدید در حال دریافت است…";

            try
            {
                string path = await ReleaseUpdateService.DownloadAsync(update);
                _availableUpdate = null;
                _updateStatusText.Text = "نسخهٔ " + CalendarEngine.ToPersianDigits(update.VersionText) +
                    " دانلود شد: " + Path.GetFileName(path) + " (پوشهٔ Downloads). برای استفاده، فایل را اجرا کنید.";
                _updateButton.Content = "بررسی مجدد";
            }
            catch
            {
                _updateStatusText.Text = "دانلود کامل نشد. دوباره تلاش کنید.";
                _updateButton.Content = "تلاش دوباره برای دانلود";
            }
            finally
            {
                _updateButton.IsEnabled = true;
            }
        }

        private void OnGregorianToggleChanged(object sender, RoutedEventArgs e)
        {
            if (_isUpdatingSettings)
            {
                return;
            }
            _showGregorianDays = _gregorianToggle.IsChecked == true;
            SaveSettings();
            RenderCalendar();
        }

        private void OnTaskbarDateFormatChanged(object sender, RoutedEventArgs e)
        {
            if (_isUpdatingSettings)
            {
                return;
            }

            RadioButton option = sender as RadioButton;
            if (option == null || option.IsChecked != true)
            {
                return;
            }

            string format = Convert.ToString(option.Tag, CultureInfo.InvariantCulture);
            _taskbarDateFormat = NormalizeTaskbarDateFormat(format);
            if (_taskbarDateController != null)
            {
                _taskbarDateController.SetFormat(_taskbarDateFormat);
            }
            SaveSettings();
        }

        private static string NormalizeTaskbarDateFormat(string format)
        {
            if (format == "day" || format == "month" || format == "day-month" || format == "full")
            {
                return format;
            }

            return "full";
        }

        private void OnAutoStartToggleChanged(object sender, RoutedEventArgs e)
        {
            if (_isUpdatingSettings)
            {
                return;
            }

            bool enabled = _autoStartToggle.IsChecked == true;
            try
            {
                using (RegistryKey key = Registry.CurrentUser.CreateSubKey(@"Software\Microsoft\Windows\CurrentVersion\Run"))
                {
                    if (key == null)
                    {
                        throw new InvalidOperationException("تنظیم شروع خودکار در دسترس نیست.");
                    }
                    if (enabled)
                    {
                        string executable = Assembly.GetExecutingAssembly().Location;
                        key.SetValue("JalaliWidget", "\"" + executable + "\"");
                    }
                    else
                    {
                        key.DeleteValue("JalaliWidget", false);
                    }
                }
                SaveSettings();
            }
            catch (Exception exception)
            {
                _isUpdatingSettings = true;
                _autoStartToggle.IsChecked = !enabled;
                _isUpdatingSettings = false;
                MessageBox.Show(exception.Message, "تنظیمات شروع ویندوز", MessageBoxButton.OK, MessageBoxImage.Warning);
            }
        }

        private bool IsAutoStartEnabled()
        {
            try
            {
                using (RegistryKey key = Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Run", false))
                {
                    return key != null && key.GetValue("JalaliWidget") != null;
                }
            }
            catch
            {
                return false;
            }
        }

        private void SaveSettings()
        {
            try
            {
                string directory = Path.GetDirectoryName(_settingsPath);
                if (!Directory.Exists(directory))
                {
                    Directory.CreateDirectory(directory);
                }
                SettingsData settings = new SettingsData();
                settings.ShowGregorianDays = _showGregorianDays;
                settings.AutoStart = _autoStartToggle.IsChecked == true;
                settings.TaskbarDateFormat = _taskbarDateFormat;
                JavaScriptSerializer serializer = new JavaScriptSerializer();
                File.WriteAllText(_settingsPath, serializer.Serialize(settings));
            }
            catch
            {
            }
        }

        private void RenderAll()
        {
            RenderHeader();
            RenderCalendar();
            RenderSelectedDate();
        }

        private void RenderHeader()
        {
            JalaliDate today = CalendarEngine.FromGregorian(_today);
            _heroWeekdayText.Text = CalendarEngine.GetWeekdayName(_today);
            _heroDateText.Text = CalendarEngine.FormatJalaliDate(_today);
            _heroGregorianText.Text = "معادل میلادی · " + CalendarEngine.FormatGregorianDate(_today);
            string taskbarDay = CalendarEngine.ToPersianDigits(today.Day.ToString(CultureInfo.InvariantCulture));
            string taskbarYear = CalendarEngine.ToPersianDigits(today.Year.ToString(CultureInfo.InvariantCulture));
            string taskbarMonth = CalendarEngine.GetMonthName(today.Month);
            _taskbarDateDayPreviewText.Text = "نمونه: " + taskbarDay;
            _taskbarDateMonthPreviewText.Text = "نمونه: " + taskbarMonth;
            _taskbarDateDayMonthPreviewText.Text = "نمونه: " + taskbarDay + " " + taskbarMonth;
            _taskbarDateFullPreviewText.Text = "نمونه: " + taskbarDay + " " + taskbarMonth + " " + taskbarYear;

            _monthNameText.Text = CalendarEngine.GetMonthName(_displayMonth);
            _yearNumberText.Text = CalendarEngine.ToPersianDigits(_displayYear.ToString(CultureInfo.InvariantCulture));
            _currentMonthSummaryText.Text = CalendarEngine.GetMonthName(_displayMonth) + " " +
                CalendarEngine.ToPersianDigits(_displayYear.ToString(CultureInfo.InvariantCulture));
            int days = CalendarEngine.GetDaysInMonth(_displayYear, _displayMonth);
            DateTime first = CalendarEngine.ToGregorian(_displayYear, _displayMonth, 1);
            DateTime last = CalendarEngine.ToGregorian(_displayYear, _displayMonth, days);
            _monthRangeText.Text = CalendarEngine.FormatGregorianDate(first) + "  تا  " + CalendarEngine.FormatGregorianDate(last);
        }

        private void RenderCalendar()
        {
            _daysGrid.Children.Clear();
            _daysGrid.RowDefinitions.Clear();
            _daysGrid.ColumnDefinitions.Clear();
            for (int column = 0; column < 7; column++)
            {
                _daysGrid.ColumnDefinitions.Add(new ColumnDefinition());
            }
            for (int row = 0; row < 6; row++)
            {
                _daysGrid.RowDefinitions.Add(new RowDefinition());
            }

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
                dayButton.Style = (Style)_window.FindResource("DayButtonStyle");
                dayButton.HorizontalContentAlignment = HorizontalAlignment.Stretch;
                dayButton.VerticalContentAlignment = VerticalAlignment.Stretch;
                dayButton.Background = isSelected
                    ? new SolidColorBrush(Color.FromRgb(232, 243, 240))
                    : new SolidColorBrush(Colors.White);
                dayButton.BorderBrush = isToday
                    ? new SolidColorBrush(Color.FromRgb(213, 156, 53))
                    : isSelected
                        ? new SolidColorBrush(Color.FromRgb(24, 121, 111))
                        : new SolidColorBrush(Color.FromRgb(237, 241, 243));
                dayButton.BorderThickness = new Thickness(isToday || isSelected ? 1.5 : 1);
                dayButton.Content = CreateDayContent(date, jalali, inDisplayedMonth, isSelected, isHoliday, events.Count > 0);
                dayButton.ToolTip = CalendarEngine.GetWeekdayName(date) + "، " + CalendarEngine.FormatJalaliDate(date);
                AutomationProperties.SetName(dayButton, Convert.ToString(dayButton.ToolTip, CultureInfo.CurrentCulture));
                dayButton.Click += delegate(object sender, RoutedEventArgs e)
                {
                    _selectedDate = date;
                    JalaliDate newMonth = CalendarEngine.FromGregorian(date);
                    _displayYear = newMonth.Year;
                    _displayMonth = newMonth.Month;
                    _settingsPage.Visibility = Visibility.Collapsed;
                    _mainPage.Visibility = Visibility.Visible;
                    RenderAll();
                };

                Grid.SetRow(dayButton, index / 7);
                Grid.SetColumn(dayButton, index % 7);
                _daysGrid.Children.Add(dayButton);
            }
        }

        private FrameworkElement CreateDayContent(DateTime date, JalaliDate jalali, bool inDisplayedMonth, bool isSelected, bool isHoliday, bool hasEvents)
        {
            StackPanel content = new StackPanel();
            content.HorizontalAlignment = HorizontalAlignment.Center;
            content.VerticalAlignment = VerticalAlignment.Center;

            TextBlock dayText = new TextBlock();
            dayText.Text = CalendarEngine.ToPersianDigits(jalali.Day.ToString(CultureInfo.InvariantCulture));
            dayText.FontSize = 17;
            dayText.FontWeight = isSelected ? FontWeights.SemiBold : FontWeights.Medium;
            dayText.HorizontalAlignment = HorizontalAlignment.Center;
            if (isSelected)
            {
                dayText.Foreground = new SolidColorBrush(Color.FromRgb(24, 121, 111));
            }
            else if (!inDisplayedMonth)
            {
                dayText.Foreground = new SolidColorBrush(Color.FromRgb(165, 175, 181));
            }
            else if (isHoliday || date.DayOfWeek == DayOfWeek.Friday)
            {
                dayText.Foreground = new SolidColorBrush(Color.FromRgb(183, 78, 95));
            }
            else
            {
                dayText.Foreground = new SolidColorBrush(Color.FromRgb(33, 48, 59));
            }
            content.Children.Add(dayText);

            if (_showGregorianDays)
            {
                TextBlock gregorianText = new TextBlock();
                gregorianText.Text = CalendarEngine.ToPersianDigits(date.Day.ToString(CultureInfo.InvariantCulture));
                gregorianText.FontSize = 9;
                gregorianText.HorizontalAlignment = HorizontalAlignment.Center;
                gregorianText.Foreground = new SolidColorBrush(Color.FromRgb(139, 151, 159));
                content.Children.Add(gregorianText);
            }

            if (hasEvents)
            {
                Border marker = new Border();
                marker.Width = 5;
                marker.Height = 5;
                marker.CornerRadius = new CornerRadius(3);
                marker.Margin = new Thickness(0, 3, 0, 0);
                marker.HorizontalAlignment = HorizontalAlignment.Center;
                marker.Background = isHoliday
                    ? new SolidColorBrush(Color.FromRgb(183, 78, 95))
                    : new SolidColorBrush(Color.FromRgb(24, 121, 111));
                content.Children.Add(marker);
            }

            return content;
        }

        private void RenderSelectedDate()
        {
            JalaliDate selected = CalendarEngine.FromGregorian(_selectedDate);
            string day = CalendarEngine.ToPersianDigits(selected.Day.ToString(CultureInfo.InvariantCulture));
            string year = CalendarEngine.ToPersianDigits(selected.Year.ToString(CultureInfo.InvariantCulture));
            _selectedDateTitleText.Text = CalendarEngine.GetWeekdayName(_selectedDate) + "، " + day + " " +
                CalendarEngine.GetMonthName(selected.Month) + " " + year;
            _selectedGregorianText.Text = "میلادی: " + CalendarEngine.FormatGregorianDate(_selectedDate);

            HijriCalendar hijri = new HijriCalendar();
            string[] hijriMonths = new string[]
            {
                "محرم", "صفر", "ربیع‌الاول", "ربیع‌الثانی", "جمادی‌الاول", "جمادی‌الثانی",
                "رجب", "شعبان", "رمضان", "شوال", "ذی‌القعده", "ذی‌الحجه"
            };
            int hijriDay = hijri.GetDayOfMonth(_selectedDate);
            int hijriMonth = hijri.GetMonth(_selectedDate);
            int hijriYear = hijri.GetYear(_selectedDate);
            _selectedHijriText.Text = "قمری: " + CalendarEngine.ToPersianDigits(hijriDay.ToString(CultureInfo.InvariantCulture)) + " " +
                hijriMonths[hijriMonth - 1] + " " + CalendarEngine.ToPersianDigits(hijriYear.ToString(CultureInfo.InvariantCulture));

            IList<CalendarEventItem> events = _eventCatalog.GetEvents(_selectedDate);
            _eventsPanel.Children.Clear();
            _eventCountText.Text = events.Count == 0
                ? ""
                : CalendarEngine.ToPersianDigits(events.Count.ToString(CultureInfo.InvariantCulture)) + " مورد";

            if (events.Count == 0)
            {
                TextBlock empty = new TextBlock();
                empty.Text = "برای این روز مناسبتی ثبت نشده است.";
                empty.FontSize = 12;
                empty.Foreground = new SolidColorBrush(Color.FromRgb(116, 130, 142));
                empty.TextWrapping = TextWrapping.Wrap;
                _eventsPanel.Children.Add(empty);
                return;
            }

            foreach (CalendarEventItem item in events)
            {
                Border eventCard = new Border();
                eventCard.CornerRadius = new CornerRadius(12);
                eventCard.Padding = new Thickness(12, 10, 12, 10);
                eventCard.Margin = new Thickness(0, 0, 0, 7);
                eventCard.Background = new SolidColorBrush(item.IsHoliday
                    ? Color.FromRgb(251, 241, 243)
                    : Color.FromRgb(240, 247, 245));

                Grid row = new Grid();
                row.ColumnDefinitions.Add(new ColumnDefinition());
                row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

                TextBlock title = new TextBlock();
                title.Text = item.Title;
                title.FontSize = 12;
                title.Foreground = new SolidColorBrush(Color.FromRgb(35, 50, 60));
                title.VerticalAlignment = VerticalAlignment.Center;
                title.TextWrapping = TextWrapping.Wrap;
                Grid.SetColumn(title, 0);
                row.Children.Add(title);

                Border badge = new Border();
                badge.CornerRadius = new CornerRadius(7);
                badge.Padding = new Thickness(7, 4, 7, 4);
                badge.Margin = new Thickness(10, 0, 0, 0);
                badge.Background = new SolidColorBrush(item.IsHoliday
                    ? Color.FromRgb(246, 224, 229)
                    : Color.FromRgb(222, 239, 234));
                TextBlock badgeText = new TextBlock();
                badgeText.Text = item.IsHoliday ? "تعطیل" : "مناسبت";
                badgeText.FontSize = 10;
                badgeText.Foreground = new SolidColorBrush(item.IsHoliday
                    ? Color.FromRgb(160, 61, 77)
                    : Color.FromRgb(24, 121, 111));
                badge.Child = badgeText;
                Grid.SetColumn(badge, 1);
                row.Children.Add(badge);

                eventCard.Child = row;
                _eventsPanel.Children.Add(eventCard);
            }
        }

        private sealed class SettingsData
        {
            public bool ShowGregorianDays { get; set; }
            public bool AutoStart { get; set; }
            public string TaskbarDateFormat { get; set; }

            public SettingsData()
            {
                ShowGregorianDays = true;
                AutoStart = false;
                TaskbarDateFormat = "full";
            }
        }
    }
}
