Option Explicit
Dim shell, folder, shortcut, name
Set shell = CreateObject("WScript.Shell")
For Each name In Array("Desktop", "Startup")
    folder = shell.SpecialFolders(name)
    Set shortcut = shell.CreateShortcut(folder & "\VendaFacil.lnk")
    shortcut.TargetPath = WScript.Arguments(0)
    shortcut.Arguments = Chr(34) & WScript.Arguments(1) & Chr(34)
    shortcut.WorkingDirectory = WScript.Arguments(2)
    shortcut.Description = "Venda Facil - vendas e fiados"
    shortcut.Save
Next
