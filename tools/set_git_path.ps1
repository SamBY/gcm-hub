$gitDir = 'E:\GameCheats\tools\Git'
$add = @("$gitDir\cmd", "$gitDir\bin")
$cur = [Environment]::GetEnvironmentVariable('Path', 'User')
$parts = @()
if ($cur) { $parts = $cur.Split(';') | Where-Object { $_ -ne '' } }
$changed = $false
foreach ($p in $add) {
  if ($parts -notcontains $p) { $parts += $p; $changed = $true }
}
if ($changed) {
  [Environment]::SetEnvironmentVariable('Path', ($parts -join ';'), 'User')
  Write-Output 'PATH_UPDATED'
} else {
  Write-Output 'PATH_ALREADY'
}
Write-Output ([Environment]::GetEnvironmentVariable('Path', 'User'))
