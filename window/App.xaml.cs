using System;
using System.Windows;

namespace Sraka
{
    /// <summary>Drawings and folders that are dropped on the program's icon come as arguments and go onto the list.</summary>
    public partial class App : Application
    {
        protected override void OnStartup(StartupEventArgs e)
        {
            base.OnStartup(e);
            DispatcherUnhandledException += (s, x) =>
            {
                x.Handled = true;
                MessageBox.Show("Zgodila se je napaka:\n" + x.Exception.Message, "SRAKA", MessageBoxButton.OK, MessageBoxImage.Error);
            };
            var w = new MainWindow();
            MainWindow = w;
            w.Show();
            if (e.Args.Length > 0) w.Add(e.Args);
        }
    }
}
