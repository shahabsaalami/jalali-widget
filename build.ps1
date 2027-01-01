param(
    [string]$OutputDirectory
)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectDirectory = Join-Path $repoRoot 'src\JalaliWidget'
$buildDirectory = Join-Path $repoRoot 'build\wpf'
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$gacVersion = 'v4.0_4.0.0.0__31bf3856ad364e35'
$gacRoot = Join-Path $env:WINDIR 'Microsoft.NET\assembly'
$mainXaml = Join-Path $projectDirectory 'MainWindow.xaml'
$widgetXaml = Join-Path $projectDirectory 'DesktopWidget.xaml'
$manifestPath = Join-Path $projectDirectory 'app.manifest'
$iconPath = Join-Path $repoRoot 'assets\khayyam-icon.ico'
$calendarDataPath = Join-Path $repoRoot 'iran-calendar-events.json'
$brandImagePath = Join-Path $repoRoot 'assets\khayyam-icon.png'
$fontPath = Join-Path $repoRoot 'assets\fonts\Vazirmatn-Regular.ttf'
$fontLicensePath = Join-Path $repoRoot 'assets\fonts\OFL.txt'
$stagedExecutable = Join-Path $buildDirectory 'jalawidget.exe'

if ([string]::IsNullOrWhiteSpace($OutputDirectory)) {
    $OutputDirectory = Join-Path $repoRoot 'dist'
}
if (-not [System.IO.Path]::IsPathRooted($OutputDirectory)) {
    $OutputDirectory = Join-Path $repoRoot $OutputDirectory
}
$OutputDirectory = [System.IO.Path]::GetFullPath($OutputDirectory)

if (-not (Test-Path -LiteralPath $compiler)) {
    throw "The .NET Framework C# compiler was not found: $compiler"
}

New-Item -ItemType Directory -Force -Path $buildDirectory | Out-Null
$sourceFiles = @(
    (Join-Path $projectDirectory 'Program.cs'),
    (Join-Path $projectDirectory 'AssemblyInfo.cs'),
    (Join-Path $projectDirectory 'DesktopShortcutService.cs'),
    (Join-Path $projectDirectory 'MainWindowController.cs'),
    (Join-Path $projectDirectory 'ReleaseUpdateService.cs'),
    (Join-Path $projectDirectory 'DesktopWidgetController.cs'),
    (Join-Path $projectDirectory 'SystemTrayController.cs'),
    (Join-Path $projectDirectory 'TaskbarDateController.cs'),
    (Join-Path $projectDirectory 'CalendarEngine.cs'),
    (Join-Path $projectDirectory 'CalendarEventCatalog.cs')
)

$compilerArguments = @(
    '/nologo',
    '/target:winexe',
    '/platform:x64',
    '/optimize+',
    '/langversion:5',
    "/out:$stagedExecutable",
    '/reference:System.dll',
    '/reference:System.Core.dll',
    '/reference:System.Drawing.dll',
    '/reference:System.Web.Extensions.dll',
    '/reference:System.Windows.Forms.dll',
    ("/reference:" + (Join-Path $gacRoot "GAC_MSIL\UIAutomationClient\$gacVersion\UIAutomationClient.dll")),
    ("/reference:" + (Join-Path $gacRoot "GAC_MSIL\UIAutomationTypes\$gacVersion\UIAutomationTypes.dll")),
    ("/reference:" + (Join-Path $gacRoot "GAC_MSIL\System.Xaml\v4.0_4.0.0.0__b77a5c561934e089\System.Xaml.dll")),
    ("/reference:" + (Join-Path $gacRoot "GAC_MSIL\WindowsBase\$gacVersion\WindowsBase.dll")),
    ("/reference:" + (Join-Path $gacRoot "GAC_64\PresentationCore\$gacVersion\PresentationCore.dll")),
    ("/reference:" + (Join-Path $gacRoot "GAC_MSIL\PresentationFramework\$gacVersion\PresentationFramework.dll")),
    "/resource:$mainXaml,JalaliWidget.MainWindow.xaml",
    "/resource:$widgetXaml,JalaliWidget.DesktopWidget.xaml",
    "/resource:$calendarDataPath,iran-calendar-events.json",
    "/resource:$brandImagePath,Assets/khayyam-icon.png",
    "/resource:$fontPath,Assets/Fonts/Vazirmatn-Regular.ttf",
    "/resource:$fontLicensePath,Assets/Fonts/OFL.txt",
    "/win32manifest:$manifestPath",
    "/win32icon:$iconPath"
) + $sourceFiles

& $compiler @compilerArguments
if ($LASTEXITCODE -ne 0) {
    throw "C# compilation failed with exit code $LASTEXITCODE."
}

New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
Copy-Item -LiteralPath $stagedExecutable -Destination (Join-Path $OutputDirectory 'jalawidget.exe') -Force

Write-Output "Built $((Join-Path $OutputDirectory 'jalawidget.exe'))"
