using System;
using System.Drawing;
using System.Reflection;
using System.Windows;
using System.Windows.Threading;
using Forms = System.Windows.Forms;

namespace JalaliWidget
{
    internal sealed class SystemTrayController : IDisposable
    {
        private readonly MainWindowController _mainController;
        private readonly Action _exitApplication;
        private readonly Dispatcher _dispatcher;
        private readonly Forms.NotifyIcon _notifyIcon;
        private readonly Forms.ContextMenuStrip _contextMenu;
        private readonly Icon _icon;

        internal SystemTrayController(MainWindowController mainController, Action exitApplication)
        {
            _mainController = mainController;
            _exitApplication = exitApplication;
            _dispatcher = Application.Current.Dispatcher;
            _icon = Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location);
            if (_icon == null)
            {
                throw new InvalidOperationException("آیکن برنامه برای نمایش در ناحیهٔ اعلان پیدا نشد.");
            }

            _contextMenu = new Forms.ContextMenuStrip();
            AddMenuItem("باز کردن ویجت", delegate { Dispatch(_mainController.ShowWidgetView); });
            AddMenuItem("باز کردن تقویم", delegate
            {
                Dispatch(delegate { _mainController.ShowCalendar(DateTime.Today); });
            });
            _contextMenu.Items.Add(new Forms.ToolStripSeparator());
            AddMenuItem("خروج از خیام‌نما", OnExitClicked);

            _notifyIcon = new Forms.NotifyIcon();
            _notifyIcon.Icon = _icon;
            _notifyIcon.Text = "خیام‌نما";
            _notifyIcon.ContextMenuStrip = _contextMenu;
            _notifyIcon.MouseClick += OnTrayIconClicked;
            _notifyIcon.Visible = true;
        }

        public void Dispose()
        {
            _notifyIcon.MouseClick -= OnTrayIconClicked;
            _notifyIcon.Visible = false;
            _notifyIcon.ContextMenuStrip = null;
            _notifyIcon.Dispose();
            _contextMenu.Dispose();
            _icon.Dispose();
        }

        private void AddMenuItem(string text, EventHandler handler)
        {
            Forms.ToolStripMenuItem item = new Forms.ToolStripMenuItem(text);
            item.Click += handler;
            _contextMenu.Items.Add(item);
        }

        private void OnTrayIconClicked(object sender, Forms.MouseEventArgs e)
        {
            if (e.Button == Forms.MouseButtons.Left)
            {
                Dispatch(_mainController.ShowWidgetView);
            }
        }

        private void OnExitClicked(object sender, EventArgs e)
        {
            Dispatch(_exitApplication);
        }

        private void Dispatch(Action action)
        {
            _dispatcher.BeginInvoke(action);
        }
    }
}
