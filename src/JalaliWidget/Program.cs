using System;
using System.IO;
using System.Reflection;
using System.Windows;
using System.Windows.Markup;

namespace JalaliWidget
{
    internal static class Program
    {
        [STAThread]
        private static int Main()
        {
            try
            {
                DesktopShortcutService.EnsureShortcuts();

                Application application = new Application();
                application.ShutdownMode = ShutdownMode.OnExplicitShutdown;

                Window mainWindow = LoadWindow("JalaliWidget.MainWindow.xaml");
                MainWindowController mainController = new MainWindowController(mainWindow);
                Window widgetWindow = LoadWindow("JalaliWidget.DesktopWidget.xaml");
                DesktopWidgetController widgetController = new DesktopWidgetController(widgetWindow, mainController);
                mainController.AttachWidgetController(widgetController);
                TaskbarDateController taskbarDateController = new TaskbarDateController(mainController, mainController.FontFamily);
                mainController.AttachTaskbarDateController(taskbarDateController);
                taskbarDateController.Show();
                application.MainWindow = widgetWindow;

                bool isShuttingDown = false;
                mainWindow.Closing += delegate(object sender, System.ComponentModel.CancelEventArgs e)
                {
                    if (!isShuttingDown)
                    {
                        e.Cancel = true;
                        mainController.ShowWidgetView();
                    }
                };
                widgetWindow.Closing += delegate(object sender, System.ComponentModel.CancelEventArgs e)
                {
                    if (!isShuttingDown)
                    {
                        e.Cancel = true;
                        isShuttingDown = true;
                        application.Shutdown();
                    }
                };

                mainWindow.ShowInTaskbar = true;
                mainWindow.WindowState = WindowState.Minimized;
                mainWindow.Show();

                SystemTrayController trayController = new SystemTrayController(mainController, new Action(delegate
                {
                    isShuttingDown = true;
                    application.Shutdown();
                }));

                try
                {
                    return application.Run(widgetWindow);
                }
                finally
                {
                    trayController.Dispose();
                    taskbarDateController.Dispose();
                }
            }
            catch (Exception exception)
            {
                MessageBox.Show(
                    "اجرای خیام‌نما با خطا روبه‌رو شد.\n\n" + exception.Message,
                    "خیام‌نما",
                    MessageBoxButton.OK,
                    MessageBoxImage.Error);
                return 1;
            }
        }

        private static Window LoadWindow(string resourceName)
        {
            Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(resourceName);
            if (stream == null)
            {
                throw new FileNotFoundException("رابط برنامه پیدا نشد.", resourceName);
            }

            using (stream)
            using (StreamReader reader = new StreamReader(stream))
            {
                return (Window)XamlReader.Parse(reader.ReadToEnd());
            }
        }
    }
}
