using System;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Threading;

namespace JalaliWidget
{
    internal sealed class TaskbarDateController
    {
        private const double OverlayWidth = 118;

        private readonly MainWindowController _mainController;
        private readonly Window _window;
        private readonly Button _dateButton;
        private readonly TextBlock _dateText;
        private readonly DispatcherTimer _layoutTimer;
        private DateTime _displayedDate;
        private double _availableWidth;
        private string _dateFormat = "full";

        public TaskbarDateController(MainWindowController mainController, FontFamily fontFamily)
        {
            _mainController = mainController;

            _dateText = new TextBlock();
            _dateText.FontFamily = fontFamily;
            _dateText.FontSize = 12;
            _dateText.FontWeight = FontWeights.Medium;
            _dateText.Foreground = new SolidColorBrush(Color.FromRgb(54, 67, 77));
            _dateText.TextAlignment = TextAlignment.Center;
            _dateText.VerticalAlignment = VerticalAlignment.Center;
            _dateText.TextTrimming = TextTrimming.CharacterEllipsis;
            _dateText.FlowDirection = FlowDirection.RightToLeft;
            _dateText.IsHitTestVisible = false;

            _dateButton = new Button();
            _dateButton.Background = Brushes.Transparent;
            _dateButton.BorderBrush = Brushes.Transparent;
            _dateButton.BorderThickness = new Thickness(0);
            _dateButton.Padding = new Thickness(5, 0, 5, 0);
            _dateButton.Focusable = false;
            _dateButton.Cursor = Cursors.Hand;
            _dateButton.Content = _dateText;
            _dateButton.Click += OnDateClicked;
            AutomationProperties.SetName(_dateButton, "باز کردن خیام‌نما");

            _window = new Window();
            _window.Title = "خیام‌نما";
            _window.Width = OverlayWidth;
            _window.Height = 48;
            _window.WindowStyle = WindowStyle.None;
            _window.ResizeMode = ResizeMode.NoResize;
            _window.ShowInTaskbar = false;
            _window.ShowActivated = false;
            _window.Topmost = true;
            _window.AllowsTransparency = true;
            _window.Background = Brushes.Transparent;
            _window.Content = _dateButton;
            _window.FlowDirection = FlowDirection.RightToLeft;

            _layoutTimer = new DispatcherTimer();
            _layoutTimer.Interval = TimeSpan.FromSeconds(2);
            _layoutTimer.Tick += OnLayoutTimerTick;
        }

        public void Show()
        {
            UpdateVisibilityAndPosition();
            _layoutTimer.Start();
        }

        public void UpdateDate(DateTime date)
        {
            DateTime currentDate = date.Date;
            if (_displayedDate == currentDate)
            {
                return;
            }

            _displayedDate = currentDate;
            RenderDateText();
        }

        public void SetFormat(string format)
        {
            _dateFormat = String.IsNullOrEmpty(format) ? "full" : format;
            RenderDateText();
        }

        public void Dispose()
        {
            _layoutTimer.Stop();
        }

        private void OnDateClicked(object sender, RoutedEventArgs e)
        {
            _mainController.ShowTodayWidget();
        }

        private void OnLayoutTimerTick(object sender, EventArgs e)
        {
            UpdateVisibilityAndPosition();
        }

        private void UpdateVisibilityAndPosition()
        {
            IntPtr taskbar = FindWindow("Shell_TrayWnd", null);
            if (taskbar == IntPtr.Zero)
            {
                _window.Hide();
                return;
            }

            IntPtr notificationArea = FindWindowEx(taskbar, IntPtr.Zero, "TrayNotifyWnd", null);
            RECT taskbarBounds;
            RECT notificationBounds;
            if (notificationArea == IntPtr.Zero ||
                !GetWindowRect(taskbar, out taskbarBounds) ||
                !GetWindowRect(notificationArea, out notificationBounds))
            {
                _window.Hide();
                return;
            }

            double dpiScale = GetDpiScale(taskbar);
            int taskbarWidth = taskbarBounds.Right - taskbarBounds.Left;
            int taskbarHeight = taskbarBounds.Bottom - taskbarBounds.Top;
            if (taskbarWidth >= taskbarHeight)
            {
                double occupiedRightEdge = FindLastTaskbarButtonRight(taskbar, taskbarBounds.Top, notificationBounds.Left, taskbarBounds.Left);
                double availableWidth = (notificationBounds.Left - occupiedRightEdge) / dpiScale;
                if (availableWidth < 20)
                {
                    _window.Hide();
                    return;
                }

                _availableWidth = Math.Min(OverlayWidth, availableWidth);
                _window.Width = _availableWidth;
                _window.Height = taskbarHeight / dpiScale;
                _window.Left = (notificationBounds.Left / dpiScale) - _window.Width;
                _window.Top = taskbarBounds.Top / dpiScale;
            }
            else
            {
                double overlayHeight = Math.Min(48, taskbarHeight / dpiScale);
                _availableWidth = Math.Min(OverlayWidth, taskbarWidth / dpiScale);
                _window.Width = taskbarWidth / dpiScale;
                _window.Height = overlayHeight;
                _window.Left = taskbarBounds.Left / dpiScale;
                _window.Top = (notificationBounds.Top - (int)Math.Round(overlayHeight * dpiScale)) / dpiScale;
            }

            RenderDateText();
            if (!_window.IsVisible)
            {
                _window.Show();
            }
        }

