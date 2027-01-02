using System.Collections.Generic;
using System.ComponentModel;
using System.IO;
using System.Linq;

namespace Sraka
{
    public enum State { Waiting, Working, Good, Look, Bad }

    /// <summary>One drawing on the list, and in words what became of it.</summary>
    public sealed class Drawing : INotifyPropertyChanged
    {
        public event PropertyChangedEventHandler PropertyChanged;

        public string Path { get; }
        public string Name { get; }
        public string Folder { get; }
        public State State { get; private set; }
        public string More { get; private set; } = "";
        public string Tip { get; private set; }

        public Drawing(string path)
        {
            Path = path;
            Name = System.IO.Path.GetFileName(path);
            var d = new DirectoryInfo(System.IO.Path.GetDirectoryName(path));
            Folder = d.Parent == null || d.Parent.Parent == null ? d.FullName : d.Parent.Name + "\\" + d.Name;     // the last two are enough to know it; the whole path is in the tooltip
        }

        public bool Done { get { return State == State.Good || State == State.Look || State == State.Bad; } }
        public string Label { get { return new[] { "Waiting", "Converting…", "Converted", "Converted, please check", "Failed" }[(int)State]; } }
        public string RemoveName { get { return "Remove " + Name; } }
        public string Spoken { get { return Name + ", " + Label + (More.Length > 0 ? ", " + More : ""); } }

        public void Set(State state, string more = "", string tip = null)
        {
            State = state;
            More = more;
            Tip = tip;
            if (PropertyChanged != null) PropertyChanged(this, new PropertyChangedEventArgs(null));
        }

        /// <summary>What the converter said (the JSON of engine/convert.py).</summary>
        public void Set(IDictionary<string, object> r)
        {
            if (!(bool)r["ok"]) { Set(State.Bad, Why((string)r["why"]), (string)r["text"]); return; }
            var files = ((System.Collections.IEnumerable)r["files"]).Cast<string>().ToList();
            var made = ((System.Collections.IEnumerable)r["made"]).Cast<string>().ToList();
            var cut = ((System.Collections.IEnumerable)r["short"]).Cast<string>().ToList();
            var lost = (IDictionary<string, object>)r["lost"];
            int unread = (int)r["unread"], homeless = (int)r["homeless"];
            var tip = new List<string> { "Made: " + string.Join(", ", files) };
            if (cut.Count > 0) tip.Add("Too short in the 1:1 file (do not measure or cut by it): " + string.Join(", ", cut));
            if (lost.Count > 0) tip.Add("Missing: " + string.Join(", ", lost.Select(x => x.Value + " × " + x.Key)));
            if (unread > 0) tip.Add("Objects that CADCraft could not read: " + unread);
            if (homeless > 0) tip.Add("Views that are on no sheet: " + homeless);
            string more = cut.Count == 1 ? "A view with a piece left out is too short"
                : cut.Count > 1 ? "Views with a piece left out are too short"
                : lost.Count > 0 || unread > 0 || homeless > 0 ? "Some objects are missing"
                : made.Count > 1 ? (files.Count > 1 ? "2 files" : "1 file") + ": sheet and " + made[1] + " 1:1" : made[0] == "model" ? "1 file: model 1:1" : "1 file: sheet";
            Set(cut.Count > 0 || lost.Count > 0 || unread > 0 || homeless > 0 ? State.Look : State.Good, more, string.Join("\n", tip));
        }

        static string Why(string code)
        {
            switch (code)
            {
                case "missing": return "The drawing is no longer there";
                case "read": return "The drawing cannot be read";
                case "not_dwg": return "This is not a DWG drawing";
                case "no_cadcraft": return "CADCraft is missing; unpack the whole ZIP";
                case "open": return "CADCraft cannot open it";
                case "empty": return "The drawing is empty";
                case "folder": return "The destination folder cannot be created";
                case "locked": return "The DXF is open in another program";
                case "write": return "Cannot write to the destination folder";
                default: return "The converter stopped with an error";
            }
        }
    }
}
