# PortALL

[![Release](https://img.shields.io/github/v/release/StormPrompt/PortALL?style=flat&color=007ec6)](https://github.com/StormPrompt/PortALL/releases/latest)
[![Stars](https://img.shields.io/github/stars/StormPrompt/PortALL?style=flat&color=007ec6)](https://github.com/StormPrompt/PortALL/stargazers)
[![Downloads](https://img.shields.io/github/downloads/StormPrompt/PortALL/total?style=flat&color=007ec6)](https://github.com/StormPrompt/PortALL/releases)
[![License: MIT](https://img.shields.io/github/license/StormPrompt/PortALL?style=flat&color=007ec6)](LICENSE)
![Python 3](https://img.shields.io/badge/Python-3%20(Zero%20Deps)-007ec6?style=flat)
![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11%20%7C%20Linux%20%7C%20macOS-007ec6?style=flat)

A free, open-source local app that guides you step-by-step through unlocking extra streaming apps, emulators, or full **Android 15** on an original **PlayStation Portal** (firmware `7.3.0` or earlier).

### What can PortALL do for your PlayStation Portal?
- **Try extra apps safely (Temporary Root, zero brick risk):** Install launchers, streaming apps (PXPlay, Chiaki, Moonlight, Better xCloud, PeaSyo), and emulators right on stock `6.0.0-7.3.0` firmware. Rebooting returns your Portal to normal. Works **natively on Windows 10/11 (built-in air-gapped Windows Hotspot, no router or WSL needed!), macOS, and Linux**.
- **Install full Android 15 (Permanent Unlock):** Unlock the bootloader and sideload Android 15 with built-in hardware, battery (`>=60%`), and dry-run safety checks before anything permanent happens. Works on **Windows 10/11 (automatic WSL2 setup + air-gapped Windows Hotspot)** and **Linux / Linux Mint Live USB**.
- **Manage your Portal afterwards:** Batch-install free open-source apps or local `.apk` files, update Android 15 without wiping data, certify Google Play Protect, unlock `+~2.5 GB` of extra storage (`/sdcard/Extra`), or revert back to signed Sony `8.0.0` stock firmware.
- **Simple Mode (default) & Advanced Mode:** Starts with plain-English steps and hides terminal clutter for everyday users. Switch to **Advanced** in the top bar anytime for detailed system checks, `qRemoteLan`, connection overrides, and full live logs. Supports 6 languages (`EN / JA / ES / FR / VI / ZH`).

> [!CAUTION]
> - **Disclaimer:** Unofficial community tool, not affiliated with Sony or PlayStation. Use at your own risk. Permanent Unlock or flashing firmware can cause data loss, void your warranty, or permanently brick the device.
> - **Supported hardware ONLY:** Original **16 GB** PlayStation Portal (`CFI-Y1000`, `CFI-Y1001`, `CFI-Y1016`) on stock firmware **`6.0.0` to `7.3.0`**. Factory units below `6.0.0` must update to `6.0.0` through PortALL's Safe Update proxy first (never connect them to normal Wi-Fi).
> - **128 GB models (`CFI-Y2100`, `CFI-Y2105`, `CFIJ-18100`) are NOT supported and will brick.** PortALL checks your model at the Safety Gate and blocks them automatically.
> - **Nothing bundled or re-hosted:** No Sony firmware, keys, or paid APKs are included. All upstream tools ([Q-HEN](https://github.com/TheOfficialFloW/Q-HEN), [psportal-6.0.0-root](https://github.com/milh0usec/psportal-6.0.0-root)), firmware, GSIs, and open-source APKs download straight from their original authors (SHA-256 verified where provided).
> - **Note on development:** PortALL's wrapper code, UI, and docs were written with LLM assistance and checked with an automated local simulator plus live hardware tests on a Linux Mint 27 Live USB and Windows 11 Pro (`7.3.0` Portal).

---

## Quick Start

### Windows 10 & 11 (Double-Click Launcher)
1. Download **[Start-PortALL.cmd](https://github.com/StormPrompt/PortALL/releases/latest/download/Start-PortALL.cmd)** (it automatically downloads `portall.py` if it isn't in the same folder).
2. Double-click **`Start-PortALL.cmd`** and pick:
   - **`[1] Quick Mode (Native Windows, no WSL, no reboot)`** for **Temporary Root (Zero Brick Risk)** (with built-in 100% air-gapped Windows Mobile Hotspot, no router needed!) and USB tools (`Install Apps`, `Play Protect`, `Extra Storage`).
   - **`[2] Full Mode (Windows 10/11 WSL2, all features)`** for **Permanent Unlock (Android 15)**, **Safe Update to 6.0.0**, **Android 15 Updates**, and **Revert to Stock**. Sets up WSL2 automatically (no Linux username setup needed), supports the built-in air-gapped Windows Hotspot (`Forwarding = Disabled`, no offline router needed!) or LAN Proxy, configures zero-reboot port-forwarding and Windows Firewall for port `8080`, and opens PortALL in a clean app window.
3. Click **`1. First-Time Setup`** inside PortALL, then follow the guided steps on screen. (Use the **Desktop Shortcut** button to put a double-click `PortALL.cmd` right on your Desktop.)

### Linux (Ubuntu, Linux Mint, Debian, Pop!_OS, or Live USB)
```bash
wget -O portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py && python3 portall.py
```

1. PortALL opens at `http://127.0.0.1:8765`.
2. Click **`1. First-Time Linux Setup (~1-2m)`** while online.
3. Click **`2. Prepare Offline Cache (~3-6m)`** while online if you plan to run Permanent Unlock offline.
4. Pick a mode or tool and follow the on-screen steps.

### macOS (Temporary Root & USB Tools)
```bash
curl -fsSL -o portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py && python3 portall.py
```
Click **`1. First-Time Setup (~1m)`** to fetch Google Platform-Tools, portable `mitmproxy 12.3.1`, and `psportal-6.0.0-root` for Native macOS **Temporary Root** and USB tools (`Install Apps`, `Play Protect`, `Extra Storage`). For Permanent Unlock on a Mac, boot a [Linux Mint 27 Live USB](#linux-mint-27-live-usb-offline-wi-fi-ap).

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

![PortALL Home](assets/home.png)

<details>
<summary><strong>More screenshots: Permanent Unlock Configure &amp; Free App Catalog</strong></summary>

#### Permanent Unlock (Offline Air-Gap AP / LAN Proxy + Readiness & Brick Warnings)
![PortALL Permanent Unlock Configure](assets/unlock-config.png)

#### Free & Open-Source App Catalog (Direct Author Releases + Storage Budget)
![PortALL Install Apps](assets/install-apps.png)

</details>

---

## Modes & Tools

| Feature | Type | Status | Summary |
| :--- | :--- | :--- | :--- |
| **Temporary Root** | Stock `6.0.0-7.3.0` • RAM-Only | **Tested** | Zero-brick-risk RAM-only root on **Windows 10/11, macOS, and Linux** (air-gapped offline proxy or Linux `PortALL` Wi-Fi AP). Restores internal DualSense USB hub (`hubPowerCtrl=0`), installs/launches APKs over Wi-Fi, and supports optional [qRemoteLan](https://github.com/hydraxis0/qRemoteLan) (in Advanced Mode). Reverts cleanly on reboot. |
| **Permanent Unlock** | Stock `6.0.0-7.3.0` • Bootloader | **Untested*** | Offline `8.0.0.pup` decrypt via `adb reverse`, model and battery (`>=60%`) checks plus `qhen_unlock --dry-run` at the mandatory Step 7 Safety Gate, bootloader unlock, Android 15 GSI build, and automatic USB Recovery sideload. |
| **Safe Update to 6.0.0** | Stock `<6.0.0` • Online Proxy | **Untested** | Optional first step only for factory Portals below `6.0.0` (skip if already `6.0.0-7.3.0`). Caps Sony updates at `6.0.0` while blocking `8.0.0+`. |
| **Install Apps** | Android 15 • USB | **Untested** | Batch-install free open-source Remote Play clients and Portal tools (Portal Launcher, PS Portal Console [Chinese UI only], PeaSyo, Chiaki-ng Android Extended, PS5Upload, Moonlight, Artemis, Better xCloud, F-Droid, Obtainium) or local `.apk` files with update detection and a storage budget bar (`~6.3 GB`, or `~8.8 GB` with `/sdcard/Extra`). |
| **Update Android 15** | Android 15 • USB | **Untested** | **Fastbootd Quick Update** (`--gsi --images`, flashes only `system` and `vbmeta_system`, keeps `/sdcard/Extra` and user data) or **Full Recovery OTA** (`--gsi --no-wipe`). |
| **Revert to Stock Firmware** | Android 15 • USB | **Untested** | Builds a signed Sony `8.0.0` stock OTA (`--stock` only, keeps Q-HEN unlock/recovery and never exposes `--unpatched`). |
| **Play Protect Certification** | Android 15 • USB | **Untested** | Reads your decimal GSF Android ID from `Checkin.xml`, pauses while you submit it to `google.com/android/uncertified/`, then triggers GMS check-in and clears old compliance caches. |
| **Extra Storage** | Android 15 • USB `fastbootd` | **Untested** | Calculates 1 MiB-aligned unused space in `super` (keeping a 256 MiB reserve), creates/formats/mounts `/sdcard/Extra` (+~2.5 GB), or removes it cleanly. |

<sub>*Permanent Unlock has been tested on real hardware through offline `adb reverse` decrypt, `qhen_unlock --install --dry-run`, and **Cancel Safely** at the Step 7 Safety Gate on both Linux Mint 27 Live USB and Windows 11 WSL2. Full unlock and sideload stay marked `Untested` until verified end-to-end.</sub>

---

## Requirements

- **OS:** **Windows 10/11** (`Start-PortALL.cmd` for Native Quick Mode or automatic WSL2 Full Mode), **Linux `x86_64`** (Linux Mint 27, Ubuntu 24.04 to 26.04 LTS, Debian, Pop!_OS, or a Linux Mint 27 Live USB), or **macOS** (Temporary Root + USB tools).
- **Python 3** (standard library only, no `pip` packages needed for PortALL itself; `Start-PortALL.cmd` can auto-install Python via `winget` on Windows).
- **~10 GB free disk space** (for cached `8.0.0.pup`, Android 15 GSI, and OTA builds).
- **Wi-Fi connection:** Just a **Windows 10/11 PC with Wi-Fi** (PortALL spins up a 100% air-gapped Windows Hotspot with internet sharing disabled, no router needed!), a **Linux Wi-Fi card with AP mode**, or same-network Wi-Fi using LAN HTTP Proxy.
- **Data-capable USB-C cable** for Android 15 sideloading and USB tools.
- **At least 60% battery** on the Portal before Permanent Unlock (plug in if close).

---

## Linux Mint 27 Live USB (Offline Wi-Fi AP)

If you want the **100% offline air-gapped `PortALL` Wi-Fi hotspot** (recommended for Permanent Unlock without needing an offline router) without installing Linux, boot a **Linux Mint 27 Live USB**:

1. **Pick an edition & USB stick:**
   - **16 GB+ RAM PC:** [Linux Mint 27 Cinnamon](https://linuxmint.com/download.php) (Ubuntu 26.04 base, Linux kernel 7.0 with modern laptop Wi-Fi drivers).
   - **8 GB RAM PC:** [Linux Mint 27 Xfce](https://linuxmint.com/download.php) (~400-600 MB lighter on RAM).
   - For **Permanent Unlock** on an 8-16 GB RAM PC, flash to a **32 GB USB stick** with [Rufus](https://rufus.ie/) and set **Persistent partition size** to **16 GB** so your decrypted `PS_Portal_remote_player_8.0.0.zip` survives reboots. On 24-32 GB+ RAM PCs, use PortALL's **Backup 8.0.0.zip** button before rebooting.
2. **Boot & run:** Connect to Wi-Fi or Ethernet, open Terminal, run the Linux Quick Start command above, and click **`1. First-Time Linux Setup (~1-2m)`**.

> [!WARNING]
> **Windows 11 Secure Boot & BitLocker (Live USB only):**
> - Many Windows 11 laptops block Linux USBs until you enable Microsoft's **3rd Party UEFI CA** in BIOS (**Security -> Secure Boot -> Allow Microsoft 3rd Party UEFI CA = Enabled**, keeps Secure Boot on).
> - **Check BitLocker first:** Changing Secure Boot can trigger a BitLocker recovery screen on your next Windows boot. Back up your key at `account.microsoft.com/devices/recoverykey` first (or skip Live USBs altogether and use `Start-PortALL.cmd` on Windows!).

---

## Tips for Temporary Root & Android 15

- **Zero-internet Windows tip:** After clicking **`2. Prepare Offline Cache`** while online, you can connect both your Windows PC and Portal to an offline router (WAN cable unplugged) so Sony's servers are physically unreachable while running Temporary Root or Permanent Unlock.
- **Turning off cleanly (Temporary Root):** When you're done with Temporary Root (or after cancelling at Step 7), hold **Power (~2-3s)** until the power menu pops up (*Turn Off* / *Restart*) and tap **Turn Off** before stopping the proxy or hotspot.
- **App switching on stock firmware:** Stock `6.0.0-7.3.0` has no Android home or recents bar. Installing **[Portal Launcher](https://github.com/kyozxx/Portal-Launcher)** (~100 KB, top of the catalog) gives you a clean controller home screen right on stock firmware, or you can switch apps from PortALL's session panel. Installed APKs stay on `/data` across reboots (only root/ADB resets).
- **LAN HTTP Proxy Wi-Fi setup:** On the Portal, **Set Up Manually** is at the **bottom of the Wi-Fi scan list**. Don't tap your SSID directly (it connects with no proxy fields). After setting **Proxy = Use**, dismiss the keyboard and scroll down to Connect.
- **Android 15 USB Hub tile:** On Q-HEN Android 15, the Quick Settings **USB Hub** tile defaults to **DualSense**, so your PC won't see the Portal over USB until you flip **USB Hub -> USB-C**. Flip it back to **DualSense** afterwards to get controller input back.
- **Entering Recovery:** Keep USB-C **unplugged** while holding **Volume Up + Power** to enter Android Recovery, then plug USB-C in and choose *Apply update from ADB*.
- **Troubleshooting logs:** Click **Save to Downloads** in PortALL's Active Session view to drop a clean `.log` file right into your Downloads folder.

---

## Safety & Brick Warnings

The PlayStation Portal has **no public EDL firehose** and **no bootloader fastboot**. Once unlocked:

- **NEVER** switch A/B slots manually (`fastboot set_active` or `bootctl`).
- **NEVER** flash non-system partitions (`vbmeta`, `init_boot`, `boot`, `recovery`, `abl`, etc.). PortALL's Fastbootd Quick Update only ever flashes `system` and `vbmeta_system`.
- **NEVER** pass `--no-wipe` when switching between stock firmware and GSI.
- **NEVER** install official Sony `8.0.0+` OTAs or `--unpatched` stock OTAs (PortALL never exposes `--unpatched`).
- **NEVER** factory-reset mid-process or power off during the 3 automatic unlock reboots.
- **Avoid accidental stock updates:** When using Temporary Root or cancelling before unlock, hold **Power (~2-3s) -> Turn Off** on the Portal before stopping the hotspot or proxy so it doesn't auto-join saved home Wi-Fi.

---

## Credits & Upstream Projects

PortALL is a local GUI wrapper. All credit for the exploits, unlock tools, Android 15 GSI work, and streaming apps goes to their original authors:

- [Q-HEN](https://github.com/TheOfficialFloW/Q-HEN) & [Mesa Turnip Adreno 610 Driver](https://github.com/TheOfficialFloW/mesa/releases/latest) by TheOfficialFloW
- [psportal-6.0.0-root](https://github.com/milh0usec/psportal-6.0.0-root) by milh0usec
- [qLiteOut](https://codeberg.org/Sy1ens/qLiteOut) by sy1ens & redmoneydash
- [qRemoteLan](https://github.com/hydraxis0/qRemoteLan) by hydraxis0
- **Free & Open-Source Apps** (downloaded straight from each author's release page):
  - [Portal Launcher](https://github.com/kyozxx/Portal-Launcher) by kyozxx
  - [PS Portal Console](https://github.com/Axixi2233/psportal-console) by Axixi2233 *(Chinese UI only)*
  - [PeaSyo](https://github.com/Geocld/PeaSyo-rs) by Geocld
  - [Chiaki-ng Android Extended](https://github.com/SalamiTheMan/chiaki-ng-android-extended) by SalamiTheMan
  - [PS5Upload](https://github.com/phantomptr/ps5upload) by phantomptr
  - [Moonlight](https://github.com/moonlight-stream/moonlight-android) by Moonlight Stream
  - [Artemis](https://github.com/ClassicOldSong/moonlight-android) by ClassicOldSong
  - [Better xCloud](https://github.com/redphx/better-xcloud-android) by redphx
  - [F-Droid](https://f-droid.org/) by F-Droid Project
  - [Obtainium](https://github.com/ImranR98/Obtainium) by ImranR98

## License

[MIT](LICENSE)
