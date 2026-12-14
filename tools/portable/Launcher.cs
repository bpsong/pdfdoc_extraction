// Windows x64 console launcher. The runtime lives next to the EXE, never in PATH.
using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;

internal static class Launcher
{
    static int Main(string[] args)
    {
        try
        {
            AppContext.SetSwitch("Switch.System.IO.UseLegacyPathHandling", false);
            AppContext.SetSwitch("Switch.System.IO.BlockLongPaths", false);
            var assembly = Assembly.GetExecutingAssembly();
            var home = Path.GetDirectoryName(assembly.Location);
            var data = Directory.CreateDirectory(Path.Combine(home, "DocFlowData")).FullName;
            using (var instance = new FileStream(Path.Combine(data, "launcher.lock"),
                       FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None))
            {
                var bundle = assembly.GetManifestResourceNames()[0];
                var runtime = Path.Combine(data, bundle);
                if (!Directory.Exists(runtime))
                {
                    Console.WriteLine("Preparing DocFlow for first use. Please wait...");
                    var stage = Path.Combine(data, "tmp-" + Guid.NewGuid().ToString("N").Substring(0, 10));
                    using (var archive = new ZipArchive(assembly.GetManifestResourceStream(bundle)))
                        archive.ExtractToDirectory(stage);
                    Directory.Move(stage, runtime);
                }
                var start = new ProcessStartInfo(Path.Combine(runtime, "python.exe"),
                    "-B -u -m tools.portable.launch");
                start.UseShellExecute = false;
                start.WorkingDirectory = Path.Combine(runtime, "app");
                start.EnvironmentVariables["DOCFLOW_DATA"] = data;
                if (Array.IndexOf(args, "--no-browser") >= 0)
                    start.Arguments += " --no-browser";
                if (Array.IndexOf(args, "--set-key") >= 0)
                    start.Arguments += " --set-key";
                Console.CancelKeyPress += delegate(object sender, ConsoleCancelEventArgs e) {
                    e.Cancel = true;
                };
                using (var child = Process.Start(start))
                {
                    child.WaitForExit();
                    if (child.ExitCode == 0) return 0;
                }
            }
            Console.Error.WriteLine("DocFlow stopped. Check the messages above and DocFlowData logs.");
        }
        catch (IOException error)
        {
            Console.Error.WriteLine("Cannot open DocFlow. Check for another running copy, a long folder path or insufficient disk space. {0}", error.Message);
        }
        catch (Exception error)
        {
            Console.Error.WriteLine("Could not start DocFlow ({0}). Use a short, writable local folder.", error.GetType().Name);
        }
        if (!Console.IsInputRedirected) {
            Console.WriteLine("Press Enter to close.");
            Console.ReadLine();
        }
        return 1;
    }
}
