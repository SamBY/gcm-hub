$add = @('D:\Git\cmd', 'D:\Git\bin')
$cur = [Environment]::GetEnvironmentVariable('Path', 'User')
$parts = @()
if ($cur) { $parts = $cur.Split(';') | Where-Object { $_ -ne '' -and $_ -notlike 'D:\Git*' -and $_ -notlike 'E:\Git*' -and $_ -notlike 'E:\GameCheats\Git*' } }
$new = (($parts + $add) -join ';')
[Environment]::SetEnvironmentVariable('Path', $new, 'User')
$new