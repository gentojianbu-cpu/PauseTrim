using System;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Windows.Forms;

class Setup {
    [STAThread]
    static int Main(string[] args) {
        bool test = args.Length == 2 && args[0] == "--extract";
        string home = test ? Path.GetFullPath(args[1]) : Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "Programs", "PauseTrim-1.1.0");
        try {
            if (Directory.Exists(home)) throw new IOException("Folder already exists: " + home);
            if (!test && MessageBox.Show("Install PauseTrim 1.1 and create a Start menu shortcut?\n" + home,
                "PauseTrim", MessageBoxButtons.OKCancel) != DialogResult.OK) return 2;
            using (Stream data = Assembly.GetExecutingAssembly().GetManifestResourceStream("Portable"))
            using (ZipArchive archive = new ZipArchive(data, ZipArchiveMode.Read)) {
                archive.ExtractToDirectory(home);
            }
            if (!test) {
                dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
                string link = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),
                    "PauseTrim 1.1.lnk");
                if (!File.Exists(link)) {
                    dynamic shortcut = shell.CreateShortcut(link);
                    shortcut.TargetPath = Path.Combine(home, "PauseTrim.exe");
                    shortcut.WorkingDirectory = home;
                    shortcut.Save();
                }
                MessageBox.Show("Installed: " + home, "PauseTrim");
            }
            return 0;
        } catch (Exception ex) {
            if (!test) MessageBox.Show(ex.Message, "PauseTrim");
            return 1;
        }
    }
}
