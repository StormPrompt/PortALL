# PortALL

[![Release](https://img.shields.io/github/v/release/StormPrompt/PortALL?style=flat&color=007ec6)](https://github.com/StormPrompt/PortALL/releases/latest)
[![Stars](https://img.shields.io/github/stars/StormPrompt/PortALL?style=flat&color=007ec6)](https://github.com/StormPrompt/PortALL/stargazers)
[![Downloads](https://img.shields.io/github/downloads/StormPrompt/PortALL/total?style=flat&color=007ec6)](https://github.com/StormPrompt/PortALL/releases)
[![License: MIT](https://img.shields.io/github/license/StormPrompt/PortALL?style=flat&color=007ec6)](LICENSE)
![Python 3](https://img.shields.io/badge/Python-3%20(Zero%20Deps)-007ec6?style=flat)
![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20Windows%2011%20WSL2%20%7C%20Win%2FMac%20USB-007ec6?style=flat)

Single-file Python 3 local web wizard (`http://127.0.0.1:8765`, zero pip dependencies) for PlayStation Portal (`Q-HEN`, `qLiteOut`-style Temporary Root, and optional `qRemoteLan`).

PortALL wraps [TheOfficialFloW/Q-HEN](https://github.com/TheOfficialFloW/Q-HEN) and [milh0usec/psportal-6.0.0-root](https://github.com/milh0usec/psportal-6.0.0-root) in a local browser UI with an offline air-gapped Wi-Fi hotspot, a hardware and battery Safety Gate, a free open-source app catalog, post-unlock USB tools, and a 6-language interface (`EN / JA / ES / FR / VI / ZH`).

> [!CAUTION]
> - **Disclaimer:** Unofficial community tool, not affiliated with Sony or PlayStation. Use at your own risk. Unlocking or flashing firmware can cause data loss, void your warranty, or permanently brick the device.
> - **Supported hardware ONLY:** Original **16 GB** PlayStation Portal (`CFI-Y1000`, `CFI-Y1001`, `CFI-Y1016`) on stock firmware **`6.0.0` to `7.3.0`**. Factory units below `6.0.0` must update to `6.0.0` through Q-HEN's proxy first (never connect them to normal Wi-Fi).
> - **128 GB models (`CFI-Y2100`, `CFI-Y2105`, `CFIJ-18100`) are NOT supported and will brick.** PortALL checks the model at the Safety Gate and blocks them automatically.
> - **Nothing bundled or re-hosted:** No Sony firmware, keys, or paid APKs are included. All upstream binaries, firmware, GSIs, and open-source APKs download straight from their original authors.
> - **Note on development:** PortALL's wrapper code, UI, and docs were written with LLM assistance and checked with a 34-test local simulator plus live hardware tests on a Linux Mint 27 Live USB and Windows 11 Pro (Native + WSL2 Ubuntu 24.04 on a `7.3.0` Portal). All actual exploits, unlock binaries, and Android 15 GSI tools come straight from upstream [Q-HEN](https://github.com/TheOfficialFloW/Q-HEN) (SHA-256 verified) and [psportal-6.0.0-root](https://github.com/milh0usec/psportal-6.0.0-root).

---

## Quick Start

On Linux (Ubuntu, Linux Mint, Debian, Pop!_OS):

```bash
wget -O portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py && python3 portall.py
```

*(Or clone the repo: `git clone https://github.com/StormPrompt/PortALL && cd PortALL && python3 portall.py`)*

1. PortALL opens at `http://127.0.0.1:8765`.
2. Click **`1. First-Time Linux Setup (~1-2m)`** while online. This installs host tools (`adb`, `fastboot`, `mitmproxy 12.3.1`, `e2fsprogs`, `dnsmasq-base`, etc.), downloads the SHA-256 verified `Q-HEN.zip`, applies the offline air-gap patch, and compiles only `qhen_serve` locally.
3. Click **`2. Prepare Offline Cache (~3-6m)`** while online to save Sony `8.0.0.pup` and Google's Android 15 GSI locally so you can run the unlock offline.
4. Pick a mode or tool and follow the on-screen steps.

> **On Windows 11?** You can run PortALL right inside **[WSL2 Ubuntu 24.04](#windows-11-wsl2-full-mode-no-reboot)** (full unlock + automatic Windows USB bridging, no Live USB reboot needed), run **Native Windows/macOS** for USB tools (`Install Apps`, `Play Protect`, `Extra Storage`), or boot a **[Linux Mint 27 Live USB](#linux-mint-27-live-usb-offline-wi-fi-ap)** for the 100% offline Wi-Fi hotspot.

<details>
<summary><strong>CLI Flags</strong></summary>

```bash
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
| **Safe Update to 6.0.0** | Stock `<6.0.0` • Online Proxy | **Untested** | Optional first step for factory Portals below `6.0.0` (skip if already `6.0.0-7.3.0`). Runs `qhen_serve` online (`--proxy` recommended, or Wi-Fi AP) capped at `6.0.0` while blocking `8.0.0+` and checking for `Fetching info.json` before you tap Download. |
| **Temporary Root** | Stock `6.0.0-7.3.0` • RAM-Only | **Tested** | RAM-only root over offline `PortALL` Wi-Fi AP (or LAN Proxy). Restores internal DualSense USB hub (`hubPowerCtrl=0`), includes a Wi-Fi APK installer/launcher and optional [qRemoteLan](https://github.com/hydraxis0/qRemoteLan) support. Reverts on reboot. |
| **Permanent Unlock** | Stock `6.0.0-7.3.0` • Bootloader | **Untested*** | Offline `8.0.0.pup` decrypt via `adb reverse`, model and battery (`>=60%`) checks plus `qhen_unlock --dry-run` at the mandatory Step 7 Safety Gate, bootloader unlock, Android 15 GSI build, and USB Recovery sideload. |
| **Install Apps** | Android 15 • USB | **Untested** | Batch-install free open-source Remote Play clients and Portal tools (Portal Launcher, PS Portal Console [Chinese UI only], PeaSyo, Chiaki-ng Android Extended, PS5Upload, Moonlight, Artemis, Better xCloud, F-Droid, Obtainium) or local `.apk` files with update detection and a storage budget bar (`~6.3 GB`, or `~8.8 GB` with `/sdcard/Extra`). |
| **Update Android 15** | Android 15 • USB | **Untested** | **Fastbootd Quick Update** (`--gsi --images`, flashes only `system` and `vbmeta_system`, keeps `/sdcard/Extra` and user data) or **Full Recovery OTA** (`--gsi --no-wipe`). |
| **Revert to Stock Firmware** | Android 15 • USB | **Untested** | Builds a signed Sony `8.0.0` stock OTA (`--stock` only, keeps Q-HEN unlock/recovery and never exposes `--unpatched`). |
| **Play Protect Certification** | Android 15 • USB | **Untested** | Reads your decimal GSF Android ID from `Checkin.xml`, pauses while you submit it to `google.com/android/uncertified/`, then triggers GMS check-in and clears old compliance caches. |
| **Extra Storage** | Android 15 • USB `fastbootd` | **Untested** | Calculates 1 MiB-aligned unused space in `super` (keeping a 256 MiB reserve), creates/formats/mounts `/sdcard/Extra` (+~2.5 GB), or removes it cleanly. |

<sub>*Permanent Unlock has been tested on real hardware through offline `adb reverse` decrypt, `qhen_unlock --install --dry-run`, and **Cancel Safely** at the Step 7 Safety Gate. Full unlock and sideload stay marked `Untested` until verified end-to-end.</sub>

---

## Requirements

- **Linux `x86_64`** (Linux Mint 27, Ubuntu 24.04 to 26.04 LTS, Debian, Pop!_OS, or a **Linux Mint 27 Live USB**), **Windows 11 + WSL2 Ubuntu 24.04** (Full Mode via LAN Proxy + Windows USB), or **Native Windows / macOS** (USB tools only: Install Apps, Play Protect, Extra Storage).
- **Python 3** (standard library only, no `pip` packages needed for PortALL itself).
- **~10 GB free disk space** (for cached `8.0.0.pup`, Android 15 GSI, and OTA builds).
- **Wi-Fi adapter with AP mode** (recommended on Linux for the offline `PortALL` hotspot), or same-LAN Wi-Fi using **LAN HTTP Proxy (`--proxy`)** (default on Windows 11 WSL2).
- **Data-capable USB-C cable** for Android 15 sideloading and USB tools.
- **At least 60% battery** on the Portal before Permanent Unlock (plug in if close).

---

## Windows & macOS Users

PortALL now gives Windows and macOS users three clean ways to run, depending on what you need:

### Native Windows / macOS (USB Tools Only, Zero WSL)
Already unlocked on Android 15 and just want to install apps, certify Play Protect, or add `/sdcard/Extra`? Run straight in PowerShell or macOS Terminal:

```powershell
curl.exe -L -o portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py
python portall.py
```

*(If Python 3 isn't installed on Windows yet, run `winget install Python.Python.3.13` once and reopen PowerShell.)*

Click **`1. First-Time Setup (~30s)`** and PortALL downloads official Google Platform-Tools (`adb` and `fastboot`) automatically into `~/portall-work/platform-tools/`.

### Windows 11 WSL2 Full Mode (No Reboot)
If you want **Temporary Root**, **Safe Update to 6.0.0**, **Permanent Unlock**, or **Android 15 updates/reverts** on Windows 11 without booting a Linux USB:

1. Open PowerShell once and install Ubuntu 24.04 on WSL2 (skip if already installed):
   ```powershell
   wsl --install -d Ubuntu-24.04
   ```
2. Inside the **Ubuntu-24.04** terminal, run:
   ```bash
   wget -O portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py && python3 portall.py
   ```
3. PortALL automatically detects WSL2 and:
   - Opens `http://127.0.0.1:8765` in your Windows browser.
   - Isolates WSL wireless `adb` on port `5038` so it never hangs fighting Windows `adb.exe` on port `5037`.
   - Downloads and uses Windows `adb.exe` and `fastboot.exe` for all USB steps (`sideload`, Install Apps, Fastbootd updates, Play Protect, Extra Storage) with automatic `wslpath -w` path conversion (no `usbipd` needed).
   - Defaults Wi-Fi modes to air-gapped **LAN HTTP Proxy** (`--proxy` with `QHEN_OFFLINE=1` for Temporary Root and Permanent Unlock), auto-detects if WSL2 is still in NAT mode (giving a 1-click `.wslconfig` `networkingMode=mirrored` command), gives a 1-click self-elevating PowerShell firewall command for TCP port `8080`, and shows a live **Portal Proxy Setup Card** with your exact Wi-Fi SSID, Security, IP, and Port.
4. **Relaunching later from Windows PowerShell** takes one line:
   ```powershell
   wsl -d Ubuntu-24.04 -- bash -lc "cd ~ && python3 portall.py"
   ```
5. **Zero-internet tip:** After clicking **`2. Prepare Offline Cache`** while online, you can connect both your Windows PC and Portal to an offline router (WAN cable unplugged) so Sony's servers are physically unreachable while running Temporary Root or Permanent Unlock over WSL2 LAN Proxy.

### Linux Mint 27 Live USB (Offline Wi-Fi AP)

If you want the **100% offline air-gapped `PortALL` Wi-Fi hotspot** (recommended for Permanent Unlock) without installing Linux, boot a **Linux Mint 27 Live USB**:

### 1. Pick an Edition & USB Stick
- **16 GB+ RAM PC:** [Linux Mint 27 Cinnamon](https://linuxmint.com/download.php) (Ubuntu 26.04 base, Linux kernel 7.0 with modern laptop Wi-Fi drivers, `NetworkManager`, and passwordless `sudo`).
- **8 GB RAM PC:** [Linux Mint 27 Xfce](https://linuxmint.com/download.php) (same drivers/tools, ~400-600 MB lighter on RAM). Ubuntu 24.04 / 26.04 Live USBs also work fine.
- **USB stick & Rufus persistence:**
  - **Temporary Root / Safe Update / USB Tools only:** Any 8 GB+ RAM PC and 8 GB+ USB stick works in RAM with no extra Rufus settings.
  - **Permanent Unlock (Android 15):** On an 8-16 GB RAM PC, use a **32 GB USB stick** and set [Rufus](https://rufus.ie/)'s **Persistent partition size** slider to **16 GB** so your workspace and decrypted `PS_Portal_remote_player_8.0.0.zip` survive reboots. (A 16 GB stick with ~10 GB persistence also works, just tighter.)
  - **24-32 GB+ RAM PC:** Any 8 GB+ stick works purely in RAM. Just use PortALL's **Backup 8.0.0.zip** button (or copy `~/portall-work/Q-HEN/PS_Portal_remote_player_8.0.0.zip`) to another drive before rebooting.

### 2. Boot & Run
1. Flash the `.iso` to a USB stick with [Rufus](https://rufus.ie/) (Windows, supports persistence) or [balenaEtcher](https://etcher.balena.io/) (macOS/Linux).
2. Boot from the USB into the Live desktop (do **not** click Install Linux Mint).
3. Connect to Wi-Fi or Ethernet, open Terminal, and run:
   ```bash
   wget -O portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py && python3 portall.py
   ```
4. Click **`1. First-Time Linux Setup (~1-2m)`**. PortALL installs host packages, grabs the SHA-256 verified prebuilt Q-HEN binaries, sets up minimal Rust `1.85+` if missing, compiles only `qhen_serve`, and deletes `target/` afterwards (no 6+ GB Docker build needed).
5. If you didn't set up persistence, back up `PS_Portal_remote_player_8.0.0.zip` before rebooting so you always have it for updates or reverting to stock.

> [!WARNING]
> **Windows 11 Secure Boot & BitLocker:**
> - Many Windows 11 laptops (like ThinkPads with Secured-core defaults) block Linux USBs until you enable Microsoft's **3rd Party UEFI CA** in BIOS (**Security -> Secure Boot -> Allow Microsoft 3rd Party UEFI CA = Enabled**, keeps Secure Boot on) or temporarily turn off Secure Boot.
> - **Check BitLocker first:** Changing Secure Boot can trigger a Windows BitLocker recovery screen on your next Windows boot. Make sure your key is backed up at `account.microsoft.com/devices/recoverykey` (or pause BitLocker first).
> - **No-reboot alternatives:** You can run Linux Mint/Ubuntu in a VM (VirtualBox / VMware) with **Bridged Networking** (for PortALL's **LAN HTTP Proxy** mode) and **USB passthrough** for ADB/Fastboot. If you want a manual Windows 11 + WSL2 CLI workflow, check out [mbcrump/psportal-qhen-windows](https://github.com/mbcrump/psportal-qhen-windows).

---

## Tips for Temporary Root & Android 15

- **Turning off cleanly (Temporary Root):** When you're done with Temporary Root (or after cancelling at Step 7), hold **Power (~2-3s)** until the power menu pops up (*Turn Off* / *Restart*) and tap **Turn Off** before stopping the `PortALL` hotspot. Only use a 10-15s hard reset if the screen freezes.
- **App switching on stock firmware:** Stock `6.0.0-7.3.0` has no Android home or recents bar. Installing **[Portal Launcher](https://github.com/kyozxx/Portal-Launcher)** (~100 KB, top of the catalog) gives you a clean controller home screen right on stock firmware, or you can switch apps from PortALL's session panel. Installed APKs stay on `/data` across reboots (only root/ADB resets).
- **LAN HTTP Proxy Wi-Fi setup:** On the Portal, **Set Up Manually** is at the **bottom of the Wi-Fi scan list**. Don't tap your SSID directly (it connects with no proxy fields). After setting **Proxy = Use**, dismiss the keyboard and scroll down to Connect.
- **Android 15 USB Hub tile:** On Q-HEN Android 15, the Quick Settings **USB Hub** tile defaults to **DualSense**, so your PC won't see the Portal over USB until you flip **USB Hub -> USB-C**. Flip it back to **DualSense** afterwards to get controller input back.
- **Entering Recovery:** Keep USB-C **unplugged** while holding **Volume Up + Power** to enter Android Recovery, then plug USB-C in and choose *Apply update from ADB*.

---

## Safety & Brick Warnings

The PlayStation Portal has **no public EDL firehose** and **no bootloader fastboot**. Once unlocked:

- **NEVER** switch A/B slots manually (`fastboot set_active` or `bootctl`).
- **NEVER** flash non-system partitions (`vbmeta`, `init_boot`, `boot`, `recovery`, `abl`, etc.). PortALL's Fastbootd Quick Update only ever flashes `system` and `vbmeta_system`.
- **NEVER** pass `--no-wipe` when switching between stock firmware and GSI.
- **NEVER** install official Sony `8.0.0+` OTAs or `--unpatched` stock OTAs (PortALL never exposes `--unpatched`).
- **NEVER** factory-reset mid-process or power off during the 3 automatic unlock reboots.
- **Avoid accidental stock updates:** When using Temporary Root or cancelling before unlock, hold **Power (~2-3s) -> Turn Off** on the Portal before stopping the `PortALL` hotspot so it doesn't auto-join saved home Wi-Fi.

---

## Credits & Upstream Projects

PortALL is just a local GUI wrapper. All credit for the exploits, unlock tools, Android 15 GSI work, and streaming apps goes to their original authors:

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
