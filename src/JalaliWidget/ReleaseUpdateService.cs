using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Net;
using System.Reflection;
using System.Threading.Tasks;
using System.Web.Script.Serialization;

namespace JalaliWidget
{
    internal sealed class ReleaseUpdate
    {
        internal Version Version { get; private set; }
        internal string VersionText { get; private set; }
        internal Uri DownloadUri { get; private set; }

        internal ReleaseUpdate(Version version, string versionText, Uri downloadUri)
        {
            Version = version;
            VersionText = versionText;
            DownloadUri = downloadUri;
        }
    }

    internal static class ReleaseUpdateService
    {
        private const string LatestReleaseApi = "https://api.github.com/repos/shahabsaalami/jalali-widget/releases/latest";

        internal static Version CurrentVersion
        {
            get
            {
                Version version = Assembly.GetExecutingAssembly().GetName().Version;
                return new Version(version.Major, version.Minor, Math.Max(version.Build, 0));
            }
        }

        internal static string CurrentVersionText
        {
            get { return CurrentVersion.ToString(3); }
        }

        internal static async Task<ReleaseUpdate> GetLatestReleaseAsync()
        {
            string json;
            using (WebClient client = CreateWebClient())
            {
                client.Headers[HttpRequestHeader.Accept] = "application/vnd.github+json";
                json = await client.DownloadStringTaskAsync(new Uri(LatestReleaseApi));
            }

            JavaScriptSerializer serializer = new JavaScriptSerializer();
            Dictionary<string, object> release = serializer.DeserializeObject(json) as Dictionary<string, object>;
            if (release == null)
            {
                throw new InvalidDataException("پاسخ انتشار GitHub قابل خواندن نیست.");
            }

            string tagName = GetString(release, "tag_name");
            string versionText = tagName.StartsWith("v", StringComparison.OrdinalIgnoreCase)
                ? tagName.Substring(1)
                : tagName;
            Version version;
            if (!Version.TryParse(versionText, out version) || version.Build < 0)
            {
                throw new InvalidDataException("شماره نسخه انتشار معتبر نیست.");
            }

            object[] assets = release.ContainsKey("assets") ? release["assets"] as object[] : null;
            if (assets == null)
            {
                throw new InvalidDataException("فایل اجرایی در انتشار پیدا نشد.");
            }

            foreach (object assetObject in assets)
            {
                Dictionary<string, object> asset = assetObject as Dictionary<string, object>;
                if (asset == null || !string.Equals(GetString(asset, "name"), "jalawidget.exe", StringComparison.OrdinalIgnoreCase))
                {
                    continue;
                }

                Uri downloadUri;
                if (!Uri.TryCreate(GetString(asset, "browser_download_url"), UriKind.Absolute, out downloadUri) || downloadUri.Scheme != Uri.UriSchemeHttps)
                {
                    throw new InvalidDataException("پیوند دانلود انتشار معتبر نیست.");
                }

                return new ReleaseUpdate(version, version.ToString(3), downloadUri);
            }

            throw new InvalidDataException("فایل اجرایی در انتشار پیدا نشد.");
        }

        internal static async Task<string> DownloadAsync(ReleaseUpdate update)
        {
            string downloadsDirectory = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
                "Downloads");
            Directory.CreateDirectory(downloadsDirectory);

            string fileName = "KhayyamNama-v" + update.VersionText + ".exe";
            string destinationPath = GetAvailablePath(downloadsDirectory, fileName);
            string temporaryPath = destinationPath + ".download";

            try
            {
                using (WebClient client = CreateWebClient())
                {
                    await client.DownloadFileTaskAsync(update.DownloadUri, temporaryPath);
                }

                if (!File.Exists(temporaryPath) || new FileInfo(temporaryPath).Length == 0)
                {
                    throw new InvalidDataException("فایل دریافت‌شده خالی است.");
                }

                File.Move(temporaryPath, destinationPath);
                return destinationPath;
            }
            finally
            {
                if (File.Exists(temporaryPath))
                {
                    File.Delete(temporaryPath);
                }
            }
        }

        private static WebClient CreateWebClient()
        {
            WebClient client = new WebClient();
            client.Headers[HttpRequestHeader.UserAgent] = "KhayyamNama/" + CurrentVersionText;
            return client;
        }

        private static string GetString(Dictionary<string, object> values, string key)
        {
            object value;
            return values.TryGetValue(key, out value) ? Convert.ToString(value, CultureInfo.InvariantCulture) : string.Empty;
        }

        private static string GetAvailablePath(string directory, string fileName)
        {
            string path = Path.Combine(directory, fileName);
            if (!File.Exists(path))
            {
                return path;
            }

            string nameWithoutExtension = Path.GetFileNameWithoutExtension(fileName);
            string extension = Path.GetExtension(fileName);
            int suffix = 2;
            do
            {
                path = Path.Combine(directory, nameWithoutExtension + "-" + suffix.ToString(CultureInfo.InvariantCulture) + extension);
                suffix++;
            }
            while (File.Exists(path));

            return path;
        }
    }
}
