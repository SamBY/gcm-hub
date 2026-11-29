$desktop = [Environment]::GetFolderPath('Desktop')
$W = New-Object -ComObject WScript.Shell
$s = $W.CreateShortcut("$desktop\GCM Hub.lnk")
$s.TargetPath = 'E:\GameCheats\python\pythonw.exe'
$s.Arguments = '"E:\GameCheats\hub\server.py"'
$s.WorkingDirectory = 'E:\GameCheats\hub'
$s.IconLocation = 'E:\GameCheats\hub\icon.ico'
$s.Description = 'GCM Hub - Game Cheats Manager UI'
$s.Save()
$s2 = $W.CreateShortcut("$desktop\Game Cheats Manager.lnk")
$s2.TargetPath = 'E:\GameCheats\app\GameCheatsManager\Game Cheats Manager.exe'
$s2.WorkingDirectory = 'E:\GameCheats\app\GameCheatsManager'
$s2.IconLocation = 'E:\GameCheats\app\GameCheatsManager\assets\logo.ico'
$s2.Description = 'Game Cheats Manager'
$s2.Save()
Write-Output ("desktop=" + $desktop)
New-Object -ComObject WScript.Shell | Out-Null
Get-ChildItem $desktop -Filter *.lnk | Select-Object -ExpandProperty Name
