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

Out of the box, a PlayStation Portal only streams from your PS5. **PortALL** is a free, single-file local app for your PC that unlocks what your Portal can really do, one clear screen at a time, with zero messy terminal commands:

- **Try apps with zero risk (Temporary):** Run a clean controller home screen ([Portal Launcher](https://github.com/kyozxx/Portal-Launcher)), alternative streaming apps (PXPlay, Chiaki, Moonlight, Artemis, Better xCloud, PeaSyo), and emulators (PPSSPP, Lemuroid) right on Sony's stock software. Restarting your Portal puts everything back to normal. Works **natively on Windows 10/11 (no Linux or reboot needed), macOS, and Linux**.
- **Unlock full Android 15 (Permanent):** Replace Sony's locked system with real Android 15 so your apps, Bluetooth audio, and emulators stay permanently. Before anything permanent happens, PortALL pauses automatically to verify your Portal model, battery (`60%+`), and hardware safety. Works on **Windows 10/11** and **Linux / Linux Mint Live USB**.
- **Built-in "offline bubble" (No extra router needed):** PortALL creates a private `PortALL` Wi-Fi hotspot straight from your Windows or Linux PC with internet sharing cut off, so your Portal can talk to your PC while Sony can never sneak in a blocking `8.0.0+` update.
- **Guided Mode + Preview before you touch anything:** Starts in **Guided Mode** with 3 quick questions, visual diagrams, **Preview Steps** so you can click through every screen before running anything, and **6 languages** (`EN / JA / ES / FR / VI / ZH`). Switch to **Advanced** anytime for full power-user tools.

---

## Will my PlayStation Portal work?

1. **Model:** Original **16 GB** PlayStation Portal (`CFI-Y1000`, `CFI-Y1001`, or `CFI-Y1016`). Newer **128 GB** models (`CFI-Y2100`, `CFI-Y2105`, `CFIJ-18100`) are **not** supported and are blocked automatically.
2. **Software version:** Must be **`7.3.0` or earlier**. Check on your Portal under **Settings > System > System Software > Device Information** (top-right shows **System Software**). Portals already on **`8.0.0` or newer** do **not** work yet.
3. **Computer:** Windows 10/11, Linux (or a Linux Mint Live USB), or macOS (for Temporary Root and USB tools).

> [!IMPORTANT]
> - **Keep a powered-off Portal offline first:** If your Portal already has home Wi-Fi saved, **turn off your home Wi-Fi** (or walk out of Wi-Fi range) before powering it on, then open **Settings > Network** and forget saved networks so Sony cannot auto-update it to `8.0.0+`.
> - **Unofficial community tool (use at your own risk):** Not affiliated with Sony or PlayStation. Permanent Unlock or flashing firmware can cause data loss, void your warranty, or permanently brick your device. Read [Safety & Brick Warnings](#safety--brick-warnings) before doing anything permanent.

---

## Quick Start

### Windows 10 & 11 (Double-Click Launcher)
1. Download **[Start-PortALL.cmd](https://github.com/StormPrompt/PortALL/releases/latest/download/Start-PortALL.cmd)** (it downloads `portall.py` automatically on first run).
2. Double-click **`Start-PortALL.cmd`** and pick your mode:
   - **`[1] Quick Mode (Native Windows, no Linux, no reboot)`** to try apps safely (**Temporary Root**) with the built-in offline `PortALL` hotspot, or run Android 15 USB tools (`Install Apps`, `Play Protect`, `Extra Storage`).
   - **`[2] Full Mode (Windows 10/11 WSL2, all features)`** to install **Permanent Android 15**, safely update a `<6.0.0` Portal to `6.0.0`, update Android 15, or revert to stock. Sets up WSL2, firewall, port-forwarding, and the offline Windows Hotspot automatically, then opens PortALL in a clean app window.
3. Follow the Guided steps on screen! *(Tip: Pause VPNs like Tailscale before starting the Windows Hotspot.)*

### Linux (Ubuntu, Linux Mint, Debian, Pop!_OS, or Live USB)
```bash
wget -O portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py && python3 portall.py
```
Opens at `http://127.0.0.1:8765`, hosts a 1-tap open offline `PortALL` Wi-Fi hotspot (no password or proxy entry needed on the Portal), and restores your PC's Wi-Fi automatically when you stop.

### macOS (Temporary Root & USB Tools)
```bash
curl -fsSL -o portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py && python3 portall.py
```
Sets up everything automatically for Native macOS **Temporary Root** and Android 15 USB tools. For Permanent Android 15 on a Mac, boot a [Linux Mint 27 Live USB](#linux-mint-27-live-usb-offline-wi-fi-ap).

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

## What You Can Do With PortALL

| Mode / Tool | Works On | Status | Plain-English Summary |
| :--- | :--- | :--- | :--- |
| **Try Apps Safely (Temporary Root)** | Stock `6.0.0-7.3.0` | **Tested** | Test launchers, streaming apps, and emulators right on stock software with zero brick risk. Reverts cleanly when you reboot. Works on Windows, macOS, and Linux. |
| **Install Android 15 (Permanent Unlock)** | Stock `6.0.0-7.3.0` | **Untested*** | Unlocks your Portal and installs full Android 15 offline, pausing automatically at a mandatory Safety Gate before making any permanent change. |
| **Safe Update to 6.0.0** | Stock `<6.0.0` only | **Untested** | Only for older Portals below `6.0.0` (skip if already `6.0.0-7.3.0`). Updates safely to `6.0.0` while blocking `8.0.0+`. |
| **Install Apps** | Android 15 (USB) | **Untested** | Batch-install 11 curated free open-source apps (streaming, emulators, launchers, stores) or your own `.apk` files with a storage budget bar. |
| **Update Android 15** | Android 15 (USB) | **Untested** | Update your Android 15 Portal to newer Q-HEN / GSI releases without wiping your apps or saved data. |
| **Revert to Stock Firmware** | Android 15 (USB) | **Untested** | Switch an unlocked Portal back to Sony's signed `8.0.0` software while keeping recovery intact. |
| **Play Protect Certification** | Android 15 (USB) | **Untested** | Fixes the "device is not certified" Google Play Store message in one guided step. |
| **Extra Storage** | Android 15 (USB) | **Untested** | Unlocks about `+2.5 GB` of bonus internal storage (`/sdcard/Extra`) for extra apps and games (or removes it cleanly). |

<sub>*Permanent Unlock has been tested on a real stock `7.3.0` Portal all the way through offline firmware decryption, read-only dry-run verification, and **Cancel Safely** at the Step 7 Safety Gate on both Linux Mint and Windows 11 WSL2. Full unlock and sideload stay marked `Untested` until verified end-to-end (PortALL includes a one-click **Report Success on GitHub** button when a tool finishes so the community can help verify them!).</sub>

<details>
<summary><strong>Technical details &amp; safety guarantees (for power users)</strong></summary>

- **Nothing bundled or re-hosted:** PortALL is a single zero-dependency Python 3 script + `.cmd` launcher with zero bundled executables, Sony firmware, keys, or paid APKs (zero Windows Defender false positives). Upstream tools ([Q-HEN](https://github.com/TheOfficialFloW/Q-HEN), [psportal-6.0.0-root](https://github.com/milh0usec/psportal-6.0.0-root)), Sony `8.0.0.pup`, Google Android 15 GSI, Google Platform-Tools, `mitmproxy 12.3.1`, and all 11 open-source APKs download directly from their original authors (SHA-256 verified where provided).
- **Hardened offline air-gap:**
  - **Linux:** Patches `Q-HEN/host/qhen_serve/src/{ap.rs,mitm.rs}` so `QHEN_OFFLINE=1` drops `FORWARD` traffic, skips `ip_forward`/`MASQUERADE`, and blocks every upstream outside `127.0.0.1:<local_port>`, then compiles only `qhen_serve` locally and cleans `Q-HEN/target/` to save ~700 MB on Live USBs. Automatically saves and restores the host's regular Wi-Fi profile on stop.
  - **Windows 10/11 (Native & WSL2):** Uses `NetworkOperatorTetheringManager` (`PortALL` / `12345678`, restores original SSID/passphrase on stop), waits for Windows ICS settle, disables **both IPv4 and IPv6 `Forwarding`** on `192.168.137.1`, verifies `Disabled` (hard-aborting if ICS flips it back), and runs a 2.5s read-only background watchdog that kills the hotspot immediately if Windows ever re-enables forwarding.
- **Temporary Root internals:** Runs `adb_root` staging, automatically resets `/sys/devices/platform/soc/soc:qcom,usb-hub-data/hubPowerCtrl=0` (restoring internal DualSense controls, triggers, haptics, and PS Link audio on stock `7.3.0`), sets `ro.vendor.disable.forbid_installapk=1`, runs `pm` / `monkey` in `u:r:shell:s0`, supports install/launch/uninstall/clear-all APKs, and integrates optional [qRemoteLan](https://github.com/hydraxis0/qRemoteLan) in Advanced Mode.
- **Permanent Unlock & Android 15 internals:**
  - Streams `PS_Portal_remote_player_8.0.0.pup` offline via `adb reverse` (`~1.25 GB` saved on Portal `/data`) and acquires a temporary wake lock during decrypt.
  - **Mandatory Step 7 Safety Gate (server-enforced):** Reads live `ro.product.model`, `ro.product.vendor.device`, battery capacity, and runs read-only `qhen_unlock --install --dry-run`. Hard-blocks 128 GB models (`CFI-Y2100`, `CFI-Y2105`, `CFIJ-18100`), battery `<60%`, or failed dry-runs.
  - **Fastbootd Quick Update (`--gsi --images`):** Strictly flashes only `system` and `vbmeta_system` (preserves `/data` and `/sdcard/Extra`). Full OTA uses `--gsi --no-wipe`. Both support optional user-supplied `--widevine <PATH>` L3 binaries in Advanced Mode.
  - **Safe Revert:** Uses `qhen_ota_build --stock` only (retains Q-HEN unlock/recovery and never exposes `--unpatched`).
  - **Play Protect & Extra Storage:** Reads decimal `android_id` from GMS `Checkin.xml` for `google.com/android/uncertified/`; carves 1 MiB-aligned unused `super` space (keeping a 256 MiB reserve) formatted as `ext4` at `/sdcard/Extra` (`~8.8 GB` total usable space).
- **Development & verification note:** PortALL's wrapper code, UI, and docs were written with LLM assistance and verified with a 42-test automated local Portal simulator plus live hardware tests on a stock `7.3.0` Portal across Linux Mint, Native Windows 11, and Windows 11 WSL2.

</details>

---

## Requirements

- **OS:** Windows 10/11 (`Start-PortALL.cmd`), Linux `x86_64` (Ubuntu 24.04–26.04, Linux Mint 27, Debian, Pop!_OS, or Live USB), or macOS (Temporary Root + USB tools).
- **Python 3** (built-in standard library only, no extra packages; `Start-PortALL.cmd` can auto-install Python via `winget` on Windows).
- **Free disk space:** ~200 MB for Temporary Root, or ~10 GB for Permanent Android 15 offline files.
- **Wi-Fi on your PC** for PortALL's built-in offline `PortALL` hotspot (or same-network LAN Proxy).
- **Data-capable USB-C cable** and **60%+ Portal battery** for Permanent Android 15 and USB tools.

---

## Linux Mint 27 Live USB (Offline Wi-Fi AP)

If you want Linux's 1-tap open `PortALL` hotspot (no password, no proxy typing on the Portal) without installing Linux, boot a **Linux Mint 27 Live USB**:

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
Check the model number on the back or retail box: original 16 GB units are `CFI-Y1000`, `CFI-Y1001`, or `CFI-Y1016`. PortALL also checks your live hardware at Step 7 and automatically blocks 128 GB models (`CFI-Y2100`, `CFI-Y2105`, `CFIJ-18100`).

**On Windows, my Portal cannot get an IP on the `PortALL` hotspot.**
Pause any VPN such as **Tailscale**, **ZeroTier**, or **WireGuard** while the hotspot runs, and make sure your Windows PC itself is connected to Wi-Fi or Ethernet so Windows Mobile Hotspot can start.

**On Windows, WSL2 says Virtual Machine Platform isn't enabled (or asks to reboot).**
Open PowerShell as Administrator, run `wsl --install --no-distribution`, reboot Windows once, and double-click `Start-PortALL.cmd` again. If it still fails, enable virtualization in your BIOS (`Intel VT-x` or `AMD SVM`). If you only want **Temporary Root** or **USB tools**, pick **`[1] Quick Mode (Native Windows)`** instead, which needs zero WSL and zero reboot.

**PortALL says "Missed This Boot" (`s2=1`) or the Portal browser froze.**
Totally normal (happens on roughly 1 in 3 boots) and nothing on your Portal was changed! Hold **Power (~3s) -> Restart** on your Portal, then click **Try Again** in PortALL. Always tap **Jailbreak** only **once** and keep hands off.

**On Windows / LAN Proxy, why can't I just tap the Wi-Fi name in the Portal's scan list?**
Sony's Portal only applies proxy settings when you scroll to the **bottom** of the Wi-Fi scan list and tap **Set Up Manually**. PortALL shows the exact fields in your Portal's exact top-to-bottom order.

**My PC won't see my unlocked Android 15 Portal over USB-C.**
On Android 15, swipe down Quick Settings and flip the **USB Hub** tile from **DualSense** to **USB-C** (and use a data USB-C cable, not charge-only). Flip it back to **DualSense** afterwards for controller input. To enter Android Recovery manually, keep USB-C **unplugged** while holding **Volume Up + Power**, then plug USB-C in.

**Does Windows Defender flag PortALL?**
No! PortALL is a plain-text Python script + `.cmd` launcher and bundles zero executables. Official tools download directly from Google and their authors on first run.

**Where can I find logs if something fails?**
Click **Save to Downloads** in PortALL's Active Session bar to drop a clean `.log` file right into your Downloads folder, and attach it to a [GitHub Issue](https://github.com/StormPrompt/PortALL/issues).

---

## Safety & Brick Warnings

The PlayStation Portal has **no public EDL firehose** and **no bootloader fastboot**. Once unlocked:

- **NEVER** switch A/B slots manually (`fastboot set_active` or `bootctl`).
- **NEVER** flash non-system partitions (`vbmeta`, `init_boot`, `boot`, `recovery`, `abl`, etc.). PortALL's Fastbootd Quick Update only ever flashes `system` and `vbmeta_system`.
- **NEVER** pass `--no-wipe` when switching between stock firmware and Android 15.
- **NEVER** install official Sony `8.0.0+` OTAs or `--unpatched` stock OTAs (PortALL never exposes `--unpatched`).
- **NEVER** factory-reset mid-process or power off during the 3 automatic unlock reboots.
- **Avoid accidental stock updates:** When done with Temporary Root or after cancelling at Step 7, hold **Power (~3s) -> Turn Off** on your Portal and wait for the screen to go black **before** clicking **Stop Hotspot** (PortALL detects when your Portal turns off and turns the Stop button green!).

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
