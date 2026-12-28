using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows;
using System.Windows.Interop;

namespace Sraka
{
    static class Folders
    {
        [DllImport("shlwapi", CharSet = CharSet.Unicode)] static extern int StrCmpLogicalW(string a, string b);
        sealed class AsExplorer : IComparer<string> { public int Compare(string a, string b) { return StrCmpLogicalW(a, b); } }

        /// <summary>The drawings in a folder and in all folders below it, in the order of Explorer. What cannot be opened is left out.</summary>
        public static IEnumerable<string> Drawings(string folder, CancellationToken stop)
        {
            var todo = new Stack<string>();
            todo.Push(folder);
            while (todo.Count > 0 && !stop.IsCancellationRequested)
            {
                string at = todo.Pop();
                string[] files, below;
                try
                {
                    files = Directory.GetFiles(at).Where(IsDrawing).ToArray();
                    below = Directory.GetDirectories(at).Where(d => (File.GetAttributes(d) & FileAttributes.ReparsePoint) == 0).ToArray();
                }
                catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { continue; }
                foreach (string f in files.OrderBy(Path.GetFileName, new AsExplorer())) yield return f;
                foreach (string d in below.OrderByDescending(Path.GetFileName, new AsExplorer())) todo.Push(d);
            }
        }

        public static bool IsDrawing(string path) { return path.EndsWith(".dwg", StringComparison.OrdinalIgnoreCase); }

        // ---- the window of Windows for choosing a folder; .NET Framework itself only has the old one with the tree
        [ComImport, Guid("DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7")] class OpenDialog { }

        [ComImport, Guid("42F85136-DB7E-439C-85F1-E4075D135FC8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IFileDialog
        {
            [PreserveSig] int Show(IntPtr owner);
            void SetFileTypes(); void SetFileTypeIndex(); void GetFileTypeIndex(); void Advise(); void Unadvise();
            void SetOptions(uint options);
            void GetOptions(out uint options);
            void SetDefaultFolder(IShellItem item);
            void SetFolder(IShellItem item);
            void GetFolder(out IShellItem item);
            void GetCurrentSelection(out IShellItem item);
            void SetFileName([MarshalAs(UnmanagedType.LPWStr)] string name);
            void GetFileName([MarshalAs(UnmanagedType.LPWStr)] out string name);
            void SetTitle([MarshalAs(UnmanagedType.LPWStr)] string title);
            void SetOkButtonLabel([MarshalAs(UnmanagedType.LPWStr)] string text);
            void SetFileNameLabel([MarshalAs(UnmanagedType.LPWStr)] string text);
            void GetResult(out IShellItem item);
        }

        [ComImport, Guid("43826D1E-E718-42EE-BC55-A1E261C37BFE"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IShellItem
        {
            void BindToHandler(); void GetParent();
            void GetDisplayName(uint what, [MarshalAs(UnmanagedType.LPWStr)] out string name);
        }

        [DllImport("shell32", CharSet = CharSet.Unicode, PreserveSig = false)]
        static extern void SHCreateItemFromParsingName(string path, IntPtr context, [MarshalAs(UnmanagedType.LPStruct)] Guid kind, out IShellItem item);

        /// <summary>The chosen folder, or null.</summary>
        public static string Choose(Window owner, string title, string from)
        {
            var d = (IFileDialog)new OpenDialog();
            uint options;
            d.GetOptions(out options);
            d.SetOptions(options | 0x20 | 0x40);       // folders, and only such that are real
            d.SetTitle(title);
            d.SetOkButtonLabel("Select folder");
            if (!string.IsNullOrEmpty(from) && Directory.Exists(from))
            {
                IShellItem start;
                SHCreateItemFromParsingName(from, IntPtr.Zero, typeof(IShellItem).GUID, out start);
                d.SetFolder(start);
            }
            if (d.Show(new WindowInteropHelper(owner).Handle) != 0) return null;
            IShellItem chosen;
            string path;
            d.GetResult(out chosen);
            chosen.GetDisplayName(0x80058000, out path);
            return path;
        }
    }
}
