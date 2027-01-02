@echo off
setlocal EnableExtensions
title PortALL: PlayStation Portal Local Web Wizard

set "HERE=%~dp0"
set "START_CMD=%~f0"
set "PORTALL_PY=%HERE%portall.py"
set "PORTALL_URL=https://github.com/StormPrompt/PortALL/releases/latest/download/portall.py"

if exist "%PORTALL_PY%" goto :CHECK_ARGS
echo [*] Downloading latest portall.py...
curl.exe -fsSL -o "%PORTALL_PY%" "%PORTALL_URL%"
if not errorlevel 1 goto :DL_OK
echo [!] Could not download portall.py. Check your internet connection and try again.
pause
exit /b 1

:DL_OK
echo [+] Downloaded portall.py.
echo.

:CHECK_ARGS
if /I "%~1"=="--native" goto :RUN_NATIVE
if /I "%~1"=="--wsl" goto :RUN_WSL

:MENU
cls
echo ====================================================================
echo   PortALL: PlayStation Portal Local Web Wizard
echo ====================================================================
echo.
echo   Choose how you want to run PortALL:
echo.
echo   [1] Quick Mode (Native Windows, no WSL, no reboot)
echo       Best for Temporary Root (Zero Brick Risk, Air-Gapped Hotspot),
echo       Install Apps, Play Protect Certification, and Extra Storage.
echo.
echo   [2] Full Mode (Windows 10/11 WSL2, all features)
echo       Best for Permanent Unlock (Android 15), Safe Update to 6.0.0,
echo       Android 15 Updates, Revert to Stock, and Temporary Root.
echo       Sets up WSL2, port-forwarding, and Windows Firewall automatically.
echo.
set "CHOICE="
set /p "CHOICE=Enter 1 or 2 and press Enter [1]: "
if "%CHOICE%"=="" set "CHOICE=1"
if "%CHOICE%"=="1" goto :RUN_NATIVE
if "%CHOICE%"=="2" goto :RUN_WSL
echo Invalid choice. Please enter 1 or 2.
timeout /t 2 >nul
goto :MENU

:RUN_NATIVE
net session >nul 2>&1
if not errorlevel 1 goto :NATIVE_ELEVATED
echo [*] Requesting Administrator permission once (so Offline Hotspot never pops UAC again)...
powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList '--native' -Verb RunAs"
exit /b 0

:NATIVE_ELEVATED
echo.
echo [*] Checking Python 3...
set "PY_CMD="
py -3 -c "import sys; raise SystemExit(0 if sys.version_info[0]>=3 and sys.platform=='win32' else 1)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=py -3"
if defined PY_CMD goto :LAUNCH_NATIVE
python -c "import sys; raise SystemExit(0 if sys.version_info[0]>=3 and sys.platform=='win32' else 1)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=python"
if defined PY_CMD goto :LAUNCH_NATIVE
python3 -c "import sys; raise SystemExit(0 if sys.version_info[0]>=3 and sys.platform=='win32' else 1)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=python3"
if defined PY_CMD goto :LAUNCH_NATIVE
py -3 -c "import sys; raise SystemExit(0 if sys.version_info[0]>=3 else 1)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=py -3"
if defined PY_CMD goto :LAUNCH_NATIVE
python -c "import sys; raise SystemExit(0 if sys.version_info[0]>=3 else 1)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=python"
if defined PY_CMD goto :LAUNCH_NATIVE
python3 -c "import sys; raise SystemExit(0 if sys.version_info[0]>=3 else 1)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=python3"
if defined PY_CMD goto :LAUNCH_NATIVE

echo [!] Python 3 was not found on this PC.
where winget >nul 2>&1
if errorlevel 1 goto :NO_WINGET
set "INST_PY="
set /p "INST_PY=Install Python 3 automatically with winget now? [Y/n]: "
if /I "%INST_PY%"=="n" goto :NO_WINGET
winget install -e --id Python.Python.3.13 --accept-package-agreements --accept-source-agreements
echo.
echo [+] Python installed! Close this window and double-click Start-PortALL.cmd again.
pause
exit /b 0

