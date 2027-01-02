using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;

namespace Sraka
{
    public partial class MainWindow : Window
    {
        readonly ObservableCollection<Drawing> drawings = new ObservableCollection<Drawing>();
        readonly Dictionary<string, Drawing> byPath = new Dictionary<string, Drawing>(StringComparer.OrdinalIgnoreCase);
        static readonly string Memory = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "SRAKA", "destination.txt");
        static readonly string RealSize = Path.Combine(Path.GetDirectoryName(Memory), "1-1.txt");      // separate, same or none

        CancellationTokenSource running;             // while it converts
        CancellationTokenSource search = new CancellationTokenSource();      // for the drawings in folders
        int searching, done;
        string note;                                 // said once, until the next thing happens
        bool over;

        public MainWindow()
        {
            InitializeComponent();
            list.ItemsSource = drawings;
            target.Text = Remembered();
            string how = RememberedRealSize();
            foreach (RadioButton b in new[] { separate, same, none })
            {
                b.IsChecked = b.Name == how;
                b.Checked += (s, e) => Remember();         // and not Click, which a screen reader does not make
            }
            target.TextChanged += (s, e) => { targetFrame.BorderBrush = Paint("#8A939E"); };
            PreviewDragEnter += OnOver;                  // before the box for the folder, which would refuse files
            PreviewDragOver += OnOver;
            PreviewDragLeave += (s, e) => { over = false; Refresh(); };
            PreviewDrop += OnDrop;
            StateChanged += (s, e) => Fit();
            Closing += (s, e) => { search.Cancel(); if (running != null) running.Cancel(); Remember(); };
            Refresh();
        }

        static Brush Paint(string color) { return (Brush)new BrushConverter().ConvertFromString(color); }

        // ---- the folder for the results

