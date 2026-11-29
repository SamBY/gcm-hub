# -*- coding: utf-8 -*-
"""Generate the GBK-encoded one-click Gitee push script."""
import io, os

CMD = r'''@echo off
chcp 936 >nul
setlocal enabledelayedexpansion
cd /d "%~dp0"

set "GIT=D:\Git\cmd\git.exe"
if not exist "%GIT%" set "GIT=git"

set "REMOTE=%~1"
if "%REMOTE%"=="" (
  for /f "usebackq delims=" %%i in (`"%GIT%" remote get-url origin 2^>nul`) do set "REMOTE=%%i"
)

if "%REMOTE%"=="" (
  echo.
  echo 第一次推送前，请先在 Gitee 网页上新建一个空仓库：
  echo    https://gitee.com/projects/new
  echo  注意：不要勾选「使用 README 文件初始化仓库」，否则推送会冲突。
  echo.
  echo 仓库建好后，把它的地址粘贴到下面，例如：
  echo    https://gitee.com/你的用户名/gcm-hub.git
  echo.
  set /p "REMOTE=仓库地址: "
)

rem 去掉粘贴时可能带上的首尾空格和引号
for /f "tokens=* delims= " %%a in ("%REMOTE%") do set "REMOTE=%%a"
set "REMOTE=%REMOTE:"=%"
set "REMOTE=%REMOTE: =%"

if not "%REMOTE%"=="" if not "%REMOTE:~1,1%"==":" if not "%REMOTE:~0,1%"=="/" if not "%REMOTE:~0,4%"=="http" if not "%REMOTE:~0,3%"=="git" if not "%REMOTE:~0,3%"=="ssh" if not "%REMOTE:~0,4%"=="file" (
  echo.
  echo 仓库地址格式不对：%REMOTE%
  echo 应该形如 https://gitee.com/用户名/gcm-hub.git
  pause
  exit /b 1
)

if "%REMOTE%"=="" (
  echo 没有提供仓库地址，已取消。
  pause
  exit /b 1
)

"%GIT%" remote remove origin >nul 2>&1
"%GIT%" remote add origin "%REMOTE%"
"%GIT%" config credential.helper "store --file=D:\.git-credentials"

echo.
echo 正在推送到：%REMOTE%
echo 首次推送会提示输入 Gitee 用户名和密码（密码不会显示，直接输入后回车）。
echo 若账号开了两步验证，密码请改用「私人令牌」。
echo.
"%GIT%" push -u origin main
if errorlevel 1 (
  echo.
  echo 推送失败：请检查仓库地址、账号密码是否正确，以及仓库是否为空。
  pause
  exit /b 1
)

echo.
echo 推送成功，仓库地址：%REMOTE%
echo 以后改了代码，双击本脚本即可再次推送。
pause
'''

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '推送到 Gitee.cmd')
path = os.path.abspath(path)
text = CMD.replace('\n', '\r\n')
with io.open(path, 'w', encoding='gbk', newline='') as f:
    f.write(text)
print('WROTE', path, os.path.getsize(path), 'bytes')
