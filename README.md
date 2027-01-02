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

Out of the box, a PlayStation Portal only streams from your PS5. **PortALL** is a free PC app that unlocks it step by step:

- **Try apps safely (zero risk):** Run launchers, streaming apps, and emulators right on stock software. Rebooting puts everything back to normal.
- **Install full Android 15:** Replace Sony's locked system permanently, with automatic model, battery, and safety checks before anything changes.
- **Built-in offline hotspot:** Keeps Sony from sneaking in a blocking `8.0.0+` update while you work. No extra router needed.
- **Beginner-friendly:** Starts with 3 quick questions, interactive **Preview Steps**, and **6 languages** (`EN / JA / ES / FR / VI / ZH`).

## Will My Portal Work?

- **Model:** Original **16 GB** (`CFI-Y1000`, `CFI-Y1001`, or `CFI-Y1016`). Newer **128 GB** models (`CFI-Y2100`, `CFI-Y2105`, `CFIJ-18100`) are **not supported** and are blocked automatically.
- **Software:** **`7.3.0` or earlier** (*Settings > System > System Software > Device Information*). **`8.0.0+`** does **not** work yet.
- **PC:** **Windows 10/11**, **Linux**, or **macOS** *(macOS supports Temporary Root & USB tools)*.

> [!IMPORTANT]
> - **Keep a powered-off Portal offline first:** If home Wi-Fi is saved, turn off your router (or walk out of range) before powering on, then forget saved Wi-Fi networks under **Settings > Network** so Sony cannot auto-update to `8.0.0+`.
> - **Unofficial community tool (use at your own risk):** Not affiliated with Sony or PlayStation. Permanent Unlock or flashing firmware risks data loss or bricking. Read [Safety & Brick Warnings](#safety--brick-warnings) before doing anything permanent.

## Quick Start

### Windows 10 & 11 (Double-Click)
1. Download **[Start-PortALL.cmd](https://github.com/StormPrompt/PortALL/releases/latest/download/Start-PortALL.cmd)** (downloads `portall.py` automatically).
2. Double-click it and choose **`[1] Quick Mode`** (try apps safely, no Linux or reboot) or **`[2] Full Mode`** (Android 15 & all tools via WSL2).
3. Follow the Guided steps on screen. *(Pause VPNs like Tailscale before starting the hotspot.)*

### Linux (Ubuntu, Linux Mint, Debian, Pop!_OS, or Live USB)
```bash
wget -O portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py && python3 portall.py
```
Opens at `http://127.0.0.1:8765`, hosts a 1-tap open offline `PortALL` hotspot, and restores your regular Wi-Fi automatically on stop.

### macOS (Temporary Root & USB Tools)
```bash
curl -fsSL -o portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py && python3 portall.py
```
Runs Native macOS Temporary Root & Android 15 USB tools. For Permanent Android 15 on Mac, see the Linux Live USB guide below.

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

| Mode / Tool | Works On | Status | What It Does |
| :--- | :--- | :--- | :--- |
| **Try Apps Safely (Temporary Root)** | Stock `6.0.0-7.3.0` | **Tested** | Run Portal Launcher, streaming apps, and emulators with zero brick risk. Reverts on reboot. |
| **Install Android 15 (Permanent)** | Stock `6.0.0-7.3.0` | **Untested*** | Unlocks your Portal offline and installs full Android 15 after a mandatory Step 7 Safety Gate. |
| **Safe Update to 6.0.0** | Stock `<6.0.0` only | **Untested** | Updates older Portals below `6.0.0` safely to `6.0.0` while blocking `8.0.0+`. |
| **Install Apps** | Android 15 (USB) | **Untested** | Batch-install 11 curated free open-source apps or your own `.apk` files with a storage tracker. |
| **Update Android 15** | Android 15 (USB) | **Untested** | Update to newer Q-HEN / Android 15 builds without wiping your apps or saved data. |
| **Revert to Stock Firmware** | Android 15 (USB) | **Untested** | Return an unlocked Portal to Sony's signed `8.0.0` software while keeping recovery intact. |
| **Play Protect Certification** | Android 15 (USB) | **Untested** | Fixes the "device is not certified" Google Play Store message in one guided step. |
| **Extra Storage** | Android 15 (USB) | **Untested** | Unlocks ~`+2.5 GB` of bonus internal storage (`/sdcard/Extra`) for extra apps and games. |

<sub>*Permanent Unlock has been hardware-tested on a stock `7.3.0` Portal through offline firmware decryption, read-only dry-run verification, and **Cancel Safely** at Step 7 on both Linux Mint and Windows 11 WSL2. Full unlock and USB tools stay marked `Untested` until verified end-to-end (PortALL includes a **Report Success on GitHub** button when a tool finishes).</sub>

---

## Guides, FAQ & Technical Details

<details>
<summary><strong>Requirements &amp; Disk Space</strong></summary>

- **OS:** Windows 10/11 (`Start-PortALL.cmd`), Linux `x86_64` (Ubuntu 24.04–26.04, Linux Mint 27, Debian, Pop!_OS, or Live USB), or macOS (Temporary Root + USB tools).
- **Python 3:** Standard library only, zero pip packages (`Start-PortALL.cmd` can auto-install Python via `winget` on Windows).
- **Free disk space:** ~200 MB for Temporary Root, or ~10 GB for Permanent Android 15 offline files.
- **Wi-Fi on your PC:** Needed for PortALL's built-in offline `PortALL` hotspot (or use same-network LAN Proxy).
- **USB-C & Battery:** Data-capable USB-C cable and **60%+ Portal battery** for Permanent Android 15 and USB tools.

</details>

<details>
<summary><strong>Linux Mint 27 Live USB (Optional 1-Tap Open Hotspot)</strong></summary>

If you want Linux's 1-tap open `PortALL` hotspot (no password or proxy typing on the Portal) without installing Linux, boot a **Linux Mint 27 Live USB**:

1. Flash [Linux Mint 27 Cinnamon](https://linuxmint.com/download.php) (16 GB+ RAM) or **Xfce** (8 GB RAM) to a **32 GB USB stick** with [Rufus](https://rufus.ie/) (set **Persistent partition size** to **16 GB** if doing Permanent Unlock, or use PortALL's **Backup 8.0.0.zip** button before rebooting).
2. Connect to Wi-Fi or Ethernet, open Terminal, run the Linux Quick Start command above, and follow Guided Mode.

> [!WARNING]
> **Windows 11 Secure Boot & BitLocker (Live USB only):**
> Many Windows 11 laptops require **Allow Microsoft 3rd Party UEFI CA = Enabled** in BIOS Secure Boot settings to boot a Linux USB. Back up your BitLocker recovery key at `account.microsoft.com/devices/recoverykey` first, or skip Live USBs and use `Start-PortALL.cmd` on Windows.

</details>

<details>
<summary><strong>Troubleshooting &amp; FAQ</strong></summary>

**My Portal is already on firmware `8.0.0` (or newer). Will this work?**
No. Your Portal must be on **`7.3.0` or earlier** (*Settings > System > System Software > Device Information*). Sony patched the exploit in `8.0.0`.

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

</details>

<details>
<summary><strong>Technical Details &amp; Safety Guarantees (Power Users)</strong></summary>

- **Nothing bundled or re-hosted:** PortALL is a single zero-dependency Python 3 script + `.cmd` launcher with zero bundled executables, Sony firmware, keys, or paid APKs. Upstream tools ([Q-HEN](https://github.com/TheOfficialFloW/Q-HEN), [psportal-6.0.0-root](https://github.com/milh0usec/psportal-6.0.0-root)), Sony `8.0.0.pup`, Google Android 15 GSI, Google Platform-Tools, `mitmproxy 12.3.1`, and all 11 open-source APKs download directly from their original authors (SHA-256 verified where provided).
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

## Safety & Brick Warnings

The PlayStation Portal has **no public EDL firehose** and **no bootloader fastboot**. Once unlocked:

- **NEVER** switch A/B slots manually (`fastboot set_active` or `bootctl`).
- **NEVER** flash non-system partitions (`vbmeta`, `init_boot`, `boot`, `recovery`, `abl`, etc.). PortALL's Fastbootd Quick Update only ever flashes `system` and `vbmeta_system`.
- **NEVER** pass `--no-wipe` when switching between stock firmware and Android 15.
- **NEVER** install official Sony `8.0.0+` OTAs or `--unpatched` stock OTAs (PortALL never exposes `--unpatched`).
- **NEVER** factory-reset mid-process or power off during the 3 automatic unlock reboots.
- **Avoid accidental stock updates:** When done with Temporary Root or after cancelling at Step 7, hold **Power (~3s) -> Turn Off** on your Portal and wait for the screen to go black **before** clicking **Stop Hotspot** (PortALL detects when your Portal turns off and turns the Stop button green).

---

## Credits & License

PortALL is a local GUI wrapper ([MIT License](LICENSE)). All credit for the exploits, unlock tools, Android 15 work, and apps goes to their original authors:

- [Q-HEN](https://github.com/TheOfficialFloW/Q-HEN) & [Mesa Turnip Adreno 610 Driver](https://github.com/TheOfficialFloW/mesa/releases/latest) by TheOfficialFloW
- [psportal-6.0.0-root](https://github.com/milh0usec/psportal-6.0.0-root) by milh0usec
- [qLiteOut](https://codeberg.org/Sy1ens/qLiteOut) by sy1ens & redmoneydash
- [qRemoteLan](https://github.com/hydraxis0/qRemoteLan) by hydraxis0

<details>
<summary><strong>11 Curated Free &amp; Open-Source Apps (Downloaded Direct From Authors)</strong></summary>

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

</details>
