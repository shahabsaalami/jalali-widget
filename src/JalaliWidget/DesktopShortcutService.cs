using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;

namespace JalaliWidget
{
    internal static class DesktopShortcutService
    {
        internal static void EnsureShortcuts()
        {
            try
            {
                string executablePath = Assembly.GetExecutingAssembly().Location;
                Type shellType = Type.GetTypeFromProgID("WScript.Shell");
                if (shellType == null)
                {
                    return;
                }

                string desktopDirectory = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
                string startMenuDirectory = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.StartMenu),
                    "Programs");
                EnsureShortcut(shellType, Path.Combine(desktopDirectory, "خیام‌نما.lnk"), executablePath);
                Directory.CreateDirectory(startMenuDirectory);
                EnsureShortcut(shellType, Path.Combine(startMenuDirectory, "خیام‌نما.lnk"), executablePath);
            }
            catch
            {
            }
        }

        private static void EnsureShortcut(Type shellType, string shortcutPath, string executablePath)
        {
            object shell = null;
            object shortcut = null;
            try
            {
                shell = Activator.CreateInstance(shellType);
                shortcut = shellType.InvokeMember(
                    "CreateShortcut",
                    BindingFlags.InvokeMethod,
                    null,
                    shell,
                    new object[] { shortcutPath });

                bool shortcutExists = File.Exists(shortcutPath);
                string existingTarget = Convert.ToString(shortcut.GetType().InvokeMember(
                    "TargetPath",
                    BindingFlags.GetProperty,
                    null,
                    shortcut,
                    null));
                if (shortcutExists && !IsKhayyamNamaExecutable(existingTarget))
                {
                    return;
                }

                SetProperty(shortcut, "TargetPath", executablePath);
                SetProperty(shortcut, "WorkingDirectory", Path.GetDirectoryName(executablePath));
                SetProperty(shortcut, "Description", "تقویم شمسی خیام‌نما");
                SetProperty(shortcut, "IconLocation", executablePath + ",0");
                SetProperty(shortcut, "WindowStyle", 1);
                shortcut.GetType().InvokeMember("Save", BindingFlags.InvokeMethod, null, shortcut, null);
            }
            finally
            {
                ReleaseComObject(shortcut);
                ReleaseComObject(shell);
            }
        }

        private static bool IsKhayyamNamaExecutable(string targetPath)
        {
            string fileName = Path.GetFileName(targetPath ?? string.Empty);
            return string.Equals(fileName, "jalawidget.exe", StringComparison.OrdinalIgnoreCase) ||
                (fileName.StartsWith("KhayyamNama-v", StringComparison.OrdinalIgnoreCase) &&
                 fileName.EndsWith(".exe", StringComparison.OrdinalIgnoreCase));
        }

        private static void SetProperty(object target, string propertyName, object value)
        {
            target.GetType().InvokeMember(
                propertyName,
                BindingFlags.SetProperty,
                null,
                target,
                new object[] { value });
        }

        private static void ReleaseComObject(object value)
        {
            if (value != null && Marshal.IsComObject(value))
            {
                Marshal.FinalReleaseComObject(value);
            }
        }
    }
}
