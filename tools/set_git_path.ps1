$add = @('E:\Git\cmd', 'E:\Git\bin')
$cur = [Environment]::GetEnvironmentVariable('Path', 'User')
$parts = @()
if ($cur) { $parts = $cur.Split(';') | Where-Object { $_ -ne '' -and $_ -notlike 'E:\GameCheats\Git*' } }
foreach ($p in $add) { if ($parts -notcontains $p) { $parts += $p } }
[Environment]::SetEnvironmentVariable('Path', ($parts -join ';'), 'User')
Write-Output ([Environment]::GetEnvironmentVariable('Path', 'User'))
