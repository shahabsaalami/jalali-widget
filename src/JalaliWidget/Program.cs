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
                string resourceName = "JalaliWidget.MainWindow.xaml";
                Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(resourceName);
                if (stream == null)
                {
                    throw new FileNotFoundException("رابط برنامه پیدا نشد.", resourceName);
                }

                Window window;
                using (stream)
                using (StreamReader reader = new StreamReader(stream))
                {
                    window = (Window)XamlReader.Parse(reader.ReadToEnd());
                }

                new MainWindowController(window);
                Application application = new Application();
                application.ShutdownMode = ShutdownMode.OnMainWindowClose;
                application.MainWindow = window;
                return application.Run(window);
            }
            catch (Exception exception)
            {
                MessageBox.Show(
                    "اجرای تقویم شمسی با خطا روبه‌رو شد.\n\n" + exception.Message,
                    "تقویم شمسی",
                    MessageBoxButton.OK,
                    MessageBoxImage.Error);
                return 1;
            }
        }
    }
}