        private double FindLastTaskbarButtonRight(IntPtr taskbar, int taskbarTop, int notificationLeft, int taskbarLeft)
        {
            double rightEdge = taskbarLeft;
            try
            {
                AutomationElement taskbarElement = AutomationElement.FromHandle(taskbar);
                AutomationElementCollection buttons = taskbarElement.FindAll(
                    TreeScope.Descendants,
                    new PropertyCondition(AutomationElement.ControlTypeProperty, ControlType.Button));

                for (int index = 0; index < buttons.Count; index++)
                {
                    AutomationElement button = buttons[index];
                    Rect bounds = button.Current.BoundingRectangle;
                    if (bounds.Width <= 0 || bounds.Height <= 0 ||
                        bounds.Y < taskbarTop - 2 || bounds.Y >= taskbarTop + 60 ||
                        bounds.X >= notificationLeft || bounds.Right > notificationLeft + 1)
                    {
                        continue;
                    }

                    rightEdge = Math.Max(rightEdge, bounds.Right);
                }
            }
            catch
            {
            }

            return rightEdge;
        }

        private void RenderDateText()
        {
            if (_displayedDate == DateTime.MinValue || _availableWidth <= 0)
            {
                return;
            }

            JalaliDate jalali = CalendarEngine.FromGregorian(_displayedDate);
            string day = CalendarEngine.ToPersianDigits(jalali.Day.ToString(System.Globalization.CultureInfo.InvariantCulture));
            string month = CalendarEngine.GetMonthName(jalali.Month);
            string year = CalendarEngine.ToPersianDigits(jalali.Year.ToString(System.Globalization.CultureInfo.InvariantCulture));
            _dateText.FontSize = _availableWidth < 64 ? 10 : 12;
            _dateButton.Padding = new Thickness(_availableWidth < 64 ? 1 : 5, 0, _availableWidth < 64 ? 1 : 5, 0);

            if (_dateFormat == "day")
            {
                _dateText.Text = day;
            }
            else if (_dateFormat == "month")
            {
                _dateText.Text = month;
            }
            else if (_dateFormat == "day-month")
            {
                _dateText.Text = _availableWidth < 44 ? day + Environment.NewLine + month : day + " " + month;
            }
            else if (_availableWidth >= 78)
            {
                _dateText.Text = CalendarEngine.FormatJalaliDate(_displayedDate);
            }
            else if (_availableWidth >= 44)
            {
                _dateText.Text = day + " " + month + Environment.NewLine + year;
            }
            else
            {
                _dateText.FontSize = 9;
                _dateText.Text = day + Environment.NewLine + month + Environment.NewLine + year;
            }

            AutomationProperties.SetName(_dateButton, "باز کردن خیام‌نما، " + _dateText.Text);
        }

        private static double GetDpiScale(IntPtr windowHandle)
        {
            try
            {
                uint dpi = GetDpiForWindow(windowHandle);
                if (dpi > 0)
                {
                    return dpi / 96.0;
                }
            }
            catch (EntryPointNotFoundException)
            {
            }

            return 1.0;
        }

        [DllImport("user32.dll", CharSet = CharSet.Auto)]
        private static extern IntPtr FindWindow(string className, string windowName);

        [DllImport("user32.dll", CharSet = CharSet.Auto)]
        private static extern IntPtr FindWindowEx(IntPtr parent, IntPtr childAfter, string className, string windowName);

        [DllImport("user32.dll", SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool GetWindowRect(IntPtr windowHandle, out RECT rectangle);

        [DllImport("user32.dll")]
        private static extern uint GetDpiForWindow(IntPtr windowHandle);

        [StructLayout(LayoutKind.Sequential)]
        private struct RECT
        {
            public int Left;
            public int Top;
            public int Right;
            public int Bottom;
        }
    }
}
