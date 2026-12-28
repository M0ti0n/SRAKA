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
        public string Label { get { return new[] { "Čaka", "Pretvarjam …", "Pretvorjeno", "Pretvorjeno, preveri", "Ni uspelo" }[(int)State]; } }
        public string RemoveName { get { return "Odstrani " + Name; } }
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
            var cut = ((System.Collections.IEnumerable)r["short"]).Cast<string>().ToList();
            var lost = (IDictionary<string, object>)r["lost"];
            int unread = (int)r["unread"], homeless = (int)r["homeless"];
            var tip = new List<string> { "Narejeno: " + string.Join(", ", files) };
            if (cut.Count > 0) tip.Add("Prekratko v datoteki 1:1 (po tem ne meri in ne reži): " + string.Join(", ", cut));
            if (lost.Count > 0) tip.Add("Manjka: " + string.Join(", ", lost.Select(x => x.Value + " × " + x.Key)));
            if (unread > 0) tip.Add("CADCraft ni prebral predmetov: " + unread);
            if (homeless > 0) tip.Add("Pogledov, ki niso na nobenem listu: " + homeless);
            string more = cut.Count == 1 ? "Pogled z izpuščenim kosom je prekratek"
                : cut.Count > 1 ? "Pogledi z izpuščenim kosom so prekratki"
                : lost.Count > 0 || unread > 0 || homeless > 0 ? "Nekaj predmetov manjka"
                : files.Count > 1 ? "2 datoteki: list in pogledi 1:1" : "1 datoteka: list";
            Set(cut.Count > 0 || lost.Count > 0 || unread > 0 || homeless > 0 ? State.Look : State.Good, more, string.Join("\n", tip));
        }

        static string Why(string code)
        {
            switch (code)
            {
                case "missing": return "Risbe ni več tam";
                case "read": return "Risbe ne morem prebrati";
                case "not_dwg": return "To ni risba DWG";
                case "no_cadcraft": return "Manjka CADCraft; razpakiraj cel ZIP";
                case "open": return "CADCraft risbe ne odpre";
                case "empty": return "Risba je prazna";
                case "folder": return "Ciljne mape ne morem narediti";
                case "locked": return "DXF je odprt v drugem programu";
                case "write": return "V ciljno mapo ne morem pisati";
                default: return "Pretvornik se je ustavil z napako";
            }
        }
    }
}
