using System.ComponentModel;
using System.Diagnostics;
using System.Text;

namespace Wootc.Shell.Core.MediaWriter;

// One helper start. Elevated starts go through the Windows elevation prompt
// (ShellExecute "runas"), which forwards no standard stream: the helper
// reports through its --events file, which the client always reads.
public sealed record HelperLaunch(string FileName, IReadOnlyList<string> Arguments, bool Elevated, Action<string>? StandardError = null);

public interface IHelperProcess : IDisposable
{
    // Completes with the helper's exit code.
    Task<int> Exited { get; }
    // Best effort: an elevated helper cannot be stopped by the unelevated
    // shell; the cancel file is how it is asked to stop.
    void Kill();
}

public interface IHelperProcessLauncher
{
    // Throws HelperElevationDeclinedException when the person refuses the
    // elevation prompt, and FileNotFoundException when the helper is absent.
    IHelperProcess Start(HelperLaunch launch);
}

public sealed class HelperElevationDeclinedException : Exception
{
    public HelperElevationDeclinedException() : base("The administrator permission request was declined") { }
}

public sealed class SystemHelperProcessLauncher : IHelperProcessLauncher
{
    private const int ErrorCancelled = 1223;

    public IHelperProcess Start(HelperLaunch launch)
    {
        if (!File.Exists(launch.FileName)) throw new FileNotFoundException("The media helper is missing", launch.FileName);
        var info = new ProcessStartInfo(launch.FileName) { WorkingDirectory = Path.GetDirectoryName(launch.FileName) ?? "" };
        if (launch.Elevated)
        {
            info.UseShellExecute = true;
            info.Verb = "runas";
            info.WindowStyle = ProcessWindowStyle.Hidden;
            info.Arguments = WindowsCommandLine.Join(launch.Arguments);
        }
        else
        {
            info.UseShellExecute = false;
            info.CreateNoWindow = true;
            info.RedirectStandardError = launch.StandardError is not null;
            info.StandardErrorEncoding = launch.StandardError is not null ? new UTF8Encoding(false) : null;
            foreach (string argument in launch.Arguments) info.ArgumentList.Add(argument);
        }
        Process process;
        try { process = Process.Start(info) ?? throw new InvalidOperationException("The media helper did not start"); }
        catch (Win32Exception error) when (launch.Elevated && error.NativeErrorCode == ErrorCancelled) { throw new HelperElevationDeclinedException(); }
        return new SystemHelperProcess(process, launch.Elevated ? null : launch.StandardError);
    }

    private sealed class SystemHelperProcess : IHelperProcess
    {
        private readonly Process process;
        public Task<int> Exited { get; }

        public SystemHelperProcess(Process process, Action<string>? standardError)
        {
            this.process = process;
            Exited = WaitAsync(standardError);
        }

        private async Task<int> WaitAsync(Action<string>? standardError)
        {
            if (standardError is not null)
                while (await process.StandardError.ReadLineAsync() is { } line) standardError(line);
            await process.WaitForExitAsync();
            return process.ExitCode;
        }

        public void Kill()
        {
            try { if (!process.HasExited) process.Kill(entireProcessTree: true); }
            catch (Exception error) when (error is InvalidOperationException or Win32Exception or NotSupportedException) { }
        }

        public void Dispose() => process.Dispose();
    }
}

// ShellExecute takes one command-line string; the helper's Go runtime splits
// it with the CommandLineToArgvW rules. Quoting follows those rules, so a
// path with spaces, quotes or trailing backslashes arrives unchanged.
public static class WindowsCommandLine
{
    public static string Join(IEnumerable<string> arguments) => string.Join(' ', arguments.Select(Quote));

    public static string Quote(string argument)
    {
        if (argument.Length != 0 && argument.IndexOfAny([' ', '\t', '\n', '\v', '"']) < 0) return argument;
        var quoted = new StringBuilder("\"");
        int backslashes = 0;
        foreach (char character in argument)
        {
            if (character == '\\') { backslashes++; continue; }
            // Backslashes before a quote are doubled, and the quote escaped.
            quoted.Append('\\', character == '"' ? backslashes * 2 + 1 : backslashes);
            backslashes = 0;
            quoted.Append(character);
        }
        // Backslashes before the closing quote are doubled.
        quoted.Append('\\', backslashes * 2);
        return quoted.Append('"').ToString();
    }
}