:NO_WINGET
echo Please install Python 3 from https://www.python.org/downloads/ and check Add python.exe to PATH, then re-run Start-PortALL.cmd.
pause
exit /b 1

:LAUNCH_NATIVE
echo [+] Launching PortALL in Native Windows Mode using %PY_CMD%...
set "MSYS_NO_PATHCONV=1"
set "MSYS2_ARG_CONV_EXCL=*"
pushd "%HERE%"
%PY_CMD% portall.py
set "PY_RC=%errorlevel%"
popd
echo.
pause
exit /b %PY_RC%

:RUN_WSL
net session >nul 2>&1
if not errorlevel 1 goto :WSL_ELEVATED
echo [*] Requesting Administrator permission for WSL2, Firewall, and Port-Forward...
powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList '--wsl' -Verb RunAs"
exit /b 0

:WSL_ELEVATED
echo [*] Preparing Windows 10/11 WSL2 Full Mode...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(Get-Content -Raw -LiteralPath $env:START_CMD); $m='###'+'POWERSHELL_WSL###'; $i=$s.IndexOf($m); if($i -lt 0){throw 'Missing WSL script block'}; Invoke-Expression $s.Substring($i+$m.Length)"
if errorlevel 1 goto :WSL_FAIL
echo.
echo [+] PortALL is running! Keep the separate WSL2 server window open while using PortALL.
pause
exit /b 0

:WSL_FAIL
echo.
echo [!] Setup did not complete. Read the message above for details.
pause
exit /b 1

###POWERSHELL_WSL###
$ErrorActionPreference = 'Stop'
$build = [int](Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion').CurrentBuildNumber
if ($build -lt 19041) {
    Write-Host '[x] WSL2 requires Windows 10 build 19041+ or Windows 11.' -ForegroundColor Red
    exit 1
}

$wsl = Get-Command wsl.exe -ErrorAction SilentlyContinue
if (-not $wsl) {
    Write-Host '[*] Installing WSL2 + Ubuntu (one-time setup)...' -ForegroundColor Cyan
    wsl.exe --install -d Ubuntu
    Write-Host '[!] WSL2 was just installed. Reboot Windows once, then double-click Start-PortALL.cmd again.' -ForegroundColor Yellow
    exit 0
}

try { wsl.exe --update | Out-Host } catch { Write-Host '[!] wsl --update skipped, continuing.' -ForegroundColor Yellow }
try { wsl.exe --set-default-version 2 | Out-Null } catch {}

$rawList = ((wsl.exe --list --quiet) -replace [char]0, '') -split '\r?\n' | ForEach-Object { $_.Trim() } | Where-Object { $_ }
$distro = ($rawList | Where-Object { $_ -eq 'Ubuntu-24.04' } | Select-Object -First 1)
if (-not $distro) { $distro = ($rawList | Where-Object { $_ -eq 'Ubuntu' } | Select-Object -First 1) }
if (-not $distro) { $distro = ($rawList | Where-Object { $_ -match '^Ubuntu' } | Select-Object -First 1) }
if (-not $distro) {
    $distro = 'Ubuntu'
    Write-Host '[*] Installing Ubuntu for WSL2 (no interactive Linux user needed)...' -ForegroundColor Cyan
    wsl.exe --install -d Ubuntu --no-launch | Out-Host
}

$probe = (& wsl.exe -d $distro -u root -- echo READY 2>&1) -join ' '
if ($probe -notmatch 'READY') {
    Write-Host ('[x] WSL distro ' + $distro + ' failed to start: ' + $probe) -ForegroundColor Red
    Write-Host 'Try rebooting Windows once, then double-click Start-PortALL.cmd again.' -ForegroundColor Yellow
    exit 1
}
Write-Host ('[+] WSL2 distro ready: ' + $distro) -ForegroundColor Green

$winLan = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.IPAddress -notmatch '^(127\.|169\.254\.)' -and $_.InterfaceAlias -notmatch 'WSL|vEthernet|Loopback|Docker|Tailscale|ZeroTier' } |
    Sort-Object @{Expression={if($_.InterfaceAlias -match 'Wi-Fi|Ethernet'){0}else{1}}}, InterfaceMetric |
    Select-Object -First 1).IPAddress

