# PortALL

**Everything for your PlayStation Portal in one place.**

[![Release](https://img.shields.io/github/v/release/StormPrompt/PortALL?style=flat&color=007ec6)](https://github.com/StormPrompt/PortALL/releases/latest)
[![Stars](https://img.shields.io/github/stars/StormPrompt/PortALL?style=flat&color=007ec6)](https://github.com/StormPrompt/PortALL/stargazers)
[![Downloads](https://img.shields.io/github/downloads/StormPrompt/PortALL/total?style=flat&color=007ec6)](https://github.com/StormPrompt/PortALL/releases)
[![License: MIT](https://img.shields.io/github/license/StormPrompt/PortALL?style=flat&color=007ec6)](LICENSE)
![Python 3](https://img.shields.io/badge/Python-3%20(Zero%20Deps)-007ec6?style=flat)
![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11%20%7C%20Linux%20%7C%20macOS-007ec6?style=flat)

<p align="center">
  <img src="assets/demo.gif" alt="PortALL Guided Mode walkthrough" width="100%">
</p>

## What is PortALL?

A stock PlayStation Portal only streams from your PS5. **PortALL** is a free, single-file local app that walks you step by step through unlocking everything your Portal can actually do, with zero messy terminal commands:

- **Try Apps Safely (Temporary Root, zero brick risk):** Run [Portal Launcher](https://github.com/kyozxx/Portal-Launcher), alternative streaming apps (PXPlay, Chiaki, Moonlight, Artemis, Better xCloud, PeaSyo), and emulators (PPSSPP, Lemuroid) right on Sony's stock software. Rebooting returns your Portal completely to normal. Works **natively on Windows 10/11 (no WSL, no reboot), macOS, and Linux**.
- **Install Full Android 15 (Permanent Unlock):** Replace Sony's locked OS with full Android 15 via [Q-HEN](https://github.com/TheOfficialFloW/Q-HEN), with automatic offline firmware decryption and a mandatory **Step 7 Safety Gate** (verifying model, battery `>=60%`, and a read-only dry-run) before anything permanent happens. Works on **Windows 10/11 (automatic WSL2 Full Mode)** and **Linux / Linux Mint Live USB**.
- **Built-in 100% Air-Gapped Offline Hotspot (Windows & Linux):** PortALL spins up a local `PortALL` hotspot straight from your PC with internet sharing disabled (`Forwarding=Disabled` + live safety watchdog on Windows, strict `iptables` air-gap on Linux), so your Portal can never accidentally reach Sony and update to `8.0.0+`.
- **Guided Mode, Interactive Previews & 6 Languages:** Starts in **Guided Mode** with a visual 3-step check (Model -> Firmware -> Path), **Preview Steps** so you can see every screen before running anything, Just-in-Time live cards, and full **6-language** support (`EN / JA / ES / FR / VI / ZH`). Switch to **Advanced** anytime for full controls, `qRemoteLan`, and optional `--widevine` L3 support.

---

## Will my PlayStation Portal work?

1. **Model:** Original **16 GB** PlayStation Portal (`CFI-Y1000`, `CFI-Y1001`, or `CFI-Y1016`). Newer **128 GB** models (`CFI-Y2100`, `CFI-Y2105`, `CFIJ-18100`) are **not** supported and are blocked automatically.
2. **Firmware:** Must be **`7.3.0` or earlier**. Check on your Portal under **Settings > System > System Software > Device Information** (top-right shows **System Software**). Portals already on **`8.0.0` or newer** do **not** work yet.
3. **Computer:** Windows 10/11, Linux (or a Linux Mint Live USB), or macOS (for Temporary Root & USB tools).

> [!IMPORTANT]
> - **Before turning on a powered-off Portal:** If your Portal already has home Wi-Fi saved, **turn off your router/Wi-Fi first** (or walk out of Wi-Fi range) before powering it on, then open **Settings > Network** and forget saved networks so Sony cannot auto-update it to `8.0.0+`.
> - **Already signed into PSN before going offline?** Sign out on your Portal first (**Settings > Users and Accounts > Sign Out**), or open **Settings > Legal Notices > Other Documents** to trigger the exploit page.

> [!CAUTION]
> - **Disclaimer:** Unofficial community tool, not affiliated with Sony or PlayStation. Use at your own risk. Permanent Unlock or flashing firmware can cause data loss, void your warranty, or permanently brick the device.
> - **Nothing bundled or re-hosted:** PortALL never bundles Sony firmware, keys, paid APKs, or precompiled executables (no antivirus false positives). All upstream tools ([Q-HEN](https://github.com/TheOfficialFloW/Q-HEN), [psportal-6.0.0-root](https://github.com/milh0usec/psportal-6.0.0-root)), firmware, GSIs, and open-source APKs download directly from their original authors (SHA-256 verified where provided).
> - **Development note:** PortALL's wrapper code, UI, and docs were built with LLM assistance and verified with a 42-test local simulator plus live hardware tests on a stock `7.3.0` Portal across Linux Mint, Native Windows 11, and Windows 11 WSL2.

---

## Quick Start

### Windows 10 & 11 (Double-Click Launcher)
1. Download **[Start-PortALL.cmd](https://github.com/StormPrompt/PortALL/releases/latest/download/Start-PortALL.cmd)** (it automatically downloads `portall.py` on first launch).
2. Double-click **`Start-PortALL.cmd`** and pick:
   - **`[1] Quick Mode (Native Windows, no WSL, no reboot)`** for **Temporary Root (Zero Brick Risk)** with the built-in air-gapped `PortALL` Windows Hotspot, plus USB tools (`Install Apps`, `Play Protect`, `Extra Storage`).
   - **`[2] Full Mode (Windows 10/11 WSL2, all features)`** for **Permanent Unlock (Android 15)**, **Safe Update to 6.0.0**, **Android 15 Updates**, and **Revert to Stock**. Automatically sets up WSL2 Ubuntu, port-forwarding, Windows Firewall, and the air-gapped Windows Hotspot, then opens PortALL in a clean Edge app window.
3. Follow the on-screen Guided steps! *(Tip: Pause VPNs like Tailscale before starting the Windows Hotspot.)*

### Linux (Ubuntu, Linux Mint, Debian, Pop!_OS, or Live USB)
```bash
wget -O portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py && python3 portall.py
```
PortALL opens at `http://127.0.0.1:8765`, hosts a 1-tap open offline `PortALL` Wi-Fi hotspot (no password or proxy entry needed on the Portal), and restores your PC's Wi-Fi automatically when stopped.

### macOS (Temporary Root & USB Tools)
```bash
curl -fsSL -o portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py && python3 portall.py
```
Auto-downloads Google Platform-Tools, portable `mitmproxy 12.3.1`, and `psportal-6.0.0-root` for Native macOS **Temporary Root** and USB tools. For Permanent Unlock on a Mac, boot a [Linux Mint 27 Live USB](#linux-mint-27-live-usb-offline-wi-fi-ap).

<details>
<summary><strong>CLI Flags &amp; Manual Launch</strong></summary>

```bash
git clone https://github.com/StormPrompt/PortALL && cd PortALL
python3 portall.py --help
python3 portall.py --no-sudo                  # UI preview / LAN Proxy mode without sudo
python3 portall.py --iface wlp0s20f3          # Pin a specific Wi-Fi interface for qhen_serve
python3 portall.py --work-dir ~/portall-work  # Custom workspace directory
python3 portall.py --port 8765 --no-browser   # Custom port / don't auto-open browser
```

</details>

---

## Screenshots

| Guided 3-Step Launchpad | Interactive Preview (Safety Gate) |
| :---: | :---: |
| ![Guided Launchpad](assets/home.png) | ![Interactive Preview](assets/preview.png) |
| **11 Free Open-Source Apps + Budget Bar** | **Permanent Unlock (Advanced View)** |
| ![Free App Catalog](assets/install-apps.png) | ![Permanent Unlock Configure](assets/unlock-config.png) |

---

## Modes & Tools

| Feature | Type | Status | What It Does |
| :--- | :--- | :--- | :--- |
| **Temporary Root** | Stock `6.0.0-7.3.0` • RAM-Only | **Tested** | Zero-brick-risk root on **Windows 10/11, macOS, and Linux** via air-gapped `PortALL` hotspot or LAN proxy. Restores DualSense & PS Link (`hubPowerCtrl=0`), installs/launches/uninstalls APKs over Wi-Fi, and supports optional [qRemoteLan](https://github.com/hydraxis0/qRemoteLan) in Advanced Mode. Reverts cleanly on reboot. |
| **Permanent Unlock** | Stock `6.0.0-7.3.0` • Bootloader | **Untested*** | Offline `8.0.0.pup` decrypt via `adb reverse`, live model + battery (`>=60%`) + `qhen_unlock --dry-run` checks at the mandatory Step 7 Safety Gate, bootloader unlock, Android 15 GSI build, and automatic USB Recovery sideload. |
| **Safe Update to 6.0.0** | Stock `<6.0.0` • Online Proxy | **Untested** | Optional first step only for factory Portals below `6.0.0` (skip if already `6.0.0-7.3.0`). Caps Sony updates at `6.0.0` while blocking `8.0.0+`. |
| **Install Apps** | Android 15 • USB | **Untested** | Batch-install 11 curated open-source apps (Portal Launcher, PeaSyo, Chiaki-ng Android Extended, PS5Upload, Moonlight, Artemis, Better xCloud, PPSSPP, Lemuroid, F-Droid, Obtainium) or local `.apk` files with update badges and a live storage budget bar (`~6.3 GB`, or `~8.8 GB` with `/sdcard/Extra`). |
| **Update Android 15** | Android 15 • USB | **Untested** | **Fastbootd Quick Update** (`--gsi --images`, flashes only `system` & `vbmeta_system`, keeps data and `/sdcard/Extra`) or **Full Recovery OTA** (`--gsi --no-wipe`). Supports optional user-supplied `--widevine` L3 binary in Advanced Mode. |
| **Revert to Stock Firmware** | Android 15 • USB | **Untested** | Builds a signed Sony `8.0.0` stock OTA (`--stock` only, keeps Q-HEN recovery and never exposes `--unpatched`). |
| **Play Protect Certification** | Android 15 • USB | **Untested** | Reads your decimal GSF Android ID from `Checkin.xml`, pauses while you submit it at `google.com/android/uncertified/`, then triggers GMS check-in and clears stale caches. |
| **Extra Storage** | Android 15 • USB `fastbootd` | **Untested** | Carves out ~2.5 GB of unused `super` space (keeping a 256 MiB reserve), formats & mounts `/sdcard/Extra` on every boot, or removes it cleanly. |

<sub>*Permanent Unlock has been verified on real `7.3.0` hardware all the way through offline `adb reverse` decrypt (`1257 MB`), `qhen_unlock --install --dry-run`, and **Cancel Safely** at the Step 7 Safety Gate on both Linux Mint and Windows 11 WSL2. Full unlock and sideload stay marked `Untested` until verified end-to-end (PortALL includes a one-click **Report Success on GitHub** button when a tool finishes so the community can help verify them!).</sub>

---

## Requirements

- **OS:** Windows 10/11 (`Start-PortALL.cmd`), Linux `x86_64` (Ubuntu 24.04–26.04, Linux Mint 27, Debian, Pop!_OS, or Live USB), or macOS (Temporary Root + USB tools).
- **Python 3** (standard library only, zero `pip` packages; `Start-PortALL.cmd` can auto-install Python via `winget` on Windows).
- **~10 GB free disk space** for Permanent Unlock offline files (~200 MB for Temporary Root only).
- **Wi-Fi on your PC** for PortALL's built-in air-gapped `PortALL` hotspot (or same-network LAN HTTP Proxy).
- **Data-capable USB-C cable** for Android 15 sideloading and USB tools.
- **At least 60% battery** on the Portal before Permanent Unlock.

---

## Linux Mint 27 Live USB (Offline Wi-Fi AP)

If you want Linux's 1-tap open `PortALL` hotspot (no password, no proxy entry on the Portal) without installing Linux, boot a **Linux Mint 27 Live USB**:

1. Flash [Linux Mint 27 Cinnamon](https://linuxmint.com/download.php) (16 GB+ RAM) or **Xfce** (8 GB RAM) to a **32 GB USB stick** with [Rufus](https://rufus.ie/) (set **Persistent partition size** to **16 GB** if doing Permanent Unlock, or use PortALL's **Backup 8.0.0.zip** button before rebooting).
2. Connect to Wi-Fi or Ethernet, open Terminal, run the Linux Quick Start command above, and follow Guided Mode.

> [!WARNING]
> **Windows 11 Secure Boot & BitLocker (Live USB only):**
> Many Windows 11 laptops require **Allow Microsoft 3rd Party UEFI CA = Enabled** in BIOS Secure Boot settings to boot a Linux USB. Back up your BitLocker recovery key at `account.microsoft.com/devices/recoverykey` first, or skip Live USBs altogether and use `Start-PortALL.cmd` on Windows!

---

## Troubleshooting & FAQ

**My Portal is already on firmware `8.0.0` (or newer). Will this work?**
No. Your Portal must be on **`7.3.0` or earlier** (check **Settings > System > System Software > Device Information**). Sony patched the exploit in `8.0.0`.

**How do I tell if my Portal is 16 GB or 128 GB?**
Check the model number on the back or retail box: original 16 GB units are `CFI-Y1000`, `CFI-Y1001`, or `CFI-Y1016`. PortALL also checks the live hardware model at Step 7 and automatically blocks 128 GB models (`CFI-Y2100`, `CFI-Y2105`, `CFIJ-18100`).

**On Windows, my Portal cannot get an IP on the `PortALL` hotspot.**
Pause any VPN such as **Tailscale**, **ZeroTier**, or **WireGuard** while the hotspot runs, and make sure your Windows PC itself is connected to Wi-Fi or Ethernet so Windows Mobile Hotspot can initialize.

**On Windows, WSL2 says Virtual Machine Platform isn't enabled (or asks to reboot).**
Open PowerShell as Administrator, run `wsl --install --no-distribution`, reboot Windows once, and double-click `Start-PortALL.cmd` again. If it still fails, enable virtualization in your BIOS (`Intel VT-x` or `AMD SVM`). If you only want **Temporary Root** or **USB tools**, pick **`[1] Quick Mode (Native Windows)`** instead, which needs zero WSL and zero reboot.

**PortALL says "Missed This Boot (s2=1)" or the Portal browser froze.**
Totally normal (~1 in 3 boots) and nothing on your Portal was changed! Hold **Power (~3s) -> Restart** on your Portal, then click **Try Again** in PortALL. Always tap **Jailbreak** only **once** and keep hands off.

**On Windows / LAN Proxy, why can't I just tap the Wi-Fi name in the Portal's scan list?**
Sony's Portal only applies proxy settings when you scroll to the **bottom** of the Wi-Fi scan list and tap **Set Up Manually**. PortALL shows the exact fields in the Portal's top-to-bottom order (`SSID` -> `Security Method` -> `Password` -> `Proxy Server: Use` -> `Address` -> `Port Number`).

**My PC won't see my unlocked Android 15 Portal over USB-C.**
On Q-HEN Android 15, swipe down Quick Settings and flip the **USB Hub** tile from **DualSense** to **USB-C** (and make sure you're using a data USB-C cable, not charge-only). Flip it back to **DualSense** afterwards for controller input. To enter Android Recovery manually, keep USB-C **unplugged** while holding **Volume Up + Power**, then plug USB-C in.

**Does Windows Defender flag PortALL?**
No! PortALL is a plain-text Python script + `.cmd` launcher and bundles zero executables. Official tools (`adb`, `mitmproxy`, `Q-HEN`) download directly from Google and their authors on first run.

**Where can I find logs if something fails?**
Click **Save to Downloads** in PortALL's Active Session bar to save a clean `.log` file right into your Downloads folder, and attach it to a [GitHub Issue](https://github.com/StormPrompt/PortALL/issues).

---

## Safety & Brick Warnings

The PlayStation Portal has **no public EDL firehose** and **no bootloader fastboot**. Once unlocked:

- **NEVER** switch A/B slots manually (`fastboot set_active` or `bootctl`).
- **NEVER** flash non-system partitions (`vbmeta`, `init_boot`, `boot`, `recovery`, `abl`, etc.). PortALL's Fastbootd Quick Update only ever flashes `system` and `vbmeta_system`.
- **NEVER** pass `--no-wipe` when switching between stock firmware and GSI.
- **NEVER** install official Sony `8.0.0+` OTAs or `--unpatched` stock OTAs (PortALL never exposes `--unpatched`).
- **NEVER** factory-reset mid-process or power off during the 3 automatic unlock reboots.
- **Avoid accidental stock updates:** When done with Temporary Root or after cancelling at Step 7, hold **Power (~3s) -> Turn Off** on your Portal and wait for the screen to go black **before** clicking **Stop Hotspot** (PortALL detects when your Portal powers off and turns the Stop button green!).

---

## Credits & Upstream Projects

PortALL is a local GUI wrapper. All credit for the exploits, unlock tools, Android 15 GSI work, and apps goes to their original authors:

- [Q-HEN](https://github.com/TheOfficialFloW/Q-HEN) & [Mesa Turnip Adreno 610 Driver](https://github.com/TheOfficialFloW/mesa/releases/latest) by TheOfficialFloW
- [psportal-6.0.0-root](https://github.com/milh0usec/psportal-6.0.0-root) by milh0usec
- [qLiteOut](https://codeberg.org/Sy1ens/qLiteOut) by sy1ens & redmoneydash
- [qRemoteLan](https://github.com/hydraxis0/qRemoteLan) by hydraxis0
- **11 Free & Open-Source Apps** (downloaded straight from each author's release page):
  - [Portal Launcher](https://github.com/kyozxx/Portal-Launcher) by kyozxx
  - [PeaSyo](https://github.com/Geocld/PeaSyo-rs) by Geocld
  - [Chiaki-ng Android Extended](https://github.com/SalamiTheMan/chiaki-ng-android-extended) by SalamiTheMan
  - [PS5Upload](https://github.com/phantomptr/ps5upload) by phantomptr
  - [Moonlight](https://github.com/moonlight-stream/moonlight-android) by Moonlight Stream
  - [Artemis](https://github.com/ClassicOldSong/moonlight-android) by ClassicOldSong
  - [Better xCloud](https://github.com/redphx/better-xcloud-android) by redphx
  - [PPSSPP](https://www.ppsspp.org/download/) by hrydgard
  - [Lemuroid](https://github.com/Swordfish90/Lemuroid) by Swordfish90
  - [F-Droid](https://f-droid.org/) by F-Droid Project
  - [Obtainium](https://github.com/ImranR98/Obtainium) by ImranR98

## License

[MIT](LICENSE)