        static string Remembered()
        {
            try { string s = File.ReadAllText(Memory).Trim(); if (s.Length > 0) return s; }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { }
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "SRAKA");
        }

        static string RememberedRealSize()
        {
            try { string s = File.ReadAllText(RealSize).Trim(); if (s == "separate" || s == "same" || s == "none") return s; }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { }
            return File.Exists(Path.Combine(Path.GetDirectoryName(Memory), "no-1-1")) ? "none" : "separate";        // the file of 0.2.2
        }

        string HowRealSize() { return same.IsChecked == true ? "same" : none.IsChecked == true ? "none" : "separate"; }

        void Remember()
        {
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(Memory));
                File.WriteAllText(Memory, target.Text.Trim());
                File.WriteAllText(RealSize, HowRealSize());
            }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { }
        }

        /// <summary>The folder that is written in the box, or null, and then it is said what is wrong.</summary>
        string Target()
        {
            string s = target.Text.Trim().Trim('"');
            try
            {
                if (s.Length > 2 && (s[1] == ':' && s[2] == '\\' || s.StartsWith("\\\\")) && s.IndexOfAny(Path.GetInvalidPathChars()) < 0 && s.IndexOfAny(new[] { '*', '?' }) < 0) return Path.GetFullPath(s);
            }
            catch (Exception e) when (e is ArgumentException || e is NotSupportedException || e is IOException) { }
            Say("Enter the full path of the destination folder, for example D:\\DXF, or browse for it.");
            targetFrame.BorderBrush = Paint("#A3231B");
            target.Focus();
            return null;
        }

        void OnChoose(object sender, RoutedEventArgs e)
        {
            string s = Folders.Choose(this, "Where should the DXF files go?", target.Text.Trim());
            if (s == null) return;
            target.Text = s;
            Remember();
            Say(null);
        }

        void OnOpen(object sender, RoutedEventArgs e)
        {
            string s = Target();
            if (s == null) return;
            if (!Directory.Exists(s)) { Say("This folder does not exist yet: " + s); return; }
            Process.Start("explorer.exe", "\"" + s + "\"");
        }

        // ---- onto the list

        void OnOver(object sender, DragEventArgs e)
        {
            if (!e.Data.GetDataPresent(DataFormats.FileDrop)) return;
            e.Effects = DragDropEffects.Copy;
            e.Handled = true;
            if (!over) { over = true; Refresh(); }
        }

        void OnDrop(object sender, DragEventArgs e)
        {
            over = false;
            var paths = e.Data.GetData(DataFormats.FileDrop) as string[];
            if (paths == null) { Refresh(); return; }
            e.Handled = true;
            Activate();
            Add(paths);
        }

        void OnAddFiles(object sender, RoutedEventArgs e)
        {
            var d = new Microsoft.Win32.OpenFileDialog { Title = "Add drawings", Filter = "DWG drawings (*.dwg)|*.dwg", Multiselect = true };
            if (d.ShowDialog(this) == true) Add(d.FileNames);
        }

        void OnAddFolder(object sender, RoutedEventArgs e)
        {
            string s = Folders.Choose(this, "Add all drawings from a folder", null);
            if (s != null) Add(new[] { s });
        }

        /// <summary>Puts drawings, and all drawings of folders, onto the list. A finished drawing that comes again waits again.</summary>
        public async void Add(IEnumerable<string> paths)
        {
            note = null;
            var stop = search.Token;
            int found = 0, other = 0;
            bool folders = false;
            searching++;
            Refresh();
            foreach (string p in paths.Select(Whole).ToList())
            {
                if (p != null && Folders.IsDrawing(p) && File.Exists(p)) { Put(p); found++; continue; }
                if (p == null || !await Task.Run(() => Directory.Exists(p))) { other++; continue; }
                folders = true;
                using (var all = Folders.Drawings(p, stop).GetEnumerator())
                    while (!stop.IsCancellationRequested)
                    {
                        // a hundred at a time: they appear while the search goes on, and the window stays awake
                        var some = await Task.Run(() => { var l = new List<string>(); var t = Stopwatch.StartNew(); while (l.Count < 100 && t.ElapsedMilliseconds < 300 && all.MoveNext()) l.Add(all.Current); return Tuple.Create(l, l.Count < 100 && t.ElapsedMilliseconds < 300); });
                        if (stop.IsCancellationRequested) break;
                        foreach (string f in some.Item1) Put(f);
                        found += some.Item1.Count;
                        Refresh();
                        if (some.Item2) break;
                    }
            }
            searching--;
            if (stop.IsCancellationRequested) { Refresh(); return; }
            Say(other > 0 ? "Only DWG drawings go on the list. Left out: " + other : found == 0 && folders ? "There are no DWG drawings in this folder." : null);
        }

        static string Whole(string path)
        {
            try { return Path.GetFullPath(path); }
            catch (Exception e) when (e is ArgumentException || e is NotSupportedException || e is IOException) { return null; }
        }

        void Put(string path)
        {
            Drawing d;
            if (byPath.TryGetValue(path, out d)) { if (d.Done) d.Set(State.Waiting); return; }
            byPath[path] = d = new Drawing(path);
            drawings.Add(d);
        }

        void Remove(Drawing d)
        {
            if (d == null || d.State == State.Working) return;
            drawings.Remove(d);
            byPath.Remove(d.Path);
            Say(null);
        }

        void OnRemove(object sender, RoutedEventArgs e) { Remove(((FrameworkElement)sender).DataContext as Drawing); }

        void OnListKey(object sender, KeyEventArgs e)
        {
            if (e.Key != Key.Delete) return;
            foreach (Drawing d in list.SelectedItems.Cast<Drawing>().ToList()) Remove(d);
            e.Handled = true;
        }

        void OnClear(object sender, RoutedEventArgs e)
        {
            search.Cancel();
            search = new CancellationTokenSource();
            drawings.Clear();
            byPath.Clear();
            Say(null);
        }

        // ---- converting

        async void OnGo(object sender, RoutedEventArgs e)
        {
            if (running != null) return;
            string folder = Target();
            if (folder == null) return;
            if (!Converter.Complete) { Say("The folder \"program\" is missing beside SRAKA. Unpack the whole ZIP first, then start SRAKA from the unpacked folder."); return; }
            Remember();
            running = new CancellationTokenSource();
            string how = HowRealSize();
            done = 0;
            note = null;
            string problem = null;
            try
            {
                Drawing d;
                while (!running.IsCancellationRequested && (d = drawings.FirstOrDefault(x => x.State == State.Waiting)) != null)
                {
                    d.Set(State.Working);
                    list.ScrollIntoView(d);
                    Refresh();
                    IDictionary<string, object> r = null;
                    try { r = await Converter.Convert(d.Path, folder, how, running.Token); }
                    catch (Exception x) { problem = "The converter cannot be started: " + x.Message; }
                    if (r == null) { d.Set(State.Waiting); break; }      // stopped: it waits again
                    d.Set(r);
                    done++;
                }
            }
            finally
            {
                running.Dispose();
                running = null;
                Say(problem);
            }
        }

        void OnStop(object sender, RoutedEventArgs e) { if (running != null) running.Cancel(); }

        // ---- what is seen

        void Say(string what) { note = what; Refresh(); }

        void Refresh()
        {
            int waiting = drawings.Count(d => d.State == State.Waiting), look = drawings.Count(d => d.State == State.Look), bad = drawings.Count(d => d.State == State.Bad), good = drawings.Count(d => d.State == State.Good) + look;
            bool busy = running != null, any = drawings.Count > 0;

            empty.Visibility = any ? Visibility.Collapsed : Visibility.Visible;
            full.Visibility = any ? Visibility.Visible : Visibility.Collapsed;
            frame.Fill = Paint(over ? "#FFF3D1" : "#FFFFFF");
            frame.Stroke = Paint(over ? "#14161A" : any ? "#C3CAD2" : "#7D8792");
            frame.StrokeDashArray = over || !any ? new DoubleCollection { 3, 2 } : null;

            clear.Visibility = any && !busy ? Visibility.Visible : Visibility.Hidden;
            target.IsReadOnly = busy;
            choose.IsEnabled = !busy;
            separate.IsEnabled = same.IsEnabled = none.IsEnabled = !busy;
            stop.Visibility = busy ? Visibility.Visible : Visibility.Collapsed;
            open.Visibility = !busy && any && waiting == 0 ? Visibility.Visible : Visibility.Collapsed;
            go.Visibility = !busy && open.Visibility != Visibility.Visible ? Visibility.Visible : Visibility.Collapsed;
            go.IsEnabled = waiting > 0;

            bar.Visibility = busy ? Visibility.Visible : Visibility.Collapsed;
            int all = done + waiting + 1;
            if (busy) bar.Value = (done + 0.5) / all;

            string said = busy ? "Converting " + (done + 1) + " of " + all
                : note != null ? note
                : !any ? (searching > 0 ? "Looking for drawings…" : "No drawings on the list yet")
                : waiting > 0 ? drawings.Count + (drawings.Count == 1 ? " drawing" : " drawings") + " on the list" + (waiting < drawings.Count ? "  ·  waiting: " + waiting : "") + (searching > 0 ? "  ·  still looking…" : "")
                : "Converted: " + good + (look > 0 ? "  ·  to check: " + look : "") + (bad > 0 ? "  ·  failed: " + bad : "");
            if (status.Text == said) return;
            status.Text = said;
            var peer = System.Windows.Automation.Peers.UIElementAutomationPeer.FromElement(status);
            if (peer != null) peer.RaiseAutomationEvent(System.Windows.Automation.Peers.AutomationEvents.LiveRegionChanged);
        }

        /// <summary>The heads of the columns stay above their columns also when the list has a scroll bar.</summary>
        void OnScroll(object sender, ScrollChangedEventArgs e)
        {
            heads.Margin = new Thickness(0, 0, e.ExtentHeight > e.ViewportHeight ? SystemParameters.VerticalScrollBarWidth : 0, 0);
        }

        // ---- the row at the top

        void OnMinimize(object sender, RoutedEventArgs e) { WindowState = WindowState.Minimized; }
        void OnMaximize(object sender, RoutedEventArgs e) { WindowState = WindowState == WindowState.Maximized ? WindowState.Normal : WindowState.Maximized; }
        void OnClose(object sender, RoutedEventArgs e) { Close(); }

        [DllImport("user32")] static extern int GetSystemMetrics(int what);

        /// <summary>A maximized window reaches over the edge of the screen by its border.</summary>
        void Fit()
        {
            bool big = WindowState == WindowState.Maximized;
            var dpi = VisualTreeHelper.GetDpi(this);
            root.Margin = big ? new Thickness((GetSystemMetrics(32) + GetSystemMetrics(92)) / dpi.DpiScaleX, (GetSystemMetrics(33) + GetSystemMetrics(92)) / dpi.DpiScaleY, (GetSystemMetrics(32) + GetSystemMetrics(92)) / dpi.DpiScaleX, (GetSystemMetrics(33) + GetSystemMetrics(92)) / dpi.DpiScaleY) : new Thickness(0);
            maximizeSign.Data = Geometry.Parse(big ? "M1.5,3.5 L8.5,3.5 L8.5,10.5 L1.5,10.5 Z M3.5,3.5 L3.5,1.5 L10.5,1.5 L10.5,8.5 L8.5,8.5" : "M1.5,1.5 L10.5,1.5 L10.5,10.5 L1.5,10.5 Z");
            System.Windows.Automation.AutomationProperties.SetName(maximize, big ? "Restore" : "Maximize");
        }
    }
}
