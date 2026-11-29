$cmd = Get-ChildItem 'E:\GameCheats' -Filter '*.cmd' | Where-Object { (Get-Content $_.FullName -Raw) -like '*server.py*' } | Select-Object -First 1
Write-Output ("launcher=" + $cmd.Name)
Start-Process -FilePath $cmd.FullName
Start-Sleep -Seconds 9
try { (Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8777/api/state' -TimeoutSec 5).Content } catch { "ERR " + $_.Exception.Message }
