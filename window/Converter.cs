using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;

namespace Sraka
{
    /// <summary>Runs engine/convert.py, one drawing at a time, in a process of its own: it can be stopped at any moment, and a bad drawing cannot take the window with it.</summary>
    static class Converter
    {
        static readonly string Program = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "program");
        static readonly string Python = Path.Combine(Program, "python", "python.exe"), Script = Path.Combine(Program, "convert.py");

        public static bool Complete { get { return File.Exists(Python) && File.Exists(Script); } }

        /// <summary>Gives what the converter said, or null when it was stopped.</summary>
        public static async Task<IDictionary<string, object>> Convert(string drawing, string folder, bool realSize, CancellationToken stop)
        {
            string temp = Path.Combine(Path.GetTempPath(), "sraka-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(temp);
            try
            {
                var info = new ProcessStartInfo(Python, string.Join(" ", new[] { "-I", "-B", "-X", "utf8", Script, "--json", realSize ? null : "--no-1-1", "--to", folder, drawing }.Where(a => a != null).Select(Quoted)))
                {
                    UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true,
                    StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8, WorkingDirectory = Program
                };
                foreach (string n in new[] { "TMP", "TEMP", "TMPDIR" }) info.EnvironmentVariables[n] = temp;      // so that nothing stays when it is stopped
                using (var job = new Job())
                using (var p = new Process { StartInfo = info, EnableRaisingEvents = true })
                {
                    var ended = new TaskCompletionSource<bool>();
                    p.Exited += (s, e) => ended.TrySetResult(true);
                    p.Start();
                    job.Add(p);
                    using (stop.Register(job.Kill))
                    {
                        var says = p.StandardOutput.ReadToEndAsync();
                        var complains = p.StandardError.ReadToEndAsync();
                        await ended.Task;
                        string line = (await says).Trim(), error = (await complains).Trim();
                        if (line.StartsWith("{")) return new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(line);
                        if (stop.IsCancellationRequested) return null;
                        return new Dictionary<string, object> { { "ok", false }, { "why", "other" }, { "text", error.Length > 0 ? error.Split('\n').Last().Trim() : "Exit code " + p.ExitCode } };
                    }
                }
            }
            finally
            {
                for (int i = 0; i < 10; i++)
                    try { Directory.Delete(temp, true); break; }
                    catch (DirectoryNotFoundException) { break; }
                    catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { Thread.Sleep(50); }      // Windows still holds the files of a stopped program for a moment
            }
        }

        /// <summary>One argument the way Windows programs take a command line apart.</summary>
        static string Quoted(string a)
        {
            var b = new StringBuilder("\"");
            int slashes = 0;
            foreach (char c in a)
            {
                if (c == '\\') { slashes++; continue; }
                b.Append('\\', c == '"' ? 2 * slashes + 1 : slashes).Append(c);
                slashes = 0;
            }
            return b.Append('\\', 2 * slashes).Append('"').ToString();
        }
    }

    /// <summary>A job of Windows: whatever runs in it ends together, also CADCraft that Python has started, and also when the window is closed.</summary>
    sealed class Job : IDisposable
    {
        [StructLayout(LayoutKind.Sequential)]
        struct Limits
        {
            public long PerProcess, PerJob;
            public uint Flags;
            public UIntPtr Least, Most;
            public uint Processes;
            public UIntPtr Affinity;
            public uint Priority, Scheduling;
            public ulong Io1, Io2, Io3, Io4, Io5, Io6;
            public UIntPtr ProcessMemory, JobMemory, PeakProcess, PeakJob;
        }

        [DllImport("kernel32", CharSet = CharSet.Unicode)] static extern IntPtr CreateJobObject(IntPtr security, string name);
        [DllImport("kernel32")] static extern bool SetInformationJobObject(IntPtr job, int what, ref Limits limits, int size);
        [DllImport("kernel32")] static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
        [DllImport("kernel32")] static extern bool TerminateJobObject(IntPtr job, uint code);
        [DllImport("kernel32")] static extern bool CloseHandle(IntPtr handle);

        readonly object gate = new object();
        IntPtr job;

        public Job()
        {
            job = CreateJobObject(IntPtr.Zero, null);
            var l = new Limits { Flags = 0x2000 };       // everything in it ends when the last handle is closed
            SetInformationJobObject(job, 9, ref l, Marshal.SizeOf(typeof(Limits)));
        }

        public void Add(Process p) { try { AssignProcessToJobObject(job, p.Handle); } catch (InvalidOperationException) { } }
        public void Kill() { lock (gate) if (job != IntPtr.Zero) TerminateJobObject(job, 1); }
        public void Dispose() { lock (gate) { if (job != IntPtr.Zero) CloseHandle(job); job = IntPtr.Zero; } }
    }
}
