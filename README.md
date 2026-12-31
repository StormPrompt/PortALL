# PortALL

[![Release](https://img.shields.io/github/v/release/StormPrompt/PortALL?style=flat)](https://github.com/StormPrompt/PortALL/releases/latest)
[![Stars](https://img.shields.io/github/stars/StormPrompt/PortALL?style=flat)](https://github.com/StormPrompt/PortALL/stargazers)
[![Downloads](https://img.shields.io/github/downloads/StormPrompt/PortALL/total?style=flat)](https://github.com/StormPrompt/PortALL/releases)
[![License: MIT](https://img.shields.io/github/license/StormPrompt/PortALL?style=flat)](LICENSE)
![Python 3](https://img.shields.io/badge/Python-3%20(Zero%20Deps)-3776AB)
![Platform](https://img.shields.io/badge/Platform-Linux%20x86__64%20%7C%20Live%20USB-4c7a57)

**Single-file, zero-dependency Python 3 local web wizard for PlayStation Portal (`Q-HEN` & `qLiteOut`).**

PortALL wraps [TheOfficialFloW/Q-HEN](https://github.com/TheOfficialFloW/Q-HEN) and [milh0usec/psportal-6.0.0-root](https://github.com/milh0usec/psportal-6.0.0-root) in a guided localhost web interface (`http://127.0.0.1:8765`) with an **offline air-gapped Wi-Fi hotspot**, a **mandatory hardware & battery Safety Gate**, a **free open-source app catalog**, and post-unlock USB tools.

> [!CAUTION]
> - **Disclaimer:** Unofficial community wrapper, not affiliated with or endorsed by Sony or PlayStation. Provided as-is without warranty — unlocking or flashing firmware risks data loss, warranty loss, or permanent bricking.
> - **Supported hardware ONLY:** Original **16 GB** PlayStation Portal (`CFI-Y1000`, `CFI-Y1001`, `CFI-Y1016`) on stock firmware **`6.0.0`–`7.3.0`** (factory `<6.0.0` devices must safely update to `6.0.0` via Q-HEN's proxy first — never connect to unproxied Wi-Fi).
> - **128 GB models (`CFI-Y2100`, `CFI-Y2105`, `CFIJ-18100`) are UNSUPPORTED and will brick.** PortALL automatically detects and hard-blocks them at the Safety Gate.
> - **No Sony firmware, keys, or paid APKs are bundled.** All upstream binaries, firmware, GSIs, and open-source APKs download directly from their original authors' servers so creators keep full credit and download counts.
> - **LLM-Assisted Development:** PortALL's Python wrapper, web UI, and docs were built with LLM assistance and verified via a 24-test local simulator plus real-hardware testing on a Linux Mint 27 Live USB (`7.3.0` Portal). All underlying exploit, bootloader unlock, and Android 15 GSI binaries come directly from upstream [Q-HEN](https://github.com/TheOfficialFloW/Q-HEN) (SHA-256 verified) and [psportal-6.0.0-root](https://github.com/milh0usec/psportal-6.0.0-root).

---

## Quick Start

**On Linux** (Ubuntu / Linux Mint / Debian / Pop!_OS):

```bash
wget -O portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py && python3 portall.py
```

*(Or clone the repo: `git clone https://github.com/StormPrompt/PortALL && cd PortALL && python3 portall.py`)*

1. PortALL opens in your browser at `http://127.0.0.1:8765`.
2. Click **`1. First-Time Linux Setup (~1–2m)`** while online — installs host packages (`adb`, `fastboot`, `mitmproxy 12.3.1`, `e2fsprogs`, `dnsmasq-base`, etc.), fetches SHA-256-verified official Q-HEN prebuilt binaries, applies the hardened offline air-gap patch, and compiles only `qhen_serve` locally.
3. Click **`2. Prepare Offline Cache (~3–6m)`** while online — caches Sony `8.0.0.pup` and Google's Android 15 GSI locally so you can perform the unlock completely offline.
4. Pick a **Mode** or **Tool** and follow the on-screen step tracker.

> **On Windows or macOS?** Boot a [Linux Mint 27 Live USB](#windows--macos-users-recommended-linux-mint-27-live-usb) (doesn't touch your existing OS) and run the exact same one-liner above.

<details>
<summary><strong>Useful CLI Flags</strong></summary>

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

![PortALL Home — System Checks, Modes & Android 15 Tools](assets/home.png)

<details>
<summary><strong>More screenshots: Permanent Unlock Configure &amp; Free App Catalog</strong></summary>

#### Permanent Unlock (Offline Air-Gap AP / LAN Proxy + Readiness & Brick Warnings)
![PortALL Permanent Unlock Configure](assets/unlock-config.png)

#### Free & Open-Source App Catalog (Direct Author Releases + Storage Budget Tracker)
![PortALL Install Apps](assets/install-apps.png)

</details>

---

## Modes & Tools

| Feature | Type | Status | Summary |
| :--- | :--- | :--- | :--- |
| **Safe Update to 6.0.0** | Stock `<6.0.0` • Online Proxy | **Untested** | Optional first step for factory-sealed Portals below `6.0.0` (skip if already `6.0.0–7.3.0`). Runs `qhen_serve` online (`--proxy` recommended, or Wi-Fi AP) capped at `6.0.0` while blocking `8.0.0+` and confirming `Fetching info.json` before you tap Download. |
| **Temporary Root** | Stock `6.0.0–7.3.0` • RAM-Only | **Tested** | qLiteOut-style zero-brick-risk temporary root over offline `PortALL` Wi-Fi AP (or optional LAN Proxy). Built-in Wi-Fi app installer & launcher plus optional [qRemoteLan](https://github.com/hydraxis0/qRemoteLan) native LAN Remote Play bridge; rebooting returns straight to stock. |
| **Permanent Unlock** | Stock `6.0.0–7.3.0` • Bootloader | **Untested*** | Offline `8.0.0.pup` decrypt via `adb reverse`, automatic model & battery (`≥60%`) interlock + `qhen_unlock --dry-run` preflight at the mandatory Step 7 Safety Gate, bootloader unlock, Android 15 GSI build, and USB Recovery sideload. |
| **Install Apps** | Android 15 • USB | **Untested** | Batch-install free open-source Remote Play clients & Portal tools (PeaSyo, Chiaki-ng Android Extended, PS5Upload, Moonlight, Artemis, Better xCloud, F-Droid, Obtainium, Portal Launcher) or custom local `.apk` files onto Android 15 with a Portal storage budget tracker (`~6.3 GB`, up to `~8.8 GB` with `/sdcard/Extra`). |
| **Update Android 15** | Android 15 • USB | **Untested** | **Fastbootd Quick Update** (`--gsi --images` — flashes only `system` & `vbmeta_system`, preserves `/sdcard/Extra` & user data) or **Full Recovery OTA** (`--gsi --no-wipe`). |
| **Revert to Stock Firmware** | Android 15 • USB | **Untested** | Builds signed Sony `8.0.0` stock OTA (`--stock` only — preserves Q-HEN unlock/recovery and **never** exposes `--unpatched`). |
| **Play Protect Certification** | Android 15 • USB | **Untested** | Reads your decimal GSF Android ID from `Checkin.xml`, pauses while you submit it to `google.com/android/uncertified/`, then triggers live GMS check-in and clears stale compliance caches. |
| **Extra Storage** | Android 15 • USB `fastbootd` | **Untested** | Dynamically computes 1 MiB-aligned unused space in `super` (keeping a 256 MiB reserve), creates/formats/mounts `/sdcard/Extra` (+~2.5 GB), or removes it cleanly. |

<sub>*Permanent Unlock has been verified on real hardware through offline `adb reverse` decrypt, `qhen_unlock --install --dry-run`, and **Cancel Safely** at the Step 7 Safety Gate; full unlock + sideload remains marked `Untested` until verified end-to-end.</sub>

---

## Requirements

- **Linux `x86_64`** (Linux Mint 27 / Ubuntu 24.04–26.04 LTS / Debian / Pop!_OS — or boot a **Linux Mint 27 Live USB** from Windows/macOS, see below).
- **Python 3** (standard library only — zero `pip` packages required).
- **~10 GB free disk space** (for cached `8.0.0.pup`, Android 15 GSI, and OTA builds).
- **Wi-Fi adapter supporting AP mode** (recommended for the 100% offline air-gapped `PortALL` hotspot), **or** same-LAN Wi-Fi using the optional **LAN HTTP Proxy (`--proxy`)** toggle.
- **Data-capable USB-C cable** for Android 15 sideloading and USB tools.
- **At least 60% battery** on the PlayStation Portal before Permanent Unlock (plug into power if close).

---

## Windows & macOS Users (Recommended: Linux Mint 27 Live USB)

`Q-HEN` builds Linux `ext4` system images and hosts a raw Wi-Fi access point with `dnsmasq` / `iptables` / `NetworkManager`, which neither Windows nor macOS supports natively. The cleanest way to run PortALL without touching your existing Windows/macOS drive is a **Linux Mint 27 Live USB**:

### 1. Pick the Right Edition & USB Stick
- **Which edition?**
  - **16 GB+ RAM PC:** [Linux Mint 27 Cinnamon](https://linuxmint.com/download.php) — familiar Windows/Mac-style desktop, Ubuntu 26.04 LTS base, Linux kernel 7.0 (modern laptop Wi-Fi drivers), `NetworkManager`, and passwordless `sudo`.
  - **8 GB RAM PC:** [Linux Mint 27 Xfce](https://linuxmint.com/download.php) — same drivers and tools, ~400–600 MB lighter on RAM.
  - *(Ubuntu 24.04 / 26.04 LTS Desktop Live USBs also work cleanly.)*
- **Which USB stick & Rufus setting?**
  - **Temporary Root / Safe Update / USB Tools only:** Any **8 GB+ RAM PC** + any **8 GB+ USB stick** works purely in RAM (no extra Rufus settings).
  - **Permanent Unlock (Android 15):**
    - **Easiest on any PC (8 GB+ RAM):** Use a **32 GB USB stick** and set [Rufus](https://rufus.ie/)'s **Persistent partition size** slider to **16 GB**. Instead of storing everything temporarily in RAM and wiping it on reboot, Linux uses those 16 GB on the USB stick like a mini hard drive — giving PortALL plenty of workspace and keeping your decrypted `PS_Portal_remote_player_8.0.0.zip` saved across reboots. *(A 16 GB stick with ~10 GB persistence also works, just tighter.)*
    - **If your PC has 24–32 GB+ RAM:** Any **8 GB+ USB stick** works purely in RAM without persistence — just copy `~/portall-work/Q-HEN/PS_Portal_remote_player_8.0.0.zip` to another drive before rebooting.

### 2. Boot & Run PortALL
1. Flash the `.iso` to your USB stick with [Rufus](https://rufus.ie/) (Windows, supports persistence) or [balenaEtcher](https://etcher.balena.io/) (macOS/Linux).
2. Boot from the USB stick into the Live desktop (do **not** click Install Linux Mint).
3. Connect to Wi-Fi or Ethernet, open Terminal, and run:
   ```bash
   wget -O portall.py https://raw.githubusercontent.com/StormPrompt/PortALL/main/portall.py && python3 portall.py
   ```
4. Click **`1. First-Time Linux Setup (~1–2m)`** — PortALL installs host packages, fetches SHA-256-verified prebuilt Q-HEN binaries, installs a minimal Rust `1.85+` toolchain if needed, compiles only `qhen_serve`, and cleans up `target/` automatically (no 6+ GB Docker build required).
5. If you didn't enable persistence, copy your decrypted `~/portall-work/Q-HEN/PS_Portal_remote_player_8.0.0.zip` to a USB drive before rebooting so you always have it for future updates or reverting to stock!

> [!WARNING]
> **Windows 11 "Secure Boot Violation" & BitLocker Heads-Up:**
> - Many modern Windows 11 laptops (such as ThinkPads with "Secured-core" defaults) block Linux USBs until you allow Microsoft's **3rd Party UEFI CA** in BIOS (**Security → Secure Boot → Allow Microsoft 3rd Party UEFI CA = Enabled** — keeps Secure Boot ON) or temporarily disable Secure Boot.
> - **Check BitLocker first:** Changing Secure Boot settings can trigger Windows BitLocker recovery on your next Windows boot. Make sure your recovery key is saved at `account.microsoft.com/devices/recoverykey` (or temporarily pause BitLocker in Windows) before changing BIOS Secure Boot settings.
> - **Locked BIOS / No-Reboot Alternatives:** You can run Linux Mint/Ubuntu inside a VM (VirtualBox / VMware) using **Bridged Networking** (with PortALL's **LAN HTTP Proxy** mode) and **USB passthrough** for ADB/Fastboot. If you strictly prefer a manual CLI workflow on Windows 11 + WSL2, see [mbcrump/psportal-qhen-windows](https://github.com/mbcrump/psportal-qhen-windows).

---

## Temporary Root & Android 15 Tips

- **Clean shutdown vs. force-reset (Temporary Root):** When finished with Temporary Root (or after cancelling at Step 7), hold **Power for ~2–3 seconds** until Sony's power menu appears (*Turn Off* / *Restart*) and tap **Turn Off** before stopping the `PortALL` hotspot. Only use the long ~10–15s forced hardware reset if the Portal screen freezes.
- **Switching between multiple apps (Temporary Root):** Stock `6.0.0–7.3.0` does not have an Android home/recents bar. Installing **[Portal Launcher](https://github.com/kyozxx/Portal-Launcher)** (~100 KB, featured at the top of PortALL's Free App Catalog) gives you a clean, controller-driven home screen right on stock `6.0.0–7.3.0` — or use PortALL's **Install & Launch APK** and **Launch Selected App** controls. Installed APKs remain on `/data` across reboots (only root/ADB vanishes), so you can launch them right away on future sessions.
- **LAN HTTP Proxy Wi-Fi setup:** On Portal firmware, **Set Up Manually** is at the **bottom of the Wi-Fi scan list** — never tap your Wi-Fi SSID directly (it auto-connects with no proxy fields). Once you set **Proxy = Use**, dismiss the keyboard and scroll down to tap Connect.
- **Android 15 USB Hub Quick Settings tile:** On Q-HEN Android 15, the Quick Settings **USB Hub** tile defaults to **DualSense** (internal controller host mode), so your PC won't see the Portal over USB until you swipe down Quick Settings and flip **USB Hub → USB-C**. Flip it back to **DualSense** when done to restore built-in controller input.
- **Entering Android Recovery:** Always keep USB-C **unplugged** while holding **Volume Up + Power** to enter Recovery, then plug USB-C in once Recovery appears and select *Apply update from ADB*.

---

## Important Safety & Brick Warnings

The PlayStation Portal has **no public EDL firehose** and **no bootloader fastboot**. Once unlocked:

- **NEVER** manually switch A/B slots (`fastboot set_active` or `bootctl`).
- **NEVER** flash non-system partitions (`vbmeta`, `init_boot`, `boot`, `recovery`, `abl`, etc.) — PortALL's Fastbootd Quick Update only ever flashes `system` and `vbmeta_system`.
- **NEVER** pass `--no-wipe` when switching between stock firmware and GSI.
- **NEVER** install official Sony `8.0.0+` OTA updates or `--unpatched` stock OTAs (PortALL never exposes `--unpatched`).
- **NEVER** factory-reset the Portal mid-process or power it off during the 3 automatic unlock reboots.
- **Prevent accidental stock updates:** When running Temporary Root or cancelling before unlock, hold **Power (~2–3s) → Turn Off** on the Portal first before stopping the `PortALL` hotspot so it cannot auto-reconnect to saved home Wi-Fi.

---

## Credits & Upstream Projects

PortALL is strictly a local GUI wrapper — all credit for the exploits, bootloader unlock, Android 15 GSI tooling, and streaming apps belongs to their original authors:

- **[Q-HEN](https://github.com/TheOfficialFloW/Q-HEN)** & **[Mesa Turnip Adreno 610 Driver](https://github.com/TheOfficialFloW/mesa/releases/latest)** — TheOfficialFloW
- **[psportal-6.0.0-root](https://github.com/milh0usec/psportal-6.0.0-root)** — milh0usec
- **[qLiteOut](https://codeberg.org/Sy1ens/qLiteOut)** — sy1ens & redmoneydash
- **[qRemoteLan](https://github.com/hydraxis0/qRemoteLan)** — hydraxis0
- **Free & Open-Source Apps** (fetched directly from each author's official release page):
  - [PeaSyo](https://github.com/Geocld/PeaSyo-rs) by Geocld
  - [Chiaki-ng Android Extended](https://github.com/SalamiTheMan/chiaki-ng-android-extended) by SalamiTheMan
  - [PS5Upload](https://github.com/phantomptr/ps5upload) by phantomptr
  - [Moonlight](https://github.com/moonlight-stream/moonlight-android) by Moonlight Stream
  - [Artemis](https://github.com/ClassicOldSong/moonlight-android) by ClassicOldSong
  - [Better xCloud](https://github.com/redphx/better-xcloud-android) by redphx
  - [F-Droid](https://f-droid.org/) by F-Droid Project
  - [Obtainium](https://github.com/ImranR98/Obtainium) by ImranR98
  - [Portal Launcher](https://github.com/kyozxx/Portal-Launcher) by kyozxx

## License

[MIT](LICENSE)
