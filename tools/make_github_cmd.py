# -*- coding: utf-8 -*-
"""Generate 推送到 GitHub.cmd (GBK, CRLF)."""
import io, os

CMD = r'''@echo off
chcp 936 >nul
setlocal enabledelayedexpansion
cd /d "%~dp0"
set "HOME=%~dp0"

set "GIT=%~dp0Git\cmd\git.exe"
if not exist "%GIT%" set "GIT=git"
set "SSH=%~dp0Git\usr\bin\ssh.exe"

set "GHUSER=%~1"
if "%GHUSER%"=="" set /p "GHUSER=GitHub 用户名: "
if "%GHUSER%"=="" (
  echo 需要 GitHub 用户名才能继续。
  pause
  exit /b 1
)

set "REPO=%~2"
if "%REPO%"=="" set /p "REPO=仓库名（直接回车用 gcm-hub）: "
if "%REPO%"=="" set "REPO=gcm-hub"

echo.
echo 本机的公钥（第一次用要粘贴到 GitHub）：
type "%~dp0.ssh\id_ed25519.pub"
echo.
echo   打开 https://github.com/settings/keys ，点 New SSH key，Title 随便写，
echo   把上面那一行粘贴进 Key，保存。
echo.
pause

"%SSH%" -o BatchMode=yes -T git@github.com 2>&1 | findstr /C:"successfully authenticated" >nul
if errorlevel 1 (
  echo.
  echo 还没通过 GitHub 认证：公钥没加成功，或网络挡了。
  echo 本机 github.com:443 是被阻断的，脚本已走 ssh.github.com:443 通道，一般没问题。
  pause
  exit /b 1
)
echo 认证通过。
echo.

set "REMOTE=git@github.com:%GHUSER%/%REPO%.git"
"%GIT%" remote remove github >nul 2>&1
"%GIT%" remote add github "%REMOTE%"
echo 正在推送到 %REMOTE% ...
"%GIT%" push -u github main
if errorlevel 1 (
  echo.
  echo 推送失败：请确认 GitHub 上已建好空仓库（不要勾初始化 README），
  echo 并检查用户名 / 仓库名是否拼对。
  pause
  exit /b 1
)
echo.
echo 推送成功：https://github.com/%GHUSER%/%REPO%
echo 以后改动完，双击本脚本即可再次推送。
pause
'''

base = os.path.dirname(os.path.abspath(__file__))
path = os.path.abspath(os.path.join(base, '..', '推送到 GitHub.cmd'))
with io.open(path, 'w', encoding='gbk', newline='') as f:
    f.write(CMD.replace('\n', '\r\n'))
print('WROTE', os.path.getsize(path), 'bytes')
