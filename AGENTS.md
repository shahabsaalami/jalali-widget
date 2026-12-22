# Repository Guidelines

## Project Structure & Module Organization

This is a Windows desktop calendar built with C# and WPF. `src/JalaliWidget/MainWindow.xaml` defines the interface and `MainWindowController.cs` connects the controls to user actions. `CalendarEngine.cs` converts Gregorian dates to the Persian calendar, and `CalendarEventCatalog.cs` loads the bundled event catalog. `build.ps1` compiles and packages the single-file executable. Keep the existing event JSON and licensed font assets intact.

## Setup, Run, and Build Commands

Use Windows PowerShell on Windows 10 or 11 with .NET Framework 4.8 and its C# compiler available.

Build the release-style executable:

```powershell
.\build.ps1
```

Run the app:

```powershell
.\dist\jalawidget.exe
```

Build a separate preview without replacing the release output:

```powershell
.\build.ps1 -OutputDirectory .\build\preview
```

## Coding Style & Naming Conventions

Use four-space indentation. Use `PascalCase` for classes, methods, and properties, and `_camelCase` for private fields. Keep Persian text in UTF-8. Prefer small event handlers and keep calendar conversion and event parsing outside the window controller. The project targets C# 5 for compatibility with the compiler available on Windows.

## Verification

There is no automated test framework. For UI or date changes, build and launch the app on Windows. Check Persian date conversion, month navigation, year selection, event display, settings, font rendering, keyboard and mouse behavior, and scaling at common Windows DPI settings. Report build verification separately from interactive or multi-monitor verification.

## Commit and Pull Request Guidelines

Use short, imperative commit subjects. Keep changes focused. Pull requests should explain the visible change and list the build and manual checks performed. Include a current screenshot when changing the interface.

## Generated Files and Configuration

Do not commit routine output under `build/` or `dist/`. Keep local settings and machine-specific files out of the repository. Do not remove unrelated user files, including untracked calendar data.
