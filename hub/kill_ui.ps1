$p = Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | Where-Object { $_.CommandLine -like '*ui_profile*' }
foreach ($x in $p) { Stop-Process -Id $x.ProcessId -Force }
Write-Output ("closed " + @($p).Count)