$wslIps = (& wsl.exe -d $distro -u root -- hostname -I 2>$null).Trim()
$wslIp = ($wslIps -split '\s+' | Where-Object { $_ -match '^\d+\.\d+\.\d+\.\d+$' -and $_ -notmatch '^127\.' } | Select-Object -First 1)
$isMirrored = $false
$wslCfg = Join-Path $env:USERPROFILE '.wslconfig'
if (Test-Path $wslCfg) {
    if ((Get-Content $wslCfg -Raw) -match '(?im)networkingMode\s*=\s*mirrored') { $isMirrored = $true }
}
if (-not $isMirrored -and $wslIp) {
    Write-Host ('[*] Configuring zero-reboot port-forward 0.0.0.0:8080 -> ' + $wslIp + ':8080...') -ForegroundColor Cyan
    netsh interface portproxy delete v4tov4 listenport=8080 listenaddress=0.0.0.0 2>$null | Out-Null
    netsh interface portproxy add v4tov4 listenport=8080 listenaddress=0.0.0.0 connectport=8080 connectaddress=$wslIp | Out-Null
}

Remove-NetFirewallRule -DisplayName 'PortALL Q-HEN Proxy (8080)' -ErrorAction SilentlyContinue
New-NetFirewallRule -DisplayName 'PortALL Q-HEN Proxy (8080)' -Direction Inbound -Protocol TCP -LocalPort 8080 -RemoteAddress LocalSubnet -Action Allow | Out-Null
if (Get-Command New-NetFirewallHyperVRule -ErrorAction SilentlyContinue) {
    Remove-NetFirewallHyperVRule -Name 'PortALL-QHEN-8080' -ErrorAction SilentlyContinue
    New-NetFirewallHyperVRule -Name 'PortALL-QHEN-8080' -DisplayName 'PortALL Q-HEN Proxy (8080)' -VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -Direction Inbound -Protocol TCP -LocalPorts 8080 -RemoteAddresses LocalSubnet -Action Allow | Out-Null
}
Write-Host ('[+] Windows Firewall & Proxy ready (Portal Proxy IP: ' + $winLan + ':8080)') -ForegroundColor Green

$pyWin = $env:PORTALL_PY
$pyWsl = (& wsl.exe -d $distro -u root -- wslpath -a ($pyWin -replace '\\','/')).Trim()
$dlWin = Join-Path $env:USERPROFILE 'Downloads'
$dlWsl = (& wsl.exe -d $distro -u root -- wslpath -a ($dlWin -replace '\\','/')).Trim()
& wsl.exe -d $distro -u root -- bash -lc ('cp -f "' + $pyWsl + '" /root/portall.py && pkill -f "/root/portall.py" 2>/dev/null || true')

Write-Host '[*] Starting PortALL server inside WSL2 (keep the new WSL window open)...' -ForegroundColor Cyan
$launchCmd = 'export PORTALL_WIN_LAN_IP="' + $winLan + '" PORTALL_WIN_DOWNLOADS="' + $dlWsl + '"; cd /root && python3 /root/portall.py --no-browser'
Start-Process wsl.exe -ArgumentList @('-d', $distro, '-u', 'root', '--', 'bash', '-lc', $launchCmd)

$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    $c = New-Object Net.Sockets.TcpClient
    try {
        $ar = $c.BeginConnect('127.0.0.1', 8765, $null, $null)
        if ($ar.AsyncWaitHandle.WaitOne(500)) { $c.EndConnect($ar); $ready = $true }
    } catch {} finally { $c.Close() }
    if ($ready) { break }
    Start-Sleep -Milliseconds 400
}

$url = 'http://127.0.0.1:8765'
Write-Host ('[+] Opening PortALL at ' + $url) -ForegroundColor Green
try { Start-Process 'msedge.exe' ('--app=' + $url) -ErrorAction Stop } catch { Start-Process $url }
