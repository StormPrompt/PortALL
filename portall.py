#!/usr/bin/env python3
"""
PortALL: Local Web Wizard for PlayStation Portal (Q-HEN & qLiteOut)
Standard-library Python 3 only.
"""

import argparse
import atexit
import functools
import hashlib
import importlib.util
import ipaddress
import json
import os
import pathlib
import platform
import queue
import re
import secrets
import select
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, SimpleHTTPRequestHandler, ThreadingHTTPServer

if sys.platform in ("msys", "cygwin"):
    os.environ.setdefault("MSYS_NO_PATHCONV", "1")
    os.environ.setdefault("MSYS2_ARG_CONV_EXCL", "*")

HOME = pathlib.Path.home()
DEFAULT_WORK = HOME / "portall-work"
WORK_DIR = DEFAULT_WORK
QHEN_DIR = WORK_DIR / "Q-HEN"
CACHE_DIR = WORK_DIR / "offline-cache"
APK_DIR = WORK_DIR / "apks"
META_FILE = WORK_DIR / "apk_meta.json"
UI_META_FILE = WORK_DIR / "ui_meta.json"
DECRYPTED_ZIP = QHEN_DIR / "PS_Portal_remote_player_8.0.0.zip"
LOGS_DIR = WORK_DIR / "logs"
QREMOTELAN_DIR = WORK_DIR / "qRemoteLan"
QREMOTELAN_META = QREMOTELAN_DIR / ".portall_tag"
PLATFORM_TOOLS_DIR = WORK_DIR / "platform-tools"
WIN_PLATFORM_TOOLS_DIR = WORK_DIR / "win-platform-tools"
MITMPROXY_DIR = WORK_DIR / "mitmproxy"
WIDEVINE_DIR = WORK_DIR / "widevine"
SESSION_TOKEN = secrets.token_hex(16)

MIN_DISK_GB = 10
PORTAL_USABLE_MB = 6300
INSTALL_EXPANSION = 2.2
BLOCKED_MODELS = ("CFI-Y2100", "CFI-Y2105", "CFIJ-18100")
AP_SSID = "PortALL"
PLATFORM_TOOLS_URLS = {
    "windows": "https://dl.google.com/android/repository/platform-tools-latest-windows.zip",
    "macos": "https://dl.google.com/android/repository/platform-tools-latest-darwin.zip",
}
NATIVE_WIN_MAC_MODES = ("temp_root", "usb_apps", "play_protect", "extra_storage")
EXPLOIT_ZIP_URL = "https://github.com/milh0usec/psportal-6.0.0-root/archive/refs/heads/main.zip"
WSL_ADB_PORT = "5038"
WSL_FIREWALL_CMD = (
    "Start-Process powershell -Verb RunAs -ArgumentList '-NoExit','-Command',\""
    "Remove-NetFirewallHyperVRule -Name 'PortALL-QHEN-8080' -ErrorAction SilentlyContinue; "
    "New-NetFirewallHyperVRule -Name 'PortALL-QHEN-8080' -DisplayName 'PortALL Q-HEN Proxy (8080)' "
    "-VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -Direction Inbound -Protocol TCP "
    "-LocalPorts 8080 -RemoteAddresses LocalSubnet -Action Allow; "
    "Remove-NetFirewallRule -DisplayName 'PortALL Q-HEN Proxy (8080)' -ErrorAction SilentlyContinue; "
    "New-NetFirewallRule -DisplayName 'PortALL Q-HEN Proxy (8080)' -Direction Inbound "
    "-Protocol TCP -LocalPort 8080 -RemoteAddress LocalSubnet -Action Allow\""
)
WSL_MIRRORED_CMD = (
    "$cfg = \"$env:USERPROFILE\\.wslconfig\"; "
    "if (!(Test-Path $cfg) -or -not ((Get-Content $cfg -Raw) -match 'networkingMode\\s*=\\s*mirrored')) "
    "{ Add-Content -Path $cfg -Value \"`r`n[wsl2]`r`nnetworkingMode=mirrored\" }; wsl --shutdown"
)
ADB_PUSH_CHUNK_BYTES = 40 * 1024 * 1024  # 40 MiB chunks (guards against >50 MB Portal USB-C truncation)
ADB_PUSH_CHUNK_THRESHOLD = 45 * 1024 * 1024
MITMPROXY_VERSION = "12.3.1"
MITMPROXY_TAR_URL = (
    f"https://downloads.mitmproxy.org/{MITMPROXY_VERSION}/"
    f"mitmproxy-{MITMPROXY_VERSION}-linux-x86_64.tar.gz"
)
MITMPROXY_URLS = {
    "linux": MITMPROXY_TAR_URL,
    "windows": f"https://downloads.mitmproxy.org/{MITMPROXY_VERSION}/mitmproxy-{MITMPROXY_VERSION}-windows-x86_64.zip",
    "macos_arm64": f"https://downloads.mitmproxy.org/{MITMPROXY_VERSION}/mitmproxy-{MITMPROXY_VERSION}-macos-arm64.tar.gz",
    "macos_x86_64": f"https://downloads.mitmproxy.org/{MITMPROXY_VERSION}/mitmproxy-{MITMPROXY_VERSION}-macos-x86_64.tar.gz",
}
QHEN_RELEASE_BASE = "https://github.com/TheOfficialFloW/Q-HEN/releases/latest/download"
QHEN_ARCHIVE_CANDIDATES = (
    ("Q-HEN.zip", "Q-HEN.zip.sha256"),
    ("qhen-build.tar.gz", "qhen-build.tar.gz.sha256"),
)
QHEN_EXEC_BINS = (
    "qhen_serve",
    "qhen_ota_build",
    "qhen_validate",
    "qhen_pup_decrypt",
    "qhen_unlock",
    "qhen_init",
    "qhen_unlock_init",
)
QREMOTELAN_REPO = "hydraxis0/qRemoteLan"
QREMOTELAN_RELEASE_API = f"https://api.github.com/repos/{QREMOTELAN_REPO}/releases/latest"
GSI_EXTENSIONS = (".zip", ".img", ".xz")
PUP_800_URL = (
    "http://dwc.dl.playstation.net/dwc/prod/M1zrjgm2VFNiAdesQ9RJWXY5ILZkhE0o/"
    "package/2026_1116/3443b923502bd29b5ab564c8e9b5e6772120933fd413b3c9bf1e599e8fce03bd/"
    "PS_Portal_remote_player_8.0.0.pup"
)

# Flip "tested" to True as each mode/tool is verified end-to-end on real hardware.
MODE_META = {
    "safe_update_600": {
        "title": "Safe Update to 6.0.0",
        "estimate": "~5–10 min",
        "risk": "Online Proxy • Caps Sony Updates at 6.0.0",
        "tested": False,
    },
    "temp_root": {
        "title": "Temporary Root",
        "estimate": "~3–5 min",
        "risk": "Zero Brick Risk • Reverts on Reboot",
        "tested": True,
    },
    "qremotelan": {
        "title": "qRemoteLan (Native LAN Bridge)",
        "estimate": "~30–60 sec",
        "risk": "RAM-Only • Native LAN Remote Play",
        "tested": False,
    },
    "unlock": {
        "title": "Permanent Unlock",
        "estimate": "~15–25 min",
        "risk": "Permanent Bootloader Unlock",
        "tested": False,
    },
    "usb_apps": {
        "title": "Install Apps",
        "estimate": "~1–2 min",
        "risk": "Android 15 USB • Safe",
        "tested": False,
    },
    "update": {
        "title": "Update Android 15",
        "estimate": "~3–8 min",
        "risk": "Android 15 USB • Keeps Data",
        "tested": False,
    },
    "stock": {
        "title": "Revert to Stock Firmware",
        "estimate": "~5–8 min",
        "risk": "Android 15 USB • Wipes Data, Keeps Unlock Chain",
        "tested": False,
    },
    "play_protect": {
        "title": "Play Protect Certification",
        "estimate": "~2–3 min",
        "risk": "Android 15 USB • Safe",
        "tested": False,
    },
    "extra_storage": {
        "title": "Extra Storage",
        "estimate": "~2–3 min",
        "risk": "Android 15 USB fastbootd • +~2.5 GB",
        "tested": False,
    },
}

FREE_APP_CATALOG = [
    {
        "id": "portal_launcher",
        "name": "Portal Launcher",
        "author": "kyozxx",
        "category": "Portal Home Screen",
        "desc": "Lightweight controller-first home screen. Works on both Q-HEN Android 15 and stock Temporary Root.",
        "est_mb": 0.1,
        "recommended": True,
        "source": "github",
        "repo": "kyozxx/Portal-Launcher",
        "url_home": "https://github.com/kyozxx/Portal-Launcher",
        "match": "portal-launcher",
        "prefer": ["portal-launcher"],
        "avoid": ["quiet-pad", "debug"],
    },
    {
        "id": "peasyo",
        "name": "PeaSyo",
        "author": "Geocld",
        "category": "PS4/PS5 Remote Play",
        "desc": "Fast open-source PlayStation Remote Play client written in Rust.",
        "est_mb": 18,
        "source": "github",
        "repo": "Geocld/PeaSyo-rs",
        "url_home": "https://github.com/Geocld/PeaSyo-rs",
        "match": "peasyo",
        "prefer": ["arm64", "release"],
        "avoid": ["debug"],
    },
    {
        "id": "chiaki_ext",
        "name": "Chiaki-ng Android Extended",
        "author": "SalamiTheMan (community fork)",
        "category": "PS4/PS5 Remote Play",
        "desc": "Community Android fork of Chiaki-ng with APK releases (upstream chiaki-ng has no Android APK yet).",
        "est_mb": 25,
        "source": "github",
        "repo": "SalamiTheMan/chiaki-ng-android-extended",
        "url_home": "https://github.com/SalamiTheMan/chiaki-ng-android-extended",
        "match": "chiaki",
        "prefix": "ChiakiExt-",
        "prefer": ["arm64", "extended", "release"],
        "avoid": ["debug"],
    },
    {
        "id": "ps5upload",
        "name": "PS5Upload",
        "author": "phantomptr",
        "category": "Jailbroken PS5 + Remote Play",
        "desc": "All-in-one jailbroken PS5 companion with built-in Remote Play (no PSN required; v14.0.25+ adds native Portal controls, adaptive triggers & fine voice-coil haptics).",
        "est_mb": 22,
        "source": "github",
        "repo": "phantomptr/ps5upload",
        "url_home": "https://github.com/phantomptr/ps5upload",
        "match": "ps5upload",
        "prefer": ["android.apk", "arm64"],
        "avoid": ["armv7", "debug"],
    },
    {
        "id": "moonlight",
        "name": "Moonlight",
        "author": "Moonlight Stream",
        "category": "PC Streaming",
        "desc": "Open-source PC streaming client for Sunshine / GameStream.",
        "est_mb": 10,
        "source": "github",
        "repo": "moonlight-stream/moonlight-android",
        "url_home": "https://github.com/moonlight-stream/moonlight-android",
        "match": "moonlight",
        "prefix": "Moonlight-",
        "prefer": ["nonroot"],
        "avoid": ["root-release"],
    },
    {
        "id": "artemis",
        "name": "Artemis",
        "author": "ClassicOldSong",
        "category": "PC Streaming",
        "desc": "Enhanced Moonlight fork with Apollo virtual display & touchpad tweaks.",
        "est_mb": 12,
        "source": "github",
        "repo": "ClassicOldSong/moonlight-android",
        "url_home": "https://github.com/ClassicOldSong/moonlight-android",
        "match": "artemis",
        "prefix": "Artemis-",
        "prefer": ["nonroot", "arm64", "release"],
        "avoid": ["debug", "root-release"],
    },
    {
        "id": "better_xcloud",
        "name": "Better xCloud",
        "author": "redphx",
        "category": "Xbox Streaming",
        "desc": "Open-source Xbox Cloud Gaming and Xbox Remote Play Android app.",
        "est_mb": 8,
        "source": "github",
        "repo": "redphx/better-xcloud-android",
        "url_home": "https://github.com/redphx/better-xcloud-android",
        "match": "betterxc",
        "prefer": ["betterxc"],
        "avoid": ["debug"],
    },
    {
        "id": "ppsspp",
        "name": "PPSSPP",
        "author": "hrydgard",
        "category": "PSP Emulator",
        "desc": "Fast open-source PlayStation Portable (PSP) emulator with Vulkan upscaling and full controller support.",
        "est_mb": 45.2,
        "source": "direct",
        "url": "https://www.ppsspp.org/files/2_0_2/ppsspp.apk",
        "url_home": "https://www.ppsspp.org/download/",
        "filename": "PPSSPP.apk",
        "match": "ppsspp",
    },
    {
        "id": "lemuroid",
        "name": "Lemuroid",
        "author": "Swordfish90",
        "category": "All-in-One Retro Emulator",
        "desc": "Beginner-friendly controller-first multi-emulator for PS1, GBA, SNES, N64, DS, and Genesis.",
        "est_mb": 11.4,
        "source": "github",
        "repo": "Swordfish90/Lemuroid",
        "url_home": "https://github.com/Swordfish90/Lemuroid",
        "match": "lemuroid",
        "prefer": ["free", "release"],
        "avoid": ["debug"],
    },
    {
        "id": "fdroid",
        "name": "F-Droid",
        "author": "F-Droid Project",
        "category": "Free App Store",
        "desc": "Open-source Android app store for browsers, launchers, and emulators.",
        "est_mb": 11,
        "source": "direct",
        "url": "https://f-droid.org/F-Droid.apk",
        "url_home": "https://f-droid.org/",
        "filename": "F-Droid.apk",
        "match": "f-droid",
    },
    {
        "id": "obtainium",
        "name": "Obtainium",
        "author": "ImranR98",
        "category": "App Updater",
        "desc": "Updates GitHub/FOSS apps directly from their official release pages.",
        "est_mb": 24,
        "source": "github",
        "repo": "ImranR98/Obtainium",
        "url_home": "https://github.com/ImranR98/Obtainium",
        "match": "obtainium",
        "prefix": "Obtainium-",
        "prefer": ["arm64-v8a", "app-release"],
        "avoid": ["fdroid", "x86", "armeabi"],
    },
]
CATALOG_BY_ID = {app["id"]: app for app in FREE_APP_CATALOG}

CORE_CREDITS = [
    {"name": "Q-HEN (Android 15 Unlock & Tools)", "author": "TheOfficialFloW", "url": "https://github.com/TheOfficialFloW/Q-HEN"},
    {"name": "Mesa Turnip Adreno 610 Driver (Emulators)", "author": "TheOfficialFloW", "url": "https://github.com/TheOfficialFloW/mesa/releases/latest"},
    {"name": "qLiteOut (Original Temp Root Research)", "author": "sy1ens & redmoneydash", "url": "https://codeberg.org/Sy1ens/qLiteOut"},
    {"name": "psportal-6.0.0-root (6.0.0–7.3.0 Exploit)", "author": "milh0usec", "url": "https://github.com/milh0usec/psportal-6.0.0-root"},
    {"name": "qRemoteLan (Native LAN Remote Play Bridge)", "author": "hydraxis0", "url": "https://github.com/hydraxis0/qRemoteLan"},
]

PORTAL_LOCKED_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>PortALL: Connected</title>
<style>
  body { margin: 0; min-height: 100vh; display: flex; align-items: center; justify-content: center;
         background: #0f172a; color: #eef2f6; font-family: system-ui, -apple-system, sans-serif; padding: 24px; }
  .box { max-width: 560px; background: #1b263b; border: 2px solid rgba(146, 210, 170, 0.55);
         border-radius: 16px; padding: 28px; text-align: center; }
  h1 { margin: 0 0 12px; font-size: 1.75rem; color: #bfe8cd; }
  p { margin: 8px 0; font-size: 1.05rem; line-height: 1.5; color: #cbd5e1; }
  .warn { margin-top: 16px; padding: 12px; border-radius: 10px; background: rgba(251, 191, 36, 0.12);
          border: 1px solid rgba(217, 155, 45, 0.45); color: #f6d58c; font-size: 0.95rem; }
</style>
</head>
<body>
  <div class="box">
    <h1>Connected to PortALL</h1>
    <p><strong>Hands off the Portal, and watch your PC screen to continue.</strong></p>
    <p>PortALL is now communicating with your Portal in the background.</p>
    <div class="warn">Do NOT power off until PortALL tells you it is safe.</div>
  </div>
</body>
</html>
"""

PORTAL_INJECT_SCRIPT = r"""<script>
(function(){
  var LOCK_KEY = "portall_shell_ok_v1";
  var locked = false;
  function showLockedScreen() {
    if (locked) return;
    locked = true;
    try { sessionStorage.setItem(LOCK_KEY, "1"); } catch (e) {}
    try { window.close = function() {}; } catch (e) {}
    var apply = function() {
      document.title = "PortALL: Connected";
      document.body.style.cssText = "margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#0f172a;color:#eef2f6;font-family:system-ui,sans-serif;padding:24px;";
      document.body.innerHTML =
        '<div style="max-width:560px;background:#1b263b;border:2px solid rgba(146,210,170,0.55);border-radius:16px;padding:28px;text-align:center;">' +
        '<h1 style="margin:0 0 12px;font-size:1.75rem;color:#bfe8cd;">Connected to PortALL</h1>' +
        '<p style="margin:8px 0;font-size:1.05rem;line-height:1.5;color:#cbd5e1;"><strong>Hands off the Portal, and watch your PC screen to continue.</strong></p>' +
        '<p style="margin:8px 0;font-size:1rem;color:#cbd5e1;">PortALL is working with your Portal in the background.</p>' +
        '<div style="margin-top:16px;padding:12px;border-radius:10px;background:rgba(251,191,36,0.12);border:1px solid rgba(217,155,45,0.45);color:#f6d58c;font-size:0.95rem;">Keep hands off until PortALL tells you it is safe to proceed or power off.</div>' +
        '</div>';
    };
    if (document.body) apply();
    else document.addEventListener("DOMContentLoaded", apply);
  }
  function checkPayload(val) {
    try {
      if (typeof val === "string" && val.indexOf("SHELL_OK") !== -1) {
        setTimeout(showLockedScreen, 450);
      }
    } catch (e) {}
  }
  try {
    if (sessionStorage.getItem(LOCK_KEY) === "1") {
      showLockedScreen();
      return;
    }
  } catch (e) {}
  if (window.fetch) {
    var origFetch = window.fetch;
    window.fetch = function(input, init) {
      try {
        checkPayload(typeof input === "string" ? input : (input && input.url));
        if (init && init.body) checkPayload(String(init.body));
      } catch (e) {}
      return origFetch.apply(this, arguments);
    };
  }
  if (window.XMLHttpRequest) {
    var origOpen = XMLHttpRequest.prototype.open;
    var origSend = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.open = function(m, url) {
      try { checkPayload(String(url || "")); } catch (e) {}
      return origOpen.apply(this, arguments);
    };
    XMLHttpRequest.prototype.send = function(body) {
      try { if (body) checkPayload(String(body)); } catch (e) {}
      return origSend.apply(this, arguments);
    };
  }
})();
</script>"""


def set_work_dir(path_str):
    global WORK_DIR, QHEN_DIR, CACHE_DIR, APK_DIR, META_FILE, UI_META_FILE, DECRYPTED_ZIP, LOGS_DIR, QREMOTELAN_DIR, QREMOTELAN_META, PLATFORM_TOOLS_DIR, WIN_PLATFORM_TOOLS_DIR, MITMPROXY_DIR, WIDEVINE_DIR
    WORK_DIR = pathlib.Path(path_str).expanduser().resolve()
    QHEN_DIR = WORK_DIR / "Q-HEN"
    CACHE_DIR = WORK_DIR / "offline-cache"
    APK_DIR = WORK_DIR / "apks"
    META_FILE = WORK_DIR / "apk_meta.json"
    UI_META_FILE = WORK_DIR / "ui_meta.json"
    DECRYPTED_ZIP = QHEN_DIR / "PS_Portal_remote_player_8.0.0.zip"
    LOGS_DIR = WORK_DIR / "logs"
    QREMOTELAN_DIR = WORK_DIR / "qRemoteLan"
    QREMOTELAN_META = QREMOTELAN_DIR / ".portall_tag"
    PLATFORM_TOOLS_DIR = WORK_DIR / "platform-tools"
    WIN_PLATFORM_TOOLS_DIR = WORK_DIR / "win-platform-tools"
    MITMPROXY_DIR = WORK_DIR / "mitmproxy"
    WIDEVINE_DIR = WORK_DIR / "widevine"


def list_widevine_files():
    if not WIDEVINE_DIR.is_dir():
        return []
    out = []
    for p in sorted(WIDEVINE_DIR.iterdir(), key=lambda x: x.name.lower()):
        if p.is_file() and not p.name.endswith(".part") and not p.name.startswith("."):
            out.append(p.name)
    return out


def resolve_widevine_path(raw_path):
    """Validate a user-supplied arm64 Widevine AIDL ELF binary for Q-HEN --widevine (never bundled)."""
    txt = str(raw_path or "").strip()
    if not txt:
        return None
    cand = pathlib.Path(txt).expanduser()
    if not cand.is_absolute():
        if "/" in txt or "\\" in txt or ".." in cand.parts:
            raise RuntimeError("Invalid Widevine binary name. Select a staged file or provide an absolute path.")
        cand = (WIDEVINE_DIR / txt).resolve()
        if WIDEVINE_DIR.resolve() not in cand.parents:
            raise RuntimeError("Invalid Widevine binary path.")
    else:
        cand = cand.resolve()
    if not cand.is_file():
        raise RuntimeError(f"Widevine binary not found: {cand}")
    size = cand.stat().st_size
    if size < 1024 or size > 64 * 1024 * 1024:
        raise RuntimeError("Widevine binary file size is out of expected range (1 KB to 64 MB).")
    with cand.open("rb") as f:
        magic = f.read(4)
    if magic != b"\x7fELF":
        raise RuntimeError("Selected Widevine file is not an ELF binary (expected an arm64 Widevine AIDL DRM service binary).")
    return cand


def build_qhen_ota_gsi_cmd(ota_bin, gsi_img, decrypted_zip, out_path, images_only=False, no_wipe=False, widevine_path=None):
    """Construct a qhen_ota_build --gsi command with optional validated --widevine <PATH>."""
    if images_only and no_wipe:
        raise RuntimeError("Cannot combine --images and --no-wipe.")
    cmd = [ota_bin, "--gsi"]
    if images_only:
        cmd.append("--images")
    elif no_wipe:
        cmd.append("--no-wipe")
    wv = resolve_widevine_path(widevine_path) if widevine_path else None
    if wv is not None:
        cmd.extend(["--widevine", str(wv)])
    cmd.extend([
        "--system-img", gsi_img,
        "-i", decrypted_zip,
        "-o", out_path,
    ])
    return cmd


def resolve_qhen_bin(name):
    """Support both new upstream build/ paths (ee3b3bf+) and legacy paths."""
    candidates = {
        "qhen_serve": [QHEN_DIR / "build/host/qhen_serve", QHEN_DIR / "host/qhen_serve/qhen_serve"],
        "qhen_ota_build": [QHEN_DIR / "build/host/qhen_ota_build", QHEN_DIR / "host/qhen_ota_build/qhen_ota_build"],
        "qhen_pup_decrypt": [QHEN_DIR / "build/android/qhen_pup_decrypt", QHEN_DIR / "android/qhen_pup_decrypt/qhen_pup_decrypt"],
        "qhen_unlock": [QHEN_DIR / "build/android/qhen_unlock", QHEN_DIR / "android/qhen_unlock/qhen_unlock"],
    }.get(name, [])
    for p in candidates:
        if p.is_file():
            return p
    return None


def extract_qhen_archive(archive_path, dest_dir):
    """Safely extract Q-HEN.zip (or legacy qhen-build.tar.gz) preserving Unix executable bits."""
    archive_path = pathlib.Path(archive_path)
    dest_dir = pathlib.Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()

    if archive_path.name.endswith(".zip"):
        with zipfile.ZipFile(archive_path, "r") as zf:
            entries = zf.infolist()
            for info in entries:
                target = (dest_dir / info.filename).resolve()
                if dest_resolved not in target.parents and target != dest_resolved:
                    raise RuntimeError(f"Unsafe path in {archive_path.name}: {info.filename}")
                mode = (info.external_attr >> 16) & 0o177777
                if stat.S_ISLNK(mode):
                    raise RuntimeError(f"Unsafe symlink in {archive_path.name}: {info.filename}")
            for info in entries:
                target = (dest_dir / info.filename).resolve()
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                perm = (info.external_attr >> 16) & 0o777
                if perm:
                    target.chmod(perm)
                elif target.name in QHEN_EXEC_BINS:
                    target.chmod(0o755)
    else:
        with tarfile.open(archive_path, "r:gz") as tf:
            members = tf.getmembers()
            for member in members:
                target = (dest_dir / member.name).resolve()
                if dest_resolved not in target.parents and target != dest_resolved:
                    raise RuntimeError(f"Unsafe path in {archive_path.name}: {member.name}")
                if member.issym() or member.islnk():
                    raise RuntimeError(f"Unsafe link in {archive_path.name}: {member.name}")
            tf.extractall(dest_dir)

    for sub in ("build/host", "build/android"):
        sub_dir = dest_dir / sub
        if not sub_dir.is_dir():
            continue
        for bin_name in QHEN_EXEC_BINS:
            p = sub_dir / bin_name
            if p.is_file():
                p.chmod(p.stat().st_mode | 0o755)


def extract_qremotelan_zip(zip_path, dest_dir):
    """Safely extract qRemoteLan release zip, stripping a single wrapper folder if present."""
    zip_path = pathlib.Path(zip_path)
    dest_dir = pathlib.Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()

    with zipfile.ZipFile(zip_path, "r") as zf:
        entries = zf.infolist()
        top_dirs = set()
        has_root_script = False
        for info in entries:
            parts = pathlib.PurePosixPath(info.filename).parts
            if not parts:
                continue
            if info.filename == "qremotelan.py":
                has_root_script = True
            top_dirs.add(parts[0])
        strip_prefix = ""
        if not has_root_script and len(top_dirs) == 1:
            only_top = next(iter(top_dirs))
            if any(info.filename == f"{only_top}/qremotelan.py" for info in entries):
                strip_prefix = only_top + "/"

        validated = []
        for info in entries:
            rel = info.filename
            if strip_prefix:
                if rel == strip_prefix or rel == strip_prefix.rstrip("/"):
                    continue
                if rel.startswith(strip_prefix):
                    rel = rel[len(strip_prefix):]
            if not rel:
                continue
            target = (dest_dir / rel).resolve()
            if dest_resolved not in target.parents and target != dest_resolved:
                raise RuntimeError(f"Unsafe path in {zip_path.name}: {info.filename}")
            mode = (info.external_attr >> 16) & 0o177777
            if stat.S_ISLNK(mode):
                raise RuntimeError(f"Unsafe symlink in {zip_path.name}: {info.filename}")
            validated.append((info, target))

        for info, target in validated:
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            perm = (info.external_attr >> 16) & 0o777
            if perm:
                target.chmod(perm)


def resolve_qremotelan_script():
    script = QREMOTELAN_DIR / "qremotelan.py"
    return script if script.is_file() else None


def qremotelan_status():
    script = resolve_qremotelan_script()
    tag = ""
    if QREMOTELAN_META.is_file():
        try:
            tag = QREMOTELAN_META.read_text(encoding="utf-8").strip()
        except OSError:
            tag = ""
    cache_dir = QREMOTELAN_DIR / ".cache"
    frida_cached = False
    if cache_dir.is_dir():
        try:
            frida_cached = any(
                p.is_file() and p.name.startswith("frida-server") and not p.name.endswith(".part")
                for p in cache_dir.iterdir()
            )
        except OSError:
            frida_cached = False
    venv_ready = (
        (QREMOTELAN_DIR / ".venv/bin/python").is_file()
        or (QREMOTELAN_DIR / ".venv/bin/python3").is_file()
        or (QREMOTELAN_DIR / ".venv/Scripts/python.exe").is_file()
    )
    ps5_payload = QREMOTELAN_DIR / "ps5/dist/qremotelan.elf"
    return {
        "installed": bool(script),
        "tag": tag,
        "frida_cached": frida_cached,
        "venv_ready": venv_ready,
        "dir": str(QREMOTELAN_DIR),
        "ps5_payload": str(ps5_payload),
        "ps5_payload_exists": ps5_payload.is_file(),
    }


def load_apk_meta():
    if META_FILE.is_file():
        try:
            return json.loads(META_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def load_ui_meta():
    if UI_META_FILE.is_file():
        try:
            return json.loads(UI_META_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_ui_meta(meta):
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    UI_META_FILE.write_text(json.dumps(meta, indent=2), encoding="utf-8")


def save_ui_meta_key(key, value):
    meta = load_ui_meta()
    meta[key] = value
    save_ui_meta(meta)


def detect_live_usb(path=None, mounts_path="/proc/mounts"):
    """Return True if path sits on a volatile Live-USB filesystem (overlay/tmpfs/squashfs/aufs)."""
    if sys.platform != "linux":
        return False
    try:
        target = pathlib.Path(path or WORK_DIR)
        while not target.exists() and target.parent != target:
            target = target.parent
        target_str = str(target.resolve())
        best_mp = ""
        best_fs = ""
        with open(mounts_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                parts = line.split()
                if len(parts) < 3:
                    continue
                mp = parts[1].replace("\\040", " ")
                fs = parts[2].lower()
                if target_str == mp or target_str.startswith(mp.rstrip("/") + "/"):
                    if len(mp) >= len(best_mp):
                        best_mp = mp
                        best_fs = fs
        return best_fs in ("overlay", "tmpfs", "squashfs", "aufs")
    except Exception:
        return False


def detect_wsl(proc_version_path="/proc/version"):
    """Return True when running inside Windows Subsystem for Linux (WSL2)."""
    if os.environ.get("WSL_INTEROP") or os.environ.get("WSL_DISTRO_NAME"):
        return True
    try:
        txt = pathlib.Path(proc_version_path).read_text(encoding="utf-8", errors="replace").lower()
        return "microsoft" in txt
    except OSError:
        return False


def detect_platform_mode():
    """Return 'windows', 'macos', 'wsl2', or 'linux'."""
    if sys.platform in ("win32", "cygwin", "msys"):
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    if sys.platform.startswith("linux"):
        return "wsl2" if detect_wsl() else "linux"
    return "linux"


def parse_netsh_wlan_output(text):
    """Parse Windows 'netsh.exe wlan show interfaces' output across Windows locales (never reads passwords)."""
    state = ""
    ssid = ""
    auth = ""
    has_bssid = False
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or ":" not in line:
            continue
        k, v = line.split(":", 1)
        kl = k.strip().lower()
        val = v.strip()
        if kl in ("state", "status", "tillstånd", "état", "estado", "状態", "状态"):
            state = val.lower()
        elif kl == "ssid":
            ssid = val
        elif kl in ("bssid", "ap bssid") and re.match(r"^[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}$", val):
            has_bssid = True
        elif any(tok in kl for tok in ("authentication", "authentifizierung", "autentisering", "authentification", "autenticación", "認証", "身份验证")):
            auth = val
    connected_states = ("connected", "verbunden", "ansluten", "connecté", "conectado", "接続されました", "已连接")
    if not ssid:
        return {"connected_wifi": False, "ssid": "", "security": ""}
    if state and state not in connected_states and not has_bssid:
        return {"connected_wifi": False, "ssid": "", "security": ""}
    al = auth.lower()
    if "wpa3" in al:
        sec = "WPA3-SAE / WPA2-PSK"
    elif "wpa2" in al:
        sec = "WPA2-PSK"
    elif "wpa" in al:
        sec = "WPA-PSK"
    elif "open" in al or "offen" in al or "öppen" in al or "none" in al:
        sec = "None (Open)"
    else:
        sec = auth or "WPA2-PSK"
    return {"connected_wifi": True, "ssid": ssid, "security": sec}


def parse_nmcli_wifi_output(text):
    """Parse Linux 'nmcli -t -f ACTIVE,SSID,SECURITY dev wifi' output (never reads passwords)."""
    for raw in (text or "").splitlines():
        parts = raw.split(":")
        if len(parts) >= 3 and parts[0].strip().lower() in ("yes", "ja", "oui", "sí", "si"):
            ssid = ":".join(parts[1:-1]).strip()
            sec_raw = parts[-1].strip()
            sl = sec_raw.lower()
            if not sec_raw or sl in ("--", "none"):
                sec = "None (Open)"
            elif "wpa3" in sl:
                sec = "WPA3-SAE / WPA2-PSK"
            elif "wpa2" in sl:
                sec = "WPA2-PSK"
            else:
                sec = sec_raw
            if ssid:
                return {"connected_wifi": True, "ssid": ssid, "security": sec}
    return {"connected_wifi": False, "ssid": "", "security": ""}


def detect_active_wifi_info(platform_mode=None):
    """Detect active Wi-Fi SSID and security type for the Portal Proxy Setup Card (never reads passwords)."""
    pmode = platform_mode or detect_platform_mode()
    if pmode in ("wsl2", "windows"):
        netsh = find_netsh_exe()
        if netsh:
            try:
                res = subprocess.run([netsh, "wlan", "show", "interfaces"], capture_output=True, text=True, errors="replace", timeout=4)
                if res.returncode == 0:
                    return parse_netsh_wlan_output(res.stdout)
            except Exception:
                pass
    elif pmode == "macos":
        ns = shutil.which("networksetup")
        if ns:
            for iface in ("en0", "en1"):
                try:
                    res = subprocess.run([ns, "-getairportnetwork", iface], capture_output=True, text=True, errors="replace", timeout=3)
                    m = re.search(r"Current Wi-Fi Network:\s*(.+)", res.stdout or "")
                    if res.returncode == 0 and m and m.group(1).strip():
                        return {"connected_wifi": True, "ssid": m.group(1).strip(), "security": "WPA2-PSK"}
                except Exception:
                    pass
    elif pmode == "linux":
        nmcli = shutil.which("nmcli")
        if nmcli:
            try:
                res = subprocess.run([nmcli, "-t", "-f", "ACTIVE,SSID,SECURITY", "dev", "wifi"], capture_output=True, text=True, errors="replace", timeout=4)
                if res.returncode == 0:
                    info = parse_nmcli_wifi_output(res.stdout)
                    if info["connected_wifi"]:
                        return info
            except Exception:
                pass
        iwgetid = shutil.which("iwgetid") or ("/sbin/iwgetid" if os.path.exists("/sbin/iwgetid") else None)
        if iwgetid:
            try:
                res = subprocess.run([iwgetid, "-r"], capture_output=True, text=True, errors="replace", timeout=3)
                ssid = (res.stdout or "").strip()
                if res.returncode == 0 and ssid:
                    return {"connected_wifi": True, "ssid": ssid, "security": "WPA2-PSK"}
            except Exception:
                pass
    return {"connected_wifi": False, "ssid": "", "security": ""}


def find_powershell_exe():
    for cand in (
        shutil.which("powershell.exe"),
        shutil.which("pwsh.exe"),
        "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe",
        "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe",
    ):
        if cand and os.path.exists(cand):
            return cand
    return None


def find_netsh_exe():
    for cand in (
        shutil.which("netsh.exe"),
        "/mnt/c/Windows/System32/netsh.exe",
        "C:\\Windows\\System32\\netsh.exe",
    ):
        if cand and os.path.exists(cand):
            return cand
    return None


def detect_wsl_ipv4(ips_text=None):
    """Return WSL2's primary non-loopback IPv4 address."""
    if ips_text is None:
        try:
            res = subprocess.run(["hostname", "-I"], capture_output=True, text=True, timeout=3)
            ips_text = res.stdout or ""
        except Exception:
            return ""
    for tok in (ips_text or "").split():
        if re.match(r"^\d+\.\d+\.\d+\.\d+$", tok) and not tok.startswith("127."):
            return tok
    return ""


def detect_lan_ipv4(platform_mode=None):
    """Best-effort detection of the host PC's LAN IPv4 address for the Portal Proxy Setup Card."""
    env_ip = (os.environ.get("PORTALL_WIN_LAN_IP") or "").strip()
    if env_ip and re.match(r"^\d+\.\d+\.\d+\.\d+$", env_ip) and not env_ip.startswith("127."):
        return env_ip
    pmode = platform_mode or detect_platform_mode()
    if pmode == "wsl2":
        ps = find_powershell_exe()
        if ps:
            try:
                ps_script = (
                    "$ips = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | "
                    "Where-Object { $_.IPAddress -notmatch '^(127\\.|169\\.254\\.)' -and "
                    "$_.InterfaceAlias -notmatch 'WSL|vEthernet|Loopback|Docker|Tailscale|ZeroTier' } | "
                    "Sort-Object -Property @{Expression={if($_.InterfaceAlias -match 'Wi-Fi|Ethernet') {0} else {1}}}, InterfaceMetric; "
                    "if ($ips) { $ips[0].IPAddress }"
                )
                res = subprocess.run([ps, "-NoProfile", "-Command", ps_script], capture_output=True, text=True, errors="replace", timeout=4)
                ip = (res.stdout or "").strip().splitlines()[-1].strip() if (res.returncode == 0 and (res.stdout or "").strip()) else ""
                if re.match(r"^\d+\.\d+\.\d+\.\d+$", ip) and not ip.startswith("127."):
                    return ip
            except Exception:
                pass
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("192.0.2.1", 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
        finally:
            sock.close()
    except Exception:
        pass
    if pmode in ("linux", "wsl2"):
        wsl_ip = detect_wsl_ipv4()
        if wsl_ip:
            return wsl_ip
    return "127.0.0.1"


def parse_portproxy_output(text, listen_port=8080, target_ip=""):
    """Parse 'netsh interface portproxy show v4tov4' output for an active listen_port rule."""
    port_s = str(listen_port)
    for raw in (text or "").splitlines():
        cols = raw.split()
        if len(cols) >= 4 and cols[1] == port_s and cols[3] == port_s:
            if cols[0] in ("0.0.0.0", "*"):
                if not target_ip or cols[2] == target_ip:
                    return True
    return False


def build_windows_net_fix_cmd(platform_mode=None, wsl_ip="", nat_mode=False, port=8080):
    """Build a single self-elevating PowerShell command for Firewall (+ WSL2 NAT portproxy if needed)."""
    pmode = platform_mode or detect_platform_mode()
    parts = [
        f"Remove-NetFirewallRule -DisplayName 'PortALL Q-HEN Proxy ({port})' -ErrorAction SilentlyContinue",
        f"New-NetFirewallRule -DisplayName 'PortALL Q-HEN Proxy ({port})' -Direction Inbound -Protocol TCP -LocalPort {port} -RemoteAddress LocalSubnet -Action Allow | Out-Null",
    ]
    if pmode == "wsl2":
        parts.append(
            f"if (Get-Command New-NetFirewallHyperVRule -ErrorAction SilentlyContinue) {{ "
            f"Remove-NetFirewallHyperVRule -Name 'PortALL-QHEN-{port}' -ErrorAction SilentlyContinue; "
            f"New-NetFirewallHyperVRule -Name 'PortALL-QHEN-{port}' -DisplayName 'PortALL Q-HEN Proxy ({port})' "
            f"-VMCreatorId '{{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}}' -Direction Inbound -Protocol TCP "
            f"-LocalPorts {port} -RemoteAddresses LocalSubnet -Action Allow | Out-Null }}"
        )
        if nat_mode and wsl_ip and re.match(r"^\d+\.\d+\.\d+\.\d+$", wsl_ip):
            parts.append(
                f"netsh interface portproxy delete v4tov4 listenport={port} listenaddress=0.0.0.0 2>$null | Out-Null"
            )
            parts.append(
                f"netsh interface portproxy add v4tov4 listenport={port} listenaddress=0.0.0.0 connectport={port} connectaddress={wsl_ip} | Out-Null"
            )
    parts.append("Write-Host 'PortALL Windows network & firewall setup complete!' -ForegroundColor Green; Start-Sleep -Seconds 2")
    inner = "; ".join(parts).replace('"', '\\"')
    return f"Start-Process powershell -Verb RunAs -Wait -ArgumentList '-NoProfile','-Command',\"{inner}\""


def check_windows_proxy_network(platform_mode=None, port=8080):
    """Inspect Windows Firewall (+ WSL2 NAT portproxy) status for TCP port 8080."""
    pmode = platform_mode or detect_platform_mode()
    if pmode not in ("windows", "wsl2"):
        return {
            "applicable": False,
            "firewall_ok": True,
            "portproxy_ok": True,
            "nat_mode": False,
            "wsl_ip": "",
            "win_lan_ip": "",
            "needs_fix": False,
            "fix_cmd": "",
        }
    nat_mode = detect_wsl_nat_mode() if pmode == "wsl2" else False
    wsl_ip = detect_wsl_ipv4() if pmode == "wsl2" else ""
    win_lan_ip = detect_lan_ipv4(platform_mode=pmode)
    firewall_ok = False
    portproxy_ok = not nat_mode
    ps = find_powershell_exe()
    if ps:
        try:
            probe_cmd = (
                f"$fw = Get-NetFirewallRule -DisplayName 'PortALL Q-HEN Proxy ({port})' -ErrorAction SilentlyContinue; "
                f"if ($fw) {{ 'FW_OK' }} else {{ 'FW_NO' }}"
            )
            res = subprocess.run([ps, "-NoProfile", "-Command", probe_cmd], capture_output=True, text=True, errors="replace", timeout=4)
            firewall_ok = "FW_OK" in (res.stdout or "")
        except Exception:
            pass
    if nat_mode:
        netsh = find_netsh_exe()
        if netsh:
            try:
                res = subprocess.run([netsh, "interface", "portproxy", "show", "v4tov4"], capture_output=True, text=True, errors="replace", timeout=4)
                portproxy_ok = parse_portproxy_output(res.stdout or "", listen_port=port, target_ip=wsl_ip)
            except Exception:
                portproxy_ok = False
    fix_cmd = build_windows_net_fix_cmd(platform_mode=pmode, wsl_ip=wsl_ip, nat_mode=nat_mode, port=port)
    return {
        "applicable": True,
        "firewall_ok": firewall_ok,
        "portproxy_ok": portproxy_ok,
        "nat_mode": nat_mode,
        "wsl_ip": wsl_ip,
        "win_lan_ip": win_lan_ip,
        "needs_fix": (not firewall_ok) or (nat_mode and not portproxy_ok),
        "fix_cmd": fix_cmd,
    }


def trigger_windows_network_fix(platform_mode=None, port=8080):
    """Trigger the native Windows UAC prompt via PowerShell to configure Firewall (+ NAT portproxy on WSL2)."""
    pmode = platform_mode or detect_platform_mode()
    if pmode not in ("windows", "wsl2"):
        raise RuntimeError("Windows network setup is only applicable on Windows or WSL2.")
    ps = find_powershell_exe()
    if not ps:
        raise RuntimeError("powershell.exe not found. Run the PowerShell command manually.")
    info = check_windows_proxy_network(platform_mode=pmode, port=port)
    cmd = info.get("fix_cmd") or build_windows_net_fix_cmd(platform_mode=pmode, port=port)
    res = subprocess.run([ps, "-NoProfile", "-Command", cmd], capture_output=True, text=True, errors="replace", timeout=60)
    if res.returncode != 0:
        err = (res.stderr or res.stdout or "").strip()
        raise RuntimeError(f"Windows UAC setup was cancelled or failed: {err or 'exit ' + str(res.returncode)}")
    return check_windows_proxy_network(platform_mode=pmode, port=port)


def _wsl_path_from_win(win_path):
    win_path = (win_path or "").strip()
    if not win_path:
        return None
    wslpath = shutil.which("wslpath")
    if wslpath:
        try:
            res = subprocess.run([wslpath, "-u", win_path], capture_output=True, text=True, timeout=4)
            if res.returncode == 0 and res.stdout.strip():
                return pathlib.Path(res.stdout.strip())
        except Exception:
            pass
    m = re.match(r"^([A-Za-z]):[\\/](.*)$", win_path)
    if m:
        drive = m.group(1).lower()
        rest = m.group(2).replace("\\", "/")
        return pathlib.Path(f"/mnt/{drive}/{rest}")
    return None


def detect_downloads_dir(platform_mode=None):
    """Return the user's Downloads folder (Windows Downloads on Windows/WSL2, ~/Downloads on Linux/macOS)."""
    env_dl = (os.environ.get("PORTALL_WIN_DOWNLOADS") or "").strip()
    if env_dl:
        p = pathlib.Path(env_dl)
        if p.is_dir():
            return p
    pmode = platform_mode or detect_platform_mode()
    if pmode == "wsl2":
        ps = find_powershell_exe()
        if ps:
            try:
                res = subprocess.run(
                    [ps, "-NoProfile", "-Command", "Join-Path $env:USERPROFILE 'Downloads'"],
                    capture_output=True, text=True, errors="replace", timeout=4,
                )
                if res.returncode == 0 and res.stdout.strip():
                    p = _wsl_path_from_win(res.stdout.strip().splitlines()[-1])
                    if p and p.is_dir():
                        return p
            except Exception:
                pass
    cand = HOME / "Downloads"
    if cand.is_dir():
        return cand
    return WORK_DIR


def detect_desktop_dir(platform_mode=None):
    """Return the Windows Desktop path (or None if unavailable)."""
    pmode = platform_mode or detect_platform_mode()
    if pmode == "windows":
        cand = HOME / "Desktop"
        if cand.is_dir():
            return cand
        ps = find_powershell_exe()
        if ps:
            try:
                res = subprocess.run(
                    [ps, "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                    capture_output=True, text=True, errors="replace", timeout=4,
                )
                if res.returncode == 0 and res.stdout.strip():
                    return pathlib.Path(res.stdout.strip().splitlines()[-1])
            except Exception:
                pass
        return HOME / "Desktop"
    if pmode == "wsl2":
        ps = find_powershell_exe()
        if ps:
            try:
                res = subprocess.run(
                    [ps, "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                    capture_output=True, text=True, errors="replace", timeout=4,
                )
                if res.returncode == 0 and res.stdout.strip():
                    return _wsl_path_from_win(res.stdout.strip().splitlines()[-1])
            except Exception:
                pass
    return None


def create_windows_desktop_shortcut(script_path=None, platform_mode=None):
    """Create a double-clickable PortALL.cmd launcher on the Windows Desktop."""
    pmode = platform_mode or detect_platform_mode()
    if pmode not in ("windows", "wsl2"):
        raise RuntimeError("Desktop shortcut creation is only supported on Windows and WSL2.")
    desktop = detect_desktop_dir(platform_mode=pmode)
    if not desktop or not desktop.is_dir():
        raise RuntimeError("Could not locate your Windows Desktop folder.")
    sp = pathlib.Path(script_path or __file__).resolve()
    shortcut = desktop / "PortALL.cmd"
    if pmode == "windows":
        start_cmd = sp.parent / "Start-PortALL.cmd"
        if start_cmd.is_file():
            content = f'@echo off\r\ncall "{start_cmd}" --native\r\n'
        else:
            content = f'@echo off\r\ntitle PortALL\r\npython "{sp}"\r\npause\r\n'
    else:
        distro = (os.environ.get("WSL_DISTRO_NAME") or "Ubuntu").strip()
        user_flag = "-u root " if (hasattr(os, "geteuid") and os.geteuid() == 0) else ""
        content = (
            "@echo off\r\n"
            "title PortALL (WSL2 Full Mode)\r\n"
            f'wsl.exe -d {distro} {user_flag}-- bash -lc "cd \'{sp.parent}\' && python3 \'{sp}\'"\r\n'
            "pause\r\n"
        )
    shortcut.write_text(content, encoding="utf-8")
    return shortcut


def extract_archive_safe(archive_path, dest_dir, strip_top_dir=False, exec_names=()):
    """Safely extract a .zip or .tar.gz archive into dest_dir (blocks path traversal and symlinks)."""
    archive_path = pathlib.Path(archive_path)
    dest_dir = pathlib.Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()
    exec_lower = {n.lower() for n in exec_names}

    if zipfile.is_zipfile(archive_path):
        with zipfile.ZipFile(archive_path, "r") as zf:
            entries = zf.infolist()
            strip_prefix = ""
            if strip_top_dir:
                tops = {pathlib.PurePosixPath(i.filename).parts[0] for i in entries if pathlib.PurePosixPath(i.filename).parts}
                if len(tops) == 1:
                    strip_prefix = next(iter(tops)) + "/"
            validated = []
            for info in entries:
                rel = info.filename
                if strip_prefix:
                    if rel == strip_prefix or rel == strip_prefix.rstrip("/"):
                        continue
                    if rel.startswith(strip_prefix):
                        rel = rel[len(strip_prefix):]
                if not rel:
                    continue
                target = (dest_dir / rel).resolve()
                if dest_resolved not in target.parents and target != dest_resolved:
                    raise RuntimeError(f"Unsafe path in {archive_path.name}: {info.filename}")
                mode = (info.external_attr >> 16) & 0o177777
                if stat.S_ISLNK(mode):
                    raise RuntimeError(f"Unsafe symlink in {archive_path.name}: {info.filename}")
                validated.append((info, target))
            for info, target in validated:
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                perm = (info.external_attr >> 16) & 0o777
                if perm:
                    try:
                        target.chmod(perm)
                    except OSError:
                        pass
                if target.name.lower() in exec_lower:
                    try:
                        target.chmod(0o755)
                    except OSError:
                        pass
        return

    with tarfile.open(archive_path, "r:*") as tf:
        members = tf.getmembers()
        strip_prefix = ""
        if strip_top_dir:
            tops = set()
            for m in members:
                r0 = m.name
                while r0.startswith("./"):
                    r0 = r0[2:]
                parts = pathlib.PurePosixPath(r0).parts
                if parts:
                    tops.add(parts[0])
            if len(tops) == 1:
                strip_prefix = next(iter(tops)) + "/"
        validated = []
        for m in members:
            if m.issym() or m.islnk() or m.isdev():
                raise RuntimeError(f"Unsafe tar member in {archive_path.name}: {m.name}")
            rel = m.name
            while rel.startswith("./"):
                rel = rel[2:]
            if rel.startswith("/") or ".." in pathlib.PurePosixPath(rel).parts:
                raise RuntimeError(f"Unsafe path in {archive_path.name}: {m.name}")
            if strip_prefix:
                if rel == strip_prefix or rel == strip_prefix.rstrip("/"):
                    continue
                if rel.startswith(strip_prefix):
                    rel = rel[len(strip_prefix):]
            if not rel:
                continue
            target = (dest_dir / rel).resolve()
            if dest_resolved not in target.parents and target != dest_resolved:
                raise RuntimeError(f"Unsafe path in {archive_path.name}: {m.name}")
            validated.append((m, target))
        for m, target in validated:
            if m.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if not m.isfile():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            src = tf.extractfile(m)
            if src is None:
                continue
            with src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            if m.mode:
                try:
                    target.chmod(m.mode & 0o777)
                except OSError:
                    pass
            if target.name.lower() in exec_lower:
                try:
                    target.chmod(0o755)
                except OSError:
                    pass


def detect_wsl_nat_mode(ips_text=None, wslconfig_paths=None):
    """Return True if WSL2 appears to be in NAT mode (172.16-31.x.x only, without networkingMode=mirrored)."""
    if wslconfig_paths is None:
        wslconfig_paths = list(pathlib.Path("/mnt/c/Users").glob("*/.wslconfig")) if pathlib.Path("/mnt/c/Users").is_dir() else []
    for p in wslconfig_paths:
        try:
            txt = pathlib.Path(p).read_text(encoding="utf-8", errors="replace")
            if re.search(r"(?i)networkingMode\s*=\s*mirrored", txt):
                return False
        except OSError:
            continue
    if ips_text is None:
        try:
            res = subprocess.run(["hostname", "-I"], capture_output=True, text=True, timeout=3)
            ips_text = res.stdout or ""
        except Exception:
            return False
    ipv4s = [tok for tok in ips_text.split() if re.match(r"^\d+\.\d+\.\d+\.\d+$", tok) and not tok.startswith("127.")]
    if not ipv4s:
        return False
    # Typical WSL2 Hyper-V NAT gives only 172.16.0.0/12 (e.g. 172.24.x.x) with no LAN 192.168.x.x / 10.x.x.x address
    has_lan = any(ip.startswith(("192.168.", "10.")) for ip in ipv4s)
    has_172_nat = any(
        ip.startswith("172.") and 16 <= int(ip.split(".")[1]) <= 31
        for ip in ipv4s
    )
    return has_172_nat and not has_lan


def is_windows_exe(bin_path):
    return str(bin_path or "").lower().endswith(".exe")


def to_windows_path(path_obj):
    """Convert a WSL or MSYS2/Cygwin POSIX path to a Windows path for adb.exe / fastboot.exe."""
    p_str = str(path_obj)
    if re.match(r"^[A-Za-z]:[\\/]", p_str):
        return p_str
    for conv_name in ("wslpath", "cygpath"):
        conv_bin = shutil.which(conv_name)
        if conv_bin:
            try:
                res = subprocess.run([conv_bin, "-w", p_str], capture_output=True, text=True, timeout=5)
                if res.returncode == 0 and res.stdout.strip():
                    return res.stdout.strip()
            except Exception:
                pass
    m = re.match(r"^/(?:mnt|cygdrive)/([a-zA-Z])(?:/(.*))?$", p_str)
    if m:
        drive = m.group(1).upper()
        rest = (m.group(2) or "").replace("/", "\\")
        return f"{drive}:\\{rest}"
    return p_str


def extract_platform_tools_zip(zip_path, dest_dir):
    """Safely extract Google Android Platform-Tools zip into dest_dir (blocks zip-slip and symlinks)."""
    zip_path = pathlib.Path(zip_path)
    dest_dir = pathlib.Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()
    with zipfile.ZipFile(zip_path, "r") as zf:
        entries = zf.infolist()
        for info in entries:
            rel = info.filename
            if rel.startswith("platform-tools/"):
                rel = rel[len("platform-tools/"):]
            if not rel:
                continue
            target = (dest_dir / rel).resolve()
            if dest_resolved not in target.parents and target != dest_resolved:
                raise RuntimeError(f"Unsafe path in {zip_path.name}: {info.filename}")
            mode = (info.external_attr >> 16) & 0o177777
            if stat.S_ISLNK(mode):
                raise RuntimeError(f"Unsafe symlink in {zip_path.name}: {info.filename}")
        for info in entries:
            rel = info.filename
            if rel.startswith("platform-tools/"):
                rel = rel[len("platform-tools/"):]
            if not rel:
                continue
            target = (dest_dir / rel).resolve()
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            if target.name.lower() in ("adb", "fastboot", "adb.exe", "fastboot.exe"):
                try:
                    target.chmod(0o755)
                except OSError:
                    pass


def resolve_adb_bin(prefer_windows=False, platform_mode=None):
    pmode = platform_mode or detect_platform_mode()
    if pmode == "windows":
        local_exe = PLATFORM_TOOLS_DIR / "adb.exe"
        if local_exe.is_file():
            return str(local_exe)
        return shutil.which("adb.exe") or shutil.which("adb")
    if pmode == "macos":
        local_bin = PLATFORM_TOOLS_DIR / "adb"
        if local_bin.is_file():
            return str(local_bin)
        return shutil.which("adb")
    if pmode == "wsl2" and prefer_windows:
        for cand in (
            WIN_PLATFORM_TOOLS_DIR / "adb.exe",
            pathlib.Path("/mnt/c/platform-tools/adb.exe"),
        ):
            if cand.is_file():
                return str(cand)
        win_path = shutil.which("adb.exe")
        if win_path:
            return win_path
    return shutil.which("adb")


def resolve_fastboot_bin(prefer_windows=False, platform_mode=None):
    pmode = platform_mode or detect_platform_mode()
    if pmode == "windows":
        local_exe = PLATFORM_TOOLS_DIR / "fastboot.exe"
        if local_exe.is_file():
            return str(local_exe)
        return shutil.which("fastboot.exe") or shutil.which("fastboot")
    if pmode == "macos":
        local_bin = PLATFORM_TOOLS_DIR / "fastboot"
        if local_bin.is_file():
            return str(local_bin)
        return shutil.which("fastboot")
    if pmode == "wsl2" and prefer_windows:
        for cand in (
            WIN_PLATFORM_TOOLS_DIR / "fastboot.exe",
            pathlib.Path("/mnt/c/platform-tools/fastboot.exe"),
        ):
            if cand.is_file():
                return str(cand)
        win_path = shutil.which("fastboot.exe")
        if win_path:
            return win_path
    return shutil.which("fastboot")


def _is_proc_tcp_port_listening(port, proc_paths=("/proc/net/tcp", "/proc/net/tcp6")):
    """Non-blocking check via /proc/net/tcp{,6} whether a local TCP port is in LISTEN (0A) state."""
    hex_port = f":{int(port):04X}"
    for p in proc_paths:
        try:
            with open(p, encoding="utf-8") as fh:
                next(fh, None)
                for line in fh:
                    parts = line.split()
                    if len(parts) >= 4 and parts[3].upper() == "0A" and parts[1].upper().endswith(hex_port):
                        return True
        except OSError:
            continue
    return False


def adb_env_for_cmd(cmd, platform_mode=None):
    """Build subprocess env overrides: prevent MSYS2/devkitPro path mangling on Windows .exe and isolate WSL2 adb."""
    env = {}
    pmode = platform_mode or detect_platform_mode()
    if cmd and (sys.platform in ("msys", "cygwin") or os.environ.get("MSYSTEM") or (pmode == "windows" and is_windows_exe(cmd[0]))):
        env["MSYS_NO_PATHCONV"] = "1"
        env["MSYS2_ARG_CONV_EXCL"] = "*"
    if pmode == "wsl2" and cmd:
        head = pathlib.Path(str(cmd[0])).name.lower()
        if head == "adb":
            env["ANDROID_ADB_SERVER_PORT"] = WSL_ADB_PORT
    return env


def save_apk_meta_entry(app_id, size_mb, tag=None, mark_cached=False):
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    meta = load_apk_meta()
    prev = meta.get(app_id, {})
    final_tag = tag if tag else prev.get("tag", "")
    cached_tag = prev.get("cached_tag", "")
    if mark_cached:
        cached_tag = final_tag or cached_tag
    meta[app_id] = {
        "mb": round(float(size_mb), 1),
        "tag": final_tag,
        "cached_tag": cached_tag,
        "updated": time.strftime("%Y-%m-%d"),
    }
    META_FILE.write_text(json.dumps(meta, indent=2), encoding="utf-8")


def apk_sizes_are_stale():
    meta = load_apk_meta()
    today = time.strftime("%Y-%m-%d")
    for app in FREE_APP_CATALOG:
        entry = meta.get(app["id"])
        if not entry or entry.get("updated") != today or entry.get("mb") is None:
            return True
    return False


def resolve_mitmdump_bin(platform_mode=None):
    pmode = platform_mode or detect_platform_mode()
    if pmode == "windows":
        for cand in (
            MITMPROXY_DIR / "mitmdump.exe",
            MITMPROXY_DIR / "mitmdump",
        ):
            if cand.is_file():
                return str(cand)
        if MITMPROXY_DIR.is_dir():
            for found in MITMPROXY_DIR.rglob("mitmdump.exe"):
                if found.is_file():
                    return str(found)
        return shutil.which("mitmdump.exe") or shutil.which("mitmdump")
    if pmode == "macos":
        for cand in (
            MITMPROXY_DIR / "mitmdump",
            MITMPROXY_DIR / "mitmproxy.app/Contents/MacOS/mitmdump",
            pathlib.Path("/opt/homebrew/bin/mitmdump"),
            pathlib.Path("/usr/local/bin/mitmdump"),
        ):
            if cand.is_file():
                return str(cand)
        if MITMPROXY_DIR.is_dir():
            for found in MITMPROXY_DIR.rglob("mitmdump"):
                if found.is_file():
                    return str(found)
        return shutil.which("mitmdump")
    local_bin = MITMPROXY_DIR / "mitmdump"
    if local_bin.is_file():
        return str(local_bin)
    return shutil.which("mitmdump") or ("/usr/bin/mitmdump" if os.path.exists("/usr/bin/mitmdump") else None)


def check_mitmproxy_emudhra(platform_mode=None):
    mitm_bin = resolve_mitmdump_bin(platform_mode=platform_mode)
    if not mitm_bin:
        return False
    try:
        # Note: mitmdump 12.3.1 prints full help and exits with code 1 on --help.
        res = subprocess.run(
            [mitm_bin, "--help"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=5,
            check=False,
        )
        return "--emudhra" in (res.stdout or "")
    except Exception:
        return False


def render_native_pup_watch_addon(local_port, proxy_port=8080):
    """Render the hardened offline air-gap mitmdump addon (mirrors Q-HEN's patched mitm.rs with QHEN_OFFLINE=1)."""
    allow_hosts_re = (
        r"(?i)^(?:(?:.+\.)?(?:playstation\.com|ca\.account\.sony\.com|playstation\.net|"
        r"gstatic\.com|google\.com|connectivitycheck\.android\.com)(?::\d+)?|[^:]+:80)$"
    )
    blocked_hosts_re = r"(?i)^(?:.+\.)?(?:bugsnag\.com|telemetry-web\.api\.playstation\.com)(?::\d+)?$"
    return f'''import os
import re
import threading
import urllib.request

from mitmproxy import http
from mitmproxy.proxy import commands, layer
from mitmproxy.proxy.layers.tls import parse_client_hello

ALLOW_HOSTS_RE = re.compile(r"{allow_hosts_re}")
BLOCKED_HOSTS_RE = re.compile(r"{blocked_hosts_re}")
INTERNAL_PREFIXES = ("/_report",)
SIGNIN_HOST = "ca.account.sony.com"
TLS_HANDSHAKE_RECORD = 0x16
PROXY_PORT = {int(proxy_port)}
LOCAL_PORT = {int(local_port)}
SELF_PROXY_BODY = b"Direct request to proxy address rejected.\\n"
LOCAL_HOSTS = ("localhost", "0.0.0.0", "::", "::1")
NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({{}}))


def _is_blocked_host(host):
    return bool(host and BLOCKED_HOSTS_RE.match(host))


def _normalize_host(host):
    if not host:
        return ""
    return host.strip().strip("[]").removeprefix("::ffff:").lower()


def _is_self_proxy(flow):
    if flow.request.port != PROXY_PORT:
        return False
    host = _normalize_host(flow.request.host)
    if not host:
        return False
    if host in LOCAL_HOSTS or host.startswith("127."):
        return True
    sock = flow.client_conn.sockname
    return bool(sock and host == _normalize_host(sock[0]))


def _reject_self_proxy(flow):
    flow.response = http.Response.make(
        400, SELF_PROXY_BODY, {{"Content-Length": str(len(SELF_PROXY_BODY))}}
    )


class _DropLayer(layer.Layer):
    def _handle_event(self, event):
        yield commands.CloseConnection(self.context.client)


def _notify(path, payload):
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{{LOCAL_PORT}}{{path}}",
            data=payload.encode("utf-8"),
            method="POST",
        )
        NO_PROXY_OPENER.open(req, timeout=1.0).close()
    except Exception:
        pass


def _notify_async(path, payload):
    threading.Thread(target=_notify, args=(path, payload), daemon=True).start()


def _format_tls_target(address, sni):
    if not address:
        return sni
    host, port = address[0], address[1]
    hp = f"{{host}}:{{port}}"
    if not sni or sni.lower() == host.lower():
        return hp
    return f"{{sni}} ({{hp}})"


class NativeOfflinePupWatch:
    def __init__(self):
        self.seen_clients = set()
        self.seen_passthrough = set()

    def _record_client(self, flow):
        peer = flow.client_conn.peername
        if not peer:
            return
        ip = peer[0].removeprefix("::ffff:")
        if ip.startswith("127.") or ip == "::1":
            return
        if ip not in self.seen_clients:
            self.seen_clients.add(ip)
            _notify_async("/__client", ip)
        flow.request.headers["X-QHen-Client"] = ip

    def http_connect(self, flow):
        if _is_self_proxy(flow):
            _reject_self_proxy(flow)
            return
        host = flow.request.host
        if _is_blocked_host(host):
            _notify_async("/__req", f"Blocked host (CONNECT): {{host}}:{{flow.request.port}}")
            flow.kill()

    def next_layer(self, data):
        server = data.context.server
        if not server or not server.address:
            return
        host, port = server.address[0], server.address[1]
        if host == "127.0.0.1" and port == LOCAL_PORT:
            return
        if _is_blocked_host(host):
            data.layer = _DropLayer(data.context)
            return
        raw = data.data_client()
        if not raw or raw[0] != TLS_HANDSHAKE_RECORD:
            return
        try:
            client_hello = parse_client_hello(raw)
        except Exception:
            return
        if client_hello is None:
            return
        sni = client_hello.sni
        if _is_blocked_host(sni):
            data.layer = _DropLayer(data.context)
            return
        hp = f"{{host}}:{{port}}"
        if ALLOW_HOSTS_RE.match(hp) or (sni and ALLOW_HOSTS_RE.match(sni)):
            return
        data.layer = _DropLayer(data.context)
        if server.id not in self.seen_passthrough:
            self.seen_passthrough.add(server.id)
            target = _format_tls_target(server.address, sni)
            if target:
                _notify_async("/__req", f"Offline drop TLS: {{target}}")

    def server_connect(self, data):
        if data.server.address:
            host, port = data.server.address[0], data.server.address[1]
            if not (host == "127.0.0.1" and port == LOCAL_PORT):
                data.server.error = f"Blocked upstream connection in offline mode: {{host}}:{{port}}"
                _notify_async("/__req", f"Offline blocked upstream: {{host}}:{{port}}")

    def server_disconnected(self, data):
        self.seen_passthrough.discard(data.server.id)

    def request(self, flow):
        if flow.request.host == "127.0.0.1" and flow.request.port == LOCAL_PORT:
            self._record_client(flow)
            return
        if _is_self_proxy(flow):
            _reject_self_proxy(flow)
            return
        self._record_client(flow)
        pretty_host = _normalize_host(flow.request.pretty_host)
        raw_host = _normalize_host(flow.request.host)
        if _is_blocked_host(pretty_host) or _is_blocked_host(raw_host):
            flow.response = http.Response.make(204, b"", {{"Content-Length": "0"}})
            _notify_async("/__req", f"Blocked: {{flow.request.method}} {{flow.request.pretty_url}}")
            return
        req_path = flow.request.path.split("?", 1)[0].split("#", 1)[0].lower()
        if pretty_host == SIGNIN_HOST or raw_host == SIGNIN_HOST:
            if (
                req_path.startswith(INTERNAL_PREFIXES)
                or req_path.endswith((".js", ".mjs", ".wasm", ".json", ".css", ".bin", ".so", ".png", ".webp", ".svg", ".ico", ".txt"))
                or (flow.request.method in ("GET", "HEAD") and (req_path == "/" or req_path.startswith("/api/authz/v3/oauth/authorize")))
            ):
                return
            flow.response = http.Response.make(204, b"", {{"Content-Length": "0"}})
            return
        if req_path.startswith(INTERNAL_PREFIXES):
            return
        if (pretty_host == "playstation.com" or pretty_host.endswith(".playstation.com")) and flow.request.method in ("GET", "HEAD"):
            return
        if req_path.endswith(("/info.json", ".pup")):
            flow.response = http.Response.make(404, b"", {{"Content-Length": "0"}})
            _notify_async("/__req", f"Offline 404: {{flow.request.method}} {{flow.request.pretty_url}}")
            return
        flow.response = http.Response.make(204, b"", {{"Content-Length": "0"}})
        _notify_async("/__req", f"Offline 204: {{flow.request.method}} {{flow.request.pretty_url}}")


addons = [NativeOfflinePupWatch()]
'''


def build_native_mitmdump_args(mitm_bin, addon_path, conf_dir, local_port, proxy_port=8080):
    """Build mitmdump --mode regular --emudhra CLI arguments matching Q-HEN's mitm.rs."""
    allow_hosts_re = (
        r"(?i)^(?:(?:.+\.)?(?:playstation\.com|ca\.account\.sony\.com|playstation\.net|"
        r"gstatic\.com|google\.com|connectivitycheck\.android\.com)(?::\d+)?|[^:]+:80)$"
    )
    routed_re = r"(?:[a-zA-Z0-9-]+\.)*(?:playstation\.com|ca\.account\.sony\.com)(?::\d+)?"
    page_re = r"(?:[a-zA-Z0-9-]+\.)*(?:playstation\.com)(?::\d+)?"
    signin_re = r"ca\.account\.sony\.com"
    base = f"http://127.0.0.1:{int(local_port)}"
    rules = [
        rf"#(?i)^https?://({routed_re})(/_report(?:\?.*)?)$#{base}\2",
        rf"@(?i)^https?://({routed_re})(/[^?#]+\.(?:js|mjs|wasm|json|css|bin|so|png|webp|svg|ico|txt)(?:\?.*)?)$@{base}\2",
        rf"#~hq ^accept:.*text/html#(?i)^https?://({page_re})(/.*)$#{base}/__page/\1\2",
        rf"#~m ^GET$#(?i)^https?://({page_re})/?((?:\?.*)?)$#{base}/__page/\1/\2",
        rf"#~m ^GET$#(?i)^https?://({signin_re}(?::\d+)?)(/api/authz/v3/oauth/authorize(?:/.*)?(?:\?.*)?|/?(?:\?.*)?)$#{base}/__page/\1\2",
        rf"#~m ^HEAD$#(?i)^https?://({signin_re}(?::\d+)?)(/api/authz/v3/oauth/authorize(?:/.*)?(?:\?.*)?|/?(?:\?.*)?)$#{base}/__page/\1\2",
    ]
    use_win_paths = sys.platform in ("cygwin", "msys") and is_windows_exe(mitm_bin)
    addon_arg = to_windows_path(addon_path) if use_win_paths else str(addon_path)
    conf_arg = to_windows_path(conf_dir) if use_win_paths else str(conf_dir)
    args = [
        str(mitm_bin),
        "-p", str(proxy_port),
        "--mode", "regular",
        "--showhost",
        "--emudhra",
        "-s", addon_arg,
        "--set", f"confdir={conf_arg}",
        "--set", "connection_strategy=lazy",
        "--set", "upstream_cert=false",
        "--set", "flow_detail=0",
        "--set", "termlog_verbosity=warn",
        "--allow-hosts", allow_hosts_re,
    ]
    for r in rules:
        args.extend(["--map-remote", r])
    return args


class NativeOfflineMitmProxy:
    """Pure-Python air-gapped exploit HTTP asset server + mitmdump --emudhra wrapper for Native Win/Mac Temp Root."""

    MIME_MAP = {
        ".html": "text/html; charset=utf-8",
        ".htm": "text/html; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".mjs": "application/javascript; charset=utf-8",
        ".wasm": "application/wasm",
        ".json": "application/json; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".png": "image/png",
        ".webp": "image/webp",
        ".svg": "image/svg+xml",
        ".txt": "text/plain; charset=utf-8",
    }

    def __init__(self, web_dir, mitm_bin, conf_dir, proxy_port=8080, on_line=None, log_path=None):
        self.web_dir = pathlib.Path(web_dir).resolve()
        self.mitm_bin = str(mitm_bin)
        self.conf_dir = pathlib.Path(conf_dir).resolve()
        self.proxy_port = int(proxy_port)
        self.on_line = on_line
        self.log_path = pathlib.Path(log_path) if log_path else None
        self.line_queue = queue.Queue()
        self._lock = threading.Lock()
        self._last_client_ip = None
        self._stopped = False
        self.http_server = None
        self.http_thread = None
        self.mitm_proc = None
        self.mitm_thread = None
        self.asset_port = 0

    def _emit(self, msg):
        if self.log_path:
            try:
                with self.log_path.open("a", encoding="utf-8") as f:
                    f.write(msg + "\n")
            except OSError:
                pass
        self.line_queue.put(msg)
        if self.on_line:
            try:
                self.on_line(msg)
            except Exception:
                pass

    def _record_client(self, raw_ip):
        if not raw_ip:
            return
        cand = raw_ip.strip().removeprefix("::ffff:")
        try:
            ip_obj = ipaddress.ip_address(cand)
        except ValueError:
            return
        if ip_obj.version != 4 or ip_obj.is_loopback or ip_obj.is_unspecified:
            return
        ip_s = str(ip_obj)
        announce = False
        with self._lock:
            if self._last_client_ip != ip_s:
                self._last_client_ip = ip_s
                announce = True
        if announce:
            self._emit(f"[+] Portal connected: {ip_s}")

    def _read_asset(self, rel_name):
        if not rel_name or rel_name.startswith(("/", "\\")) or ".." in pathlib.PurePosixPath(rel_name).parts:
            return None
        try:
            target = (self.web_dir / rel_name).resolve()
            if self.web_dir not in target.parents and target != self.web_dir:
                return None
            if target.is_file():
                return target.read_bytes()
        except OSError:
            pass
        return None

    def start(self, spawn_mitm=True, announce_ip=None):
        owner = self

        class _AssetHandler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, format, *args):
                return

            def _send(self, code, ctype=None, body=b"", head_only=False):
                self.send_response(code)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                if code != 204:
                    self.send_header("Content-Length", str(len(body)))
                if ctype:
                    self.send_header("Content-Type", ctype)
                self.end_headers()
                if not head_only and body:
                    self.wfile.write(body)

            def _handle(self, head_only=False):
                hdr_ip = self.headers.get("X-QHen-Client")
                if hdr_ip:
                    owner._record_client(hdr_ip)
                parsed = urllib.parse.urlsplit(self.path)
                req_path = parsed.path or "/"
                length = int(self.headers.get("Content-Length", "0") or "0")
                body = self.rfile.read(min(length, 4 * 1024 * 1024)) if length > 0 else b""

                if req_path == "/_report":
                    qs = urllib.parse.parse_qs(parsed.query)
                    tag = (qs.get("t", [""])[0] or "").strip()
                    msg = (qs.get("m", [""])[0] or "").strip()
                    btxt = body.decode("utf-8", errors="replace").strip()
                    detail = f"{msg} ({btxt})" if (msg and btxt) else (msg or btxt)
                    if tag and detail:
                        owner._emit(f"[REPORT] {tag}: {detail}")
                    elif tag:
                        owner._emit(f"[REPORT] {tag}")
                    elif detail:
                        owner._emit(f"[REPORT] {detail}")
                    self._send(204, head_only=True)
                    return

                if req_path in ("/_beacon", "/_hb"):
                    self._send(204, head_only=True)
                    return

                if req_path == "/__client":
                    owner._record_client(body.decode("utf-8", errors="replace"))
                    self._send(204, head_only=True)
                    return

                if req_path == "/__req":
                    line = body.decode("utf-8", errors="replace").strip()
                    if line:
                        owner._emit(f"[*] {line}")
                    self._send(204, head_only=True)
                    return

                if req_path == "/__pup":
                    owner._emit("[-] Blocked PUP in offline Temporary Root mode.")
                    self._send(403, "text/plain; charset=utf-8", b"", head_only=head_only)
                    return

                if self.path.startswith("/__page/") or req_path == "/":
                    label = self.path[len("/__page/"):] if self.path.startswith("/__page/") else self.path
                    with owner._lock:
                        cip = hdr_ip or owner._last_client_ip or "0.0.0.0"
                    raw = owner._read_asset("index.html")
                    if raw is not None:
                        html = raw.decode("utf-8", errors="replace").replace("{{CLIENT}}", cip).encode("utf-8")
                        self._send(200, "text/html; charset=utf-8", html, head_only=head_only)
                        owner._emit(f"[+] Serving index.html for: {label}")
                    else:
                        self._send(404, "text/plain; charset=utf-8", b"not found\n", head_only=head_only)
                        owner._emit(f"[-] Missing index.html for: {label}")
                    return

                rel = req_path.lstrip("/")
                data = owner._read_asset(rel)
                if data is None and rel == "favicon.ico":
                    self._send(204, head_only=True)
                elif data is None:
                    self._send(404, "text/plain; charset=utf-8", b"not found\n", head_only=head_only)
                    owner._emit(f"[-] Asset not found: {rel}")
                else:
                    ext = pathlib.Path(rel).suffix.lower()
                    mime = owner.MIME_MAP.get(ext, "application/octet-stream")
                    self._send(200, mime, data, head_only=head_only)

            def do_GET(self):
                self._handle(head_only=False)

            def do_HEAD(self):
                self._handle(head_only=True)

            def do_POST(self):
                self._handle(head_only=False)

        self.http_server = ThreadingHTTPServer(("127.0.0.1", 0), _AssetHandler)
        self.asset_port = self.http_server.server_address[1]
        self.http_thread = threading.Thread(target=self.http_server.serve_forever, daemon=True)
        self.http_thread.start()

        self.conf_dir.mkdir(parents=True, exist_ok=True)
        addon_path = self.conf_dir / "pup_watch.py"
        addon_path.write_text(render_native_pup_watch_addon(self.asset_port, self.proxy_port), encoding="utf-8")

        if spawn_mitm:
            cmd = build_native_mitmdump_args(
                self.mitm_bin, addon_path, self.conf_dir, self.asset_port, self.proxy_port
            )
            env = os.environ.copy()
            env["QHEN_OFFLINE"] = "1"
            self.mitm_proc = subprocess.Popen(
                cmd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                bufsize=1,
            )

            def _read_mitm():
                try:
                    assert self.mitm_proc.stdout is not None
                    for line in self.mitm_proc.stdout:
                        s = line.rstrip("\r\n")
                        if s:
                            self._emit(s)
                except OSError:
                    pass
                finally:
                    self.line_queue.put(None)

            self.mitm_thread = threading.Thread(target=_read_mitm, daemon=True)
            self.mitm_thread.start()
            lan_ip = announce_ip or detect_lan_ipv4()
            self._emit(f"[+] Air-gapped offline proxy listening on 0.0.0.0:{self.proxy_port} (asset server 127.0.0.1:{self.asset_port})")
            self._emit(f"Configure HTTP proxy on Portal: {lan_ip}:{self.proxy_port}")

    def poll(self):
        if self.mitm_proc is not None:
            return self.mitm_proc.poll()
        return 0 if self._stopped else None

    def stop(self):
        self._stopped = True
        proc = self.mitm_proc
        self.mitm_proc = None
        if proc and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=3)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        srv = self.http_server
        self.http_server = None
        if srv:
            try:
                srv.shutdown()
                srv.server_close()
            except Exception:
                pass
        self.line_queue.put(None)


def render_win_hotspot_start_ps(result_win_path, wsl_ip="", nat_mode=False, port=8080, is_wsl2=False):
    """Render PowerShell script that starts Windows Mobile Hotspot and enforces Forwarding=Disabled air-gap."""
    port_i = int(port)
    res_esc = str(result_win_path).replace("'", "''")
    extra_rules = []
    if is_wsl2:
        extra_rules.append(
            f"if (Get-Command New-NetFirewallHyperVRule -ErrorAction SilentlyContinue) {{ "
            f"Remove-NetFirewallHyperVRule -Name 'PortALL-QHEN-{port_i}' -ErrorAction SilentlyContinue; "
            f"New-NetFirewallHyperVRule -Name 'PortALL-QHEN-{port_i}' -DisplayName 'PortALL Q-HEN Proxy ({port_i})' "
            f"-VMCreatorId '{{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}}' -Direction Inbound -Protocol TCP "
            f"-LocalPorts {port_i} -RemoteAddresses LocalSubnet -Action Allow | Out-Null }}"
        )
        if nat_mode and wsl_ip and re.match(r"^\d+\.\d+\.\d+\.\d+$", wsl_ip):
            extra_rules.append(
                f"netsh interface portproxy delete v4tov4 listenport={port_i} listenaddress=0.0.0.0 2>$null | Out-Null"
            )
            extra_rules.append(
                f"netsh interface portproxy add v4tov4 listenport={port_i} listenaddress=0.0.0.0 connectport={port_i} connectaddress={wsl_ip} | Out-Null"
            )
    extra_block = "\n".join(extra_rules)
    return f"""$ErrorActionPreference = 'Stop'
$outPath = '{res_esc}'
function Write-Result($obj) {{
    $json = $obj | ConvertTo-Json -Compress
    [System.IO.File]::WriteAllText($outPath, $json, [System.Text.UTF8Encoding]::new($false))
}}
try {{
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {{ $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' }})[0]
    $asAction = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {{ $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' }})[0]
    function Await($op, $t) {{
        $m = $asTask.MakeGenericMethod($t)
        $task = $m.Invoke($null, @($op))
        $task.Wait(-1) | Out-Null
        $task.Result
    }}
    function AwaitAction($op) {{
        $task = $asAction.Invoke($null, @($op))
        $task.Wait(-1) | Out-Null
    }}
    [Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType=WindowsRuntime] | Out-Null
    [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows.Networking.NetworkOperators, ContentType=WindowsRuntime] | Out-Null

    $profiles = [Windows.Networking.Connectivity.NetworkInformation]::GetConnectionProfiles()
    $prof = $profiles | Where-Object {{ $_.GetNetworkConnectivityLevel() -ne 'None' -and $_.ProfileName -notmatch 'Tailscale|ZeroTier|WireGuard|VPN|WSL|vEthernet' }} | Select-Object -First 1
    if (-not $prof) {{ $prof = [Windows.Networking.Connectivity.NetworkInformation]::GetInternetConnectionProfile() }}
    if (-not $prof) {{ $prof = $profiles | Where-Object {{ $_.GetNetworkConnectivityLevel() -ne 'None' }} | Select-Object -First 1 }}
    if (-not $prof) {{ throw 'No active Windows network adapter found to initialize Mobile Hotspot. Connect your PC to Wi-Fi or Ethernet first.' }}

    $tm = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager]::CreateFromConnectionProfile($prof)
    $cfg = $tm.GetCurrentAccessPointConfiguration()
    $origSsid = [string]$cfg.Ssid
    $origPass = [string]$cfg.Passphrase
    $changedCfg = $false
    if ($tm.TetheringOperationalState -ne 1) {{
        try {{
            $cfg.Ssid = 'PortALL'
            $cfg.Passphrase = '12345678'
            AwaitAction ($tm.ConfigureAccessPointAsync($cfg))
            if ($origSsid -ne 'PortALL' -or $origPass -ne '12345678') {{ $changedCfg = $true }}
        }} catch {{}}
    }}
    $cfgNow = $tm.GetCurrentAccessPointConfiguration()
    $ssid = [string]$cfgNow.Ssid
    $pass = [string]$cfgNow.Passphrase
    if ($tm.TetheringOperationalState -ne 1) {{
        $res = Await ($tm.StartTetheringAsync()) ([Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult])
        if ($res.Status -ne 0) {{ throw ("Windows Mobile Hotspot failed to start (status: " + $res.Status + "). Make sure Wi-Fi is turned on.") }}
    }}

    $ap = $null
    for ($i = 0; $i -lt 16; $i++) {{
        $ap = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object {{ $_.IPAddress -like '192.168.137.*' }} | Select-Object -First 1
        if ($ap) {{ break }}
        Start-Sleep -Milliseconds 500
    }}
    if (-not $ap) {{
        Await ($tm.StopTetheringAsync()) ([Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult]) | Out-Null
        throw 'Windows Mobile Hotspot started, but no 192.168.137.x adapter appeared.'
    }}

    # Hard air-gap: wait for Windows ICS to finish initializing, then disable IPv4 & IPv6 forwarding
    # and re-verify after a settle window so ICS cannot silently flip Forwarding back to Enabled.
    Start-Sleep -Seconds 4
    $fwd4 = ''
    $fwd6 = ''
    for ($try = 0; $try -lt 3; $try++) {{
        Set-NetIPInterface -InterfaceIndex $ap.InterfaceIndex -AddressFamily IPv4 -Forwarding Disabled
        Set-NetIPInterface -InterfaceIndex $ap.InterfaceIndex -AddressFamily IPv6 -Forwarding Disabled -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 3
        $fwd4 = [string](Get-NetIPInterface -InterfaceIndex $ap.InterfaceIndex -AddressFamily IPv4).Forwarding
        $fwd6Obj = Get-NetIPInterface -InterfaceIndex $ap.InterfaceIndex -AddressFamily IPv6 -ErrorAction SilentlyContinue
        $fwd6 = if ($fwd6Obj) {{ [string]$fwd6Obj.Forwarding }} else {{ 'Disabled' }}
        if ($fwd4 -eq 'Disabled' -and $fwd6 -eq 'Disabled') {{ break }}
    }}
    if ($fwd4 -ne 'Disabled' -or $fwd6 -ne 'Disabled') {{
        Await ($tm.StopTetheringAsync()) ([Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult]) | Out-Null
        throw ("Air-gap check failed: Windows ICS kept Forwarding enabled (IPv4=" + $fwd4 + ", IPv6=" + $fwd6 + "). Hotspot stopped for safety.")
    }}
    $fwd = $fwd4

    Remove-NetFirewallRule -DisplayName 'PortALL Q-HEN Proxy ({port_i})' -ErrorAction SilentlyContinue
    New-NetFirewallRule -DisplayName 'PortALL Q-HEN Proxy ({port_i})' -Direction Inbound -Protocol TCP -LocalPort {port_i} -RemoteAddress LocalSubnet -Action Allow | Out-Null
{extra_block}
    Write-Result @{{ ok = $true; ssid = $ssid; passphrase = $pass; orig_ssid = $(if ($changedCfg) {{ $origSsid }} else {{ '' }}); orig_pass = $(if ($changedCfg) {{ $origPass }} else {{ '' }}); ap_ip = [string]$ap.IPAddress; if_index = [int]$ap.InterfaceIndex; forwarding = $fwd }}
}} catch {{
    Write-Result @{{ ok = $false; error = [string]$_.Exception.Message }}
    exit 1
}}
"""


def render_win_hotspot_stop_ps(if_index=None, orig_ssid="", orig_pass=""):
    """Render PowerShell script that restores Forwarding=Enabled, stops Windows Mobile Hotspot, and restores original SSID/pass."""
    idx_line = (
        f"Set-NetIPInterface -InterfaceIndex {int(if_index)} -AddressFamily IPv4 -Forwarding Enabled -ErrorAction SilentlyContinue"
        if if_index is not None
        else "$ap = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -like '192.168.137.*' } | Select-Object -First 1; if ($ap) { Set-NetIPInterface -InterfaceIndex $ap.InterfaceIndex -AddressFamily IPv4 -Forwarding Enabled -ErrorAction SilentlyContinue }"
    )
    restore_cfg_block = ""
    if orig_ssid and orig_pass:
        s_esc = str(orig_ssid).replace("'", "''")
        p_esc = str(orig_pass).replace("'", "''")
        restore_cfg_block = f"""
    try {{
        $cfg = $tm.GetCurrentAccessPointConfiguration()
        $cfg.Ssid = '{s_esc}'
        $cfg.Passphrase = '{p_esc}'
        AwaitAction ($tm.ConfigureAccessPointAsync($cfg))
    }} catch {{}}"""
    return f"""$ErrorActionPreference = 'SilentlyContinue'
{idx_line}
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {{ $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' }})[0]
$asAction = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {{ $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' }})[0]
function Await($op, $t) {{
    $m = $asTask.MakeGenericMethod($t)
    $task = $m.Invoke($null, @($op))
    $task.Wait(-1) | Out-Null
    $task.Result
}}
function AwaitAction($op) {{
    $task = $asAction.Invoke($null, @($op))
    $task.Wait(-1) | Out-Null
}}
[Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType=WindowsRuntime] | Out-Null
[Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows.Networking.NetworkOperators, ContentType=WindowsRuntime] | Out-Null
$profiles = [Windows.Networking.Connectivity.NetworkInformation]::GetConnectionProfiles()
$prof = $profiles | Where-Object {{ $_.GetNetworkConnectivityLevel() -ne 'None' -and $_.ProfileName -notmatch 'Tailscale|ZeroTier|WireGuard|VPN|WSL|vEthernet' }} | Select-Object -First 1
if (-not $prof) {{ $prof = [Windows.Networking.Connectivity.NetworkInformation]::GetInternetConnectionProfile() }}
if (-not $prof) {{ $prof = $profiles | Where-Object {{ $_.GetNetworkConnectivityLevel() -ne 'None' }} | Select-Object -First 1 }}
if ($prof) {{
    $tm = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager]::CreateFromConnectionProfile($prof)
    if ($tm.TetheringOperationalState -eq 1) {{
        Await ($tm.StopTetheringAsync()) ([Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult]) | Out-Null
    }}{restore_cfg_block}
}}
"""


class WindowsOfflineHotspot:
    """Starts/stops Windows 10/11 Mobile Hotspot with verified Forwarding=Disabled kernel air-gap."""

    def __init__(self, work_dir, platform_mode=None):
        self.work_dir = pathlib.Path(work_dir)
        self.pmode = platform_mode or detect_platform_mode()
        self.active = False
        self.ap_ip = ""
        self.ssid = ""
        self.passphrase = ""
        self.orig_ssid = ""
        self.orig_pass = ""
        self.if_index = None
        self._watchdog_stop = threading.Event()
        self._watchdog_thread = None

    def get_client_count(self):
        """Read-only check (no UAC) returning number of clients currently connected to Windows Mobile Hotspot."""
        if not self.active:
            return None
        ps = find_powershell_exe()
        if not ps:
            return None
        cmd = (
            "[Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType=WindowsRuntime] | Out-Null; "
            "[Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows.Networking.NetworkOperators, ContentType=WindowsRuntime] | Out-Null; "
            "$ps = [Windows.Networking.Connectivity.NetworkInformation]::GetConnectionProfiles(); "
            "$p = $ps | Where-Object { $_.GetNetworkConnectivityLevel() -ne 'None' -and $_.ProfileName -notmatch 'Tailscale|ZeroTier|WireGuard|VPN|WSL|vEthernet' } | Select-Object -First 1; "
            "if (-not $p) { $p = [Windows.Networking.Connectivity.NetworkInformation]::GetInternetConnectionProfile() }; "
            "if ($p) { [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager]::CreateFromConnectionProfile($p).ClientCount }"
        )
        try:
            res = subprocess.run([ps, "-NoProfile", "-Command", cmd], capture_output=True, text=True, errors="replace", timeout=3)
            out = (res.stdout or "").strip()
            return int(out) if out.isdigit() else None
        except Exception:
            return None

    def check_forwarding_disabled(self):
        """Read-only check (no UAC) confirming IPv4 & IPv6 Forwarding remain Disabled on the hotspot adapter."""
        if self.if_index is None:
            return True, "no_index"
        ps = find_powershell_exe()
        if not ps:
            return True, "no_ps"
        cmd = (
            f"$ifs = Get-NetIPInterface -InterfaceIndex {int(self.if_index)} -ErrorAction SilentlyContinue; "
            "if (-not $ifs) { 'GONE' } else { ($ifs | ForEach-Object { $_.AddressFamily.ToString() + '=' + $_.Forwarding.ToString() }) -join ',' }"
        )
        try:
            res = subprocess.run([ps, "-NoProfile", "-Command", cmd], capture_output=True, text=True, errors="replace", timeout=4)
            out = (res.stdout or "").strip()
            if not out or out == "GONE":
                return True, out
            if "Enabled" in out:
                return False, out
            return True, out
        except Exception:
            return True, "err"

    def start_watchdog(self, on_breach):
        """Monitor Forwarding state every 2.5s while hotspot is active; invoke on_breach if Windows flips it to Enabled."""
        self._watchdog_stop.clear()

        def _loop():
            while not self._watchdog_stop.wait(2.5):
                if not self.active:
                    break
                ok, detail = self.check_forwarding_disabled()
                if not ok:
                    try:
                        on_breach(detail)
                    except Exception:
                        pass
                    break

        self._watchdog_thread = threading.Thread(target=_loop, daemon=True)
        self._watchdog_thread.start()

    def _run_elevated_ps1(self, ps1_path, timeout=60):
        ps = find_powershell_exe()
        if not ps:
            raise RuntimeError("powershell.exe not found; cannot control Windows Mobile Hotspot.")
        win_ps1 = to_windows_path(ps1_path) if (self.pmode == "wsl2" or sys.platform in ("cygwin", "msys")) else str(ps1_path)
        win_ps1_esc = win_ps1.replace("'", "''")
        wrapper = (
            "$isAdm = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent())"
            ".IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator); "
            f"if ($isAdm) {{ & '{win_ps1_esc}' }} "
            f"else {{ Start-Process powershell -Verb RunAs -Wait -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','{win_ps1_esc}' }}"
        )
        return subprocess.run([ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", wrapper], capture_output=True, text=True, errors="replace", timeout=timeout)

    def start(self, wsl_ip="", nat_mode=False, port=8080):
        self.work_dir.mkdir(parents=True, exist_ok=True)
        ps1_path = self.work_dir / "portall_win_hotspot_start.ps1"
        res_path = self.work_dir / "portall_win_hotspot_result.json"
        res_path.unlink(missing_ok=True)
        res_win = to_windows_path(res_path) if (self.pmode == "wsl2" or sys.platform in ("cygwin", "msys")) else str(res_path)
        ps1_path.write_text(
            render_win_hotspot_start_ps(
                res_win,
                wsl_ip=wsl_ip,
                nat_mode=nat_mode,
                port=port,
                is_wsl2=(self.pmode == "wsl2"),
            ),
            encoding="utf-8",
        )
        try:
            proc = self._run_elevated_ps1(ps1_path, timeout=60)
            if not res_path.is_file():
                err = (proc.stderr or proc.stdout or "").strip()
                raise RuntimeError(
                    f"Windows Offline Hotspot setup was cancelled or did not finish ({err or 'UAC cancelled'}). "
                    "Accept the Windows Admin prompt (or switch to LAN HTTP Proxy mode)."
                )
            data = json.loads(res_path.read_text(encoding="utf-8"))
            if not data.get("ok"):
                raise RuntimeError(data.get("error") or "Windows Offline Hotspot failed to start.")
            if str(data.get("forwarding", "")).lower() != "disabled":
                self.if_index = data.get("if_index")
                self.stop()
                raise RuntimeError("Air-gap verification failed: Windows Hotspot Forwarding was not Disabled.")
            self.active = True
            self.ap_ip = str(data.get("ap_ip") or "192.168.137.1")
            self.ssid = str(data.get("ssid") or "PortALL")
            self.passphrase = str(data.get("passphrase") or "")
            self.orig_ssid = str(data.get("orig_ssid") or "")
            self.orig_pass = str(data.get("orig_pass") or "")
            self.if_index = data.get("if_index")
            return {
                "ap_ip": self.ap_ip,
                "ssid": self.ssid,
                "passphrase": self.passphrase,
                "if_index": self.if_index,
                "forwarding": "Disabled",
            }
        finally:
            ps1_path.unlink(missing_ok=True)
            res_path.unlink(missing_ok=True)

    def stop(self):
        self._watchdog_stop.set()
        if not self.active and self.if_index is None:
            return
        ps1_path = self.work_dir / "portall_win_hotspot_stop.ps1"
        try:
            self.work_dir.mkdir(parents=True, exist_ok=True)
            ps1_path.write_text(
                render_win_hotspot_stop_ps(
                    if_index=self.if_index,
                    orig_ssid=self.orig_ssid,
                    orig_pass=self.orig_pass,
                ),
                encoding="utf-8",
            )
            self._run_elevated_ps1(ps1_path, timeout=30)
        except Exception:
            pass
        finally:
            ps1_path.unlink(missing_ok=True)
            self.active = False
            self.if_index = None
            self.passphrase = ""
            self.orig_ssid = ""
            self.orig_pass = ""


def has_host_bin(name):
    return bool(shutil.which(name) or os.path.exists(f"/usr/sbin/{name}") or os.path.exists(f"/sbin/{name}"))


def find_modern_cargo(min_ver=(1, 85)):
    """Return a cargo path whose rustc meets min_ver (Q-HEN uses edition 2024 / resolver 3 -> rustc 1.85+)."""
    candidates = []
    rustup_cargo = HOME / ".cargo/bin/cargo"
    if rustup_cargo.is_file():
        candidates.append(str(rustup_cargo))
    sys_cargo = shutil.which("cargo")
    if sys_cargo and sys_cargo not in candidates:
        candidates.append(sys_cargo)
    for cpath in candidates:
        cdir = pathlib.Path(cpath).parent
        rustc_bin = str(cdir / "rustc") if (cdir / "rustc").is_file() else (shutil.which("rustc") or "")
        if not rustc_bin:
            continue
        try:
            res = subprocess.run([rustc_bin, "--version"], capture_output=True, text=True, timeout=5)
            m = re.search(r"rustc\s+(\d+)\.(\d+)", res.stdout or "")
            if m and (int(m.group(1)), int(m.group(2))) >= min_ver:
                return cpath
        except Exception:
            continue
    return None


def find_cached_files():
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    APK_DIR.mkdir(parents=True, exist_ok=True)
    pup = CACHE_DIR / "PS_Portal_remote_player_8.0.0.pup"
    gsi = next(
        (
            p for p in sorted(CACHE_DIR.iterdir())
            if p.is_file()
            and not p.name.endswith(".part")
            and not p.name.lower().endswith(".pup")
            and p.suffix.lower() in GSI_EXTENSIONS
        ),
        None,
    )
    apk_paths = sorted(p for p in APK_DIR.iterdir() if p.is_file() and p.suffix.lower() == ".apk")
    apks = [p.name for p in apk_paths]
    apk_sizes = {p.name: round(p.stat().st_size / (1024 * 1024), 1) for p in apk_paths}
    saved_meta = load_apk_meta()

    catalog_status = []
    for app in FREE_APP_CATALOG:
        matched = next(
            (name for name in reversed(apks) if app["match"] in name.lower()),
            None,
        )
        disk_mb = apk_sizes.get(matched) if matched else None
        meta_entry = saved_meta.get(app["id"], {})
        known_mb = disk_mb if disk_mb is not None else meta_entry.get("mb")
        latest_tag = (meta_entry.get("tag") or "").strip()
        cached_tag = (meta_entry.get("cached_tag") or "").strip()
        update_available = False
        if matched and latest_tag:
            if cached_tag:
                update_available = (cached_tag != latest_tag)
            elif re.search(r"\d+\.\d+", matched):
                norm_latest = latest_tag.lstrip("vV").lower()
                update_available = bool(norm_latest) and (norm_latest not in matched.lower())
        catalog_status.append({
            **app,
            "cached_file": matched,
            "known_mb": known_mb,
            "size_exact": known_mb is not None,
            "release_tag": latest_tag,
            "cached_tag": cached_tag,
            "update_available": update_available,
        })
    return {
        "pup": pup if pup.is_file() else None,
        "gsi": gsi,
        "apks": apks,
        "apk_sizes": apk_sizes,
        "catalog": catalog_status,
    }


def check_preflight():
    pmode = detect_platform_mode()
    is_linux_env = pmode in ("linux", "wsl2")
    files = find_cached_files()
    qserve_bin = resolve_qhen_bin("qhen_serve") if is_linux_env else None
    ota_bin = resolve_qhen_bin("qhen_ota_build") if is_linux_env else None
    exploit_dir = QHEN_DIR / "psportal-6.0.0-root"

    offline_patched = False
    offline_airgapped = False
    if qserve_bin:
        try:
            qbytes = qserve_bin.read_bytes()
            offline_patched = b"QHEN_OFFLINE" in qbytes
            offline_airgapped = offline_patched and (b"Offline blocked upstream" in qbytes)
        except OSError:
            pass

    ap_capable = False if pmode != "linux" else None
    if pmode == "linux":
        iw_bin = shutil.which("iw") or ("/usr/sbin/iw" if os.path.exists("/usr/sbin/iw") else None)
        if iw_bin:
            try:
                out = subprocess.check_output([iw_bin, "list"], stderr=subprocess.DEVNULL, text=True, timeout=5)
                ap_capable = "* AP" in out
            except Exception:
                ap_capable = None

    disk_gb = round(shutil.disk_usage(WORK_DIR if WORK_DIR.exists() else HOME).free / (1024 ** 3), 1)
    zip_ok = DECRYPTED_ZIP.is_file() and zipfile.is_zipfile(DECRYPTED_ZIP)
    mitmproxy_ok = check_mitmproxy_emudhra(platform_mode=pmode)
    e2fsprogs_ok = (has_host_bin("resize2fs") and has_host_bin("e2fsck") and has_host_bin("debugfs")) if is_linux_env else False
    adb_bin = resolve_adb_bin(prefer_windows=False, platform_mode=pmode)
    fb_bin = resolve_fastboot_bin(prefer_windows=(pmode == "wsl2"), platform_mode=pmode)
    win_adb_bin = resolve_adb_bin(prefer_windows=True, platform_mode="wsl2") if pmode == "wsl2" else None
    win_fb_bin = resolve_fastboot_bin(prefer_windows=True, platform_mode="wsl2") if pmode == "wsl2" else None
    win_adb_ok = bool(win_adb_bin and is_windows_exe(win_adb_bin))
    win_fb_ok = bool(win_fb_bin and is_windows_exe(win_fb_bin))
    win_net = check_windows_proxy_network(platform_mode=pmode)
    ui_meta = load_ui_meta()
    ui_mode = ui_meta.get("ui_mode", "simple")
    if ui_mode not in ("simple", "advanced"):
        ui_mode = "simple"

    return {
        "platform_mode": pmode,
        "native_supported_modes": list(NATIVE_WIN_MAC_MODES),
        "wsl_firewall_cmd": win_net["fix_cmd"] if win_net["applicable"] else "",
        "wsl_mirrored_cmd": WSL_MIRRORED_CMD if pmode == "wsl2" else "",
        "wsl_nat_mode": win_net["nat_mode"] if pmode == "wsl2" else False,
        "win_net": win_net,
        "desktop_shortcut_supported": pmode in ("windows", "wsl2"),
        "downloads_dir": str(detect_downloads_dir(platform_mode=pmode)),
        "ui_mode": ui_mode,
        "work_dir": str(WORK_DIR),
        "apk_dir": str(APK_DIR),
        "widevine_dir": str(WIDEVINE_DIR),
        "widevine_files": list_widevine_files(),
        "qhen_dir": QHEN_DIR.is_dir(),
        "qhen_serve": bool(qserve_bin),
        "qhen_layout": "build/" if (qserve_bin and "/build/" in str(qserve_bin)) else ("legacy" if qserve_bin else "none"),
        "offline_patched": offline_patched,
        "offline_airgapped": offline_airgapped,
        "ota_build": bool(ota_bin),
        "exploit_repo": exploit_dir.is_dir(),
        "adb_installed": bool(adb_bin),
        "fastboot_installed": bool(fb_bin),
        "win_adb_installed": win_adb_ok,
        "win_fastboot_installed": win_fb_ok,
        "mitmproxy_ok": mitmproxy_ok,
        "e2fsprogs_ok": e2fsprogs_ok,
        "docker_installed": bool(shutil.which("docker")) if is_linux_env else False,
        "ap_capable": ap_capable,
        "disk_free_gb": disk_gb,
        "min_disk_gb": MIN_DISK_GB,
        "pup_cached": bool(files["pup"]),
        "gsi_cached": files["gsi"].name if files["gsi"] else None,
        "decrypted_zip": zip_ok,
        "decrypted_zip_mb": round(DECRYPTED_ZIP.stat().st_size / (1024 * 1024), 1) if zip_ok else None,
        "live_usb": detect_live_usb(WORK_DIR) if pmode == "linux" else False,
        "apks": files["apks"],
        "apk_sizes": files["apk_sizes"],
        "catalog": files["catalog"],
        "sizes_stale": apk_sizes_are_stale(),
        "core_credits": CORE_CREDITS,
        "mode_meta": MODE_META,
        "portal_usable_mb": PORTAL_USABLE_MB,
        "install_expansion": INSTALL_EXPANSION,
        "qremotelan": qremotelan_status(),
        "ui_meta": ui_meta,
    }


def apply_offline_patch_to_qhen(qhen_dir):
    ap_path = qhen_dir / "host/qhen_serve/src/ap.rs"
    ap = ap_path.read_text(encoding="utf-8")
    ap_changed = False
    if "address=/#/198.51.100.1" not in ap:
        old_ap = (
            '    for server in upstream_dns {\n'
            '        let _ = writeln!(out, "server={server}");\n'
            '    }'
        )
        new_ap = (
            '    if std::env::var_os("QHEN_OFFLINE").is_some() {\n'
            '        out.push_str("address=/#/198.51.100.1\\n");\n'
            '    } else {\n'
            '        for server in upstream_dns {\n'
            '            let _ = writeln!(out, "server={server}");\n'
            '        }\n'
            '    }'
        )
        if old_ap not in ap:
            raise RuntimeError("Upstream ap.rs changed: offline DNS block not found.")
        ap = ap.replace(old_ap, new_ap, 1)
        ap_changed = True

    if "QHEN_OFFLINE_AIRGAP" not in ap:
        old_fw = (
            'pub fn build_firewall_rules(iface: &str, port: u16) -> Vec<IptablesRule> {\n'
            '    let ins = |chain, spec: String| IptablesRule::new("filter", true, chain, &spec);\n'
            '    let nat = |chain, spec: String| IptablesRule::new("nat", false, chain, &spec);\n'
            '    vec![\n'
            '        ins("INPUT", format!("-i {iface} -p udp --dport 67 -j ACCEPT")),\n'
            '        ins("INPUT", format!("-i {iface} -p udp --dport 53 -j ACCEPT")),\n'
            '        ins("INPUT", format!("-i {iface} -p tcp --dport 53 -j ACCEPT")),\n'
            '        ins(\n'
            '            "INPUT",\n'
            '            format!("-i {iface} -p tcp --dport {port} -j ACCEPT"),\n'
            '        ),\n'
            '        ins("INPUT", format!("-i {iface} -p icmp -j ACCEPT")),\n'
            '        ins("OUTPUT", format!("-o {iface} -j ACCEPT")),\n'
            '        ins("FORWARD", format!("-i {iface} -j ACCEPT")),\n'
            '        ins(\n'
            '            "FORWARD",\n'
            '            format!("-o {iface} -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT"),\n'
            '        ),\n'
            '        nat(\n'
            '            "POSTROUTING",\n'
            '            format!("-s {AP_SUBNET_CIDR} ! -o {iface} -j MASQUERADE"),\n'
            '        ),\n'
            '        // Inserted after FORWARD ACCEPT so it sits at position 1, blocking QUIC UDP/443.\n'
            '        ins(\n'
            '            "FORWARD",\n'
            '            format!("-i {iface} -p udp --dport 443 -j REJECT --reject-with icmp-port-unreachable"),\n'
            '        ),\n'
            '        nat(\n'
            '            "PREROUTING",\n'
            '            format!("-i {iface} -p tcp --dport 80 -j REDIRECT --to-port {port}"),\n'
            '        ),\n'
            '        nat(\n'
            '            "PREROUTING",\n'
            '            format!("-i {iface} -p tcp --dport 443 -j REDIRECT --to-port {port}"),\n'
            '        ),\n'
            '    ]\n'
            '}'
        )
        new_fw = (
            'pub fn build_firewall_rules(iface: &str, port: u16) -> Vec<IptablesRule> {\n'
            '    let ins = |chain, spec: String| IptablesRule::new("filter", true, chain, &spec);\n'
            '    let nat = |chain, spec: String| IptablesRule::new("nat", false, chain, &spec);\n'
            '    let mut rules = vec![\n'
            '        ins("INPUT", format!("-i {iface} -p udp --dport 67 -j ACCEPT")),\n'
            '        ins("INPUT", format!("-i {iface} -p udp --dport 53 -j ACCEPT")),\n'
            '        ins("INPUT", format!("-i {iface} -p tcp --dport 53 -j ACCEPT")),\n'
            '        ins(\n'
            '            "INPUT",\n'
            '            format!("-i {iface} -p tcp --dport {port} -j ACCEPT"),\n'
            '        ),\n'
            '        ins("INPUT", format!("-i {iface} -p icmp -j ACCEPT")),\n'
            '        ins("OUTPUT", format!("-o {iface} -j ACCEPT")),\n'
            '    ];\n'
            '    // QHEN_OFFLINE_AIRGAP: drop all forwarded traffic in offline mode so Portal cannot reach other host NICs.\n'
            '    if std::env::var_os("QHEN_OFFLINE").is_some() {\n'
            '        rules.extend([\n'
            '            ins("FORWARD", format!("-i {iface} -j DROP")),\n'
            '            ins("FORWARD", format!("-o {iface} -j DROP")),\n'
            '        ]);\n'
            '    } else {\n'
            '        rules.extend([\n'
            '            ins("FORWARD", format!("-i {iface} -j ACCEPT")),\n'
            '            ins(\n'
            '                "FORWARD",\n'
            '                format!("-o {iface} -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT"),\n'
            '            ),\n'
            '            nat(\n'
            '                "POSTROUTING",\n'
            '                format!("-s {AP_SUBNET_CIDR} ! -o {iface} -j MASQUERADE"),\n'
            '            ),\n'
            '            // Inserted after FORWARD ACCEPT so it sits at position 1, blocking QUIC UDP/443.\n'
            '            ins(\n'
            '                "FORWARD",\n'
            '                format!("-i {iface} -p udp --dport 443 -j REJECT --reject-with icmp-port-unreachable"),\n'
            '            ),\n'
            '        ]);\n'
            '    }\n'
            '    rules.extend([\n'
            '        nat(\n'
            '            "PREROUTING",\n'
            '            format!("-i {iface} -p tcp --dport 80 -j REDIRECT --to-port {port}"),\n'
            '        ),\n'
            '        nat(\n'
            '            "PREROUTING",\n'
            '            format!("-i {iface} -p tcp --dport 443 -j REDIRECT --to-port {port}"),\n'
            '        ),\n'
            '    ]);\n'
            '    rules\n'
            '}'
        )
        if old_fw not in ap:
            raise RuntimeError("Upstream ap.rs changed: build_firewall_rules block not found.")
        ap = ap.replace(old_fw, new_fw, 1)
        ap_changed = True

    if "QHEN_OFFLINE_NO_FORWARD" not in ap:
        old_cfg = (
            '    pub fn configure_firewall(&mut self, iface: &str, port: u16) -> Result<()> {\n'
            '        if fs::read_to_string(IP_FORWARD_PATH).is_ok_and(|val| val.trim() == "0") {\n'
            '            self.restore_ip_forward_zero = true;\n'
            '        }\n'
            '        run_cmd_checked("sysctl", &["-qw", "net.ipv4.ip_forward=1"])?;'
        )
        new_cfg = (
            '    pub fn configure_firewall(&mut self, iface: &str, port: u16) -> Result<()> {\n'
            '        // QHEN_OFFLINE_NO_FORWARD: never enable IPv4 forwarding in offline mode.\n'
            '        if std::env::var_os("QHEN_OFFLINE").is_none() {\n'
            '            if fs::read_to_string(IP_FORWARD_PATH).is_ok_and(|val| val.trim() == "0") {\n'
            '                self.restore_ip_forward_zero = true;\n'
            '            }\n'
            '            run_cmd_checked("sysctl", &["-qw", "net.ipv4.ip_forward=1"])?;\n'
            '        }'
        )
        if old_cfg not in ap:
            raise RuntimeError("Upstream ap.rs changed: configure_firewall block not found.")
        ap = ap.replace(old_cfg, new_cfg, 1)
        ap_changed = True

    if ap_changed:
        ap_path.write_text(ap, encoding="utf-8")

    mitm_path = qhen_dir / "host/qhen_serve/src/mitm.rs"
    mitm = mitm_path.read_text(encoding="utf-8")
    mitm_changed = False
    if "QHEN_OFFLINE" not in mitm:
        replacements = [
            (
                '    for host in all_pup_guard_hosts() {\n'
                '        if !hosts.contains(&host) {\n'
                '            hosts.push(host);\n'
                '        }\n'
                '    }\n'
                '    hosts',
                '    for host in all_pup_guard_hosts() {\n'
                '        if !hosts.contains(&host) {\n'
                '            hosts.push(host);\n'
                '        }\n'
                '    }\n'
                '    if std::env::var_os("QHEN_OFFLINE").is_some() {\n'
                '        for host in ["gstatic.com", "google.com", "connectivitycheck.android.com", "playstation.net"] {\n'
                '            if !hosts.contains(&host) {\n'
                '                hosts.push(host);\n'
                '            }\n'
                '        }\n'
                '    }\n'
                '    hosts',
            ),
            (
                'import re\nimport threading',
                'import os\nimport re\nimport threading',
            ),
            (
                'INTERNAL_PREFIXES = ("/_report",)',
                'INTERNAL_PREFIXES = ("/_report",)\nOFFLINE_MODE = bool(os.environ.get("QHEN_OFFLINE"))',
            ),
            (
                '        if ALLOW_HOSTS_RE.match(host_port) or (sni and ALLOW_HOSTS_RE.match(sni)):\n'
                '            return\n'
                '        self.seen_passthrough.add(server.id)',
                '        if ALLOW_HOSTS_RE.match(host_port) or (sni and ALLOW_HOSTS_RE.match(sni)):\n'
                '            return\n'
                '        if OFFLINE_MODE:\n'
                '            data.layer = _DropLayer(data.context)\n'
                '            if server.id not in self.seen_passthrough:\n'
                '                self.seen_passthrough.add(server.id)\n'
                '                target = _format_tls_target(server.address, sni)\n'
                '                if target:\n'
                '                    _notify_async("/__req", f"Offline drop TLS: {{target}}")\n'
                '            return\n'
                '        self.seen_passthrough.add(server.id)',
            ),
            (
                '        if pretty_host == SIGNIN_HOST or raw_host == SIGNIN_HOST:\n'
                '            flow.response = http.Response.make(',
                '        req_path = flow.request.path.split("?", 1)[0].split("#", 1)[0].lower()\n'
                '        if OFFLINE_MODE and (pretty_host == SIGNIN_HOST or raw_host == SIGNIN_HOST):\n'
                '            if req_path.startswith(INTERNAL_PREFIXES) or req_path.endswith((".js", ".mjs", ".wasm", ".json", ".css", ".bin", ".so", ".png", ".webp", ".svg", ".ico", ".txt")) or (flow.request.method in ("GET", "HEAD") and (req_path == "/" or req_path.startswith("/api/authz/v3/oauth/authorize"))):\n'
                '                return\n'
                '        if pretty_host == SIGNIN_HOST or raw_host == SIGNIN_HOST:\n'
                '            flow.response = http.Response.make(',
            ),
            (
                '        path = flow.request.path.split("?", 1)[0].split("#", 1)[0]\n'
                '        lower_path = path.lower()\n'
                '        if lower_path.endswith("/info.json"):',
                '        path = flow.request.path.split("?", 1)[0].split("#", 1)[0]\n'
                '        lower_path = path.lower()\n'
                '        if OFFLINE_MODE:\n'
                '            if lower_path.startswith(INTERNAL_PREFIXES):\n'
                '                return\n'
                '            if (pretty_host == "playstation.com" or pretty_host.endswith(".playstation.com")) and flow.request.method in ("GET", "HEAD"):\n'
                '                return\n'
                '            if lower_path.endswith(("/info.json", ".pup")):\n'
                '                flow.response = http.Response.make(404, b"", {{"Content-Length": "0"}})\n'
                '                _notify_async("/__req", f"Offline 404: {{flow.request.method}} {{flow.request.pretty_url}}")\n'
                '                return\n'
                '            flow.response = http.Response.make(204, b"", {{"Content-Length": "0"}})\n'
                '            _notify_async("/__req", f"Offline 204: {{flow.request.method}} {{flow.request.pretty_url}}")\n'
                '            return\n'
                '        if lower_path.endswith("/info.json"):',
            ),
        ]
        for old, new in replacements:
            if old not in mitm:
                raise RuntimeError(f"Upstream mitm.rs changed: expected block not found: {old[:40]}")
            mitm = mitm.replace(old, new, 1)
        mitm_changed = True

    if "Offline blocked upstream" not in mitm:
        old_disc = (
            '    def server_disconnected(self, data) -> None:\n'
            '        self.seen_passthrough.discard(data.server.id)'
        )
        new_disc = (
            '    def server_connect(self, data) -> None:\n'
            '        if OFFLINE_MODE and data.server.address:\n'
            '            host, port = data.server.address[0], data.server.address[1]\n'
            '            if not (host == "127.0.0.1" and port == {local_port}):\n'
            '                data.server.error = f"Blocked upstream connection in offline mode: {{host}}:{{port}}"\n'
            '                _notify_async("/__req", f"Offline blocked upstream: {{host}}:{{port}}")\n'
            '\n'
            '    def server_disconnected(self, data) -> None:\n'
            '        self.seen_passthrough.discard(data.server.id)'
        )
        if old_disc not in mitm:
            raise RuntimeError("Upstream mitm.rs changed: server_disconnected block not found.")
        mitm = mitm.replace(old_disc, new_disc, 1)
        mitm_changed = True

    if mitm_changed:
        mitm_path.write_text(mitm, encoding="utf-8")


def pick_best_apk_asset(assets, prefer=None, avoid=None):
    apks = [a for a in assets if a.get("name", "").lower().endswith(".apk")]
    if not apks:
        return None
    prefer = [p.lower() for p in (prefer or [])]
    avoid = [a.lower() for a in (avoid or [])]

    def score(asset):
        name = asset.get("name", "").lower()
        s = 0
        for idx, kw in enumerate(prefer):
            if kw in name:
                s += (len(prefer) - idx) * 10
        for kw in avoid:
            if kw in name:
                s -= 25
        return s

    return max(apks, key=score)


def _needs_curl_https(url):
    return str(url).lower().startswith("https://") and not hasattr(urllib.request, "HTTPSHandler")


def _resolve_curl_bin():
    for cand in ("curl.exe", "curl"):
        found = shutil.which(cand)
        if found:
            return found
    for win_curl in (
        "/c/Windows/System32/curl.exe",
        "/cygdrive/c/Windows/System32/curl.exe",
        r"C:\Windows\System32\curl.exe",
    ):
        if os.path.exists(win_curl):
            return win_curl
    return None


def http_get_json(url, headers=None, timeout=20):
    hdrs = {"User-Agent": "PortALL/1.4"}
    if headers:
        hdrs.update(headers)
    if _needs_curl_https(url):
        curl_bin = _resolve_curl_bin()
        if not curl_bin:
            raise RuntimeError("This Python build lacks HTTPS/SSL support and curl was not found.")
        cmd = [curl_bin, "-fsSL", "--max-time", str(timeout)]
        for k, v in hdrs.items():
            cmd.extend(["-H", f"{k}: {v}"])
        cmd.append(url)
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 5)
        if res.returncode != 0:
            raise RuntimeError(res.stderr.strip() or f"curl failed (exit {res.returncode})")
        return json.loads(res.stdout)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_head_content_length(url, timeout=15):
    if _needs_curl_https(url):
        curl_bin = _resolve_curl_bin()
        if not curl_bin:
            return 0
        cmd = [curl_bin, "-fsSIL", "--max-time", str(timeout), "-A", "PortALL/1.4", url]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 5)
        if res.returncode == 0:
            matches = re.findall(r"(?i)^content-length:\s*(\d+)", res.stdout or "", re.M)
            if matches:
                return int(matches[-1])
        return 0
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "PortALL/1.4"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return int(resp.headers.get("Content-Length", "0") or "0")


def fetch_github_apk_info(app):
    repo = app["repo"]
    for endpoint in (
        f"https://api.github.com/repos/{repo}/releases/latest",
        f"https://api.github.com/repos/{repo}/releases?per_page=8",
    ):
        try:
            payload = http_get_json(endpoint, timeout=20)
        except Exception:
            continue
        releases = payload if isinstance(payload, list) else [payload]
        for rel in releases:
            asset = pick_best_apk_asset(rel.get("assets", []), app.get("prefer"), app.get("avoid"))
            if asset:
                return asset, rel.get("tag_name", "")
    return None, ""


class QuietDirectoryHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        return


class PrepCancelled(Exception):
    pass


class UserCancelled(Exception):
    pass


class WizardEngine:
    def __init__(self, no_sudo=False, iface=None):
        self.no_sudo = no_sudo
        self.iface = iface
        self.lock = threading.Lock()
        self.cancel_event = threading.Event()
        self.prep_cancel_event = threading.Event()
        self.unlock_event = threading.Event()
        self.play_protect_event = threading.Event()
        self.unlock_approved = False
        self.qserve_proc = None
        self.native_proxy = None
        self.win_hotspot = None
        self._qserve_used_sudo = False
        self.qserve_drain_thread = None
        self.prep_proc = None
        self._stop_lock = threading.Lock()
        self._saved_wifi_conn = None
        self.worker_thread = None
        self.prep_thread = None
        self.sizes_thread = None
        self.sizes_busy = False
        self.prep_busy = False
        self.prep_tone = "info"
        self.prep_msg = ""
        self.qremotelan_busy = False
        self.reset_state()

    def reset_state(self):
        with self.lock:
            self.status = "idle"
            self.mode = None
            self.started_at = None
            self.ended_at = None
            self.banner = {
                "tone": "info",
                "title": "Ready",
                "message": "Select a mode or tool to begin.",
            }
            self.milestones = []
            self.portal_ip = ""
            self.proxy_addr = ""
            self.use_proxy = False
            self.wifi_info = {"connected_wifi": False, "ssid": "", "security": ""}
            self.adb_serial = ""
            self.usb_adb_mode = False
            self.portal_free_mb = None
            self.live_progress = ""
            self.model = ""
            self.vendor_device = ""
            self.dry_run_ok = False
            self.battery = ""
            self.gsf_id = ""
            self.extra_size_mb = None
            self._prev_screen_timeout = ""
            self.unlock_blocked = False
            self.unlock_block_reasons = []
            self.installed_pkgs = []
            self.exploit_stage = ""
            self.exploit_stage_since = 0.0
            self.ap_iface = ""
            self.portal_wifi_connected = None
            self._ap_sta_seen_once = False
            self._last_sta_poll = 0.0
            self.last_log_file = ""
            self.logs = []

    def adb_cmd(self, *args, usb=None, include_serial=True):
        pmode = detect_platform_mode()
        use_usb = self.usb_adb_mode if usb is None else bool(usb)
        prefer_win = use_usb and (pmode == "wsl2")
        resolved = resolve_adb_bin(prefer_windows=prefer_win, platform_mode=pmode)
        if pmode == "linux" or (pmode == "wsl2" and not prefer_win):
            adb_bin = "adb"
        else:
            adb_bin = resolved or "adb"
        win_bridge = (pmode == "wsl2" or sys.platform in ("cygwin", "msys")) and is_windows_exe(adb_bin)
        conv_args = [to_windows_path(a) if (win_bridge and isinstance(a, pathlib.Path)) else a for a in args]
        if include_serial and self.adb_serial:
            return [adb_bin, "-s", self.adb_serial, *conv_args]
        return [adb_bin, *conv_args]

    def fastboot_cmd(self, *args):
        pmode = detect_platform_mode()
        prefer_win = (pmode == "wsl2")
        resolved = resolve_fastboot_bin(prefer_windows=prefer_win, platform_mode=pmode)
        fb_bin = "fastboot" if pmode == "linux" else (resolved or "fastboot")
        win_bridge = (pmode == "wsl2" or sys.platform in ("cygwin", "msys")) and is_windows_exe(fb_bin)
        conv_args = [to_windows_path(a) if (win_bridge and isinstance(a, pathlib.Path)) else a for a in args]
        return [fb_bin, *conv_args]

    def set_prep(self, busy, msg="", tone="info"):
        with self.lock:
            self.prep_busy = busy
            self.prep_msg = msg
            self.prep_tone = tone

    def cancel_prep(self):
        self.prep_cancel_event.set()
        proc = self.prep_proc
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
        self.set_prep(False, "Preparation cancelled cleanly.", "warn")

    def log(self, msg, level="info"):
        ts = time.strftime("%H:%M:%S")
        with self.lock:
            self.logs.append({"ts": ts, "level": level, "text": msg})
            if len(self.logs) > 800:
                self.logs = self.logs[-800:]

    def set_banner(self, tone, title, message):
        with self.lock:
            self.banner = {"tone": tone, "title": title, "message": message}

    def set_milestone(self, mid, state):
        with self.lock:
            for m in self.milestones:
                if m["id"] == mid:
                    m["state"] = state
                    break

    def fail_active_milestone(self):
        with self.lock:
            for m in self.milestones:
                if m["state"] == "active":
                    m["state"] = "error"

    def _has_ap_stations(self, iface):
        if not iface or not sys.platform.startswith("linux") or not shutil.which("iw"):
            return None
        try:
            proc = subprocess.run(
                ["iw", "dev", iface, "station", "dump"],
                capture_output=True,
                text=True,
                timeout=1.5,
            )
            if proc.returncode != 0:
                return None
            return "Station " in (proc.stdout or "")
        except Exception:
            return None

    def snapshot(self, since=0):
        # Poll Linux AP station association (or Windows Mobile Hotspot ClientCount) every ~2-2.5s while Portal is on Temp Root / Safety Gate
        ap_iface_snap = ""
        win_hs_snap = None
        should_poll_sta = False
        now_ts = time.time()
        with self.lock:
            ap_iface_snap = self.ap_iface
            win_hs_snap = self.win_hotspot if (self.win_hotspot and self.win_hotspot.active) else None
            should_poll_sta = (
                (bool(ap_iface_snap) or win_hs_snap is not None)
                and self.status in ("temp_root_ready", "confirm_unlock")
                and (now_ts - self._last_sta_poll) >= 2.2
            )
            if should_poll_sta:
                self._last_sta_poll = now_ts
        if should_poll_sta:
            has_sta = None
            if ap_iface_snap:
                has_sta = self._has_ap_stations(ap_iface_snap)
            elif win_hs_snap is not None:
                cnt = win_hs_snap.get_client_count()
                if cnt is not None:
                    has_sta = (cnt > 0)
            if has_sta is True:
                with self.lock:
                    self._ap_sta_seen_once = True
                    self.portal_wifi_connected = True
            elif has_sta is False:
                with self.lock:
                    if self._ap_sta_seen_once:
                        self.portal_wifi_connected = False
        with self.lock:
            logs_slice = self.logs[since:] if since <= len(self.logs) else []
            meta = MODE_META.get(self.mode, {})
            if self.started_at:
                end_ts = self.ended_at if self.ended_at is not None else time.time()
                elapsed = max(0, int(end_ts - self.started_at))
            else:
                elapsed = 0
            return {
                "status": self.status,
                "mode": self.mode,
                "mode_title": meta.get("title", ""),
                "mode_estimate": meta.get("estimate", ""),
                "mode_risk": meta.get("risk", ""),
                "mode_tested": meta.get("tested", False),
                "elapsed_sec": elapsed,
                "banner": self.banner,
                "milestones": list(self.milestones),
                "portal_ip": self.portal_ip,
                "proxy_addr": self.proxy_addr,
                "use_proxy": self.use_proxy,
                "wifi_info": dict(self.wifi_info),
                "portal_free_mb": self.portal_free_mb,
                "live_progress": self.live_progress,
                "model": self.model,
                "vendor_device": self.vendor_device,
                "dry_run_ok": self.dry_run_ok,
                "battery": self.battery,
                "gsf_id": self.gsf_id,
                "extra_size_mb": self.extra_size_mb,
                "unlock_blocked": self.unlock_blocked,
                "unlock_block_reasons": list(self.unlock_block_reasons),
                "installed_pkgs": list(self.installed_pkgs),
                "exploit_stage": self.exploit_stage,
                "stage_elapsed_sec": max(0, int(time.time() - self.exploit_stage_since)) if self.exploit_stage_since else 0,
                "portal_wifi_connected": self.portal_wifi_connected,
                "adb_connected": bool(self.adb_serial) and self.status in ("temp_root_ready", "confirm_unlock", "running"),
                "prep_busy": self.prep_busy,
                "prep_msg": self.prep_msg,
                "prep_tone": self.prep_tone,
                "sizes_busy": self.sizes_busy,
                "qremotelan_busy": self.qremotelan_busy,
                "last_log_file": self.last_log_file,
                "logs": logs_slice,
                "log_next": len(self.logs),
            }

    def _is_tcp_port_busy(self, port=8080):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.2)
                return s.connect_ex(("127.0.0.1", int(port))) == 0
        except OSError:
            return False

    def _cleanup_stale_mitm(self, allow_sudo=True):
        if not sys.platform.startswith("linux"):
            return
        subprocess.run(
            ["pkill", "-TERM", "-f", "mitmdump.*--emudhra"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if allow_sudo and not self.no_sudo:
            subprocess.run(
                ["sudo", "-n", "pkill", "-TERM", "-f", "mitmdump.*--emudhra"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    def _ensure_port_8080_free(self):
        if not self._is_tcp_port_busy(8080):
            return
        self.log("Port 8080 is busy; clearing any leftover mitmdump process from an earlier session...", "warn")
        self._cleanup_stale_mitm(allow_sudo=True)
        deadline = time.time() + 2.5
        while time.time() < deadline:
            if not self._is_tcp_port_busy(8080):
                self.log("Cleared stale mitmdump; port 8080 is free.", "ok")
                return
            time.sleep(0.2)
        raise RuntimeError(
            "TCP port 8080 is already in use by another program on this PC. "
            "Close whatever is using port 8080 (check with: sudo ss -tlnp 'sport = :8080') and click Try Again."
        )

    def _save_linux_wifi_profile(self):
        if not sys.platform.startswith("linux") or not shutil.which("nmcli"):
            return
        try:
            r = subprocess.run(
                ["nmcli", "-t", "-f", "NAME,TYPE,DEVICE", "connection", "show", "--active"],
                capture_output=True,
                text=True,
                timeout=3,
            )
            if r.returncode != 0:
                return
            picked = None
            for raw in r.stdout.splitlines():
                parts = raw.split(":")
                if len(parts) < 3:
                    continue
                name, ctype, dev = parts[0].strip(), parts[1].strip(), parts[2].strip()
                if ctype != "802-11-wireless" or not name or not dev:
                    continue
                if name.lower() in (AP_SSID.lower(), "qhen", "qhen-ap"):
                    continue
                if self.iface and dev == self.iface:
                    picked = (name, dev)
                    break
                if picked is None:
                    picked = (name, dev)
            if picked:
                self._saved_wifi_conn = picked
                self.log(f"Saved active Wi-Fi profile '{picked[0]}' ({picked[1]}) for automatic restore after hotspot stops.", "info")
        except Exception:
            pass

    def _restore_linux_wifi_profile(self):
        saved = self._saved_wifi_conn
        self._saved_wifi_conn = None
        if not sys.platform.startswith("linux") or not shutil.which("nmcli"):
            return
        try:
            time.sleep(0.8)
            r = subprocess.run(
                ["nmcli", "-t", "-f", "NAME,TYPE,DEVICE", "connection", "show", "--active"],
                capture_output=True,
                text=True,
                timeout=4,
            )
            active_names = []
            if r.returncode == 0:
                for raw in r.stdout.splitlines():
                    parts = raw.split(":")
                    if len(parts) >= 2 and parts[1].strip() == "802-11-wireless":
                        active_names.append(parts[0].strip())
            # Tear down any leftover PortALL / qhen hotspot profile still active
            for nm in active_names:
                if nm.lower() in (AP_SSID.lower(), "qhen", "qhen-ap"):
                    res = subprocess.run(["nmcli", "connection", "down", nm], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
                    if res.returncode != 0 and not self.no_sudo:
                        subprocess.run(["sudo", "-n", "nmcli", "connection", "down", nm], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
            if not saved:
                return
            conn_name, dev_name = saved
            if conn_name in active_names:
                self.log(f"Regular Wi-Fi restored automatically ({conn_name}).", "ok")
                return
            self.log(f"Reconnecting regular Wi-Fi '{conn_name}' on {dev_name}...", "info")
            up = subprocess.run(
                ["nmcli", "connection", "up", conn_name],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
            )
            if up.returncode != 0 and not self.no_sudo:
                up = subprocess.run(
                    ["sudo", "-n", "nmcli", "connection", "up", conn_name],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=10,
                )
            if up.returncode == 0:
                self.log(f"Regular Wi-Fi restored ({conn_name}).", "ok")
        except Exception:
            pass

    def stop_qserve(self):
        with self._stop_lock:
            nproxy = self.native_proxy
            self.native_proxy = None
            if nproxy is not None:
                self.log("Stopping native offline proxy...", "warn")
                try:
                    nproxy.stop()
                except Exception:
                    pass
            whs = self.win_hotspot
            self.win_hotspot = None
            if whs is not None:
                self.log("Restoring Windows Mobile Hotspot Forwarding and stopping hotspot...", "warn")
                try:
                    whs.stop()
                except Exception:
                    pass
            proc = self.qserve_proc
            used_sudo = self._qserve_used_sudo
            self.qserve_proc = None
            self._qserve_used_sudo = False
            if proc and proc.poll() is None:
                self.log("Stopping qhen_serve...", "warn")
                sent = False
                if used_sudo and not self.no_sudo:
                    # Send ONE clean SIGINT directly to qhen_serve so its own AP teardown completes cleanly
                    r_pk = subprocess.run(
                        ["sudo", "-n", "pkill", "-INT", "-x", "qhen_serve"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    sent = (r_pk.returncode == 0)
                if not sent and (not used_sudo or self.no_sudo):
                    try:
                        proc.send_signal(signal.SIGINT)
                        sent = True
                    except PermissionError:
                        sent = False
                    except OSError:
                        sent = True
                if not sent and not self.no_sudo:
                    subprocess.run(
                        ["sudo", "-n", "kill", "-INT", str(proc.pid)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                try:
                    proc.wait(timeout=7)
                except subprocess.TimeoutExpired:
                    if used_sudo and not self.no_sudo:
                        subprocess.run(
                            ["sudo", "-n", "kill", "-INT", str(proc.pid)],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                        )
                        try:
                            proc.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            pass
            if sys.platform.startswith("linux") and self._is_tcp_port_busy(8080):
                self._cleanup_stale_mitm(allow_sudo=(used_sudo or not self.no_sudo))
            if used_sudo and sys.platform.startswith("linux"):
                self._restore_linux_wifi_profile()

    def _cancel_banner_msg(self):
        if self.mode == "safe_update_600":
            if self.use_proxy:
                return "Safe 6.0.0 update proxy stopped cleanly. Once your Portal is on 6.0.0, proceed to Temporary Root or Permanent Unlock."
            return "Safe 6.0.0 update hotspot stopped cleanly. Once your Portal is on 6.0.0, proceed to Temporary Root or Permanent Unlock."
        if self.mode in ("temp_root", "unlock"):
            if self.use_proxy:
                return "Q-HEN LAN proxy stopped cleanly. Clear the Portal proxy setting or power off the Portal."
            return "Q-HEN hotspot stopped cleanly. If your home Wi-Fi is saved on the Portal, power off the Portal first before walking away."
        return "Operation cancelled cleanly."

    def stop_all(self, custom_msg=None):
        with self.lock:
            was_tr_ready = (self.status == "temp_root_ready")
            was_portal_off = (self.portal_wifi_connected is False)
            was_proxy = bool(self.use_proxy)
        self.cancel_event.set()
        self.unlock_approved = False
        self.unlock_event.set()
        self.play_protect_event.set()
        self.stop_qserve()
        already_stopped = False
        with self.lock:
            already_stopped = (self.status in ("stopped", "done"))
            self.live_progress = ""
            self.exploit_stage = ""
            self.exploit_stage_since = 0.0
            self.ap_iface = ""
            self.portal_wifi_connected = None
            self._ap_sta_seen_once = False
            if self.started_at and self.ended_at is None:
                self.ended_at = time.time()
            if was_tr_ready and not custom_msg:
                self.status = "done"
                if was_portal_off and not was_proxy:
                    done_msg = "Portal powered off, hotspot stopped, and your regular Wi-Fi is restored."
                elif was_proxy:
                    done_msg = "Temporary Root proxy stopped cleanly. Remember to power off your Portal or clear its proxy setting."
                else:
                    done_msg = "Hotspot stopped cleanly and your regular Wi-Fi is restored. Remember to power off your Portal if your home Wi-Fi is saved on it."
                self.banner = {
                    "tone": "success",
                    "title": "Session Finished Cleanly!",
                    "message": done_msg,
                }
            else:
                self.status = "stopped"
                self.banner = {
                    "tone": "warn",
                    "title": "Stopped Safely" if custom_msg else "Cancelled by User",
                    "message": custom_msg or self._cancel_banner_msg(),
                }
        if not already_stopped:
            if was_tr_ready and not custom_msg:
                self.log("Temporary Root session finished cleanly.", "ok")
            else:
                self.log(custom_msg or "Session cancelled cleanly by user.", "warn")

    def run_cmd(self, cmd, cwd=None, stream=True, check=True, quiet=False, env=None):
        if not quiet:
            self.log(f"$ {' '.join(str(c) for c in cmd)}", "cmd")
        full_env = os.environ.copy()
        full_env.update(adb_env_for_cmd(cmd))
        if env:
            full_env.update(env)
        proc = subprocess.Popen(
            [str(c) for c in cmd],
            cwd=str(cwd) if cwd else None,
            env=full_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=0,
        )
        out_lines = []
        buf = bytearray()
        assert proc.stdout is not None
        chunk_q = queue.Queue()
        last_pct_milestone = -1

        def _reader():
            try:
                while True:
                    data = proc.stdout.read(4096)
                    if not data:
                        break
                    chunk_q.put(data)
            except OSError:
                pass
            finally:
                chunk_q.put(None)

        reader_t = threading.Thread(target=_reader, daemon=True)
        reader_t.start()

        def handle_segment(seg_text, is_cr):
            nonlocal last_pct_milestone
            text = seg_text.strip()
            if not text:
                return
            if not stream:
                out_lines.append(text)
                return
            is_progress = is_cr or bool(re.search(r"(\[=*>*\s*\]|\b\d{1,3}(?:\.\d+)?%\s)", text))
            if is_progress:
                with self.lock:
                    self.live_progress = text
                m_pct = re.search(r"(\d{1,3})(?:\.\d+)?%", text)
                if m_pct:
                    pct = int(m_pct.group(1))
                    milestone = (pct // 25) * 25
                    if milestone > last_pct_milestone and milestone in (25, 50, 75, 100):
                        last_pct_milestone = milestone
                        self.log(text, "live")
            else:
                out_lines.append(text)
                self.log(text, "live")

        exited_at = None
        try:
            while True:
                if self.cancel_event.is_set():
                    proc.terminate()
                    raise UserCancelled()
                try:
                    chunk = chunk_q.get(timeout=0.25)
                except queue.Empty:
                    if proc.poll() is not None:
                        if not reader_t.is_alive():
                            break
                        if exited_at is None:
                            exited_at = time.monotonic()
                        elif (time.monotonic() - exited_at) >= 0.6:
                            break
                    continue
                if chunk is None:
                    break
                buf.extend(chunk)
                while True:
                    idx_r = buf.find(b"\r")
                    idx_n = buf.find(b"\n")
                    if idx_r == -1 and idx_n == -1:
                        break
                    if idx_r != -1 and (idx_n == -1 or idx_r < idx_n):
                        seg = bytes(buf[:idx_r]).decode("utf-8", errors="replace")
                        del buf[:idx_r + 1]
                        if buf.startswith(b"\n"):
                            del buf[:1]
                            handle_segment(seg, False)
                        else:
                            handle_segment(seg, True)
                    else:
                        seg = bytes(buf[:idx_n]).decode("utf-8", errors="replace")
                        del buf[:idx_n + 1]
                        handle_segment(seg, False)
            if buf:
                handle_segment(bytes(buf).decode("utf-8", errors="replace"), False)
            rc = proc.wait()
        finally:
            with self.lock:
                self.live_progress = ""
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.stdout.close()
            except OSError:
                pass
            reader_t.join(timeout=1.0)

        if self.cancel_event.is_set():
            raise UserCancelled()
        if check and rc != 0:
            raise RuntimeError(f"Command failed (exit {rc}): {' '.join(str(c) for c in cmd)}")
        return rc, "\n".join(out_lines)

    def _run_prep_cmd(self, cmd, cwd=None, env=None, label=""):
        if self.prep_cancel_event.is_set():
            raise PrepCancelled()
        if label:
            self.set_prep(True, label, "info")
        full_env = os.environ.copy()
        if env:
            full_env.update(env)
        proc = subprocess.Popen(
            [str(c) for c in cmd],
            cwd=str(cwd) if cwd else None,
            env=full_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        )
        self.prep_proc = proc
        last_lines = []
        try:
            assert proc.stdout is not None
            for raw in proc.stdout:
                if self.prep_cancel_event.is_set():
                    proc.terminate()
                    raise PrepCancelled()
                line = raw.strip()
                if line:
                    last_lines.append(line)
                    if len(last_lines) > 6:
                        last_lines = last_lines[-6:]
                    if label:
                        self.set_prep(True, f"{label}: {line[:80]}", "info")
            rc = proc.wait()
            if self.prep_cancel_event.is_set():
                raise PrepCancelled()
            if rc != 0:
                tail = " | ".join(last_lines[-2:])
                raise RuntimeError(f"{label or cmd[0]} failed (exit {rc}): {tail}")
        finally:
            self.prep_proc = None
            if proc.stdout is not None:
                try:
                    proc.stdout.close()
                except OSError:
                    pass

    def _fetch_qhen_prebuilt_binaries(self, release_base=None):
        base = (release_base or QHEN_RELEASE_BASE).rstrip("/")
        last_404 = None
        for idx, (archive_name, sha_name) in enumerate(QHEN_ARCHIVE_CANDIDATES):
            archive_path = WORK_DIR / archive_name
            sha_path = WORK_DIR / sha_name
            try:
                try:
                    self._download_file(
                        f"{base}/{archive_name}",
                        archive_path,
                        label=f"official Q-HEN prebuilt binaries ({archive_name})",
                        check_prep_cancel=True,
                    )
                except urllib.error.HTTPError as exc:
                    if exc.code == 404 and idx + 1 < len(QHEN_ARCHIVE_CANDIDATES):
                        last_404 = exc
                        continue
                    raise
                self._download_file(
                    f"{base}/{sha_name}",
                    sha_path,
                    label=f"Q-HEN SHA-256 checksum ({sha_name})",
                    check_prep_cancel=True,
                    min_bytes=64,
                )
                sha_parts = sha_path.read_text(encoding="utf-8").strip().split()
                expected_sha = sha_parts[0].lower() if sha_parts else ""
                if len(expected_sha) != 64 or any(c not in "0123456789abcdef" for c in expected_sha):
                    raise RuntimeError(
                        f"Downloaded {sha_name} does not contain a valid SHA-256 digest."
                    )
                actual_sha = hashlib.sha256(archive_path.read_bytes()).hexdigest().lower()
                if expected_sha != actual_sha:
                    raise RuntimeError(f"{archive_name} SHA-256 mismatch ({actual_sha} != {expected_sha}).")
                self.set_prep(True, f"Extracting verified {archive_name} binaries into build/...", "info")
                extract_qhen_archive(archive_path, QHEN_DIR)
                return archive_name
            finally:
                archive_path.unlink(missing_ok=True)
                sha_path.unlink(missing_ok=True)
        if last_404 is not None:
            raise last_404
        raise RuntimeError("Failed to download official Q-HEN prebuilt binaries.")

    def _download_file(self, url, dest, label=None, check_prep_cancel=False, min_bytes=10_000):
        dest = pathlib.Path(dest)
        tmp = dest.with_suffix(dest.suffix + ".part")
        try:
            if _needs_curl_https(url):
                curl_bin = _resolve_curl_bin()
                if not curl_bin:
                    raise RuntimeError("This Python build lacks HTTPS/SSL support and curl was not found.")
                out_arg = (
                    to_windows_path(tmp)
                    if (is_windows_exe(curl_bin) and sys.platform in ("cygwin", "msys"))
                    else str(tmp)
                )
                if label:
                    self.set_prep(True, f"Downloading {label} via curl...", "info")
                proc = subprocess.Popen(
                    [curl_bin, "-fSL", "-A", "PortALL/1.4", "-o", out_arg, url],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                last_report = 0.0
                while proc.poll() is None:
                    if check_prep_cancel and self.prep_cancel_event.is_set():
                        proc.terminate()
                        raise PrepCancelled()
                    if not check_prep_cancel and self.cancel_event.is_set():
                        proc.terminate()
                        raise UserCancelled()
                    now = time.time()
                    if label and tmp.is_file() and (now - last_report) >= 0.45:
                        last_report = now
                        mb = tmp.stat().st_size / (1024 * 1024)
                        self.set_prep(True, f"Downloading {label}: {mb:.1f} MB", "info")
                    time.sleep(0.2)
                err_txt = (proc.stderr.read() or "").strip() if proc.stderr else ""
                if proc.returncode != 0:
                    raise RuntimeError(f"curl download failed (exit {proc.returncode}): {err_txt or url}")
            else:
                req = urllib.request.Request(url, headers={"User-Agent": "PortALL/1.4"})
                with urllib.request.urlopen(req, timeout=60) as resp, tmp.open("wb") as out:
                    total = int(resp.headers.get("Content-Length", "0") or "0")
                    downloaded = 0
                    last_report = 0.0
                    while True:
                        if check_prep_cancel and self.prep_cancel_event.is_set():
                            raise PrepCancelled()
                        if not check_prep_cancel and self.cancel_event.is_set():
                            raise UserCancelled()
                        chunk = resp.read(1024 * 128)
                        if not chunk:
                            break
                        out.write(chunk)
                        downloaded += len(chunk)
                        now = time.time()
                        if label and (now - last_report) >= 0.35:
                            last_report = now
                            mb = downloaded / (1024 * 1024)
                            if total > 0:
                                tot_mb = total / (1024 * 1024)
                                pct = int((downloaded * 100) / total)
                                self.set_prep(True, f"Downloading {label}: {pct}% ({mb:.0f} / {tot_mb:.0f} MB)", "info")
                            else:
                                self.set_prep(True, f"Downloading {label}: {mb:.1f} MB", "info")
        except Exception:
            tmp.unlink(missing_ok=True)
            raise

        if not tmp.is_file() or tmp.stat().st_size < min_bytes:
            tmp.unlink(missing_ok=True)
            raise RuntimeError(f"Downloaded file {dest.name} looks too small or corrupted.")
        tmp.replace(dest)
        return dest

    def cache_catalog_app(self, app_id, force=False, report_prep=False):
        if app_id not in CATALOG_BY_ID:
            raise RuntimeError(f"Unknown app id: {app_id}")
        app = CATALOG_BY_ID[app_id]
        APK_DIR.mkdir(parents=True, exist_ok=True)

        if not force:
            files = find_cached_files()
            existing = next((c["cached_file"] for c in files["catalog"] if c["id"] == app_id), None)
            if existing:
                p = APK_DIR / existing
                save_apk_meta_entry(app_id, p.stat().st_size / (1024 * 1024))
                self.log(f"Using cached {app['name']}: {existing}", "ok")
                return p

        if app["source"] == "direct":
            dest = APK_DIR / app["filename"]
            self.log(f"Downloading {app['name']} from official server...", "info")
            self._download_file(app["url"], dest, label=app["name"] if report_prep else None, check_prep_cancel=report_prep)
            save_apk_meta_entry(app_id, dest.stat().st_size / (1024 * 1024))
            self.log(f"Cached {dest.name}", "ok")
            return dest

        repo = app["repo"]
        if report_prep:
            if self.prep_cancel_event.is_set():
                raise PrepCancelled()
            self.set_prep(True, f"Fetching official GitHub release for {app['name']} ({repo})...", "info")
        self.log(f"Checking official GitHub releases for {app['name']} ({repo})...", "info")
        asset, tag = fetch_github_apk_info(app)
        if not asset:
            raise RuntimeError(
                f"No .apk release asset found for {app['name']} ({repo}). "
                "Drop it manually into apks/ if needed."
            )

        raw_name = asset["name"]
        prefix = app.get("prefix", "")
        fname = raw_name if (not prefix or app["match"] in raw_name.lower()) else (prefix + raw_name)
        dest = APK_DIR / fname
        self.log(f"Downloading {fname} from GitHub Releases...", "info")
        self._download_file(asset["browser_download_url"], dest, label=app["name"] if report_prep else None, check_prep_cancel=report_prep)
        save_apk_meta_entry(app_id, dest.stat().st_size / (1024 * 1024), tag=tag, mark_cached=True)
        self.log(f"Cached {dest.name} in {APK_DIR}", "ok")
        return dest

    def start_refresh_sizes_async(self, silent=False):
        if silent:
            with self.lock:
                if self.sizes_busy:
                    return
                self.sizes_busy = True

            def _silent_job():
                try:
                    for app in FREE_APP_CATALOG:
                        if app["source"] == "direct":
                            try:
                                cl = http_head_content_length(app["url"], timeout=10)
                                if cl > 0:
                                    save_apk_meta_entry(app["id"], cl / (1024 * 1024))
                            except Exception:
                                pass
                        else:
                            asset, tag = fetch_github_apk_info(app)
                            if asset and asset.get("size"):
                                save_apk_meta_entry(app["id"], asset["size"] / (1024 * 1024), tag=tag)
                finally:
                    with self.lock:
                        self.sizes_busy = False

            self.sizes_thread = threading.Thread(target=_silent_job, daemon=True)
            self.sizes_thread.start()
            return

        with self.lock:
            if self.prep_busy:
                raise RuntimeError("A task is already running. Click Cancel first.")
            self.prep_cancel_event.clear()
            self.prep_busy = True
            self.prep_tone = "info"
            self.prep_msg = "Checking latest APK sizes from GitHub Releases..."

        def _job():
            updated = 0
            try:
                for app in FREE_APP_CATALOG:
                    if self.prep_cancel_event.is_set():
                        raise PrepCancelled()
                    self.set_prep(True, f"Checking live size for {app['name']}...", "info")
                    if app["source"] == "direct":
                        try:
                            cl = http_head_content_length(app["url"], timeout=15)
                            if cl > 0:
                                save_apk_meta_entry(app["id"], cl / (1024 * 1024))
                                updated += 1
                        except Exception:
                            pass
                    else:
                        asset, tag = fetch_github_apk_info(app)
                        if asset and asset.get("size"):
                            save_apk_meta_entry(app["id"], asset["size"] / (1024 * 1024), tag=tag)
                            updated += 1
                self.set_prep(False, f"Updated exact latest release sizes for {updated}/{len(FREE_APP_CATALOG)} apps.", "ok")
            except PrepCancelled:
                self.set_prep(False, "Size check cancelled.", "warn")
            except Exception as exc:
                self.set_prep(False, f"Size check failed: {exc}", "error")

        self.prep_thread = threading.Thread(target=_job, daemon=True)
        self.prep_thread.start()

    def _install_platform_tools(self, target_os, dest_dir, url=None):
        dl_url = url or PLATFORM_TOOLS_URLS.get(target_os)
        if not dl_url:
            raise RuntimeError(f"No Platform-Tools URL configured for {target_os}.")
        zip_dest = WORK_DIR / f"platform-tools-{target_os}.zip"
        try:
            self._download_file(
                dl_url,
                zip_dest,
                label=f"Google Android Platform-Tools ({target_os})",
                check_prep_cancel=True,
                min_bytes=100_000 if url is None else 100,
            )
            self.set_prep(True, f"Extracting Platform-Tools ({target_os})...", "info")
            extract_platform_tools_zip(zip_dest, dest_dir)
        finally:
            zip_dest.unlink(missing_ok=True)

    def _install_native_mitmproxy(self, pmode, url=None):
        if url:
            dl_url = url
        elif pmode == "windows":
            dl_url = MITMPROXY_URLS["windows"]
        elif pmode == "macos":
            arch = (platform.machine() or "").lower()
            dl_url = MITMPROXY_URLS["macos_arm64"] if ("arm" in arch or "aarch64" in arch) else MITMPROXY_URLS["macos_x86_64"]
        else:
            dl_url = MITMPROXY_URLS["linux"]
        ext = ".zip" if dl_url.endswith(".zip") else ".tar.gz"
        arch_dest = WORK_DIR / f"mitmproxy-{MITMPROXY_VERSION}-{pmode}{ext}"
        try:
            self._download_file(
                dl_url,
                arch_dest,
                label=f"mitmproxy {MITMPROXY_VERSION} ({pmode})",
                check_prep_cancel=True,
                min_bytes=100_000 if url is None else 100,
            )
            self.set_prep(True, f"Extracting mitmproxy {MITMPROXY_VERSION}...", "info")
            extract_archive_safe(
                arch_dest,
                MITMPROXY_DIR,
                strip_top_dir=False,
                exec_names=("mitmdump", "mitmproxy", "mitmweb", "mitmdump.exe"),
            )
        finally:
            arch_dest.unlink(missing_ok=True)

    def _install_exploit_zip(self, url=None):
        dl_url = url or EXPLOIT_ZIP_URL
        exploit_dir = QHEN_DIR / "psportal-6.0.0-root"
        zip_dest = WORK_DIR / "psportal-6.0.0-root.zip"
        try:
            self._download_file(
                dl_url,
                zip_dest,
                label="milh0usec/psportal-6.0.0-root",
                check_prep_cancel=True,
                min_bytes=10_000 if url is None else 100,
            )
            self.set_prep(True, "Extracting browser exploit files (psportal-6.0.0-root)...", "info")
            QHEN_DIR.mkdir(parents=True, exist_ok=True)
            if exploit_dir.exists():
                shutil.rmtree(exploit_dir, ignore_errors=True)
            extract_archive_safe(zip_dest, exploit_dir, strip_top_dir=True)
        finally:
            zip_dest.unlink(missing_ok=True)

    def start_first_time_setup_async(self):
        pmode = detect_platform_mode()
        with self.lock:
            if self.prep_busy:
                raise RuntimeError("A setup/download task is already running. Click Cancel first.")
            self.prep_cancel_event.clear()
            self.prep_busy = True
            self.prep_tone = "info"
            if pmode in ("windows", "macos"):
                self.prep_msg = f"Starting first-time {pmode.capitalize()} setup (Platform-Tools, mitmproxy, Temporary Root exploit)..."
            elif pmode == "wsl2":
                self.prep_msg = "Starting first-time WSL2 setup (Linux + Windows USB Platform-Tools)..."
            else:
                self.prep_msg = "Starting first-time Linux setup..."

        def _job():
            try:
                WORK_DIR.mkdir(parents=True, exist_ok=True)
                CACHE_DIR.mkdir(parents=True, exist_ok=True)
                APK_DIR.mkdir(parents=True, exist_ok=True)

                if pmode in ("windows", "macos"):
                    if not (resolve_adb_bin(platform_mode=pmode) and resolve_fastboot_bin(platform_mode=pmode)):
                        self._install_platform_tools(pmode, PLATFORM_TOOLS_DIR)
                    if not (resolve_adb_bin(platform_mode=pmode) and resolve_fastboot_bin(platform_mode=pmode)):
                        raise RuntimeError("Platform-Tools extracted, but adb or fastboot was not found.")
                    if not check_mitmproxy_emudhra(platform_mode=pmode):
                        self._install_native_mitmproxy(pmode)
                    if not check_mitmproxy_emudhra(platform_mode=pmode):
                        raise RuntimeError(f"mitmproxy {MITMPROXY_VERSION} extracted, but mitmdump --emudhra was not detected.")
                    exploit_dir = QHEN_DIR / "psportal-6.0.0-root"
                    if not (exploit_dir / "tools/build_and_flash.py").is_file():
                        self._install_exploit_zip()
                    self.set_prep(
                        False,
                        f"First-time {pmode.capitalize()} setup complete! Temporary Root and USB tools (Install Apps, Play Protect, Extra Storage) are ready.",
                        "ok",
                    )
                    return

                needed = []
                pkg_specs = [
                    ("git", "git"),
                    ("curl", "curl"),
                    ("adb", "adb"),
                    ("fastboot", "fastboot"),
                    ("resize2fs", "e2fsprogs"),
                    ("losetup", "util-linux"),
                    ("cc", "build-essential"),
                ]
                if pmode == "linux":
                    pkg_specs.extend([
                        ("iw", "iw"),
                        ("dnsmasq", "dnsmasq-base"),
                        ("nmcli", "network-manager"),
                        ("iptables", "iptables"),
                    ])
                for bin_name, pkg in pkg_specs:
                    if not has_host_bin(bin_name) and pkg not in needed:
                        needed.append(pkg)
                if importlib.util.find_spec("ensurepip") is None and "python3-venv" not in needed:
                    needed.append("python3-venv")

                if needed:
                    if self.no_sudo:
                        raise RuntimeError(
                            f"Missing Linux packages ({', '.join(needed)}). Restart without --no-sudo to auto-install them."
                        )
                    if not shutil.which("apt-get"):
                        raise RuntimeError(f"Please install manually using your distro package manager: {', '.join(needed)}")
                    if any(p in needed for p in ("adb", "fastboot")) and shutil.which("add-apt-repository"):
                        probe = subprocess.run(["apt-cache", "show", "adb"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        if probe.returncode != 0:
                            self._run_prep_cmd(
                                ["sudo", "-n", "add-apt-repository", "-y", "universe"],
                                label="Enabling Ubuntu universe repository (for adb/fastboot)",
                            )
                    self._run_prep_cmd(["sudo", "-n", "apt-get", "update"], label="Updating apt package list")
                    self._run_prep_cmd(
                        ["sudo", "-n", "apt-get", "install", "-y", *needed],
                        label=f"Installing Linux packages ({', '.join(needed)})",
                    )

                if not check_mitmproxy_emudhra():
                    if self.no_sudo:
                        raise RuntimeError(
                            f"Missing mitmproxy {MITMPROXY_VERSION}+ (--emudhra support). Restart without --no-sudo to install it."
                        )
                    arch = os.uname().machine
                    if arch != "x86_64":
                        raise RuntimeError(
                            f"mitmproxy {MITMPROXY_VERSION}+ with --emudhra is required; please install it manually for {arch}."
                        )
                    tar_dest = WORK_DIR / f"mitmproxy-{MITMPROXY_VERSION}-linux-x86_64.tar.gz"
                    try:
                        self._download_file(
                            MITMPROXY_TAR_URL,
                            tar_dest,
                            label=f"mitmproxy {MITMPROXY_VERSION} (--emudhra)",
                            check_prep_cancel=True,
                        )
                        self._run_prep_cmd(
                            ["sudo", "-n", "tar", "-xzf", str(tar_dest), "-C", "/usr/bin"],
                            label=f"Installing mitmproxy {MITMPROXY_VERSION} into /usr/bin",
                        )
                    finally:
                        tar_dest.unlink(missing_ok=True)
                    if not check_mitmproxy_emudhra():
                        raise RuntimeError("mitmdump was installed, but --emudhra support was not detected.")

                if not QHEN_DIR.is_dir():
                    self._run_prep_cmd(
                        ["git", "clone", "https://github.com/TheOfficialFloW/Q-HEN", str(QHEN_DIR)],
                        label="Cloning TheOfficialFloW/Q-HEN",
                    )

                exploit_dir = QHEN_DIR / "psportal-6.0.0-root"
                if not exploit_dir.is_dir():
                    self._run_prep_cmd(
                        ["git", "clone", "https://github.com/milh0usec/psportal-6.0.0-root", str(exploit_dir)],
                        label="Cloning milh0usec/psportal-6.0.0-root",
                    )

                # Fast Live-USB-friendly path: fetch prebuilt upstream release binaries (SHA-256 verified)
                # so we only have to compile qhen_serve with the offline air-gap patch (~10s instead of 6+ GB Docker).
                missing_core = any(
                    resolve_qhen_bin(name) is None
                    for name in ("qhen_ota_build", "qhen_pup_decrypt", "qhen_unlock")
                )
                if missing_core:
                    self._fetch_qhen_prebuilt_binaries()

                self.set_prep(True, "Applying hardened offline AP patch to qhen_serve (ap.rs & mitm.rs)...", "info")
                apply_offline_patch_to_qhen(QHEN_DIR)
                self._build_offline_qhen_serve(force=False)

                if pmode == "wsl2":
                    win_adb = resolve_adb_bin(prefer_windows=True, platform_mode="wsl2")
                    win_fb = resolve_fastboot_bin(prefer_windows=True, platform_mode="wsl2")
                    if not (win_adb and is_windows_exe(win_adb) and win_fb and is_windows_exe(win_fb)):
                        self._install_platform_tools("windows", WIN_PLATFORM_TOOLS_DIR)

                if pmode == "wsl2":
                    self.set_prep(False, "First-time WSL2 setup complete! Next, click '2. Prepare Offline Cache' for offline Android 15 files.", "ok")
                else:
                    self.set_prep(False, "First-time Linux setup complete! Next, click '2. Prepare Offline Cache' for offline Android 15 files.", "ok")
            except PrepCancelled:
                self.set_prep(False, "Setup cancelled cleanly.", "warn")
            except Exception as exc:
                self.set_prep(False, f"Setup failed: {exc}", "error")

        self.prep_thread = threading.Thread(target=_job, daemon=True)
        self.prep_thread.start()

    def _build_offline_qhen_serve(self, force=False):
        qserve_bin = resolve_qhen_bin("qhen_serve")
        qbytes = qserve_bin.read_bytes() if qserve_bin else b""
        needs_build = force or (not qserve_bin) or (b"QHEN_OFFLINE" not in qbytes) or (b"Offline blocked upstream" not in qbytes)
        if not needs_build:
            return
        cargo_bin = find_modern_cargo()
        if not cargo_bin:
            rustup_sh = WORK_DIR / "rustup-init.sh"
            try:
                self._download_file(
                    "https://sh.rustup.rs",
                    rustup_sh,
                    label="Rust 1.85+ installer (rustup)",
                    check_prep_cancel=True,
                    min_bytes=1_000,
                )
                self._run_prep_cmd(
                    [
                        "sh",
                        str(rustup_sh),
                        "-y",
                        "--profile",
                        "minimal",
                        "--default-toolchain",
                        "stable",
                        "--no-modify-path",
                    ],
                    label="Installing minimal Rust stable toolchain (~30–60s)",
                )
            finally:
                rustup_sh.unlink(missing_ok=True)
            cargo_bin = find_modern_cargo()

        built_fast = False
        if cargo_bin:
            cargo_dir = str(pathlib.Path(cargo_bin).parent)
            cargo_env = {"PATH": f"{cargo_dir}:{os.environ.get('PATH', '')}"}
            try:
                self._run_prep_cmd(
                    [cargo_bin, "build", "--release", "-p", "qhen_serve"],
                    cwd=QHEN_DIR,
                    env=cargo_env,
                    label="Building offline-patched qhen_serve (~15–45s)",
                )
                rel_bin = QHEN_DIR / "target/release/qhen_serve"
                if rel_bin.is_file():
                    dst_bin = QHEN_DIR / "build/host/qhen_serve"
                    dst_bin.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(rel_bin, dst_bin)
                    dst_bin.chmod(0o755)
                    shutil.rmtree(QHEN_DIR / "target", ignore_errors=True)
                    built_fast = True
            except PrepCancelled:
                raise
            except Exception as cargo_exc:
                if not shutil.which("docker"):
                    raise RuntimeError(f"Building qhen_serve with cargo failed: {cargo_exc}")

        if not built_fast:
            docker_cmd = ["docker"]
            if subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
                if self.no_sudo:
                    raise RuntimeError("Docker requires sudo. Restart PortALL without --no-sudo to build Q-HEN.")
                docker_cmd = ["sudo", "-n", "docker"]
            self._run_prep_cmd(
                [*docker_cmd, "build", "--target", "export", "-o", ".", "."],
                cwd=QHEN_DIR,
                env={"DOCKER_BUILDKIT": "1"},
                label="Compiling Q-HEN binaries in Docker (~5–10 min fallback)",
            )

    def _update_upstream_repos(self, release_base=None):
        if not QHEN_DIR.is_dir():
            raise RuntimeError("Q-HEN is not set up yet. Click '1. First-Time Linux Setup' first.")

        if (QHEN_DIR / ".git").exists():
            # Restore only PortALL's local air-gap edits so git pull --ff-only stays clean.
            self._run_prep_cmd(
                ["git", "checkout", "--", "host/qhen_serve/src/ap.rs", "host/qhen_serve/src/mitm.rs"],
                cwd=QHEN_DIR,
                label="Resetting local air-gap patch before pulling Q-HEN",
            )
            self._run_prep_cmd(
                ["git", "pull", "--ff-only"],
                cwd=QHEN_DIR,
                label="Updating TheOfficialFloW/Q-HEN",
            )

        exploit_dir = QHEN_DIR / "psportal-6.0.0-root"
        if (exploit_dir / ".git").exists():
            self._run_prep_cmd(
                ["git", "pull", "--ff-only"],
                cwd=exploit_dir,
                label="Updating milh0usec/psportal-6.0.0-root",
            )
        elif not exploit_dir.is_dir():
            self._run_prep_cmd(
                ["git", "clone", "https://github.com/milh0usec/psportal-6.0.0-root", str(exploit_dir)],
                label="Cloning milh0usec/psportal-6.0.0-root",
            )

        self._fetch_qhen_prebuilt_binaries(release_base=release_base)
        self.set_prep(True, "Re-applying hardened offline AP patch to qhen_serve (ap.rs & mitm.rs)...", "info")
        apply_offline_patch_to_qhen(QHEN_DIR)
        self._build_offline_qhen_serve(force=True)

        def _short_sha(repo_dir):
            try:
                out = subprocess.check_output(
                    ["git", "rev-parse", "--short", "HEAD"],
                    cwd=str(repo_dir),
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=5,
                ).strip()
                return out
            except Exception:
                return ""

        q_sha = _short_sha(QHEN_DIR)
        e_sha = _short_sha(exploit_dir)
        parts = []
        if q_sha:
            parts.append(f"Q-HEN {q_sha}")
        if e_sha:
            parts.append(f"exploit {e_sha}")
        summary = " • ".join(parts) if parts else "Q-HEN & exploit"
        save_ui_meta_key("upstream_updated_at", time.strftime("%Y-%m-%d %H:%M"))
        return summary

    def start_update_upstream_async(self):
        with self.lock:
            if self.prep_busy:
                raise RuntimeError("A setup/download task is already running. Click Cancel first.")
            self.prep_cancel_event.clear()
            self.prep_busy = True
            self.prep_tone = "info"
            self.prep_msg = "Updating upstream Q-HEN & exploit repos..."

        def _job():
            try:
                summary = self._update_upstream_repos()
                self.set_prep(
                    False,
                    f"Upstream updated ({summary})! Offline patch re-applied and qhen_serve rebuilt. Your cached firmware/APKs were untouched.",
                    "ok",
                )
            except PrepCancelled:
                self.set_prep(False, "Upstream update cancelled cleanly.", "warn")
            except Exception as exc:
                self.set_prep(False, f"Upstream update failed: {exc}", "error")

        self.prep_thread = threading.Thread(target=_job, daemon=True)
        self.prep_thread.start()

    def _cache_qremotelan(self, release_api_url=None, skip_venv=False):
        WORK_DIR.mkdir(parents=True, exist_ok=True)
        api_url = release_api_url or QREMOTELAN_RELEASE_API
        self.set_prep(True, "Checking latest hydraxis0/qRemoteLan release...", "info")
        rel = http_get_json(api_url, headers={"Accept": "application/vnd.github+json"}, timeout=20)
        tag = (rel.get("tag_name") or "").strip()
        assets = rel.get("assets") or []
        zip_asset = next(
            (a for a in assets if a.get("name", "").lower().endswith(".zip") and "qremotelan" in a.get("name", "").lower()),
            None,
        ) or next((a for a in assets if a.get("name", "").lower().endswith(".zip")), None)
        sha_asset = next(
            (a for a in assets if "sha256" in a.get("name", "").lower()),
            None,
        )
        if not zip_asset or not sha_asset:
            raise RuntimeError("Could not find qRemoteLan release zip and SHA256SUMS.txt on GitHub.")

        zip_name = pathlib.Path(zip_asset["name"]).name
        sha_name = pathlib.Path(sha_asset["name"]).name
        zip_tmp = WORK_DIR / zip_name
        sha_tmp = WORK_DIR / sha_name
        prev_tag = QREMOTELAN_META.read_text(encoding="utf-8").strip() if QREMOTELAN_META.is_file() else ""
        try:
            self._download_file(
                zip_asset["browser_download_url"],
                zip_tmp,
                label=f"qRemoteLan {tag or zip_name}",
                check_prep_cancel=True,
                min_bytes=10_000,
            )
            self._download_file(
                sha_asset["browser_download_url"],
                sha_tmp,
                label=f"qRemoteLan checksum ({sha_name})",
                check_prep_cancel=True,
                min_bytes=64,
            )
            expected_sha = ""
            lines = [ln.strip() for ln in sha_tmp.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
            for ln in lines:
                parts = ln.split()
                if len(parts) >= 2 and pathlib.Path(parts[-1].lstrip("*")).name == zip_name:
                    expected_sha = parts[0].lower()
                    break
            if not expected_sha and len(lines) == 1:
                expected_sha = lines[0].split()[0].lower()
            if len(expected_sha) != 64 or any(c not in "0123456789abcdef" for c in expected_sha):
                raise RuntimeError(f"Downloaded {sha_name} does not contain a valid SHA-256 for {zip_name}.")
            actual_sha = hashlib.sha256(zip_tmp.read_bytes()).hexdigest().lower()
            if actual_sha != expected_sha:
                raise RuntimeError(f"{zip_name} SHA-256 mismatch ({actual_sha} != {expected_sha}).")

            self.set_prep(True, f"Extracting verified {zip_name} into qRemoteLan/...", "info")
            extract_qremotelan_zip(zip_tmp, QREMOTELAN_DIR)
            if tag:
                QREMOTELAN_META.write_text(tag + "\n", encoding="utf-8")
        finally:
            zip_tmp.unlink(missing_ok=True)
            sha_tmp.unlink(missing_ok=True)

        script = resolve_qremotelan_script()
        if not script:
            raise RuntimeError(f"qremotelan.py was not found after extracting {zip_name}.")

        self._run_prep_cmd(
            [sys.executable, str(script), "download-frida"],
            cwd=QREMOTELAN_DIR,
            label="Downloading SHA-256-verified frida-server for qRemoteLan",
        )

        venv_note = ""
        req_file = QREMOTELAN_DIR / "requirements.txt"
        venv_py = QREMOTELAN_DIR / ".venv/bin/python"
        tag_changed = bool(tag and prev_tag and tag != prev_tag)
        if not skip_venv and req_file.is_file() and (not venv_py.is_file() or tag_changed):
            try:
                if not venv_py.is_file():
                    if importlib.util.find_spec("ensurepip") is None and not self.no_sudo and shutil.which("apt-get"):
                        self._run_prep_cmd(["sudo", "-n", "apt-get", "update"], label="Updating apt package list (for python3-venv)")
                        self._run_prep_cmd(
                            ["sudo", "-n", "apt-get", "install", "-y", "python3-venv"],
                            label="Installing python3-venv for qRemoteLan",
                        )
                    self._run_prep_cmd(
                        [sys.executable, "-m", "venv", str(QREMOTELAN_DIR / ".venv")],
                        cwd=QREMOTELAN_DIR,
                        label="Creating qRemoteLan Python environment (.venv)",
                    )
                pip_bin = QREMOTELAN_DIR / (".venv/Scripts/pip.exe" if sys.platform == "win32" else ".venv/bin/pip")
                self._run_prep_cmd(
                    [str(pip_bin), "install", "-r", str(req_file)],
                    cwd=QREMOTELAN_DIR,
                    label="Syncing qRemoteLan Python packages (frida, cryptography)" if tag_changed else "Installing qRemoteLan Python packages (frida, cryptography)",
                )
            except PrepCancelled:
                raise
            except Exception as venv_exc:
                if not venv_py.is_file():
                    shutil.rmtree(QREMOTELAN_DIR / ".venv", ignore_errors=True)
                venv_note = f" (Note: .venv setup skipped: {venv_exc}; run First-Time Linux Setup to install python3-venv before 'connect'.)"
        return tag or zip_name, venv_note

    def start_cache_qremotelan_async(self):
        with self.lock:
            if self.prep_busy:
                raise RuntimeError("A setup/download task is already running. Click Cancel first.")
            self.prep_cancel_event.clear()
            self.prep_busy = True
            self.prep_tone = "info"
            self.prep_msg = "Downloading qRemoteLan from hydraxis0/qRemoteLan..."

        def _job():
            try:
                tag, venv_note = self._cache_qremotelan()
                self.set_prep(
                    False,
                    f"qRemoteLan {tag} + frida-server ready for offline/LAN use!{venv_note}",
                    "warn" if venv_note else "ok",
                )
            except PrepCancelled:
                self.set_prep(False, "qRemoteLan download cancelled cleanly.", "warn")
            except Exception as exc:
                self.set_prep(False, f"qRemoteLan setup failed: {exc}", "error")

        self.prep_thread = threading.Thread(target=_job, daemon=True)
        self.prep_thread.start()

    def run_qremotelan_cmd(self, subcmd, portal_ip="", ps5_ip="", skip_inject=False):
        if subcmd not in ("prepare-portal", "connect", "status", "clean", "unblock-net"):
            raise RuntimeError(f"Unsupported qRemoteLan command: {subcmd}")
        script = resolve_qremotelan_script()
        if not script:
            raise RuntimeError("qRemoteLan is not cached yet. Open Temporary Root Configure and click 'Cache qRemoteLan' while online.")

        portal_ip = (portal_ip or "").strip()
        ps5_ip = (ps5_ip or "").strip()
        if portal_ip:
            try:
                ipaddress.ip_address(portal_ip)
            except ValueError:
                raise RuntimeError(f"Invalid Portal IP address: {portal_ip}")
        if ps5_ip:
            try:
                ipaddress.ip_address(ps5_ip)
            except ValueError:
                raise RuntimeError(f"Invalid PS5 IP address: {ps5_ip}")

        with self.lock:
            if self.qremotelan_busy:
                raise RuntimeError("Another qRemoteLan command is already running.")
            self.qremotelan_busy = True

        try:
            cmd = [sys.executable, str(script), subcmd]
            if subcmd in ("prepare-portal", "clean", "unblock-net") and portal_ip:
                cmd.extend(["--portal-ip", portal_ip])
            elif subcmd in ("connect", "status"):
                if portal_ip:
                    cmd.extend(["--portal-ip", portal_ip])
                if ps5_ip:
                    cmd.extend(["--ps5-ip", ps5_ip])
                if subcmd == "connect" and skip_inject:
                    cmd.append("--skip-inject")

            self.log(f"Running qRemoteLan ({subcmd})...", "info")
            q_env = {"ANDROID_ADB_SERVER_PORT": WSL_ADB_PORT} if detect_platform_mode() == "wsl2" else None
            rc, _ = self.run_cmd(cmd, cwd=QREMOTELAN_DIR, stream=True, check=False, env=q_env)
            if rc != 0:
                self.log(f"qRemoteLan {subcmd} exited with code {rc}.", "error")
                return rc
            if subcmd == "prepare-portal":
                self.log(
                    "qRemoteLan prepare-portal succeeded! Next: switch your Portal to Home Wi-Fi (do NOT reboot), "
                    "click 'Stop Hotspot' so this PC returns to Home Wi-Fi, then click 'Connect to PS5 (Home LAN)' on the Temporary Root page.",
                    "ok",
                )
            elif subcmd == "connect":
                self.log(
                    "qRemoteLan connect complete! Press the PS button on your Portal and tap Connect (PC no longer needed while playing).",
                    "ok",
                )
            else:
                self.log(f"qRemoteLan {subcmd} completed.", "ok")
            return 0
        finally:
            with self.lock:
                self.qremotelan_busy = False

    def start_prepare_cache_async(self):
        with self.lock:
            if self.prep_busy:
                raise RuntimeError("A download/setup task is already running. Click Cancel first.")
            self.prep_cancel_event.clear()
            self.prep_busy = True
            self.prep_tone = "info"
            self.prep_msg = "Checking offline firmware cache..."

        def _job():
            try:
                CACHE_DIR.mkdir(parents=True, exist_ok=True)
                files = find_cached_files()
                if not files["pup"]:
                    pup_dest = CACHE_DIR / "PS_Portal_remote_player_8.0.0.pup"
                    self._download_file(PUP_800_URL, pup_dest, label="Sony 8.0.0 Firmware", check_prep_cancel=True)
                if not files["gsi"]:
                    cfg = QHEN_DIR / "host/qhen_ota_build/src/gsi/config.rs"
                    if not cfg.is_file():
                        raise RuntimeError("Run '1. First-Time Linux Setup' first so PortALL can read the exact Android 15 GSI URL from Q-HEN.")
                    joined = re.sub(r"\\\n[ \t]*", "", cfg.read_text(encoding="utf-8"))
                    m = re.search(r'url:\s*"(https://dl\.google\.com/[^"]+)"', joined)
                    if not m:
                        raise RuntimeError("Could not find default Android 15 GSI URL in config.rs.")
                    gsi_url = m.group(1)
                    gsi_name = pathlib.Path(urllib.parse.urlparse(gsi_url).path).name
                    self._download_file(gsi_url, CACHE_DIR / gsi_name, label="Android 15 GSI", check_prep_cancel=True)
                exploit_dir = QHEN_DIR / "psportal-6.0.0-root"
                if QHEN_DIR.is_dir() and not exploit_dir.is_dir():
                    self._run_prep_cmd(
                        ["git", "clone", "https://github.com/milh0usec/psportal-6.0.0-root", str(exploit_dir)],
                        label="Cloning browser exploit repo",
                    )
                self.set_prep(False, "Offline firmware cache ready! You can now disconnect from the internet.", "ok")
            except PrepCancelled:
                self.set_prep(False, "Offline cache download cancelled cleanly (partial files removed).", "warn")
            except Exception as exc:
                self.set_prep(False, f"Prepare failed: {exc}", "error")

        self.prep_thread = threading.Thread(target=_job, daemon=True)
        self.prep_thread.start()

    def start_cache_apps_async(self, app_ids, force=False):
        with self.lock:
            if self.prep_busy:
                raise RuntimeError("A download/setup task is already running. Click Cancel first.")
            self.prep_cancel_event.clear()
            self.prep_busy = True
            self.prep_tone = "info"
            self.prep_msg = f"Caching {len(app_ids)} selected app(s) from official releases..."

        def _job():
            ok_names = []
            errors = []
            try:
                for aid in app_ids:
                    if self.prep_cancel_event.is_set():
                        raise PrepCancelled()
                    try:
                        p = self.cache_catalog_app(aid, force=force, report_prep=True)
                        ok_names.append(p.name)
                    except PrepCancelled:
                        raise
                    except Exception as exc:
                        errors.append(f"{aid}: {exc}")
                if errors:
                    self.set_prep(False, f"Cached {len(ok_names)} app(s). Errors: {'; '.join(errors)}", "error")
                else:
                    self.set_prep(False, f"Cached {len(ok_names)} app(s) directly from official developer releases.", "ok")
            except PrepCancelled:
                self.set_prep(False, "App download cancelled cleanly.", "warn")

        self.prep_thread = threading.Thread(target=_job, daemon=True)
        self.prep_thread.start()

    def query_portal_free_mb(self):
        _, df_out = self.run_cmd(self.adb_cmd("shell", "df", "-k", "/data"), stream=False, check=False)
        free_mb = None
        for line in df_out.splitlines()[1:]:
            cols = line.split()
            if len(cols) >= 4 and cols[3].isdigit():
                free_mb = int(cols[3]) // 1024
                break
        with self.lock:
            self.portal_free_mb = free_mb
        if free_mb is not None:
            level = "warn" if free_mb < 500 else "info"
            self.log(f"Portal internal /data free space: ~{free_mb} MB", level)
        return free_mb

    def _adb_push_chunked(self, local_path, remote_path, chunk_size=ADB_PUSH_CHUNK_BYTES):
        local_path = pathlib.Path(local_path)
        total = local_path.stat().st_size
        part_remote = f"{remote_path}.part"
        self.run_cmd(self.adb_cmd("shell", "rm", "-f", remote_path, part_remote), stream=False, check=False)
        with tempfile.NamedTemporaryFile(dir=str(WORK_DIR), prefix="portall_chunk_", delete=False) as tf:
            tmp_path = pathlib.Path(tf.name)
        try:
            sent = 0
            part_idx = 0
            with local_path.open("rb") as src:
                while sent < total:
                    if self.cancel_event.is_set():
                        raise UserCancelled()
                    data = src.read(chunk_size)
                    if not data:
                        break
                    part_idx += 1
                    tmp_path.write_bytes(data)
                    self.run_cmd(self.adb_cmd("push", tmp_path, part_remote), stream=False)
                    self.run_cmd(self.adb_cmd("shell", f"cat {part_remote} >> {remote_path} && rm -f {part_remote}"), stream=False)
                    sent += len(data)
                    pct = int((sent * 100) / max(1, total))
                    self.log(f"Chunked push {local_path.name}: part {part_idx} ({pct}%)", "info")
        finally:
            tmp_path.unlink(missing_ok=True)
            self.run_cmd(self.adb_cmd("shell", "rm", "-f", part_remote), stream=False, check=False)

    def _adb_push_verified(self, local_path, remote_path, chunk_threshold=ADB_PUSH_CHUNK_THRESHOLD):
        """Push a file via ADB and verify exact remote byte size (chunks large files to avoid Portal USB-C truncation)."""
        local_path = pathlib.Path(local_path)
        expected = local_path.stat().st_size
        if expected > chunk_threshold:
            self.log(
                f"{local_path.name} is {expected / (1024 * 1024):.1f} MB (>45 MB); pushing in 40 MiB chunks to avoid Portal USB truncation...",
                "info",
            )
            self._adb_push_chunked(local_path, remote_path)
        else:
            self.run_cmd(self.adb_cmd("push", local_path, remote_path))

        rc, out = self.run_cmd(self.adb_cmd("shell", "stat", "-c%s", remote_path), stream=False, check=False, quiet=True)
        remote_sz = out.strip().splitlines()[-1].strip() if (rc == 0 and out.strip()) else ""
        if remote_sz.isdigit() and int(remote_sz) != expected:
            self.log(
                f"Detected truncated adb push for {local_path.name} ({remote_sz} vs {expected} bytes). Retrying in safe chunks...",
                "warn",
            )
            self._adb_push_chunked(local_path, remote_path, chunk_size=min(ADB_PUSH_CHUNK_BYTES, max(1024 * 1024, expected // 2)))
            rc2, out2 = self.run_cmd(self.adb_cmd("shell", "stat", "-c%s", remote_path), stream=False, check=False, quiet=True)
            remote_sz2 = out2.strip().splitlines()[-1].strip() if (rc2 == 0 and out2.strip()) else ""
            if remote_sz2.isdigit() and int(remote_sz2) != expected:
                raise RuntimeError(
                    f"ADB push verification failed for {local_path.name}: Portal received {remote_sz2} bytes instead of {expected} bytes."
                )

    def _ensure_adb_server(self):
        """Ensure ~/.android/adbkey.pub exists and the local wireless ADB daemon is listening (WSL2-safe)."""
        pmode = detect_platform_mode()
        adb_dir = HOME / ".android"
        priv_key = adb_dir / "adbkey"
        pub_key = adb_dir / "adbkey.pub"
        base_cmd = self.adb_cmd("start-server", usb=False, include_serial=False)
        adb_bin = str(base_cmd[0])
        adb_env = os.environ.copy()
        adb_env.update(adb_env_for_cmd(base_cmd, platform_mode=pmode))

        if not pub_key.is_file():
            adb_dir.mkdir(parents=True, exist_ok=True)
            key_arg = to_windows_path(priv_key) if (sys.platform in ("cygwin", "msys") and is_windows_exe(adb_bin)) else str(priv_key)
            try:
                subprocess.run(
                    [adb_bin, "keygen", key_arg],
                    env=adb_env,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=10,
                    check=False,
                )
            except Exception:
                pass

        if pmode == "wsl2":
            port_i = int(WSL_ADB_PORT)
            if not _is_proc_tcp_port_listening(port_i):
                self.log(f"$ {adb_bin} -P {WSL_ADB_PORT} nodaemon server (detached WSL2 daemon)", "cmd")
                try:
                    subprocess.Popen(
                        [adb_bin, "-P", WSL_ADB_PORT, "nodaemon", "server"],
                        env=adb_env,
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        start_new_session=True,
                    )
                except Exception as exc:
                    self.log(f"WSL2 adb daemon note: {exc}", "warn")
                deadline = time.monotonic() + 5.0
                while time.monotonic() < deadline:
                    if _is_proc_tcp_port_listening(port_i):
                        break
                    time.sleep(0.1)
            return

        self.log(f"$ {' '.join(str(c) for c in base_cmd)}", "cmd")
        try:
            subprocess.run(
                [str(c) for c in base_cmd],
                env=adb_env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=(os.name != "nt"),
                timeout=20,
                check=False,
            )
        except Exception as exc:
            self.log(f"adb start-server note: {exc}", "warn")

    def stage_exploit(self):
        self.set_milestone("stage", "active")
        self.set_banner(
            "info",
            "Preparing Session...",
            "Starting local ADB and staging the browser exploit...",
        )
        self._ensure_adb_server()
        pub_key = HOME / ".android/adbkey.pub"
        for _ in range(10):
            if pub_key.is_file():
                break
            time.sleep(0.5)
        if not pub_key.is_file():
            raise RuntimeError("ADB public key (~/.android/adbkey.pub) was not created.")

        stage_py = (
            "import inspect, pathlib, sys\n"
            "sys.path.insert(0, 'psportal-6.0.0-root/tools')\n"
            "import build_and_flash as bf\n"
            "params = inspect.signature(bf.stage_fw73_variant).parameters\n"
            "key = (pathlib.Path.home() / '.android/adbkey.pub').read_text(encoding='utf-8').strip()\n"
            "if 'adb_root' in params:\n"
            "    d = bf.stage_fw73_variant(with_apk=False, adb_root=True)\n"
            "    p = d / 'root_adb_payload.js'\n"
            "    ptxt = p.read_text(encoding='utf-8')\n"
            "    if '__ADB_PUB_KEY__' in ptxt:\n"
            "        p.write_text(ptxt.replace('__ADB_PUB_KEY__', key, 1), encoding='utf-8')\n"
            "    print('Staged exploit natively (adb_root=True) in', d)\n"
            "else:\n"
            "    d = bf.stage_fw73_variant(with_apk=False)\n"
            "    p = d / 'root_adb_payload.js'\n"
            "    p.write_text(p.read_text(encoding='utf-8').replace('__ADB_PUB_KEY__', key, 1), encoding='utf-8')\n"
            "    r = d / 'root_adb.js'\n"
            "    cmd = 'F=/dev/__properties__/u:object_r:build_prop:s0; "
            "O=$(grep -abom1 ro.debuggable $F); "
            "[ $O ] && printf 1 | dd of=$F bs=1 seek=$((${O%%:*}-92)) conv=notrunc'\n"
            "    r.write_text(r.read_text(encoding='utf-8').replace('\"#!/system/bin/sh\",', f'\"#!/system/bin/sh\", \"{cmd}\",', 1), encoding='utf-8')\n"
            "    print('Staged exploit (legacy fallback) in', d)\n"
        )
        self.log("Staging browser exploit (psportal-6.0.0-root)...", "info")
        self.run_cmd([sys.executable, "-c", stage_py], cwd=QHEN_DIR, quiet=True)

        # Inject passive SHELL_OK visual lock into staged Portal index.html
        idx_file = QHEN_DIR / "psportal-6.0.0-root/build/www_fw73/index.html"
        if idx_file.is_file():
            html = idx_file.read_text(encoding="utf-8", errors="replace")
            if "portall_shell_ok_v1" not in html:
                if "<head>" in html:
                    html = html.replace("<head>", "<head>\n" + PORTAL_INJECT_SCRIPT, 1)
                else:
                    html = PORTAL_INJECT_SCRIPT + "\n" + html
                idx_file.write_text(html, encoding="utf-8")
                self.log("Applied Portal screen visual lock (replaces 'Done' and hides button after SHELL_OK).", "ok")
        self.set_milestone("stage", "done")

    def _lock_portal_index_on_disk(self):
        idx_file = QHEN_DIR / "psportal-6.0.0-root/build/www_fw73/index.html"
        if idx_file.is_file():
            try:
                idx_file.write_text(PORTAL_LOCKED_HTML, encoding="utf-8")
            except OSError:
                pass

    def _run_native_proxy_and_jailbreak(self, use_win_hotspot=False):
        pmode = detect_platform_mode()
        mitm_bin = resolve_mitmdump_bin(platform_mode=pmode)
        if not mitm_bin or not check_mitmproxy_emudhra(platform_mode=pmode):
            raise RuntimeError(
                f"mitmdump with --emudhra (mitmproxy {MITMPROXY_VERSION}+) is not installed. Run '1. First-Time Setup' first."
            )
        web_dir = QHEN_DIR / "psportal-6.0.0-root/build/www_fw73"
        if not (web_dir / "index.html").is_file():
            raise RuntimeError("Exploit web files not staged yet. Run '1. First-Time Setup' first.")

        self.set_milestone("ap", "active")
        hs_info = None
        if use_win_hotspot and pmode == "windows":
            self.set_banner(
                "info",
                "Starting Air-Gapped Windows Hotspot (~10 sec)",
                "Creating the 100% offline 'PortALL' hotspot with internet sharing disabled...",
            )
            self.log("Starting air-gapped Windows Mobile Hotspot (Forwarding=Disabled)...", "info")
            self.win_hotspot = WindowsOfflineHotspot(WORK_DIR, platform_mode="windows")
            hs_info = self.win_hotspot.start(port=8080)
            self.win_hotspot.start_watchdog(self._on_win_hotspot_airgap_breach)
            self.log(
                f"Windows air-gapped hotspot ready: SSID='{hs_info['ssid']}' IP={hs_info['ap_ip']} (Forwarding={hs_info['forwarding']}).",
                "ok",
            )
        else:
            self.set_banner(
                "info",
                "Starting Native Air-Gapped LAN Proxy (Port 8080)",
                "Starting PortALL's built-in offline proxy on port 8080 (blocks all Sony/internet traffic while serving the Temporary Root page over your LAN).",
            )
        with self.lock:
            self.status = "waiting_portal"
            self.use_proxy = True
            self.exploit_stage = "wait_wifi"
            self.exploit_stage_since = time.time()

        log_path = WORK_DIR / "native_proxy.log"
        log_path.write_text("", encoding="utf-8")
        self.native_proxy = NativeOfflineMitmProxy(
            web_dir=web_dir,
            mitm_bin=mitm_bin,
            conf_dir=WORK_DIR / "native-mitm-conf",
            proxy_port=8080,
            log_path=log_path,
        )
        self.log(f"Starting native air-gapped offline proxy ({pathlib.Path(mitm_bin).name} --emudhra; QHEN_OFFLINE=1)...", "info")
        self.native_proxy.start(spawn_mitm=True, announce_ip=(hs_info["ap_ip"] if hs_info else None))

        index_seen_at = None
        exploit_started_at = None
        last_sta_check = time.time()
        miss_sta_count = 0
        warned_stall = False
        shell_ok = False
        stage2_missed = False
        port_missed = False
        while True:
            if self.cancel_event.is_set():
                raise UserCancelled()
            if exploit_started_at and not warned_stall and (time.time() - exploit_started_at) > 65:
                warned_stall = True
                self.log("No SHELL_OK after 65s since tapping Jailbreak. If the Portal browser froze, hold Power to reboot the Portal and try again.", "warn")
            now_loop = time.time()
            if (
                hs_info
                and self.win_hotspot
                and self.win_hotspot.active
                and self.portal_ip
                and exploit_started_at is None
                and not shell_ok
                and (now_loop - last_sta_check) >= 2.5
            ):
                last_sta_check = now_loop
                cnt = self.win_hotspot.get_client_count()
                if cnt is not None and cnt > 0:
                    miss_sta_count = 0
                    with self.lock:
                        self._ap_sta_seen_once = True
                        self.portal_wifi_connected = True
                elif cnt == 0 and self._ap_sta_seen_once:
                    miss_sta_count += 1
                    if miss_sta_count >= 2:
                        miss_sta_count = 0
                        with self.lock:
                            self.portal_ip = ""
                            self.portal_wifi_connected = False
                            self.exploit_stage = "wait_wifi"
                            self.exploit_stage_since = time.time()
                            self.live_progress = ""
                        index_seen_at = None
                        exploit_started_at = None
                        warned_stall = False
                        self.set_milestone("exploit", "pending")
                        self.set_milestone("portal", "active")
                        self.log("Device disconnected from Windows hotspot; waiting for Portal to connect...", "warn")
            try:
                line = self.native_proxy.line_queue.get(timeout=0.25)
            except queue.Empty:
                if self.native_proxy.poll() is not None:
                    break
                continue
            if line is None:
                break
            self.log(line, "live")
            m_proxy = re.search(r"Configure HTTP proxy on Portal:\s*(\S+)", line)
            if m_proxy:
                addr = f"{hs_info['ap_ip']}:8080" if hs_info else m_proxy.group(1)
                wifi = (
                    {
                        "connected_wifi": True,
                        "ssid": hs_info["ssid"],
                        "passphrase": hs_info.get("passphrase", ""),
                        "security": "WPA-Personal/WPA2-Personal",
                        "is_win_hotspot": True,
                    }
                    if hs_info
                    else detect_active_wifi_info(platform_mode=pmode)
                )
                with self.lock:
                    self.proxy_addr = addr
                    self.wifi_info = wifi
                self.set_milestone("ap", "done")
                self.set_milestone("portal", "active")
                title_txt = (
                    f"Action on Portal: Join Air-Gapped Hotspot '{hs_info['ssid']}' (Proxy {addr})"
                    if hs_info
                    else f"Action on Portal: Connect Using HTTP Proxy {addr}"
                )
                self.set_banner(
                    "info",
                    title_txt,
                    "Enter the exact Wi-Fi & Proxy values shown in the card below under 'Set Up Manually' (at the bottom of your Portal's Wi-Fi list).",
                )
            m = re.search(r"Portal connected:\s*(\d+\.\d+\.\d+\.\d+)", line)
            if m:
                last_sta_check = time.time()
                miss_sta_count = 0
                with self.lock:
                    self.portal_ip = m.group(1)
                    self.portal_wifi_connected = True
                    if index_seen_at is None:
                        self.exploit_stage = "open_page"
                        self.exploit_stage_since = time.time()
                self.set_milestone("portal", "done")
                self.set_milestone("exploit", "active")
                if index_seen_at is None:
                    self.set_banner(
                        "info",
                        "Portal Connected! Now Open the Jailbreak Page",
                        "1) Press Circle (○) back to the start screen.  2) Press the PS button (or tap the PS icon in the center) to open the Jailbreak page.",
                    )
            if "Serving index.html" in line and index_seen_at is None:
                index_seen_at = time.time()
                with self.lock:
                    self.exploit_stage = "tap_jailbreak"
                    self.exploit_stage_since = time.time()
                self.set_banner(
                    "info",
                    "Tap 'Jailbreak' Once on Your Portal",
                    "Tap the 'Jailbreak' button ONCE on your Portal screen, then keep hands off.",
                )
            if "raw.begin:" in line and exploit_started_at is None:
                exploit_started_at = time.time()
                warned_stall = False
                with self.lock:
                    self.exploit_stage = "running_exploit"
                    self.exploit_stage_since = time.time()
                    self.live_progress = "Running browser exploit on Portal (~30s)..."
                self.set_banner(
                    "info",
                    "Jailbreak Running (~30 sec) - Keep Hands Off!",
                    "Your tap worked! PortALL is running the exploit on your Portal right now. Do not tap again.",
                )
            elif "raw.root.dex:" in line:
                with self.lock:
                    self.live_progress = "Starting temporary root on Portal (~15s left)..."
            elif "raw.root.rc:" in line:
                with self.lock:
                    self.live_progress = "Starting wireless ADB on Portal (~10s left)..."
            if "raw.root.markers:" in line and "s2=1" in line:
                stage2_missed = True
            if "raw.root.poll:" in line and "port=1" in line:
                port_missed = True
            if "SHELL_OK" in line:
                if stage2_missed or port_missed:
                    raise RuntimeError(
                        "Browser exploit succeeded, but kernel stage-2 root missed on this boot "
                        "(s2=1 / port=1, which happens on roughly 1 in 3 boots). Hold Power to reboot the Portal, then try again."
                    )
                shell_ok = True
                self._lock_portal_index_on_disk()
                self.set_milestone("exploit", "done")
                with self.lock:
                    self.status = "running"
                    self.exploit_stage = ""
                    self.exploit_stage_since = 0.0
                    self.live_progress = ""
                break

        if self.cancel_event.is_set():
            raise UserCancelled()
        if not shell_ok:
            raise RuntimeError("Native offline proxy stopped before SHELL_OK was received.")

    def _on_win_hotspot_airgap_breach(self, detail):
        self.log(f"AIR-GAP ALERT: Windows re-enabled Hotspot Forwarding ({detail})! Stopping hotspot immediately for safety.", "error")
        self.cancel_event.set()
        self.stop_qserve()
        with self.lock:
            self.status = "error"
            if self.started_at and self.ended_at is None:
                self.ended_at = time.time()
            self.banner = {
                "tone": "danger",
                "title": "Hotspot Stopped for Safety (Windows Re-Enabled Forwarding)",
                "message": f"Windows flipped Hotspot Forwarding back to Enabled ({detail}). PortALL immediately shut down the hotspot to keep your Portal offline. Use an offline router (LAN HTTP Proxy) or Linux Live USB instead.",
            }

    def run_offline_ap_and_jailbreak(self, use_proxy=False):
        pmode = detect_platform_mode()
        if pmode == "windows":
            return self._run_native_proxy_and_jailbreak(use_win_hotspot=(not use_proxy))
        if pmode == "macos":
            return self._run_native_proxy_and_jailbreak(use_win_hotspot=False)
        use_wsl_hotspot = (pmode == "wsl2" and not use_proxy)
        if not use_proxy and not use_wsl_hotspot and self.no_sudo:
            raise RuntimeError("Started with --no-sudo (UI preview only). Restart without --no-sudo to host the Wi-Fi AP, or enable LAN HTTP Proxy mode.")
        qserve_bin = resolve_qhen_bin("qhen_serve")
        if not qserve_bin:
            raise RuntimeError("qhen_serve binary not found. Run '1. First-Time Linux Setup' first.")
        if not check_mitmproxy_emudhra():
            raise RuntimeError(
                f"mitmdump with --emudhra (mitmproxy {MITMPROXY_VERSION}+) is not installed. Run '1. First-Time Linux Setup' first."
            )
        self._ensure_port_8080_free()

        self.set_milestone("ap", "active")
        hs_info = None
        if use_wsl_hotspot:
            self.set_banner(
                "info",
                "Starting Air-Gapped Windows Hotspot (~10 sec)",
                "Creating the 100% offline 'PortALL' hotspot with internet sharing disabled...",
            )
            self.log("Starting air-gapped Windows Mobile Hotspot from WSL2 (Forwarding=Disabled)...", "info")
            self.win_hotspot = WindowsOfflineHotspot(WORK_DIR, platform_mode="wsl2")
            hs_info = self.win_hotspot.start(
                wsl_ip=detect_wsl_ipv4(),
                nat_mode=detect_wsl_nat_mode(),
                port=8080,
            )
            self.win_hotspot.start_watchdog(self._on_win_hotspot_airgap_breach)
            self.log(
                f"Windows air-gapped hotspot ready: SSID='{hs_info['ssid']}' IP={hs_info['ap_ip']} (Forwarding={hs_info['forwarding']}).",
                "ok",
            )
            with self.lock:
                self.use_proxy = True
                self.proxy_addr = f"{hs_info['ap_ip']}:8080"
                self.wifi_info = {
                    "connected_wifi": True,
                    "ssid": hs_info["ssid"],
                    "passphrase": hs_info.get("passphrase", ""),
                    "security": "WPA-Personal/WPA2-Personal",
                    "is_win_hotspot": True,
                }
            self.set_milestone("ap", "done")
            self.set_milestone("portal", "active")
            self.set_banner(
                "info",
                f"Action on Portal: Join Air-Gapped Hotspot '{hs_info['ssid']}' (Proxy {hs_info['ap_ip']}:8080)",
                "Enter the exact Wi-Fi & Proxy values shown in the card below under 'Set Up Manually' (at the bottom of your Portal's Wi-Fi list).",
            )
        elif use_proxy:
            self.set_banner(
                "info",
                "Starting LAN HTTP Proxy (qhen_serve --proxy)",
                "Starting local proxy on port 8080 (blocks Sony 8.0.0 updates while serving the browser exploit over your LAN).",
            )
        else:
            self.set_banner(
                "info",
                f"Connect Your Portal to Wi-Fi '{AP_SSID}' (100% Offline)",
                f"Tap '{AP_SSID}' in your Portal's Wi-Fi settings (no password or proxy needed), exit Settings, open PS icon -> Sign In Manually, and tap 'Jailbreak' ONCE. What you should see: Portal joins '{AP_SSID}' with no internet (normal), then loads the Jailbreak page.",
            )
        with self.lock:
            self.status = "waiting_portal"

        qserve_env = os.environ.copy()
        if use_proxy or use_wsl_hotspot:
            qserve_env["QHEN_OFFLINE"] = "1"
            cmd = [
                "stdbuf", "-oL", "-eL",
                str(qserve_bin),
                "--proxy",
                "--web-dir", "psportal-6.0.0-root/build/www_fw73",
            ]
            self._qserve_used_sudo = False
            self.log(f"Starting air-gapped Q-HEN Proxy ({qserve_bin.relative_to(QHEN_DIR)} --proxy; QHEN_OFFLINE=1)...", "info")
        else:
            self._save_linux_wifi_profile()
            cmd = [
                "sudo", "-n", "env", "QHEN_OFFLINE=1",
                "stdbuf", "-oL", "-eL",
                str(qserve_bin),
                "--ssid", AP_SSID,
                "--web-dir", "psportal-6.0.0-root/build/www_fw73",
            ]
            if self.iface:
                cmd.extend(["-i", self.iface])
            self._qserve_used_sudo = True
            self.log(f"Starting offline '{AP_SSID}' Wi-Fi AP ({qserve_bin.relative_to(QHEN_DIR)})...", "info")

        qproc = subprocess.Popen(
            cmd,
            cwd=str(QHEN_DIR),
            env=qserve_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=0,
        )
        self.qserve_proc = qproc
        assert qproc.stdout is not None
        fd = qproc.stdout.fileno()

        with self.lock:
            self.exploit_stage = "wait_wifi"
            self.exploit_stage_since = time.time()

        index_seen_at = None
        exploit_started_at = None
        last_known_portal_ip = ""
        last_sta_check = time.time()
        miss_sta_count = 0
        warned_stall = False
        shell_ok = False
        stage2_missed = False
        port_missed = False
        port_in_use = False
        handed_off = False
        buf = bytearray()
        log_out = (QHEN_DIR / "qhen_serve.log").open("w", encoding="utf-8")
        try:
            while True:
                if self.cancel_event.is_set():
                    raise UserCancelled()
                if exploit_started_at and not warned_stall and (time.time() - exploit_started_at) > 65:
                    warned_stall = True
                    self.log("No SHELL_OK after 65s since tapping Jailbreak. If the Portal browser froze, hold Power to reboot the Portal and try again.", "warn")
                now_loop = time.time()
                if (
                    use_wsl_hotspot
                    and self.win_hotspot
                    and self.portal_ip
                    and exploit_started_at is None
                    and not shell_ok
                    and (now_loop - last_sta_check) >= 2.5
                ):
                    last_sta_check = now_loop
                    cnt = self.win_hotspot.get_client_count()
                    if cnt is not None and cnt > 0:
                        miss_sta_count = 0
                        with self.lock:
                            self._ap_sta_seen_once = True
                            self.portal_wifi_connected = True
                    elif cnt == 0 and self._ap_sta_seen_once:
                        miss_sta_count += 1
                        if miss_sta_count >= 2:
                            miss_sta_count = 0
                            with self.lock:
                                self.portal_ip = ""
                                self.portal_wifi_connected = False
                                self.exploit_stage = "wait_wifi"
                                self.exploit_stage_since = time.time()
                                self.live_progress = ""
                            index_seen_at = None
                            exploit_started_at = None
                            warned_stall = False
                            self.set_milestone("exploit", "pending")
                            self.set_milestone("portal", "active")
                            self.log("Device disconnected from Windows Hotspot; waiting for Portal to connect...", "warn")
                if (
                    not use_proxy
                    and not use_wsl_hotspot
                    and self.ap_iface
                    and self.portal_ip
                    and exploit_started_at is None
                    and not shell_ok
                    and (now_loop - last_sta_check) >= 2.0
                ):
                    last_sta_check = now_loop
                    has_sta = self._has_ap_stations(self.ap_iface)
                    if has_sta is True:
                        miss_sta_count = 0
                        with self.lock:
                            self._ap_sta_seen_once = True
                            self.portal_wifi_connected = True
                    elif has_sta is False and self._ap_sta_seen_once:
                        miss_sta_count += 1
                        if miss_sta_count >= 2:
                            miss_sta_count = 0
                            with self.lock:
                                self.portal_ip = ""
                                self.portal_wifi_connected = False
                                self.exploit_stage = "wait_wifi"
                                self.exploit_stage_since = time.time()
                                self.live_progress = ""
                            index_seen_at = None
                            exploit_started_at = None
                            warned_stall = False
                            self.set_milestone("exploit", "pending")
                            self.set_milestone("portal", "active")
                            self.log("Portal disconnected from 'PortALL' Wi-Fi; waiting for it to reconnect...", "warn")
                rlist, _, _ = select.select([fd], [], [], 0.25)
                if not rlist:
                    if self.cancel_event.is_set():
                        raise UserCancelled()
                    if qproc.poll() is not None:
                        break
                    continue
                chunk = os.read(fd, 4096)
                if not chunk:
                    break
                buf.extend(chunk)
                while b"\n" in buf:
                    idx = buf.find(b"\n")
                    line = bytes(buf[:idx]).decode("utf-8", errors="replace").rstrip("\r")
                    del buf[:idx + 1]
                    log_out.write(line + "\n")
                    log_out.flush()
                    if line:
                        self.log(line, "live")
                        low_ln = line.lower()
                        if "address already in use" in low_ln or "errno 98" in low_ln:
                            port_in_use = True
                    m_ap_if = re.search(r"AP '[^']+' (?:is up )?on ([A-Za-z0-9_.-]+)", line)
                    if m_ap_if:
                        with self.lock:
                            self.ap_iface = m_ap_if.group(1)
                    if re.search(r"AP '[^']+' is up", line) or "Connect to Wi-Fi AP on Portal:" in line:
                        self.set_milestone("ap", "done")
                        self.set_milestone("portal", "active")
                    m_proxy = re.search(r"Configure HTTP proxy on Portal:\s*(\S+)", line)
                    m_proxy_fallback = re.search(r"HTTP proxy listening on port\s+(\d+)", line)
                    if m_proxy or m_proxy_fallback:
                        if hs_info:
                            addr = f"{hs_info['ap_ip']}:8080"
                            wifi = {
                                "connected_wifi": True,
                                "ssid": hs_info["ssid"],
                                "passphrase": hs_info.get("passphrase", ""),
                                "security": "WPA-Personal/WPA2-Personal",
                                "is_win_hotspot": True,
                            }
                        else:
                            addr = m_proxy.group(1) if m_proxy else f"{detect_lan_ipv4()}:{m_proxy_fallback.group(1)}"
                            if detect_platform_mode() == "wsl2":
                                win_lan = detect_lan_ipv4(platform_mode="wsl2")
                                if win_lan and not win_lan.startswith("127."):
                                    port_part = addr.split(":")[1] if ":" in addr else "8080"
                                    addr = f"{win_lan}:{port_part}"
                            wifi = detect_active_wifi_info()
                        with self.lock:
                            self.proxy_addr = addr
                            self.wifi_info = wifi
                        self.set_milestone("ap", "done")
                        self.set_milestone("portal", "active")
                        title_txt = (
                            f"Action on Portal: Join Air-Gapped Hotspot '{hs_info['ssid']}' (Proxy {addr})"
                            if hs_info
                            else f"Action on Portal: Connect Using HTTP Proxy {addr}"
                        )
                        self.set_banner(
                            "info",
                            title_txt,
                            "Enter the exact Wi-Fi & Proxy values shown in the card below under 'Set Up Manually' (at the bottom of your Portal's Wi-Fi list), then open PS icon -> Sign In Manually and tap 'Jailbreak' ONCE.",
                        )
                    if "wi-fi station associated:" in low_ln and not shell_ok and exploit_started_at is None:
                        last_sta_check = time.time()
                        miss_sta_count = 0
                        restored_ip = False
                        with self.lock:
                            self.portal_wifi_connected = True
                            if not self.portal_ip and last_known_portal_ip:
                                self.portal_ip = last_known_portal_ip
                                restored_ip = True
                        if index_seen_at is not None or restored_ip:
                            index_seen_at = None
                            warned_stall = False
                            with self.lock:
                                self.exploit_stage = "open_page"
                                self.exploit_stage_since = time.time()
                                self.live_progress = ""
                            self.set_milestone("portal", "done")
                            self.set_milestone("exploit", "active")
                            self.log("Portal reconnected to 'PortALL' Wi-Fi; ready to open the Jailbreak page.", "info")
                    if any(tok in low_ln for tok in ("disassociated", "ap-sta-disconnected", "station disconnected", "station left")) and not shell_ok:
                        with self.lock:
                            self.portal_ip = ""
                            self.portal_wifi_connected = False
                            self.exploit_stage = "wait_wifi"
                            self.exploit_stage_since = time.time()
                            self.live_progress = ""
                        index_seen_at = None
                        exploit_started_at = None
                        warned_stall = False
                        self.set_milestone("exploit", "pending")
                        self.set_milestone("portal", "active")
                        self.log("Portal disconnected from Wi-Fi AP; waiting for it to reconnect to PortALL...", "warn")
                    m = re.search(r"Portal connected:\s*(\d+\.\d+\.\d+\.\d+)", line)
                    if m:
                        last_sta_check = time.time()
                        miss_sta_count = 0
                        last_known_portal_ip = m.group(1)
                        with self.lock:
                            self.portal_ip = m.group(1)
                            self.portal_wifi_connected = True
                            if index_seen_at is None:
                                self.exploit_stage = "open_page"
                                self.exploit_stage_since = time.time()
                        self.set_milestone("portal", "done")
                        self.set_milestone("exploit", "active")
                        if index_seen_at is None:
                            self.set_banner(
                                "info",
                                "Portal Joined 'PortALL'! Now Open the Jailbreak Page",
                                "1) Press Circle (○) back to the start screen.  2) Press the PS button (or tap the PS icon in the center) to open the Jailbreak page.",
                            )
                    if "Serving index.html" in line and index_seen_at is None:
                        index_seen_at = time.time()
                        with self.lock:
                            if not self.portal_ip and last_known_portal_ip:
                                self.portal_ip = last_known_portal_ip
                            self.exploit_stage = "tap_jailbreak"
                            self.exploit_stage_since = time.time()
                        self.set_milestone("portal", "done")
                        self.set_milestone("exploit", "active")
                        self.set_banner(
                            "info",
                            "Tap 'Jailbreak' Once on Your Portal",
                            "Tap the 'Jailbreak' button ONCE on your Portal screen, then keep hands off.",
                        )
                    if "raw.begin:" in line and exploit_started_at is None:
                        exploit_started_at = time.time()
                        warned_stall = False
                        with self.lock:
                            if not self.portal_ip and last_known_portal_ip:
                                self.portal_ip = last_known_portal_ip
                            self.exploit_stage = "running_exploit"
                            self.exploit_stage_since = time.time()
                            self.live_progress = "Running browser exploit on Portal (~30s)..."
                        self.set_milestone("portal", "done")
                        self.set_milestone("exploit", "active")
                        self.set_banner(
                            "info",
                            "Jailbreak Running (~30 sec) - Keep Hands Off!",
                            "Your tap worked! PortALL is running the exploit on your Portal right now. Do not tap again.",
                        )
                    elif "raw.root.dex:" in line:
                        with self.lock:
                            self.live_progress = "Starting temporary root on Portal (~15s left)..."
                    elif "raw.root.rc:" in line:
                        with self.lock:
                            self.live_progress = "Starting wireless ADB on Portal (~10s left)..."
                    if "raw.root.markers:" in line and "s2=1" in line:
                        stage2_missed = True
                    if "raw.root.poll:" in line and "port=1" in line:
                        port_missed = True
                    if "SHELL_OK" in line:
                        if stage2_missed or port_missed:
                            raise RuntimeError(
                                "Browser exploit succeeded, but kernel stage-2 root missed on this boot "
                                "(s2=1 / port=1, which happens on roughly 1 in 3 boots). Hold Power to reboot the Portal, then try again."
                            )
                        shell_ok = True
                        self._lock_portal_index_on_disk()
                        self.set_milestone("exploit", "done")
                        with self.lock:
                            self.status = "running"
                            self.exploit_stage = ""
                            self.exploit_stage_since = 0.0
                            self.live_progress = ""
                        break
                if shell_ok:
                    # Keep draining qhen_serve stdout in background so the 64 KiB pipe never blocks during decrypt.
                    proc_ref = qproc
                    rem_buf = bytearray(buf)

                    def _drain_stdout():
                        try:
                            while True:
                                r_ready, _, _ = select.select([fd], [], [], 0.5)
                                if not r_ready:
                                    if proc_ref.poll() is not None:
                                        break
                                    continue
                                data = os.read(fd, 4096)
                                if not data:
                                    break
                                rem_buf.extend(data)
                                while b"\n" in rem_buf:
                                    i = rem_buf.find(b"\n")
                                    ln = bytes(rem_buf[:i]).decode("utf-8", errors="replace").rstrip("\r")
                                    del rem_buf[:i + 1]
                                    log_out.write(ln + "\n")
                                log_out.flush()
                            if rem_buf:
                                log_out.write(bytes(rem_buf).decode("utf-8", errors="replace") + "\n")
                                log_out.flush()
                        except OSError:
                            pass
                        finally:
                            try:
                                log_out.close()
                            except OSError:
                                pass
                            if proc_ref.stdout is not None:
                                try:
                                    proc_ref.stdout.close()
                                except OSError:
                                    pass

                    handed_off = True
                    self.qserve_drain_thread = threading.Thread(target=_drain_stdout, daemon=True)
                    self.qserve_drain_thread.start()
                    break
        finally:
            if not handed_off:
                log_out.close()
                if qproc and qproc.stdout is not None:
                    try:
                        qproc.stdout.close()
                    except OSError:
                        pass

        if self.cancel_event.is_set():
            raise UserCancelled()
        if port_in_use:
            raise RuntimeError(
                "TCP port 8080 is already in use by another program on this PC. "
                "Close whatever is using port 8080 (check with: sudo ss -tlnp 'sport = :8080') and click Try Again."
            )
        if not shell_ok:
            raise RuntimeError("qhen_serve stopped before SHELL_OK was received.")

    def run_safe_update_600(self, use_proxy=True):
        if not use_proxy and self.no_sudo:
            raise RuntimeError(
                "Started with --no-sudo. Keep LAN HTTP Proxy Mode selected (recommended) or restart without --no-sudo for Wi-Fi AP mode."
            )
        qserve_bin = resolve_qhen_bin("qhen_serve")
        if not qserve_bin:
            raise RuntimeError("qhen_serve binary not found. Run '1. First-Time Linux Setup' first.")
        if not check_mitmproxy_emudhra():
            raise RuntimeError(
                f"mitmdump with --emudhra (mitmproxy {MITMPROXY_VERSION}+) is not installed. Run '1. First-Time Linux Setup' first."
            )
        self._ensure_port_8080_free()

        # qhen_serve requires a --web-dir containing index.html even when only proxying 6.0.0 updates.
        web_dir = QHEN_DIR / "psportal-6.0.0-root/build/www_fw73"
        if not (web_dir / "index.html").is_file():
            web_dir = QHEN_DIR / "_safe_update_web"
            web_dir.mkdir(parents=True, exist_ok=True)
            (web_dir / "index.html").write_text(
                "<!doctype html><html><body><h2>PortALL Safe 6.0.0 Update Proxy Active</h2></body></html>\n",
                encoding="utf-8",
            )

        self.set_milestone("ap", "active")
        if use_proxy:
            self.set_banner(
                "info",
                "Starting Safe 6.0.0 LAN Proxy (qhen_serve --proxy)",
                "Starting online proxy capped at firmware 6.0.0 (blocks 8.0.0+ updates automatically).",
            )
        else:
            self.set_banner(
                "info",
                f"Starting Safe 6.0.0 Online Hotspot ({AP_SSID} AP)",
                f"Starting Wi-Fi AP '{AP_SSID}' with internet sharing (requires Ethernet/second NIC) capped at firmware 6.0.0.",
            )
        with self.lock:
            self.status = "waiting_portal"

        clean_env = {k: v for k, v in os.environ.items() if k != "QHEN_OFFLINE"}
        if use_proxy:
            cmd = [
                "stdbuf", "-oL", "-eL",
                str(qserve_bin),
                "--proxy",
                "--web-dir", str(web_dir),
            ]
            self._qserve_used_sudo = False
            self.log(f"Starting online Safe 6.0.0 LAN Proxy ({qserve_bin.relative_to(QHEN_DIR)} --proxy; QHEN_OFFLINE unset)...", "info")
        else:
            self._save_linux_wifi_profile()
            cmd = [
                "sudo", "-n", "env", "-u", "QHEN_OFFLINE",
                "stdbuf", "-oL", "-eL",
                str(qserve_bin),
                "--ssid", AP_SSID,
                "--web-dir", str(web_dir),
            ]
            if self.iface:
                cmd.extend(["-i", self.iface])
            self._qserve_used_sudo = True
            self.log(f"Starting online Safe 6.0.0 '{AP_SSID}' Wi-Fi AP ({qserve_bin.relative_to(QHEN_DIR)}; QHEN_OFFLINE unset)...", "info")

        qproc = subprocess.Popen(
            cmd,
            cwd=str(QHEN_DIR),
            env=clean_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=0,
        )
        self.qserve_proc = qproc
        assert qproc.stdout is not None
        fd = qproc.stdout.fileno()
        buf = bytearray()
        intercept_seen = False
        blocked_newer_seen = False
        log_out = (QHEN_DIR / "qhen_serve.log").open("w", encoding="utf-8")
        try:
            while True:
                if self.cancel_event.is_set():
                    raise UserCancelled()
                rlist, _, _ = select.select([fd], [], [], 0.25)
                if not rlist:
                    if self.cancel_event.is_set():
                        raise UserCancelled()
                    if qproc.poll() is not None:
                        break
                    continue
                chunk = os.read(fd, 4096)
                if not chunk:
                    break
                buf.extend(chunk)
                while b"\n" in buf:
                    idx = buf.find(b"\n")
                    line = bytes(buf[:idx]).decode("utf-8", errors="replace").rstrip("\r")
                    del buf[:idx + 1]
                    log_out.write(line + "\n")
                    log_out.flush()
                    if line:
                        self.log(line, "live")
                        low_ln = line.lower()
                        if "address already in use" in low_ln or "errno 98" in low_ln:
                            port_in_use = True
                    m_ap_if = re.search(r"AP '[^']+' (?:is up )?on ([A-Za-z0-9_.-]+)", line)
                    if m_ap_if:
                        with self.lock:
                            self.ap_iface = m_ap_if.group(1)
                    if re.search(r"AP '[^']+' is up", line) or "Connect to Wi-Fi AP on Portal:" in line:
                        self.set_milestone("ap", "done")
                        self.set_milestone("portal", "active")
                        self.set_banner(
                            "warn",
                            f"Action on Portal: Connect to '{AP_SSID}' & Check Update (Wait Before Downloading!)",
                            f"1) Connect Portal to Wi-Fi '{AP_SSID}'.  2) Trigger System Software Update (or initial setup).  3) NEVER click Download until PortALL confirms 'Fetching info.json' below.",
                        )
                    m_proxy = re.search(r"Configure HTTP proxy on Portal:\s*(\S+)", line)
                    if m_proxy:
                        addr = m_proxy.group(1)
                        if detect_platform_mode() == "wsl2":
                            win_lan = detect_lan_ipv4(platform_mode="wsl2")
                            if win_lan and not win_lan.startswith("127."):
                                port_part = addr.split(":")[1] if ":" in addr else "8080"
                                addr = f"{win_lan}:{port_part}"
                        wifi = detect_active_wifi_info()
                        with self.lock:
                            self.proxy_addr = addr
                            self.wifi_info = wifi
                        self.set_milestone("ap", "done")
                        self.set_milestone("portal", "active")
                        self.set_banner(
                            "warn",
                            f"Action on Portal: Set HTTP Proxy to {addr} (Wait Before Downloading!)",
                            "Enter the exact Wi-Fi & Proxy values shown in the card below under 'Set Up Manually', trigger System Software Update, and NEVER tap Download until PortALL confirms 'Fetching info.json' below.",
                        )
                    m = re.search(r"Portal connected:\s*(\d+\.\d+\.\d+\.\d+)", line)
                    if m:
                        with self.lock:
                            self.portal_ip = m.group(1)
                        self.set_milestone("portal", "done")
                        if not intercept_seen and not blocked_newer_seen:
                            self.set_milestone("intercept", "active")
                    if "Fetching info.json:" in line and not blocked_newer_seen:
                        intercept_seen = True
                        self.set_milestone("ap", "done")
                        self.set_milestone("portal", "done")
                        self.set_milestone("intercept", "done")
                        self.set_milestone("update", "active")
                        self.log("Confirmed qhen_serve intercepted info.json (capped at 6.0.0).", "ok")
                        self.set_banner(
                            "success",
                            "Safe 6.0.0 Interception Confirmed! You May Download & Install",
                            "qhen_serve intercepted info.json and capped updates at 6.0.0. What you should see: Portal offers System Software Version 6.0.0 (never 8.0.0+). Let it install and reboot into 6.0.0, then stop the proxy.",
                        )
                    if "Blocked PUP targeting firmware" in line:
                        blocked_newer_seen = True
                        self.set_milestone("ap", "done")
                        self.set_milestone("portal", "done")
                        self.set_milestone("intercept", "done")
                        self.set_milestone("update", "done")
                        self.log("Q-HEN blocked an >6.0.0 update because your Portal is already on 6.0.0 or newer!", "ok")
                        self.set_banner(
                            "success",
                            "Portal Already on 6.0.0+ (Newer Update Safely Blocked)",
                            "Q-HEN blocked an update newer than 6.0.0, which means your Portal is already on 6.0.0–7.3.0! Click 'Stop Proxy / Done' and proceed directly to Temporary Root or Permanent Unlock.",
                        )
        finally:
            log_out.close()
            if self.qserve_proc and self.qserve_proc.stdout is not None:
                try:
                    self.qserve_proc.stdout.close()
                except OSError:
                    pass

        if self.cancel_event.is_set():
            raise UserCancelled()
        raise RuntimeError("qhen_serve exited unexpectedly while running the Safe 6.0.0 update proxy.")

    def connect_root_adb(self):
        self.set_milestone("adb", "active")
        ip = self.portal_ip
        if not ip:
            _, neigh = self.run_cmd(["ip", "neigh", "show"], stream=False, check=False)
            m = re.search(r"(10\.42\.0\.\d+)", neigh)
            if m:
                ip = m.group(1)
                with self.lock:
                    self.portal_ip = ip
        if not ip:
            raise RuntimeError("Could not detect Portal IP address.")

        serial = f"{ip}:5555"
        with self.lock:
            self.adb_serial = serial

        self.log(f"Connecting root ADB to {serial}...", "info")
        last_uid = ""
        for attempt in range(1, 7):
            if self.cancel_event.is_set():
                raise UserCancelled()
            self.run_cmd(self.adb_cmd("connect", serial, usb=False, include_serial=False), stream=False, check=False)
            self.run_cmd(self.adb_cmd("root", usb=False), stream=False, check=False)
            time.sleep(1.5 if attempt > 1 else 2.0)
            self.run_cmd(self.adb_cmd("connect", serial, usb=False, include_serial=False), stream=False, check=False)
            rc, uid_out = self.run_cmd(self.adb_cmd("shell", "id", usb=False), stream=False, check=False)
            last_uid = uid_out.strip()
            if rc == 0 and "uid=0(root)" in uid_out:
                break
            if attempt < 6:
                self.log(f"Waiting for root ADB on {serial} (attempt {attempt}/6)...", "warn")
        else:
            raise RuntimeError(f"Root ADB failed on {serial} after retries (got: {last_uid or 'no response'}).")

        self.log(f"Root ADB connected to {serial}!", "ok")
        self.query_portal_free_mb()
        self.set_milestone("adb", "done")

    def _shell_as_shell_ctx(self, inner_cmd):
        """Switch root shell subprocess to u:r:shell:s0 so Android servicemanager allows pm/am."""
        return f"echo -n u:r:shell:s0 > /proc/self/attr/current; {inner_cmd}"

    def _unlock_stock_apk_install(self):
        """Flip Sony stock OS ro.vendor.disable.forbid_installapk to 1 (RAM-only, resets on reboot)."""
        cmd = (
            "F=/dev/__properties__/u:object_r:vendor_audio_prop:s0; "
            "O=$(grep -a -b -o forbid_installapk $F | head -1 | cut -d: -f1); "
            "case $O in ''|*[!0-9]*) O=0;; esac; "
            "if [ $O -gt 3000 ] && [ $O -lt 3600 ]; then "
            "printf 1 | dd of=$F bs=1 seek=$((O+24)) conv=notrunc 2>/dev/null; "
            "fi; "
            "echo FORBID=$(getprop ro.vendor.disable.forbid_installapk)"
        )
        _, out = self.run_cmd(self.adb_cmd("shell", cmd), stream=False, check=False)
        if "FORBID=1" in out:
            self.log("Unlocked stock APK install flag (ro.vendor.disable.forbid_installapk=1).", "ok")
        else:
            self.log(f"Stock APK install flag status: {out.strip() or 'unknown'}", "warn")

    def _restore_dualsense_usb_hub(self):
        """Restore internal DualSense & PS Link USB hub after fw73 usbadb probe (RAM-only)."""
        cmd = (
            "P=/sys/devices/platform/soc/soc:qcom,usb-hub-data/hubPowerCtrl; "
            "if [ -w \"$P\" ]; then "
            "cur=$(cat \"$P\" 2>/dev/null); "
            "if [ \"$cur\" = \"1\" ]; then echo 0 > \"$P\" 2>/dev/null; fi; "
            "echo HUB=$(cat \"$P\" 2>/dev/null); "
            "fi"
        )
        _, out = self.run_cmd(self.adb_cmd("shell", cmd), stream=False, check=False)
        if "HUB=0" in out:
            self.log("Restored internal DualSense & PS Link USB hub (hubPowerCtrl=0).", "ok")

    def list_third_party_pkgs(self):
        if self.mode == "temp_root":
            cmd = self.adb_cmd("shell", self._shell_as_shell_ctx("pm list packages -3"))
        else:
            cmd = self.adb_cmd("shell", "pm", "list", "packages", "-3")
        _, out = self.run_cmd(cmd, stream=False, check=False)
        pkgs = sorted(
            line.replace("package:", "").strip()
            for line in out.splitlines()
            if line.strip().startswith("package:")
        )
        with self.lock:
            self.installed_pkgs = pkgs
        return pkgs

    def install_and_launch_apk(self, apk_path, auto_launch=True):
        apk_path = pathlib.Path(apk_path)
        if not apk_path.is_file():
            raise RuntimeError(f"APK not found: {apk_path}")
        before = set(self.list_third_party_pkgs())
        size_mb = round(apk_path.stat().st_size / (1024 * 1024), 1)
        self.log(f"Installing {apk_path.name} ({size_mb} MB)...", "info")

        if self.mode == "temp_root":
            remote_apk = "/data/local/tmp/_portall_install.apk"
            self._adb_push_verified(apk_path, remote_apk)
            self.run_cmd(self.adb_cmd("shell", "chmod", "644", remote_apk), stream=False, check=False)
            try:
                rc, out = self.run_cmd(
                    self.adb_cmd("shell", self._shell_as_shell_ctx(f"pm install -r -g {remote_apk}")),
                    check=False,
                )
                if rc != 0 or "Success" not in out:
                    rc, out = self.run_cmd(
                        self.adb_cmd("shell", self._shell_as_shell_ctx(f"pm install -r {remote_apk}")),
                        check=False,
                    )
                if rc != 0 or "Success" not in out:
                    fallback = (
                        f"S=$(wc -c < {remote_apk}); "
                        f"cmd package install -r -g -S $S < {remote_apk}"
                    )
                    rc, out = self.run_cmd(
                        self.adb_cmd("shell", self._shell_as_shell_ctx(fallback)),
                        check=False,
                    )
                    if rc != 0 or "Success" not in out:
                        raise RuntimeError(f"APK install failed on stock Portal: {out.strip() or f'exit {rc}'}")
            finally:
                self.run_cmd(self.adb_cmd("shell", "rm", "-f", remote_apk), stream=False, check=False)
        else:
            rc, _ = self.run_cmd(self.adb_cmd("install", "-r", "-g", apk_path), check=False)
            if rc != 0:
                self.run_cmd(self.adb_cmd("install", "-r", apk_path))

        after = self.list_third_party_pkgs()
        self.query_portal_free_mb()
        new_pkgs = [p for p in after if p not in before]
        launch_pkg = new_pkgs[0] if new_pkgs else None
        if not launch_pkg:
            stem = apk_path.stem.lower()
            for stem_kw, pkg_kw in (
                ("portal-launcher", "portalhome"),
                ("peasyo", "peasyo"),
                ("chiaki", "chiaki"),
                ("ps5upload", "ps5upload"),
                ("moonlight", "moonlight"),
                ("artemis", "artemis"),
                ("betterxc", "betterxc"),
                ("ppsspp", "ppsspp"),
                ("lemuroid", "lemuroid"),
                ("fdroid", "fdroid"),
                ("obtainium", "obtainium"),
            ):
                if stem_kw in stem:
                    launch_pkg = next((p for p in after if pkg_kw in p.lower()), None)
                    break
        if auto_launch and launch_pkg:
            self.launch_pkg(launch_pkg)
        else:
            self.log(f"Installed {apk_path.name}.", "ok")

    def launch_pkg(self, pkg_name):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", pkg_name or ""):
            raise RuntimeError(f"Invalid Android package name: {pkg_name}")
        self.log(f"Launching {pkg_name} on Portal...", "info")
        if self.mode == "temp_root":
            cmd = self.adb_cmd(
                "shell",
                self._shell_as_shell_ctx(f"monkey -p {pkg_name} -c android.intent.category.LAUNCHER 1"),
            )
        else:
            cmd = self.adb_cmd("shell", "monkey", "-p", pkg_name, "-c", "android.intent.category.LAUNCHER", "1")
        self.run_cmd(cmd, stream=False, check=False)
        self.log(f"Launch command sent for {pkg_name}.", "ok")

    def uninstall_pkg(self, pkg_name):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", pkg_name or ""):
            raise RuntimeError(f"Invalid Android package name: {pkg_name}")
        self.log(f"Uninstalling {pkg_name} from Portal...", "info")
        if self.mode == "temp_root":
            cmd = self.adb_cmd("shell", self._shell_as_shell_ctx(f"pm uninstall {pkg_name}"))
        else:
            cmd = self.adb_cmd("shell", "pm", "uninstall", pkg_name)
        rc, out = self.run_cmd(cmd, stream=False, check=False)
        if rc == 0 and "Success" in out:
            self.log(f"Removed {pkg_name}.", "ok")
        else:
            self.log(f"Could not uninstall {pkg_name}: {out.strip() or f'exit {rc}'}", "warn")
        self.list_third_party_pkgs()
        self.query_portal_free_mb()

    def uninstall_all_third_party_pkgs(self):
        pkgs = list(self.list_third_party_pkgs())
        if not pkgs:
            self.log("No 3rd-party apps installed on Portal to remove.", "info")
            return
        self.log(f"Removing {len(pkgs)} 3rd-party app(s) from Portal...", "info")
        removed = 0
        for pkg in pkgs:
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", pkg or ""):
                continue
            cmd = (
                self.adb_cmd("shell", self._shell_as_shell_ctx(f"pm uninstall {pkg}"))
                if self.mode == "temp_root"
                else self.adb_cmd("shell", "pm", "uninstall", pkg)
            )
            rc, out = self.run_cmd(cmd, stream=False, check=False)
            if rc == 0 and "Success" in out:
                removed += 1
                self.log(f"Removed {pkg}.", "ok")
            else:
                self.log(f"Skipped {pkg}: {out.strip() or f'exit {rc}'}", "warn")
        self.list_third_party_pkgs()
        self.query_portal_free_mb()
        self.log(f"Cleanup complete: removed {removed} of {len(pkgs)} app(s).", "ok")

    def _set_portal_keep_awake(self, enable=True):
        """Hold a kernel wake lock and keep the screen awake during long decrypt/pull operations."""
        if enable:
            _, cur_to = self.run_cmd(
                self.adb_cmd("shell", self._shell_as_shell_ctx("settings get system screen_off_timeout")),
                stream=False,
                check=False,
            )
            cur_to = cur_to.strip()
            if cur_to.isdigit():
                self._prev_screen_timeout = cur_to
            self.run_cmd(
                self.adb_cmd(
                    "shell",
                    "echo portall_decrypt > /sys/power/wake_lock 2>/dev/null; "
                    + self._shell_as_shell_ctx("svc power stayon true 2>/dev/null; settings put system screen_off_timeout 1800000 2>/dev/null"),
                ),
                stream=False,
                check=False,
            )
            self.log("Portal keep-awake lock acquired for decrypt & pull.", "info")
        else:
            restore_to = self._prev_screen_timeout if self._prev_screen_timeout.isdigit() else "300000"
            self.run_cmd(
                self.adb_cmd(
                    "shell",
                    "echo portall_decrypt > /sys/power/wake_unlock 2>/dev/null; "
                    + self._shell_as_shell_ctx(f"svc power stayon false 2>/dev/null; settings put system screen_off_timeout {restore_to} 2>/dev/null"),
                ),
                stream=False,
                check=False,
            )
            self._prev_screen_timeout = ""

    def _pull_with_progress(self, remote_path, local_path):
        """Run adb pull while polling the growing local file so the UI shows live progress."""
        local_path = pathlib.Path(local_path)
        _, sz_out = self.run_cmd(
            self.adb_cmd("shell", f"stat -c %s {remote_path} 2>/dev/null || wc -c < {remote_path}"),
            stream=False,
            check=False,
        )
        m_sz = re.search(r"(\d+)", sz_out or "")
        total_bytes = int(m_sz.group(1)) if m_sz else 0
        stop_watch = threading.Event()
        started = time.time()
        last_milestone = 0

        def _watch():
            nonlocal last_milestone
            while not stop_watch.wait(1.5):
                if not local_path.is_file():
                    continue
                try:
                    cur = local_path.stat().st_size
                except OSError:
                    continue
                elapsed = max(0.5, time.time() - started)
                mb = cur / (1024 * 1024)
                rate = mb / elapsed
                if total_bytes > 0:
                    tot_mb = total_bytes / (1024 * 1024)
                    pct = min(99.9, (cur * 100.0) / total_bytes)
                    msg = f"Pulling {local_path.name}: {mb:.1f} / {tot_mb:.1f} MB ({pct:.1f}%, {rate:.1f} MB/s)"
                    milestone = (int(pct) // 25) * 25
                    if milestone > last_milestone and milestone in (25, 50, 75):
                        last_milestone = milestone
                        self.log(msg, "live")
                else:
                    msg = f"Pulling {local_path.name}: {mb:.1f} MB ({rate:.1f} MB/s)"
                with self.lock:
                    self.live_progress = msg

        watcher = threading.Thread(target=_watch, daemon=True)
        watcher.start()
        try:
            self.run_cmd(self.adb_cmd("pull", remote_path, local_path))
        finally:
            stop_watch.set()
            watcher.join(timeout=2.0)
            with self.lock:
                self.live_progress = ""

    def _decrypt_pup_offline(self, pup_path, keep_awake_after=False):
        decrypt_bin = resolve_qhen_bin("qhen_pup_decrypt")
        if not decrypt_bin:
            raise RuntimeError("qhen_pup_decrypt binary not found. Run '1. First-Time Linux Setup' first.")

        self.query_portal_free_mb()
        self._set_portal_keep_awake(True)
        succeeded = False
        try:
            self._adb_push_verified(decrypt_bin, "/data/local/tmp/qhen_pup_decrypt")
            self.run_cmd(self.adb_cmd("shell", "chmod", "755", "/data/local/tmp/qhen_pup_decrypt"))

            # Upstream method (ee3b3bf+): stream cached .pup via adb reverse + 127.0.0.1 HTTP server
            handler = functools.partial(QuietDirectoryHandler, directory=str(pup_path.parent))
            httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            local_port = httpd.server_address[1]
            threading.Thread(target=httpd.serve_forever, daemon=True).start()

            rc_rev, _ = self.run_cmd(self.adb_cmd("reverse", "tcp:8000", f"tcp:{local_port}"), stream=False, check=False)
            if rc_rev == 0:
                self.log(f"Streaming {pup_path.name} offline via adb reverse (127.0.0.1:8000 -> host:{local_port}), saving ~1.25 GB on the Portal.", "ok")
                try:
                    self.run_cmd(self.adb_cmd(
                        "shell",
                        f"/data/local/tmp/qhen_pup_decrypt -i http://127.0.0.1:8000/{pup_path.name} -o /data/ota_package/PS_Portal_remote_player_8.0.0.zip",
                    ))
                finally:
                    self.run_cmd(self.adb_cmd("reverse", "--remove", "tcp:8000"), stream=False, check=False)
                    httpd.shutdown()
                    httpd.server_close()

                self.log("Pulling decrypted PS_Portal_remote_player_8.0.0.zip back to PC (~3–6 min)...", "info")
                self._pull_with_progress("/data/ota_package/PS_Portal_remote_player_8.0.0.zip", DECRYPTED_ZIP)
                self.run_cmd(self.adb_cmd("shell", "rm", "-f", "/data/ota_package/PS_Portal_remote_player_8.0.0.zip"), check=False)
                succeeded = True
                return

            # Fallback if adb reverse is unavailable
            httpd.shutdown()
            httpd.server_close()
            self.log("adb reverse unavailable; falling back to pushing 8.0.0.pup to the Portal...", "warn")
            self._adb_push_verified(pup_path, "/data/local/tmp/PS_Portal_remote_player_8.0.0.pup")
            self.run_cmd(self.adb_cmd(
                "shell",
                "/data/local/tmp/qhen_pup_decrypt -i /data/local/tmp/PS_Portal_remote_player_8.0.0.pup -o /data/ota_package/PS_Portal_remote_player_8.0.0.zip",
            ))
            self._pull_with_progress("/data/ota_package/PS_Portal_remote_player_8.0.0.zip", DECRYPTED_ZIP)
            self.run_cmd(self.adb_cmd(
                "shell", "rm", "-f",
                "/data/local/tmp/PS_Portal_remote_player_8.0.0.pup",
                "/data/ota_package/PS_Portal_remote_player_8.0.0.zip",
            ), check=False)
            succeeded = True
        finally:
            if not (succeeded and keep_awake_after):
                self._set_portal_keep_awake(False)

    def _detect_single_usb_adb(self):
        self.usb_adb_mode = True
        _, devices = self.run_cmd(self.adb_cmd("devices", usb=True, include_serial=False), stream=False, check=False)
        online = [ln.split("\t")[0] for ln in devices.splitlines() if "\tdevice" in ln]
        if not online:
            raise RuntimeError(
                "No Portal detected via USB ADB. On Q-HEN Android 15: enable Developer Options -> USB Debugging, swipe down Quick Settings and switch the 'USB Hub' tile from DualSense to USB-C, plug in USB-C, and approve the RSA prompt."
            )
        if len(online) > 1:
            raise RuntimeError(
                f"Multiple ADB devices detected ({', '.join(online)}). Disconnect other Android devices so PortALL only targets your Portal."
            )
        with self.lock:
            self.adb_serial = online[0]
        return online[0]

    def _wait_for_usb_adb_device(self, timeout=120):
        self.usb_adb_mode = True
        self.log("Waiting for Portal to boot back into Android 15 USB ADB...", "info")
        deadline = time.time() + timeout
        while not self.cancel_event.is_set() and time.time() < deadline:
            _, out = self.run_cmd(self.adb_cmd("devices", usb=True, include_serial=False), stream=False, check=False, quiet=True)
            online = [ln.split("\t")[0] for ln in out.splitlines() if "\tdevice" in ln]
            if len(online) == 1:
                with self.lock:
                    self.adb_serial = online[0]
                return online[0]
            if len(online) > 1:
                raise RuntimeError(
                    f"Multiple ADB devices detected ({', '.join(online)}). Disconnect other Android devices."
                )
            time.sleep(2)
        if self.cancel_event.is_set():
            raise UserCancelled()
        raise RuntimeError("Timed out waiting for Portal to return over USB ADB. Check USB Debugging, the Quick Settings 'USB Hub' tile (USB-C), and your cable.")

    def _ensure_usb_root_adb(self):
        self.usb_adb_mode = True
        self.run_cmd(self.adb_cmd("root", usb=True), stream=False, check=False)
        for attempt in range(1, 8):
            if self.cancel_event.is_set():
                raise UserCancelled()
            time.sleep(1.5 if attempt > 1 else 2.0)
            rc, uid_out = self.run_cmd(self.adb_cmd("shell", "id", usb=True), stream=False, check=False, quiet=True)
            if rc == 0 and "uid=0(root)" in uid_out:
                return
        raise RuntimeError("Could not obtain root ADB over USB. Ensure Q-HEN Android 15 is booted and USB Debugging is authorized.")

    def _wait_for_fastboot_device(self, timeout=90):
        pmode = detect_platform_mode()
        if not resolve_fastboot_bin(prefer_windows=(pmode == "wsl2"), platform_mode=pmode):
            raise RuntimeError("fastboot is not installed. Run '1. First-Time Setup' first.")
        self.log("Waiting for Portal in userspace fastbootd mode...", "info")
        deadline = time.time() + timeout
        while not self.cancel_event.is_set() and time.time() < deadline:
            _, out = self.run_cmd(self.fastboot_cmd("devices"), stream=False, check=False, quiet=True)
            devs = []
            for ln in out.splitlines():
                parts = ln.strip().split()
                if len(parts) >= 2 and parts[1] == "fastboot":
                    devs.append(parts[0])
            if len(devs) == 1:
                self.log(f"Detected fastbootd device: {devs[0]}", "ok")
                return devs[0]
            if len(devs) > 1:
                raise RuntimeError(f"Multiple fastboot devices detected ({', '.join(devs)}). Disconnect other devices.")
            time.sleep(1.5)
        if self.cancel_event.is_set():
            raise UserCancelled()
        raise RuntimeError("Timed out waiting for Portal in fastbootd mode. Check USB cable and permissions.")

    def _sleep_cancellable(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            if self.cancel_event.is_set():
                raise UserCancelled()
            time.sleep(min(0.5, max(0.05, end - time.time())))

    def wait_for_usb_sideload_and_flash(self, zip_path):
        self.usb_adb_mode = True
        self.set_milestone("sideload", "active")
        with self.lock:
            self.status = "waiting_sideload"
        self.set_banner(
            "warn",
            "CRITICAL USB ORDER: Enter Android Recovery (~3–5 min)",
            "1) Keep USB-C UNPLUGGED and hold VOLUME UP + Power into Recovery.  2) NOW plug USB-C into your PC and pick 'Apply update from ADB'.  What you should see: Android Recovery displays 'Now send the package you want to apply...'",
        )
        self.log("Waiting for Portal in USB 'sideload' mode...", "info")
        sideload_serial = ""
        pmode = detect_platform_mode()
        while not self.cancel_event.is_set():
            _, out = self.run_cmd(self.adb_cmd("devices", usb=True, include_serial=False), stream=False, check=False, quiet=True)
            sideload_devs = [ln.split("\t")[0] for ln in out.splitlines() if "\tsideload" in ln]
            if sideload_devs:
                sideload_serial = sideload_devs[0]
                break
            if "no permissions" in out and not self.no_sudo and pmode == "linux":
                self.log("Restarting ADB server with elevated permissions...", "warn")
                subprocess.run(["sudo", "-n", "adb", "kill-server"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["sudo", "-n", "adb", "start-server"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)

        if self.cancel_event.is_set():
            raise UserCancelled()

        self.set_banner(
            "info",
            f"Sideloading {zip_path.name} (~3–5 min)...",
            "Do NOT unplug USB-C. What you should see: progress climbs steadily on PC and Portal; pausing near 47% or finishing at 94% is normal.",
        )
        with self.lock:
            self.adb_serial = sideload_serial
        self.run_cmd(self.adb_cmd("sideload", pathlib.Path(zip_path), usb=True))
        self.set_milestone("sideload", "done")
        with self.lock:
            self.status = "done"
            self.ended_at = time.time()
        self.set_banner(
            "success",
            "Complete! Reboot your PlayStation Portal",
            "What you should see: 'Install from ADB completed with status 0' in Android Recovery. Select 'Reboot system now' on the Portal.",
        )

    def start_mode(self, mode, apk_ids=None, local_apk="", options=None):
        apk_ids = apk_ids or []
        options = options or {}
        if mode not in MODE_META:
            raise RuntimeError(f"Unknown mode: {mode}")
        pmode = detect_platform_mode()
        if pmode in ("windows", "macos") and mode not in NATIVE_WIN_MAC_MODES:
            raise RuntimeError(
                f"'{MODE_META[mode]['title']}' requires Linux Q-HEN tools (qhen_serve / ext4 image builder). "
                "On Windows 11, run PortALL inside WSL2 Ubuntu (no Live USB reboot needed), or boot a Linux Mint 27 Live USB."
            )
        use_proxy = bool(options.get("use_proxy", False))
        if pmode == "wsl2" and mode == "safe_update_600" and not use_proxy:
            use_proxy = True
            options = {**options, "use_proxy": True}
        update_method = options.get("update_method", "sideload")
        extra_action = options.get("extra_action", "create")

        # If a previous session was just stopped/cancelled, let its worker finish cleanup briefly.
        prev_thr = self.worker_thread
        if prev_thr and prev_thr.is_alive() and self.cancel_event.is_set():
            prev_thr.join(timeout=2.5)

        with self.lock:
            if self.worker_thread and self.worker_thread.is_alive():
                raise RuntimeError("A session is already running. Stop it first.")
            self.cancel_event.clear()
            self.unlock_event.clear()
            self.play_protect_event.clear()
            self.unlock_approved = False
            self.mode = mode
            self.started_at = time.time()
            self.ended_at = None
            self.status = "running"
            self.portal_ip = ""
            self.proxy_addr = ""
            self.use_proxy = use_proxy
            self.adb_serial = ""
            self.usb_adb_mode = mode in ("usb_apps", "update", "stock", "play_protect", "extra_storage")
            self.portal_free_mb = None
            self.live_progress = ""
            self.model = ""
            self.vendor_device = ""
            self.dry_run_ok = False
            self.battery = ""
            self.gsf_id = ""
            self.extra_size_mb = None
            self._prev_screen_timeout = ""
            self.unlock_blocked = False
            self.unlock_block_reasons = []
            self.installed_pkgs = []
            self.exploit_stage = ""
            self.exploit_stage_since = 0.0
            self.ap_iface = ""
            self.portal_wifi_connected = None
            self._ap_sta_seen_once = False
            self._last_sta_poll = 0.0
            self.last_log_file = ""
            self.logs = []

            net_label = "LAN Proxy" if use_proxy else "Offline Hotspot"
            if mode == "safe_update_600":
                safe_net = "Start Proxy" if use_proxy else "Start Hotspot"
                self.milestones = [
                    {"id": "ap", "label": safe_net, "eta": "~10s", "state": "pending"},
                    {"id": "portal", "label": "Connect Portal", "eta": "~1m", "state": "pending"},
                    {"id": "intercept", "label": "Verify 6.0.0 Cap", "eta": "~30s", "state": "pending"},
                    {"id": "update", "label": "Update to 6.0.0", "eta": "~5–8m", "state": "pending"},
                ]
            elif mode == "temp_root":
                self.milestones = [
                    {"id": "stage", "label": "Prepare", "eta": "~10s", "state": "pending"},
                    {"id": "ap", "label": net_label, "eta": "~10s", "state": "pending"},
                    {"id": "portal", "label": "Connect Portal", "eta": "~1m", "state": "pending"},
                    {"id": "exploit", "label": "Run Exploit", "eta": "~1m", "state": "pending"},
                    {"id": "adb", "label": "Install Apps", "eta": "~30s", "state": "pending"},
                ]
            elif mode == "qremotelan":
                q_sub = options.get("subcmd", "connect")
                self.milestones = [
                    {"id": "qrl", "label": f"qRemoteLan ({q_sub})", "eta": "~30–60s", "state": "pending"},
                ]
            elif mode == "usb_apps":
                self.milestones = [
                    {"id": "adb", "label": "Connect USB", "eta": "~5s", "state": "pending"},
                    {"id": "cache", "label": "Prepare Apps", "eta": "~30s", "state": "pending"},
                    {"id": "install", "label": "Install on Portal", "eta": "~30s", "state": "pending"},
                ]
            elif mode == "unlock":
                self.milestones = [
                    {"id": "stage", "label": "Prepare", "eta": "~10s", "state": "pending"},
                    {"id": "ap", "label": net_label, "eta": "~10s", "state": "pending"},
                    {"id": "portal", "label": "Connect Portal", "eta": "~1m", "state": "pending"},
                    {"id": "exploit", "label": "Run Exploit", "eta": "~1m", "state": "pending"},
                    {"id": "adb", "label": "Connect Portal", "eta": "~15s", "state": "pending"},
                    {"id": "decrypt", "label": "Decrypt 8.0.0", "eta": "~5–10m", "state": "pending"},
                    {"id": "unlock", "label": "Safety Gate & Unlock", "eta": "~3–5m", "state": "pending"},
                    {"id": "build", "label": "Build Android 15", "eta": "~2–4m", "state": "pending"},
                    {"id": "sideload", "label": "USB Install", "eta": "~3–5m", "state": "pending"},
                ]
            elif mode == "update" and update_method == "fastboot":
                self.milestones = [
                    {"id": "adb", "label": "Connect USB", "eta": "~5s", "state": "pending"},
                    {"id": "build", "label": "Build Update", "eta": "~2m", "state": "pending"},
                    {"id": "flash", "label": "Flash System", "eta": "~1–2m", "state": "pending"},
                ]
            elif mode == "play_protect":
                self.milestones = [
                    {"id": "adb", "label": "Connect USB", "eta": "~10s", "state": "pending"},
                    {"id": "read_id", "label": "Read Device ID", "eta": "~5s", "state": "pending"},
                    {"id": "register", "label": "Register Google", "eta": "~1m", "state": "pending"},
                    {"id": "apply", "label": "Apply Fix", "eta": "~15s", "state": "pending"},
                ]
            elif mode == "extra_storage":
                if extra_action == "remove":
                    self.milestones = [
                        {"id": "adb", "label": "Connect USB", "eta": "~5s", "state": "pending"},
                        {"id": "fastboot", "label": "Delete Partition", "eta": "~30s", "state": "pending"},
                        {"id": "finish", "label": "Reboot Portal", "eta": "~10s", "state": "pending"},
                    ]
                else:
                    self.milestones = [
                        {"id": "check", "label": "Check Storage", "eta": "~10s", "state": "pending"},
                        {"id": "fastboot", "label": "Create Partition", "eta": "~45s", "state": "pending"},
                        {"id": "format", "label": "Format & Mount", "eta": "~45s", "state": "pending"},
                    ]
            else:
                self.milestones = [
                    {"id": "build", "label": "Build Firmware", "eta": "~2–3m", "state": "pending"},
                    {"id": "sideload", "label": "USB Install", "eta": "~3–5m", "state": "pending"},
                ]

        self.worker_thread = threading.Thread(
            target=self._worker,
            args=(mode, apk_ids, local_apk, options),
            daemon=True,
        )
        self.worker_thread.start()

    def format_session_log(self, status_override=None):
        with self.lock:
            mode = self.mode or "idle"
            status = status_override or self.status
            model = self.model
            battery = self.battery
            portal_ip = self.portal_ip
            lines = [f"[{item['ts']}] {item['text']}" for item in self.logs]
        header = [
            f"PortALL Session Log ({time.strftime('%Y-%m-%d %H:%M:%S')})",
            f"Mode: {mode} | Status: {status}",
        ]
        meta_bits = []
        if model:
            meta_bits.append(f"Model: {model}")
        if battery:
            meta_bits.append(f"Battery: {battery}%")
        if portal_ip:
            meta_bits.append(f"Portal IP: {portal_ip}")
        if meta_bits:
            header.append(" | ".join(meta_bits))
        header.append("-" * 60)
        return "\n".join(header + lines) + "\n"

    def _save_session_log(self, status_override=None):
        with self.lock:
            if not self.logs:
                return None
            mode = re.sub(r"[^A-Za-z0-9_-]+", "_", self.mode or "session")
        try:
            LOGS_DIR.mkdir(parents=True, exist_ok=True)
            fname = f"portall-{mode}-{time.strftime('%Y%m%d-%H%M%S')}.log"
            dest = LOGS_DIR / fname
            dest.write_text(self.format_session_log(status_override=status_override), encoding="utf-8")
            with self.lock:
                self.last_log_file = str(dest)
            # Prune old logs, keeping the 20 newest
            existing = sorted(LOGS_DIR.glob("portall-*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
            for old in existing[20:]:
                old.unlink(missing_ok=True)
            return dest
        except Exception:
            return None

    def save_log_to_downloads(self):
        dl_dir = detect_downloads_dir()
        dl_dir.mkdir(parents=True, exist_ok=True)
        with self.lock:
            mode = re.sub(r"[^A-Za-z0-9_-]+", "_", self.mode or "session")
        fname = f"portall-{mode}-{time.strftime('%Y%m%d-%H%M%S')}.log"
        dest = dl_dir / fname
        dest.write_text(self.format_session_log(), encoding="utf-8")
        return dest

    def _worker(self, mode, apk_ids, local_apk, options=None):
        options = options or {}
        use_proxy = bool(options.get("use_proxy", False))
        update_method = options.get("update_method", "sideload")
        extra_action = options.get("extra_action", "create")
        widevine_raw = (options.get("widevine_path") or "").strip()
        try:
            widevine_bin = resolve_widevine_path(widevine_raw) if (widevine_raw and mode in ("unlock", "update")) else None
            if widevine_bin is not None:
                self.log(f"Optional Widevine L3 binary enabled (--widevine): {widevine_bin.name}", "info")
            files = find_cached_files()
            ota_bin = resolve_qhen_bin("qhen_ota_build")

            if mode == "safe_update_600":
                if not resolve_qhen_bin("qhen_serve"):
                    raise RuntimeError("Q-HEN is not built yet. Return to Home and click '1. First-Time Linux Setup' first.")
                self.run_safe_update_600(use_proxy=use_proxy)

            elif mode == "usb_apps":
                if not apk_ids and not local_apk:
                    raise RuntimeError("Select at least one app (or local .apk) before starting.")
                self.set_milestone("adb", "active")
                self.set_banner("info", "Checking USB ADB Connection", "Connect your unlocked Android 15 Portal via USB-C (USB Debugging ON, Quick Settings 'USB Hub' tile set to USB-C).")
                self._detect_single_usb_adb()
                self.query_portal_free_mb()
                self.set_milestone("adb", "done")

                self.set_milestone("cache", "active")
                queued = [self.cache_catalog_app(aid) for aid in apk_ids]
                if local_apk:
                    queued.append(APK_DIR / local_apk)
                self.set_milestone("cache", "done")

                self.set_milestone("install", "active")
                self.set_banner("info", f"Installing {len(queued)} App(s) via USB", "Keep USB-C plugged in until installation completes.")
                for apk_path in queued:
                    self.install_and_launch_apk(apk_path, auto_launch=False)
                self.set_milestone("install", "done")
                with self.lock:
                    self.status = "done"
                    self.ended_at = time.time()
                self.set_banner(
                    "success",
                    "Apps Installed!",
                    f"Installed {len(queued)} app(s) onto your Portal. When you unplug USB-C, flip Quick Settings USB Hub back to DualSense so your controller buttons work again.",
                )

            elif mode == "temp_root":
                pmode = detect_platform_mode()
                if pmode in ("windows", "macos"):
                    if not check_mitmproxy_emudhra(platform_mode=pmode) or not (QHEN_DIR / "psportal-6.0.0-root/tools/build_and_flash.py").is_file():
                        raise RuntimeError("First-time setup is incomplete. Return to Home and click '1. First-Time Setup' first.")
                    if pmode == "macos":
                        use_proxy = True
                elif not resolve_qhen_bin("qhen_serve"):
                    raise RuntimeError("Q-HEN is not built yet. Return to Home and click '1. First-Time Linux Setup' first.")
                queued_apks = [self.cache_catalog_app(app_id) for app_id in apk_ids]
                if local_apk:
                    queued_apks.append(APK_DIR / local_apk)

                self.stage_exploit()
                self.run_offline_ap_and_jailbreak(use_proxy=use_proxy)
                self.connect_root_adb()
                self._restore_dualsense_usb_hub()
                self._unlock_stock_apk_install()
                for idx, apk_path in enumerate(queued_apks):
                    self.install_and_launch_apk(apk_path, auto_launch=(idx == len(queued_apks) - 1))
                self.list_third_party_pkgs()
                with self.lock:
                    self.status = "temp_root_ready"
                stop_lbl = "Stop Proxy" if use_proxy else "Stop Hotspot"
                self.set_banner(
                    "success",
                    "Temporary Root Active!",
                    "Your apps and root ADB are running on your Portal with zero permanent changes (reverts cleanly on reboot).",
                )

            elif mode == "unlock":
                unlock_bin = resolve_qhen_bin("qhen_unlock")
                if not resolve_qhen_bin("qhen_serve") or not unlock_bin or not ota_bin:
                    raise RuntimeError("Q-HEN binaries are incomplete. Return to Home and click '1. First-Time Linux Setup' first.")
                if not files["gsi"]:
                    raise RuntimeError(f"Missing cached Android 15 GSI in {CACHE_DIR}. Return to Home and click '2. Prepare Offline Cache' while online.")
                if not (DECRYPTED_ZIP.is_file() and zipfile.is_zipfile(DECRYPTED_ZIP)) and not files["pup"]:
                    raise RuntimeError(f"Missing PS_Portal_remote_player_8.0.0.pup in {CACHE_DIR}. Return to Home and click '2. Prepare Offline Cache' while online.")

                self.stage_exploit()
                self.run_offline_ap_and_jailbreak(use_proxy=use_proxy)
                self.connect_root_adb()

                self.set_milestone("decrypt", "active")
                keep_awake_held = False
                if DECRYPTED_ZIP.is_file() and zipfile.is_zipfile(DECRYPTED_ZIP):
                    self.log("Found valid pre-decrypted PS_Portal_remote_player_8.0.0.zip; reusing it.", "ok")
                else:
                    self.set_banner(
                        "info",
                        "Decrypting & Pulling 8.0.0.pup Offline (~6–10 min, Hands Off Portal)",
                        "Streaming firmware via adb reverse. It's normal if the Portal returns to the PS symbol or dims. PortALL is keeping it awake in the background and will pause at the Safety Gate before anything permanent happens.",
                    )
                    self._decrypt_pup_offline(files["pup"], keep_awake_after=True)
                    keep_awake_held = True
                self.set_milestone("decrypt", "done")

                # MANDATORY SAFETY GATE: THREAD BLOCKS HERE UNTIL EXPLICIT USER APPROVAL
                self.set_milestone("unlock", "active")
                _, model = self.run_cmd(self.adb_cmd("shell", "getprop", "ro.product.model"), stream=False, check=False)
                _, vendor_dev = self.run_cmd(self.adb_cmd("shell", "getprop", "ro.product.vendor.device"), stream=False, check=False)
                _, bat = self.run_cmd(self.adb_cmd("shell", "cat", "/sys/class/power_supply/battery/capacity"), stream=False, check=False)
                model = model.strip() or "unknown"
                vendor_dev = vendor_dev.strip() or "unknown"
                bat = bat.strip() or "unknown"

                reasons = []
                if any(b in model or b in vendor_dev for b in BLOCKED_MODELS):
                    reasons.append(f"Unsupported 128 GB model detected ({model} / {vendor_dev}). Unlocking will brick this device.")
                if bat.isdigit() and int(bat) < 60:
                    reasons.append(f"Battery is {bat}% (must be at least 60% before unlocking).")

                # Run upstream read-only preflight (--install --dry-run) before presenting the Safety Gate
                self.log("Running read-only Q-HEN unlock preflight (qhen_unlock --install --dry-run)...", "info")
                self._adb_push_verified(unlock_bin, "/data/local/tmp/qhen_unlock")
                self.run_cmd(self.adb_cmd("shell", "chmod", "755", "/data/local/tmp/qhen_unlock"))
                dry_rc, dry_out = self.run_cmd(
                    self.adb_cmd("shell", "/data/local/tmp/qhen_unlock", "--install", "--dry-run"),
                    check=False,
                )
                dry_ok = (dry_rc == 0) and ("[-]" not in dry_out)
                if not dry_ok:
                    dry_err = next((ln.strip() for ln in reversed(dry_out.splitlines()) if ln.strip()), f"exit {dry_rc}")
                    reasons.append(f"Upstream qhen_unlock --dry-run preflight failed: {dry_err}")
                else:
                    self.log("Read-only qhen_unlock --dry-run preflight passed.", "ok")

                with self.lock:
                    self.model = model
                    self.vendor_device = vendor_dev
                    self.dry_run_ok = dry_ok
                    self.battery = bat
                    self.unlock_blocked = len(reasons) > 0
                    self.unlock_block_reasons = reasons
                    self.status = "confirm_unlock"

                self.set_banner(
                    "danger",
                    "PAUSED AT BRICK-RISK GATE: Nothing Permanent Has Happened Yet",
                    "Review your detected Hardware, Battery, and Q-HEN Dry-Run below. You can safely click Cancel to abort with zero permanent changes.",
                )
                self.log(f"Paused at Safety Gate. Model={model} (vendor={vendor_dev}), Battery={bat}%, DryRun={'OK' if dry_ok else 'FAILED'}.", "warn")

                self.unlock_event.wait()
                if keep_awake_held:
                    self._set_portal_keep_awake(False)
                if self.cancel_event.is_set() or not self.unlock_approved or self.unlock_blocked:
                    self.run_cmd(
                        self.adb_cmd("shell", "rm", "-f", "/data/local/tmp/qhen_pup_decrypt", "/data/local/tmp/qhen_unlock"),
                        stream=False,
                        check=False,
                    )
                    self._restore_dualsense_usb_hub()
                    self.stop_qserve()
                    with self.lock:
                        self.status = "stopped"
                        self.ended_at = time.time()
                    self.set_milestone("unlock", "error")
                    self.set_banner(
                        "warn",
                        "Bootloader Unlock Safely Cancelled",
                        "Nothing permanent was modified. Hold Power (~3s) -> Turn Off (or Restart) on your Portal to return cleanly to stock.",
                    )
                    self.log("Bootloader unlock cancelled safely.", "warn")
                    return

                with self.lock:
                    self.status = "running"
                self.set_banner(
                    "danger",
                    "Unlocking Bootloader: HANDS OFF PORTAL (~3–5 min)",
                    "The Portal will wipe data and automatically reboot 3 TIMES while Android 15 builds on your PC. What you should see: an 'unlocked / different OS' notice on boot before entering Android Recovery.",
                )
                unlock_rc, unlock_out = self.run_cmd(
                    self.adb_cmd("shell", "/data/local/tmp/qhen_unlock", "--install"),
                    check=False,
                )
                if "[-]" in unlock_out:
                    err_line = next((ln.strip() for ln in reversed(unlock_out.splitlines()) if "[-]" in ln), unlock_out.strip())
                    raise RuntimeError(f"qhen_unlock --install reported an error: {err_line}")
                self.set_milestone("unlock", "done")

                self.set_milestone("build", "active")
                out_ota = QHEN_DIR / "PS_Portal_remote_player_8.0.0_gsi.zip"
                self.run_cmd(
                    build_qhen_ota_gsi_cmd(
                        ota_bin, files["gsi"], DECRYPTED_ZIP, out_ota,
                        widevine_path=widevine_bin,
                    ),
                    cwd=QHEN_DIR,
                )
                self.set_milestone("build", "done")
                self.stop_qserve()
                self.wait_for_usb_sideload_and_flash(out_ota)

            elif mode == "update":
                if not ota_bin:
                    raise RuntimeError("qhen_ota_build not found. Run '1. First-Time Linux Setup' first.")
                if not files["gsi"]:
                    raise RuntimeError(f"Missing cached Android 15 GSI in {CACHE_DIR}.")
                if not (DECRYPTED_ZIP.is_file() and zipfile.is_zipfile(DECRYPTED_ZIP)):
                    raise RuntimeError(f"Missing decrypted stock zip at {DECRYPTED_ZIP}.")

                if update_method == "fastboot":
                    pmode = detect_platform_mode()
                    if not resolve_fastboot_bin(prefer_windows=(pmode == "wsl2"), platform_mode=pmode):
                        raise RuntimeError("fastboot is not installed. Run '1. First-Time Setup' first.")
                    self.set_milestone("adb", "active")
                    self.set_banner(
                        "info",
                        "Checking USB ADB Connection",
                        "Connect your unlocked Android 15 Portal via USB-C (USB Debugging ON, Quick Settings 'USB Hub' tile set to USB-C).",
                    )
                    self._detect_single_usb_adb()
                    self.set_milestone("adb", "done")

                    self.set_milestone("build", "active")
                    self.set_banner(
                        "info",
                        "Building Fastbootd Images (~2 min)",
                        "Building only system.img and vbmeta_system.img (--gsi --images). Keeps user data and /sdcard/Extra intact.",
                    )
                    img_dir = QHEN_DIR / "gsi_images"
                    if img_dir.exists():
                        shutil.rmtree(img_dir)
                    self.run_cmd(
                        build_qhen_ota_gsi_cmd(
                            ota_bin, files["gsi"], DECRYPTED_ZIP, img_dir,
                            images_only=True, widevine_path=widevine_bin,
                        ),
                        cwd=QHEN_DIR,
                    )
                    sys_img = img_dir / "system.img"
                    vbmeta_sys_img = img_dir / "vbmeta_system.img"
                    if not sys_img.is_file() or not vbmeta_sys_img.is_file():
                        raise RuntimeError(f"Expected system.img and vbmeta_system.img in {img_dir}, but they were not generated.")
                    self.set_milestone("build", "done")

                    self.set_milestone("flash", "active")
                    self.set_banner(
                        "warn",
                        "Flashing System Images via fastbootd (~1–2 min, Do NOT Unplug USB-C)",
                        "Rebooting Portal into userspace fastbootd and flashing ONLY system and vbmeta_system.",
                    )
                    self.run_cmd(self.adb_cmd("reboot", "fastboot", usb=True))
                    fb_serial = self._wait_for_fastboot_device()
                    self.run_cmd(self.fastboot_cmd("-s", fb_serial, "flash", "system", sys_img))
                    self.run_cmd(self.fastboot_cmd("-s", fb_serial, "flash", "vbmeta_system", vbmeta_sys_img))
                    self.run_cmd(self.fastboot_cmd("-s", fb_serial, "reboot"))
                    self.set_milestone("flash", "done")
                    with self.lock:
                        self.status = "done"
                        self.ended_at = time.time()
                    self.set_banner(
                        "success",
                        "Quick Update Complete!",
                        "Updated system & vbmeta_system via fastbootd. Your apps, data, and /sdcard/Extra were preserved. When you unplug USB-C, flip Quick Settings USB Hub back to DualSense so your controller buttons work again.",
                    )
                else:
                    self.set_milestone("build", "active")
                    self.set_banner("info", "Building No-Wipe Q-HEN Update (~2–3 min)", "Rebuilding Android 15 GSI with --no-wipe to keep your apps and data.")
                    out_ota = QHEN_DIR / "PS_Portal_remote_player_8.0.0_gsi_nowipe.zip"
                    self.run_cmd(
                        build_qhen_ota_gsi_cmd(
                            ota_bin, files["gsi"], DECRYPTED_ZIP, out_ota,
                            no_wipe=True, widevine_path=widevine_bin,
                        ),
                        cwd=QHEN_DIR,
                    )
                    self.set_milestone("build", "done")
                    self.wait_for_usb_sideload_and_flash(out_ota)

            elif mode == "play_protect":
                self.set_milestone("adb", "active")
                self.set_banner(
                    "info",
                    "Connecting USB Root ADB",
                    "Connect your unlocked Android 15 Portal via USB-C (USB Debugging ON, Quick Settings 'USB Hub' tile set to USB-C).",
                )
                self._detect_single_usb_adb()
                self._ensure_usb_root_adb()
                self.set_milestone("adb", "done")

                self.set_milestone("read_id", "active")
                self.set_banner(
                    "info",
                    "Reading Google Services Framework (GSF) ID",
                    "Reading decimal android_id from GMS Checkin.xml...",
                )
                _, id_out = self.run_cmd(
                    self.adb_cmd(
                        "shell",
                        'grep \'name="android_id"\' /data/user/0/com.google.android.gms/shared_prefs/Checkin.xml',
                    ),
                    stream=False,
                    check=False,
                )
                m_id = re.search(r'value="(\d+)"', id_out or "")
                if not m_id:
                    self.run_cmd(self.adb_cmd("unroot"), stream=False, check=False)
                    raise RuntimeError(
                        "Could not find decimal android_id in Checkin.xml. Open the Play Store once on your Portal while connected to Wi-Fi, then try again."
                    )
                gsf_id = m_id.group(1)
                with self.lock:
                    self.gsf_id = gsf_id
                    self.status = "play_protect_wait"
                self.log(f"Found decimal GSF Android ID: {gsf_id}", "ok")
                self.set_milestone("read_id", "done")

                self.set_milestone("register", "active")
                self.set_banner(
                    "warn",
                    "Register Your GSF ID on Google's Uncertified Page",
                    "1) Copy your decimal GSF ID below.  2) Open google.com/android/uncertified/ and submit it (What you should see: 'Android ID registered' beneath the form).  3) Return here and click 'Apply Certification Now'.",
                )
                self.play_protect_event.wait()
                if self.cancel_event.is_set():
                    self.run_cmd(self.adb_cmd("unroot"), stream=False, check=False)
                    raise UserCancelled()
                self.set_milestone("register", "done")

                with self.lock:
                    self.status = "running"
                self.set_milestone("apply", "active")
                self.set_banner(
                    "info",
                    "Applying Certification & Clearing Stale GMS Cache (~15s)",
                    "Triggering fresh Google check-in broadcasts and clearing stale compliance cache files...",
                )
                self.run_cmd(
                    self.adb_cmd("shell", "am", "broadcast", "-a", "android.server.checkin.CHECKIN", "-p", "com.google.android.gms"),
                    check=False,
                )
                self.run_cmd(
                    self.adb_cmd(
                        "shell", "am", "broadcast",
                        "-a", "android.provider.Telephony.SECRET_CODE",
                        "-d", "android_secret_code://2432546",
                        "-p", "com.google.android.gms",
                    ),
                    check=False,
                )
                self._sleep_cancellable(5.0)
                clear_script = (
                    'for cache_file in /data/user/0/*/cache/gmscompliance.pb; do '
                    '[ -f "$cache_file" ] || continue; '
                    'am force-stop "$(echo "$cache_file" | cut -d/ -f5)"; '
                    'rm -f "$cache_file"; '
                    'done; '
                    'am force-stop com.google.android.gms; '
                    'rm -f /data/user/0/com.google.android.gms/files/gmscompliance/shared/cache.pb'
                )
                self.run_cmd(self.adb_cmd("shell", clear_script), check=False)
                self.run_cmd(self.adb_cmd("unroot"), stream=False, check=False)
                self.set_milestone("apply", "done")
                with self.lock:
                    self.status = "done"
                    self.ended_at = time.time()
                self.set_banner(
                    "success",
                    "Play Protect Certification Applied!",
                    "Reopen the Google Play Store on your Portal. When you unplug USB-C, flip Quick Settings USB Hub back to DualSense so your controller buttons work again.",
                )

            elif mode == "extra_storage":
                pmode = detect_platform_mode()
                if not resolve_fastboot_bin(prefer_windows=(pmode == "wsl2"), platform_mode=pmode):
                    raise RuntimeError("fastboot is not installed. Run '1. First-Time Setup' first.")

                if extra_action == "remove":
                    self.set_milestone("adb", "active")
                    self.set_banner("info", "Checking USB ADB Connection", "Connect your unlocked Android 15 Portal via USB-C (USB Debugging ON, Quick Settings 'USB Hub' tile set to USB-C).")
                    self._detect_single_usb_adb()
                    self.set_milestone("adb", "done")

                    self.set_milestone("fastboot", "active")
                    self.set_banner(
                        "warn",
                        "Removing Extra Storage Partition (/sdcard/Extra)",
                        "Rebooting into fastbootd and deleting logical partition 'extra'. Keep USB-C connected.",
                    )
                    self.run_cmd(self.adb_cmd("reboot", "fastboot", usb=True))
                    fb_serial = self._wait_for_fastboot_device()
                    self.run_cmd(self.fastboot_cmd("-s", fb_serial, "delete-logical-partition", "extra"))
                    self.set_milestone("fastboot", "done")

                    self.set_milestone("finish", "active")
                    self.run_cmd(self.fastboot_cmd("-s", fb_serial, "reboot"))
                    self.set_milestone("finish", "done")
                    with self.lock:
                        self.status = "done"
                        self.ended_at = time.time()
                    self.set_banner(
                        "success",
                        "Extra Storage Partition Removed!",
                        "Logical partition 'extra' was deleted cleanly and your Portal is rebooting into Android 15. When you unplug USB-C, flip Quick Settings USB Hub back to DualSense so your controller buttons work again.",
                    )
                else:
                    self.set_milestone("check", "active")
                    self.set_banner("info", "Inspecting Super Partition Space (lpdump)", "Connect your unlocked Android 15 Portal via USB-C (USB Debugging ON, Quick Settings 'USB Hub' tile set to USB-C).")
                    self._detect_single_usb_adb()
                    _, lp_raw = self.run_cmd(self.adb_cmd("shell", "lpdump", "--json"), stream=False)
                    try:
                        lp_data = json.loads(lp_raw)
                    except Exception as exc:
                        raise RuntimeError(f"Failed to parse lpdump --json output from Portal: {exc}")

                    existing_names = {p.get("name") for p in lp_data.get("partitions", []) if isinstance(p, dict)}
                    if "extra" in existing_names:
                        raise RuntimeError(
                            "Logical partition 'extra' already exists on this Portal. Choose 'Remove /sdcard/Extra' first if you want to recreate it."
                        )

                    group_maxes = [
                        int(g["maximum_size"])
                        for g in lp_data.get("groups", [])
                        if int(g.get("maximum_size", 0)) > 0
                    ]
                    super_dev = lp_data.get("super_device", {})
                    max_sz = min(group_maxes) if group_maxes else (int(super_dev["total_size"]) - 4 * 1024 * 1024)
                    used_sz = int(super_dev["used_size"])
                    reserve = 256 * 1024 * 1024  # 256 MiB headroom for future fastbootd system updates
                    free_sz = max(0, max_sz - used_sz - reserve)
                    size_bytes = (free_sz // (1024 * 1024)) * (1024 * 1024)
                    size_mib = size_bytes // (1024 * 1024)
                    if size_bytes < 64 * 1024 * 1024:
                        raise RuntimeError(
                            f"Not enough unallocated space left in super partition (computed {size_mib} MiB after 256 MiB safety reserve)."
                        )
                    with self.lock:
                        self.extra_size_mb = size_mib
                    self.log(f"Computed 1 MiB-aligned extra partition size: {size_bytes} bytes ({size_mib} MiB, leaving 256 MiB reserve).", "ok")
                    self.set_milestone("check", "done")

                    self.set_milestone("fastboot", "active")
                    self.set_banner(
                        "warn",
                        f"Creating /sdcard/Extra ({size_mib} MiB) in fastbootd (Do NOT Unplug USB-C)",
                        "Rebooting into userspace fastbootd, creating logical partition 'extra', and rebooting back to Android 15.",
                    )
                    self.run_cmd(self.adb_cmd("reboot", "fastboot", usb=True))
                    fb_serial = self._wait_for_fastboot_device()
                    self.run_cmd(self.fastboot_cmd("-s", fb_serial, "create-logical-partition", "extra", str(size_bytes)))
                    self.run_cmd(self.fastboot_cmd("-s", fb_serial, "reboot"))
                    self.set_milestone("fastboot", "done")

                    self.set_milestone("format", "active")
                    self.set_banner(
                        "info",
                        "Formatting & Mounting /sdcard/Extra (~45s)",
                        "Waiting for Android 15 to finish booting over USB ADB, then formatting ext4 and running qhen.sh mount-extra.",
                    )
                    self._wait_for_usb_adb_device()
                    self._ensure_usb_root_adb()
                    self.run_cmd(
                        self.adb_cmd(
                            "shell",
                            "mke2fs -t ext4 -m 0 -F /dev/block/mapper/extra && /system/bin/sh /system/etc/qhen.sh mount-extra",
                        )
                    )
                    self.run_cmd(self.adb_cmd("unroot"), stream=False, check=False)
                    self.set_milestone("format", "done")
                    with self.lock:
                        self.status = "done"
                        self.ended_at = time.time()
                    self.set_banner(
                        "success",
                        f"/sdcard/Extra Ready (+{size_mib} MiB)!",
                        "Mounted at /sdcard/Extra and configured to auto-mount on every boot. When you unplug USB-C, flip Quick Settings USB Hub back to DualSense so your controller buttons work again.",
                    )

            elif mode == "qremotelan":
                q_sub = (options.get("subcmd") or "connect").strip()
                q_ps5 = (options.get("ps5_ip") or "").strip()
                q_portal = (options.get("portal_ip") or "").strip()
                q_skip = bool(options.get("skip_inject", False))
                self.set_milestone("qrl", "active")
                self.set_banner(
                    "info",
                    f"Running qRemoteLan ({q_sub})",
                    "Make sure both your rooted Portal and homebrew PS5 (with qremotelan.elf loaded) are on the same home LAN.",
                )
                rc = self.run_qremotelan_cmd(q_sub, portal_ip=q_portal, ps5_ip=q_ps5, skip_inject=q_skip)
                if rc != 0:
                    raise RuntimeError(f"qRemoteLan {q_sub} failed (exit code {rc}). See live logs below.")
                self.set_milestone("qrl", "done")
                with self.lock:
                    self.status = "done"
                    self.ended_at = time.time()
                if q_sub == "connect":
                    self.set_banner(
                        "success",
                        "qRemoteLan Connected!",
                        "Hooks are resident in Portal RAM. Press the PS button on your Portal and tap Connect (PC no longer needed while playing).",
                    )
                else:
                    self.set_banner(
                        "success",
                        f"qRemoteLan {q_sub} Complete",
                        "See the live output below for details.",
                    )

            elif mode == "stock":
                if not ota_bin:
                    raise RuntimeError("qhen_ota_build not found. Run '1. First-Time Linux Setup' first.")
                if not (DECRYPTED_ZIP.is_file() and zipfile.is_zipfile(DECRYPTED_ZIP)):
                    raise RuntimeError(f"Missing decrypted stock zip at {DECRYPTED_ZIP}.")
                self.set_milestone("build", "active")
                self.set_banner(
                    "warn",
                    "Building Signed Stock OTA (~2–3 min)",
                    "Rebuilding signed stock OTA (--stock; keeps Q-HEN unlock chain and never passes --unpatched).",
                )
                out_ota = QHEN_DIR / "PS_Portal_remote_player_8.0.0_stock.zip"
                self.run_cmd([
                    ota_bin,
                    "--stock",
                    "-i", DECRYPTED_ZIP,
                    "-o", out_ota,
                ], cwd=QHEN_DIR)
                self.set_milestone("build", "done")
                self.wait_for_usb_sideload_and_flash(out_ota)

        except UserCancelled:
            self.stop_qserve()
            already_stopped = False
            with self.lock:
                already_stopped = (self.status == "stopped")
            if not already_stopped:
                self.log("Session cancelled cleanly by user.", "warn")
            self._save_session_log(status_override="stopped")
            with self.lock:
                self.live_progress = ""
                self.status = "stopped"
                if self.started_at and self.ended_at is None:
                    self.ended_at = time.time()
            self.set_banner("warn", "Cancelled by User", self._cancel_banner_msg())
        except Exception as exc:
            self.stop_qserve()
            self.fail_active_milestone()
            self.log(f"ERROR: {exc}", "error")
            self._save_session_log(status_override="error")
            err_str = str(exc)
            is_soft_miss = ("s2=1" in err_str.lower()) or ("stage-2" in err_str.lower())
            with self.lock:
                self.live_progress = ""
                self.exploit_stage = ""
                self.exploit_stage_since = 0.0
                self.status = "error"
                self.ended_at = time.time()
            if is_soft_miss:
                self.set_banner(
                    "warn",
                    "Missed This Boot (Nothing Was Changed)",
                    "Not your fault! This happens on roughly 1 in 3 boots and nothing on your Portal was touched. Hold Power (~3s) on your Portal -> Restart, wait for it to boot, then click Try Again.",
                )
            else:
                self.set_banner("danger", "Stopped With an Error", err_str)
        finally:
            if not self.last_log_file:
                self._save_session_log()


ENGINE = None


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>PortALL | Everything for your PS Portal in one place.</title>
<style>
  :root {
    --bg: #0f172a; --card: #1b263b; --inner: #111c30; --border: #2e3f5b;
    --text: #eef2f6; --muted: #9aa9bf; --blue: #2563eb;
    --sage-bg: rgba(167, 223, 184, 0.08);
    --sage-border: rgba(146, 210, 170, 0.32);
    --sage-text: #bfe8cd;
    --sage-btn: #2f7d5c;
    --amber-bg: rgba(251, 191, 36, 0.08); --amber-border: rgba(217, 155, 45, 0.35); --amber-text: #f3d285;
    --red-bg: rgba(239, 68, 68, 0.09); --red-border: rgba(220, 76, 76, 0.38); --red-text: #f5b0b0;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); line-height: 1.4; }
  a { color: #93c5fd; text-decoration: none; }
  a:hover { text-decoration: underline; }
  .wrap { max-width: 1020px; margin: 0 auto; padding: 14px 18px; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 13px; padding: 14px 16px; margin-bottom: 13px; }
  .hero-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 14px; flex-wrap: nowrap; }
  .hero-top > div:first-child { flex: 1; min-width: 0; }
  .hero-top > .row { flex-shrink: 0; }
  @media (max-width: 640px) { .hero-top { flex-wrap: wrap; } }
  h1 { margin: 0; font-size: 1.45rem; letter-spacing: -0.015em; }
  .subtitle { color: var(--muted); font-size: 0.85rem; margin-top: 2px; }

  .top-notices { display: flex; flex-direction: column; gap: 9px; margin-top: 10px; }
  .notice-disclaimer { padding: 9px 12px; border-radius: 9px; background: rgba(251, 191, 36, 0.07); border: 1px solid rgba(217, 155, 45, 0.34); color: #ebd9b0; font-size: 0.79rem; }
  .notice-needs { padding: 9px 12px; border-radius: 9px; background: var(--inner); border: 1px solid var(--border); color: #cbd5e1; font-size: 0.79rem; }
  .notice-needs ul { margin: 5px 0 0 18px; padding: 0; }
  .notice-needs li { margin-bottom: 2px; }

  .divider { border: 0; border-top: 1px solid var(--border); margin: 11px 0 10px; }
  .req-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }

  /* Flat non-clickable status indicators (visually distinct from buttons) */
  .status-grid { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 9px; }
  .stat { font-size: 0.72rem; padding: 3px 8px; border-radius: 5px; border: 1px solid transparent; background: rgba(15, 23, 42, 0.55); color: var(--muted); display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; cursor: default; user-select: none; }
  .stat .dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; flex-shrink: 0; }
  .stat.ok { color: var(--sage-text); background: var(--sage-bg); }
  .stat.ok .dot { background: #6ee7b7; }
  .stat.warn { color: var(--amber-text); background: var(--amber-bg); }
  .stat.warn .dot { background: #fbbf24; }
  .stat.bad { color: var(--red-text); background: var(--red-bg); }
  .stat.bad .dot { background: #f87171; }

  /* Fixed-height anti-jump progress bar */
  .prep-bar { margin-top: 10px; padding: 0 11px; height: 36px; border-radius: 8px; font-size: 0.8rem; border: 1px solid var(--border); background: var(--inner); color: #cde2fe; display: flex; justify-content: space-between; align-items: center; gap: 10px; overflow: hidden; }
  .prep-text { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; flex: 1; min-width: 0; }
  .prep-bar.ok { background: var(--sage-bg); border-color: var(--sage-border); color: var(--sage-text); }
  .prep-bar.warn { background: var(--amber-bg); border-color: var(--amber-border); color: var(--amber-text); }
  .prep-bar.error { background: var(--red-bg); border-color: var(--red-border); color: var(--red-text); }

  /* Clearly clickable elevated buttons */
  button, select { font: inherit; border-radius: 8px; padding: 7px 12px; cursor: pointer; }
  select { background: var(--card); color: var(--text); font-size: 0.83rem; border: 1px solid #475569; }
  button {
    background: var(--blue); color: #fff; font-weight: 600; font-size: 0.83rem;
    border: 1px solid rgba(255,255,255,0.22);
    box-shadow: 0 2px 5px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255,255,255,0.16);
    transition: transform 0.08s ease, filter 0.12s ease;
  }
  button:hover:not(:disabled) { filter: brightness(1.12); transform: translateY(-1px); }
  button:active:not(:disabled) { transform: translateY(0); }
  button:disabled { opacity: 0.45; cursor: not-allowed; box-shadow: none; }
  button.secondary { background: #334563; color: #f1f5f9; border-color: #5b7196; }
  button.sage { background: var(--sage-btn); color: #f0fdf4; border-color: rgba(167, 243, 208, 0.38); }
  button.danger { background: #c53030; color: #fff; border-color: rgba(254, 202, 202, 0.35); }
  button.small { padding: 5px 10px; font-size: 0.76rem; }

  .sec-header { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
  .sec-title { font-size: 1.02rem; font-weight: 700; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .badge, .eta-tag { display: inline-flex; align-items: center; height: 21px; padding: 0 6px; border-radius: 5px; font-size: 0.67rem; font-weight: 700; letter-spacing: 0.03em; line-height: 1; white-space: nowrap; user-select: none; }
  .badge { text-transform: uppercase; }
  .badge.safe { background: var(--sage-bg); border: 1px solid var(--sage-border); color: var(--sage-text); }
  .badge.perm { background: var(--red-bg); border: 1px solid var(--red-border); color: var(--red-text); }
  .badge.usb { background: rgba(59, 130, 246, 0.14); border: 1px solid rgba(96, 165, 250, 0.35); color: #bfdbfe; }
  .badge.untested { background: var(--amber-bg); border: 1px solid var(--amber-border); color: var(--amber-text); }
  .eta-tag { color: var(--muted); background: rgba(255,255,255,0.04); border: 1px solid var(--border); font-weight: 600; flex-shrink: 0; }

  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 11px; }
  .grid-3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 11px; }
  .panel { background: var(--inner); border: 1px solid var(--border); border-radius: 10px; padding: 13px 14px; display: flex; flex-direction: column; justify-content: space-between; gap: 12px; }
  .panel.safe-panel { border-color: var(--sage-border); background: linear-gradient(180deg, rgba(167, 223, 184, 0.04), var(--inner) 75px); }
  .panel.perm-panel { border-color: rgba(220, 96, 96, 0.38); background: linear-gradient(180deg, rgba(239, 68, 68, 0.045), var(--inner) 75px); }
  .panel h3 { margin: 0; font-size: 0.96rem; line-height: 1.25; }
  .panel p { margin: 5px 0 0; font-size: 0.81rem; color: var(--muted); }
  .panel-foot { display: flex; flex-direction: column; gap: 8px; }
  .panel-tags { display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: nowrap; }
  .panel-tags .row { flex-wrap: nowrap; min-width: 0; }

  .app-list { display: flex; flex-direction: column; gap: 7px; }
  .choice-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  @media (max-width: 680px) { .choice-grid { grid-template-columns: 1fr; } }
  .choice-card {
    display: flex; align-items: flex-start; gap: 10px;
    padding: 11px 13px; border-radius: 9px; cursor: pointer;
    background: var(--inner); border: 1px solid var(--border);
    transition: border-color 0.14s ease, background 0.14s ease, box-shadow 0.14s ease;
    text-align: left; user-select: none;
  }
  .choice-card:hover { border-color: #4b658f; background: #141f35; }
  .choice-card.selected {
    border-color: #60a5fa;
    background: rgba(59, 130, 246, 0.11);
    box-shadow: inset 0 0 0 1px rgba(96, 165, 250, 0.25);
  }
  .choice-radio {
    width: 16px; height: 16px; margin-top: 2px; border-radius: 50%; flex-shrink: 0;
    border: 2px solid #64748b; display: inline-flex; align-items: center; justify-content: center;
  }
  .choice-card.selected .choice-radio { border-color: #60a5fa; }
  .choice-card.selected .choice-radio::after {
    content: ""; width: 8px; height: 8px; border-radius: 50%; background: #60a5fa;
  }
  .choice-title { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; font-size: 0.86rem; font-weight: 700; color: var(--text); }
  .choice-desc { font-size: 0.77rem; color: var(--muted); margin-top: 3px; line-height: 1.35; }
  .app-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 8px 10px; border-radius: 9px; background: var(--inner); border: 1px solid var(--border); }
  .app-row label { display: flex; align-items: flex-start; gap: 9px; cursor: pointer; font-size: 0.85rem; flex: 1; }
  .app-meta { color: var(--muted); font-size: 0.76rem; display: block; margin-top: 2px; }
  .size-tag { font-size: 0.72rem; color: #cde2fe; background: rgba(59, 130, 246, 0.12); border: 1px solid rgba(96, 165, 250, 0.25); padding: 2px 7px; border-radius: 5px; white-space: nowrap; user-select: none; }
  .mini-stat { font-size: 0.71rem; padding: 2px 6px; border-radius: 5px; color: var(--muted); background: rgba(255,255,255,0.04); white-space: nowrap; user-select: none; }
  .mini-stat.ok { background: var(--sage-bg); color: var(--sage-text); }

  .budget-box { background: var(--inner); border: 1px solid var(--border); border-radius: 10px; padding: 11px 13px; margin-top: 11px; }
  .budget-bar { height: 7px; border-radius: 999px; background: #1e293b; overflow: hidden; margin-top: 7px; }
  .budget-fill { height: 100%; background: var(--sage-btn); transition: width 0.25s ease; }

  .step-preview { margin: 8px 0 0 18px; padding: 0; font-size: 0.83rem; color: #cbd5e1; }
  .step-preview li { margin-bottom: 4px; }

  .disclaimer-box { background: rgba(251, 191, 36, 0.07); border: 1px solid rgba(217, 155, 45, 0.35); border-radius: 10px; padding: 11px 13px; font-size: 0.82rem; color: #e9d9b4; }
  .disclaimer-box ul { margin: 5px 0 0 18px; padding: 0; }
  .disclaimer-box li { margin-bottom: 3px; }

  details summary { cursor: pointer; font-weight: 600; font-size: 0.84rem; color: var(--muted); }
  details[open] summary { color: var(--text); }
  .credits-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 8px; margin-top: 9px; }
  .credit-item { background: var(--inner); border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px; font-size: 0.79rem; }
  .credit-item strong { display: block; font-size: 0.83rem; }
  .credit-item span { color: var(--muted); font-size: 0.75rem; }

  .row { display: flex; gap: 7px; flex-wrap: wrap; align-items: center; }

  .banner { padding: 14px 17px; min-height: 76px; display: flex; flex-direction: column; justify-content: center; border-radius: 11px; border: 1px solid var(--border); margin-bottom: 12px; }
  .banner.info { background: #162447; border-color: #2c5282; }
  .banner.warn { background: #3b2208; border-color: #b7791f; }
  .banner.danger { background: #3b0d0d; border-color: #c53030; }
  .banner.success { background: rgba(58, 125, 96, 0.20); border-color: var(--sage-border); }
  .banner strong { display: block; font-size: 1.04rem; margin-bottom: 5px; flex-shrink: 0; }
  .banner #bannerMsg { font-size: 0.89rem; line-height: 1.5; color: #e2ecff; }
  .banner-see { margin-top: 9px; padding: 8px 11px; border-radius: 8px; background: rgba(15, 23, 42, 0.45); border: 1px solid rgba(110, 231, 183, 0.32); font-size: 0.82rem; color: #d6f2e2; line-height: 1.45; }
  .banner-see b { color: #86efac; margin-right: 4px; }

  .proxy-card { background: #11203d; border: 1px solid #3b6cb7; border-radius: 11px; padding: 13px 15px; margin-bottom: 12px; }
  .proxy-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 8px; margin-top: 9px; }
  .proxy-field { background: rgba(15, 23, 42, 0.72); border: 1px solid var(--border); border-radius: 8px; padding: 7px 10px; }
  .proxy-field .pf-lbl { font-size: 0.71rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); }
  .proxy-field .pf-val { font-size: 0.94rem; font-weight: 700; color: #f8fafc; margin-top: 2px; font-family: ui-monospace, SFMono-Regular, monospace; word-break: break-word; }
  .proxy-field.hi { border-color: #60a5fa; background: rgba(37, 99, 235, 0.16); }
  .proxy-field.hi .pf-val { color: #bfdbfe; font-size: 1.02rem; }
  .portal-field-list { display: flex; flex-direction: column; gap: 5px; margin-top: 11px; }
  .portal-field-row { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 7px 12px; border-radius: 8px; background: rgba(15, 23, 42, 0.72); border: 1px solid var(--border); font-size: 0.88rem; }
  .portal-field-row.hi { border-color: #60a5fa; background: rgba(37, 99, 235, 0.16); }
  .portal-field-row.def { opacity: 0.72; background: rgba(15, 23, 42, 0.42); font-size: 0.82rem; }
  .portal-field-row .pfr-lbl { color: var(--muted); font-weight: 600; }
  .portal-field-row.hi .pfr-lbl { color: #dbeafe; }
  .portal-field-row .pfr-val { font-family: ui-monospace, SFMono-Regular, monospace; font-weight: 700; color: #f8fafc; text-align: right; word-break: break-word; }
  .portal-field-row.hi .pfr-val { color: #bfdbfe; font-size: 0.96rem; }
  .portal-field-row.def .pfr-val { font-family: inherit; font-weight: 500; color: var(--muted); }

  .steps { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 0; margin-top: 10px; }
  .step { font-size: 0.77rem; padding: 4px 9px; border-radius: 999px; background: var(--inner); border: 1px solid var(--border); color: var(--muted); display: inline-flex; gap: 5px; align-items: center; }
  .step .seta { opacity: 0.65; font-size: 0.7rem; }
  .step.active { border-color: #60a5fa; background: rgba(37, 99, 235, 0.16); color: #dbeafe; font-weight: 700; }
  .step.done { background: var(--sage-bg); border-color: var(--sage-border); color: var(--sage-text); }
  .step.error { background: var(--red-bg); border-color: var(--red-border); color: var(--red-text); }

  .gate { border: 2px solid #dc2626; background: #2a0a0a; border-radius: 12px; padding: 16px 18px; margin-bottom: 12px; }
  .gate ul { margin: 9px 0 12px 18px; padding: 0; font-size: 0.86rem; line-height: 1.5; }
  .gate label { display: flex; gap: 8px; align-items: flex-start; font-size: 0.87rem; margin: 11px 0; cursor: pointer; }
  .gate-checks { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 9px; margin: 11px 0; }
  @media (max-width: 640px) { .gate-checks { grid-template-columns: minmax(0, 1fr); } }
  .gate-tile { background: rgba(15, 23, 42, 0.78); border: 1px solid var(--border); border-radius: 9px; padding: 9px 11px; }
  .gate-tile.ok { border-color: var(--sage-border); background: rgba(58, 125, 96, 0.16); }
  .gate-tile.bad { border-color: var(--red-border); background: rgba(220, 38, 38, 0.18); }
  .gate-tile-lbl { font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); }
  .gate-tile-val { font-size: 0.92rem; font-weight: 700; color: #f8fafc; margin-top: 3px; word-break: break-word; }
  .sess-prog-fill.done { background: var(--sage-btn); animation: none; }
  .sess-prog-fill.warn { background: #d97706; animation: none; }
  .sess-prog-fill.error { background: #dc2626; animation: none; }
  .status-pill { display: inline-flex; align-items: center; gap: 5px; padding: 3px 9px; border-radius: 999px; font-size: 0.74rem; font-weight: 600; background: var(--inner); border: 1px solid var(--border); color: #cbd5e1; }
  .status-pill.ok { background: var(--sage-bg); border-color: var(--sage-border); color: var(--sage-text); }
  .status-pill.warn { background: var(--amber-bg); border-color: var(--amber-border); color: var(--amber-text); }
  .status-pill.err { background: var(--red-bg); border-color: var(--red-border); color: var(--red-text); }
  .status-pill.live { background: rgba(37, 99, 235, 0.18); border-color: rgba(96, 165, 250, 0.45); color: #bfdbfe; }

  .live-prog { margin-bottom: 8px; padding: 8px 11px; border-radius: 8px; background: #0c1a33; border: 1px solid #2c5282; color: #93c5fd; font-family: ui-monospace, SFMono-Regular, monospace; font-size: 0.78rem; }
  .live-prog-text { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .live-prog-track { height: 6px; border-radius: 999px; background: rgba(148, 163, 184, 0.2); overflow: hidden; margin-top: 6px; }
  .live-prog-fill { height: 100%; width: 0%; background: linear-gradient(90deg, #3b82f6, #38bdf8); transition: width 0.35s ease; }
  .console { background: #070d19; border: 1px solid var(--border); border-radius: 10px; padding: 11px; height: clamp(520px, 62vh, 780px); min-height: 260px; resize: vertical; overflow-y: auto; font-family: ui-monospace, SFMono-Regular, monospace; font-size: 0.79rem; }
  .log-line { white-space: pre-wrap; word-break: break-word; margin-bottom: 2px; }
  .log-cmd { color: #7cc4fa; }
  .log-ok { color: var(--sage-text); }
  .log-warn { color: var(--amber-text); }
  .log-error { color: #fca5a5; font-weight: 700; }
  .log-live { color: #cbd5e1; }
  .hidden { display: none !important; }
  body.ui-simple .adv-only { display: none !important; }
  body.ui-advanced .simple-only { display: none !important; }
  .feynman-box { margin-top: 10px; padding: 11px 14px; border-radius: 10px; background: rgba(59, 130, 246, 0.11); border: 1px solid rgba(96, 165, 250, 0.38); font-size: 0.83rem; line-height: 1.5; color: #e2ecff; }
  .feynman-tagline { margin-top: 8px; font-size: 0.85rem; color: #dbeafe; line-height: 1.45; }
  .drawer-stack { display: flex; flex-direction: column; gap: 7px; margin-top: 9px; }
  details.layer-drawer { background: rgba(15, 23, 42, 0.62); border: 1px solid rgba(96, 165, 250, 0.34); border-radius: 9px; padding: 8px 12px; }
  details.layer-drawer.warn-drawer { border-color: rgba(217, 155, 45, 0.38); background: rgba(251, 191, 36, 0.06); }
  details.layer-drawer > summary { cursor: pointer; font-size: 0.82rem; font-weight: 600; color: #dbeafe; list-style-position: outside; margin-left: 14px; }
  details.layer-drawer.warn-drawer > summary { color: #f3d285; }
  details.layer-drawer[open] > summary { margin-bottom: 8px; }
  body.ui-advanced details.layer-drawer.adv-flat { background: transparent; border: 0; padding: 0; }
  body.ui-advanced details.layer-drawer.adv-flat > summary { display: none; }
  .feynman-box strong { color: #dbeafe; }
  .feynman-steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 8px; margin-top: 6px; }
  .feynman-step { background: rgba(15, 23, 42, 0.65); border: 1px solid rgba(96, 165, 250, 0.22); border-radius: 8px; padding: 8px 10px; font-size: 0.8rem; color: #cbd5e1; }
  .feynman-step b { color: #93c5fd; display: block; margin-bottom: 2px; font-size: 0.81rem; }
  .checkpoint-box { margin-top: 9px; padding: 8px 11px; border-radius: 8px; background: rgba(58, 125, 96, 0.16); border: 1px solid var(--sage-border); font-size: 0.8rem; color: #d6f2e2; line-height: 1.45; }
  .guard-box { margin-top: 10px; padding: 10px 13px; border-radius: 10px; background: var(--amber-bg); border: 1px solid var(--amber-border); color: #f8e5ba; font-size: 0.83rem; line-height: 1.45; }
  .messup-box { margin: 9px 0 0; padding: 10px 13px; border-radius: 9px; background: rgba(239, 68, 68, 0.13); border: 1px solid rgba(248, 113, 113, 0.55); border-left: 4px solid #f87171; color: #fee2e2; font-size: 0.82rem; line-height: 1.48; }
  .messup-box strong.messup-head { display: block; color: #fca5a5; font-size: 0.85rem; margin-bottom: 3px; letter-spacing: 0.01em; }
  .messup-box ul { margin: 4px 0 0 18px; padding: 0; }
  .messup-box li { margin-bottom: 2px; }
  .error-help-box { margin-top: 9px; padding: 9px 11px; border-radius: 8px; background: rgba(15, 23, 42, 0.58); border: 1px solid rgba(252, 165, 165, 0.38); font-size: 0.82rem; color: #fee2e2; line-height: 1.45; }
  .banner.warn .error-help-box { border-color: var(--amber-border); color: #f8e5ba; }
  .banner.success strong { font-size: 1.06rem; }
  .tools-toggle-bar { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }
  .modal-backdrop { position: fixed; inset: 0; background: rgba(7, 13, 25, 0.84); backdrop-filter: blur(4px); z-index: 999; display: flex; align-items: center; justify-content: center; padding: 16px; }
  .modal-backdrop.hidden { display: none; }
  .modal-card { background: var(--card); border: 1px solid var(--border); border-radius: 14px; max-width: 610px; width: 100%; max-height: 90vh; overflow-y: auto; padding: 18px 20px; box-shadow: 0 24px 60px rgba(0, 0, 0, 0.55); }
  .modal-card h2 { margin: 0 0 6px; font-size: 1.15rem; }
  .modal-card ul { margin: 8px 0 12px 18px; padding: 0; font-size: 0.85rem; color: #dbeafe; line-height: 1.5; }
  .modal-card li { margin-bottom: 5px; }
  .quiz-wrap { display: flex; flex-direction: column; gap: 10px; margin-top: 6px; }
  .quiz-q { background: rgba(15, 23, 42, 0.65); border: 1px solid rgba(96, 165, 250, 0.22); border-radius: 9px; padding: 9px 11px; }
  .quiz-q-title { font-size: 0.82rem; font-weight: 700; color: #dbeafe; margin-bottom: 6px; }
  .quiz-opts { display: flex; flex-wrap: wrap; gap: 6px; }
  .quiz-opt { background: var(--inner); color: var(--text); border: 1px solid var(--border); border-radius: 7px; padding: 5px 10px; font-size: 0.78rem; font-weight: 600; cursor: pointer; }
  .quiz-opt:hover { border-color: #60a5fa; }
  .quiz-opt.selected { background: var(--blue); border-color: #60a5fa; color: #fff; }
  .quiz-verdict { border-radius: 9px; padding: 10px 12px; font-size: 0.82rem; line-height: 1.48; }
  .quiz-verdict.ok { background: var(--sage-bg); border: 1px solid var(--sage-border); color: #d6f2e2; }
  .quiz-verdict.warn { background: var(--amber-bg); border: 1px solid var(--amber-border); color: #f8e5ba; }
  .quiz-verdict.bad { background: var(--red-bg); border: 1px solid var(--red-border); color: #fee2e2; }
  .dry-banner { display: inline-block; padding: 4px 10px; border-radius: 999px; background: rgba(37, 99, 235, 0.22); border: 1px solid #60a5fa; color: #bfdbfe; font-size: 0.72rem; font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase; margin-bottom: 10px; }
  .dry-step-do { background: var(--inner); border: 1px solid var(--border); border-radius: 9px; padding: 10px 12px; font-size: 0.84rem; color: #eef2f6; line-height: 1.5; margin-top: 8px; }
  .dry-dots { display: flex; gap: 5px; align-items: center; }
  .dry-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--border); }
  .dry-dot.active { background: #60a5fa; width: 20px; border-radius: 999px; }
  .dry-dot.done { background: var(--sage-btn); }
  .welcome-wrap { max-width: 700px; margin: 26px auto 0; }
  .welcome-card { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 22px 24px; }
  .welcome-card h2 { margin: 0 0 6px; font-size: 1.2rem; }
  .welcome-card ul { margin: 10px 0 14px 18px; padding: 0; font-size: 0.86rem; color: #dbeafe; line-height: 1.55; }
  .welcome-card li { margin-bottom: 6px; }
  .route-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 10px; margin-top: 12px; }
  .route-card { background: var(--inner); border: 1px solid var(--border); border-radius: 11px; padding: 13px 14px; text-align: left; cursor: pointer; display: flex; flex-direction: column; gap: 5px; transition: border-color 0.15s, background 0.15s; }
  .route-card:hover { border-color: #60a5fa; background: #162440; }
  .route-card.rec { border-color: var(--sage-border); background: rgba(58, 125, 96, 0.12); }
  .route-card.rec:hover { border-color: #6ee7b7; background: rgba(58, 125, 96, 0.22); }
  .route-card strong { font-size: 0.96rem; color: var(--text); }
  .route-card span { font-size: 0.8rem; color: var(--muted); line-height: 1.45; }
  .guided-layout { display: grid; grid-template-columns: 245px minmax(0, 1fr); gap: 14px; margin-top: 12px; align-items: start; }
  @media (max-width: 780px) { .guided-layout { grid-template-columns: minmax(0, 1fr); } }
  .guided-side { min-width: 0; background: rgba(15, 23, 42, 0.72); border: 1px solid var(--border); border-radius: 12px; padding: 12px 13px; display: flex; flex-direction: column; gap: 10px; }
  .guided-side-title { font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); font-weight: 700; }
  .g-trail { display: flex; flex-direction: column; gap: 6px; }
  .g-trail-item { background: var(--inner); border: 1px solid var(--border); border-radius: 8px; padding: 7px 9px; text-align: left; cursor: pointer; display: flex; flex-direction: column; gap: 2px; transition: border-color 0.15s; }
  .g-trail-item:hover:not(:disabled) { border-color: #60a5fa; }
  .g-trail-item:disabled { opacity: 0.45; cursor: default; }
  .g-trail-item.active { border-color: #60a5fa; background: rgba(37, 99, 235, 0.15); }
  .g-trail-item.done { border-color: var(--sage-border); background: rgba(58, 125, 96, 0.11); }
  .g-trail-lbl { font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); }
  .g-trail-val { font-size: 0.81rem; font-weight: 700; color: var(--text); }
  .g-needs { background: rgba(15, 23, 42, 0.65); border: 1px solid rgba(96, 165, 250, 0.25); border-radius: 9px; padding: 9px 10px; font-size: 0.78rem; color: #cbd5e1; line-height: 1.45; }
  .g-needs > strong { display: block; color: #93c5fd; font-size: 0.76rem; text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 4px; }
  .g-needs ul { margin: 3px 0 0 15px; padding: 0; }
  .g-needs li { margin-bottom: 3px; }
  .guided-stage { min-width: 0; overflow: hidden; background: rgba(15, 23, 42, 0.68); border: 1px solid rgba(96, 165, 250, 0.34); border-radius: 12px; padding: 16px 18px; min-height: 290px; }
  .guided-stage h2 { margin: 0 0 4px; font-size: 1.12rem; color: #f8fafc; }
  .g-big-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; margin-top: 13px; }
  .g-big-grid.cols-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  @media (max-width: 640px) { .g-big-grid.cols-2 { grid-template-columns: minmax(0, 1fr); } }
  .g-big-btn.span-full { grid-column: 1 / -1; }
  .g-help-drawer { width: 100%; margin-top: 10px; border-radius: 10px; background: rgba(30, 41, 59, 0.55); border: 1px dashed rgba(96, 165, 250, 0.45); overflow: hidden; transition: border-color 0.15s, background 0.15s; }
  .g-help-drawer:hover, .g-help-drawer[open] { border-color: #60a5fa; background: rgba(37, 99, 235, 0.11); }
  .g-help-drawer > summary { list-style: none; padding: 11px 14px; color: #bfdbfe; font-size: 0.84rem; font-weight: 600; text-align: center; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 7px; }
  .g-help-drawer > summary::-webkit-details-marker { display: none; }
  .g-help-drawer[open] > summary { color: #eff6ff; border-bottom: 1px solid rgba(96, 165, 250, 0.22); }
  .g-help-body { padding: 12px 14px; }
  .g-reassure { margin-top: 10px; padding: 9px 12px; border-radius: 9px; background: var(--inner); border: 1px solid var(--border); font-size: 0.79rem; color: var(--muted); text-align: center; line-height: 1.45; }
  .setup-sheet { display: flex; flex-direction: column; gap: 0; }
  .setup-sec { padding-top: 15px; margin-top: 15px; border-top: 1px solid rgba(148, 163, 184, 0.16); }
  .setup-sec.hidden { display: none; }
  .session-hero-card .banner { margin-top: 14px; margin-bottom: 0; }
  .session-hero-card .sess-prog-wrap { background: transparent; border: 0; border-top: 1px solid rgba(148, 163, 184, 0.16); border-radius: 0; padding: 13px 0 0; margin: 14px 0 0; }
  .session-hero-card .proxy-card { margin: 14px 0 0; }
  .session-hero-card .gate { margin: 14px 0 0; }
  .session-inner-box { margin-top: 14px; padding: 13px 15px; border-radius: 10px; background: var(--inner); border: 1px solid var(--border); }
  .session-log-sec { padding-top: 14px; margin-top: 15px; border-top: 1px solid rgba(148, 163, 184, 0.16); }
  .live-stage-card { margin-top: 14px; padding: 18px 20px; border-radius: 12px; background: linear-gradient(135deg, rgba(37, 99, 235, 0.14), rgba(17, 28, 48, 0.96)); border: 1px solid #3b6cb7; }
  .live-stage-card.running { border-color: #34d399; background: linear-gradient(135deg, rgba(52, 211, 153, 0.13), rgba(17, 28, 48, 0.96)); }
  .live-stage-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 10px; }
  .live-stage-title { font-size: 1.14rem; font-weight: 700; color: #f8fafc; margin: 0; }
  .live-stage-body { font-size: 0.97rem; color: #e2e8f0; line-height: 1.62; }
  .live-stage-body ol { margin: 4px 0 0 20px; padding: 0; }
  .live-stage-body li { margin-bottom: 6px; }
  .live-stage-sub { font-size: 0.82rem; color: var(--muted); margin-top: 10px; }
  .live-stage-help { margin-top: 12px; padding: 9px 12px; border-radius: 9px; background: rgba(15, 23, 42, 0.6); border: 1px solid var(--border); font-size: 0.83rem; color: #cbd5e1; }
  .live-stage-help summary { cursor: pointer; font-weight: 600; color: #93c5fd; }
  .live-stage-help[open] { border-color: var(--amber-border); background: rgba(251, 191, 36, 0.08); }
  .live-stage-help[open] summary { color: var(--amber-text); margin-bottom: 6px; }
  .g-side-hint { font-size: 0.72rem; color: var(--muted); margin-top: -6px; line-height: 1.35; }
  .g-phase-subrow { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; padding-top: 8px; border-top: 1px solid rgba(148, 163, 184, 0.16); }
  .sess-prog-wrap { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 10px 14px; margin-bottom: 10px; }
  .sess-prog-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 0.81rem; color: #dbeafe; margin-bottom: 6px; }
  .sess-prog-track { width: 100%; height: 8px; border-radius: 999px; background: var(--inner); border: 1px solid var(--border); overflow: hidden; }
  .sess-prog-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #2563eb 0%, #38bdf8 35%, #34d399 65%, #2563eb 100%); background-size: 200% 100%; transition: width 0.4s ease; animation: sessBarFlow 2.2s linear infinite; }
  @keyframes sessBarFlow { 0% { background-position: 200% 50%; } 100% { background-position: 0% 50%; } }
  .ap-steps-list { margin: 11px 0 0 20px; padding: 0; font-size: 0.95rem; color: #e2e8f0; line-height: 1.62; }
  .ap-steps-list li { margin-bottom: 4px; }
  .guided-conn-bar { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; padding: 10px 13px; border-radius: 9px; background: var(--sage-bg); border: 1px solid var(--sage-border); color: #d6f2e2; font-size: 0.84rem; }
  .guided-conn-bar.proxy-active { background: rgba(59, 130, 246, 0.12); border-color: rgba(96, 165, 250, 0.4); color: #dbeafe; }
  .g-big-btn { background: var(--inner); border: 1px solid var(--border); border-radius: 11px; padding: 14px 15px; text-align: left; cursor: pointer; display: flex; flex-direction: column; gap: 5px; transition: border-color 0.15s, background 0.15s, transform 0.1s; }
  .g-big-btn:hover { border-color: #60a5fa; background: #162440; transform: translateY(-1px); }
  .g-big-btn.rec { border-color: var(--sage-border); background: rgba(58, 125, 96, 0.12); }
  .g-big-btn.rec:hover { border-color: #6ee7b7; background: rgba(58, 125, 96, 0.22); }
  .g-big-btn.warn-card:hover { border-color: var(--amber-border); background: rgba(251, 191, 36, 0.1); }
  .g-big-btn strong { font-size: 0.96rem; color: var(--text); }
  .g-big-btn span { font-size: 0.8rem; color: var(--muted); line-height: 1.42; }
  .g-phase-list { display: flex; flex-direction: column; gap: 10px; margin-top: 12px; min-width: 0; }
  .g-phase { min-width: 0; overflow: hidden; background: var(--inner); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; display: flex; flex-direction: column; gap: 7px; }
  .g-phase.ready { border-color: var(--sage-border); background: rgba(58, 125, 96, 0.09); }
  .g-phase-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }
  .g-phase-num { display: inline-flex; align-items: center; justify-content: center; width: 22px; height: 22px; border-radius: 50%; background: var(--blue); color: #fff; font-size: 0.76rem; font-weight: 700; flex-shrink: 0; }
  .g-phase.ready .g-phase-num { background: var(--sage-btn); }
  .diagram-box { margin-top: 11px; padding: 12px; border-radius: 10px; background: rgba(7, 13, 25, 0.72); border: 1px solid var(--border); text-align: center; }
  .diagram-box svg { max-width: 100%; height: auto; display: block; margin: 0 auto; }
  .cog-wrap { position: relative; }
  .cog-btn { background: var(--inner); color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 5px 9px; font-size: 0.92rem; line-height: 1.1; cursor: pointer; }
  .cog-btn:hover { border-color: #60a5fa; background: #162440; }
  .cog-menu { position: absolute; right: 0; top: calc(100% + 6px); min-width: 215px; background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 6px; box-shadow: 0 16px 36px rgba(0, 0, 0, 0.5); z-index: 60; display: flex; flex-direction: column; gap: 3px; }
  .cog-menu.hidden { display: none; }
  .cog-item { display: flex; align-items: center; justify-content: space-between; width: 100%; text-align: left; background: transparent; color: var(--text); border: 0; border-radius: 7px; padding: 7px 10px; font-size: 0.81rem; font-weight: 600; cursor: pointer; text-decoration: none; }
  .cog-item:hover { background: var(--inner); color: #dbeafe; text-decoration: none; }
  .preview-mock { margin-top: 11px; padding: 11px 13px; border-radius: 10px; background: rgba(7, 13, 25, 0.75); border: 1px dashed rgba(96, 165, 250, 0.45); font-size: 0.81rem; color: #cbd5e1; }
  .footer-link { display: inline-flex; align-items: center; gap: 4px; padding: 5px 10px; border-radius: 7px; border: 1px solid var(--border); background: var(--inner); color: var(--text); font-size: 0.78rem; font-weight: 600; text-decoration: none; }
  .footer-link:hover { border-color: #60a5fa; text-decoration: none; color: #dbeafe; }
  .mode-toggle { display: inline-flex; background: var(--inner); border: 1px solid var(--border); border-radius: 8px; padding: 2px; gap: 2px; }
  .mode-toggle .mt-btn { background: transparent; color: var(--muted); border: 0; border-radius: 6px; padding: 4px 10px; font-size: 0.76rem; font-weight: 600; cursor: pointer; }
  .mode-toggle .mt-btn.active { background: var(--blue); color: #fff; }
  .mode-toggle .mt-btn:hover:not(.active) { color: var(--text); }
</style>
</head>
<body class="ui-simple">
<div class="wrap">

  <!-- ======================================================== -->
  <!-- PAGE 0: FULL-PAGE WELCOME, DISCLAIMER & ROUTE CHOICE     -->
  <!-- ======================================================== -->
  <div id="viewWelcome">
    <div class="welcome-wrap">
      <div class="welcome-card" style="border-color: rgba(96, 165, 250, 0.42);">
        <div class="hero-top" style="margin-bottom: 10px;">
          <div>
            <h1 data-i18n="welcome_title">Welcome to PortALL</h1>
            <div class="subtitle" data-i18n="subtitle">Everything for your PS Portal in one place.</div>
          </div>
          <div class="row" style="gap: 8px;">
            <select id="welcomeLangSelect" onchange="setLanguage(this.value)" title="Language" style="padding: 6px 8px; font-size: 0.78rem;">
              <option value="en">EN • English</option>
              <option value="ja">JA • 日本語</option>
              <option value="es">ES • Español</option>
              <option value="fr">FR • Français</option>
              <option value="vi">VI • Tiếng Việt</option>
              <option value="zh">ZH • 简体中文</option>
            </select>
            <button type="button" class="secondary small hidden" id="btnCloseDisclaimer" onclick="closeDisclaimerModal()" data-i18n="welcome_return">&larr; Return to Home</button>
          </div>
        </div>

        <div id="onboardStep1">
          <p style="margin: 4px 0 12px; font-size: 0.91rem; color: #dbeafe; line-height: 1.55;" data-i18n-html="welcome_intro">
            Safely try extra streaming apps and emulators on your PlayStation Portal,<br>or install full <strong>Android 15</strong> step by step with built-in safety checks.
          </p>
          <div class="notice-disclaimer" style="margin: 8px 0 14px; line-height: 1.65;" data-i18n-html="disclaimer">
            <strong>Disclaimer:</strong><br>Unofficial community tool, not affiliated with Sony or PlayStation.<br>Provided as-is.<br>Unlocking or flashing firmware risks data loss or bricking (128 GB models are unsupported and will brick).<br>No Sony firmware or paid APKs are bundled; all files download directly from their original authors.<br>Items marked <strong>Untested</strong> have not yet been verified end-to-end on real hardware.
          </div>
          <div class="row" style="justify-content: flex-end; align-items: center;">
            <button type="button" class="sage" id="btnAcceptDisclaimer" onclick="advanceOnboardingToRoute()" data-i18n="welcome_continue">I Understand, Continue &rarr;</button>
          </div>
        </div>

        <div id="onboardStep2" class="hidden">
          <h2 style="color: #dbeafe;" data-i18n="route_title">Choose How You Want to Start</h2>
          <div class="subtitle" style="margin-bottom: 4px;" data-i18n="route_sub">You can switch between Guided and Advanced anytime in the top-right bar.</div>
          <div class="route-grid">
            <button type="button" class="route-card rec" id="btnRouteGuided" onclick="finishOnboarding('simple')">
              <div class="row" style="justify-content: space-between; width: 100%;">
                <strong data-i18n="route_guided_title">Guided Setup</strong>
                <span class="badge safe" data-i18n="badge_rec">Recommended</span>
              </div>
              <span data-i18n-html="route_guided_desc">Walks you one step at a time, checks your Portal first, and follows a clean path:<br><strong>Preview &rarr; Prepare &rarr; Start</strong>.</span>
            </button>
            <button type="button" class="route-card" id="btnRouteAdvanced" onclick="finishOnboarding('advanced')">
              <div class="row" style="justify-content: space-between; width: 100%;">
                <strong data-i18n="route_adv_title">Advanced Dashboard</strong>
                <span class="badge usb" data-i18n="badge_power">Power Users</span>
              </div>
              <span data-i18n-html="route_adv_desc">Skips the guide and opens all 8 modes &amp; tools immediately with full system checks, <code>qRemoteLan</code>, Widevine L3, and live logs.</span>
            </button>
          </div>
          <div class="row" style="justify-content: flex-start; margin-top: 14px;">
            <button type="button" class="secondary small" onclick="backToDisclaimerStep()" data-i18n="btn_back">&larr; Back</button>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- ======================================================== -->
  <!-- PERSISTENT TOP BAR (HOME / CONFIGURE / SESSION / PREVIEW)-->
  <!-- ======================================================== -->
  <div class="card hidden" id="appTopBar" style="padding: 13px 18px; margin-bottom: 12px;">
    <div class="hero-top">
      <div>
        <h1 style="font-size: 1.48rem;">PortALL</h1>
        <div class="subtitle" data-i18n="subtitle">Everything for your PS Portal in one place.</div>
      </div>
      <div class="row" style="gap: 8px;">
        <div class="mode-toggle" id="uiModeToggle" role="group" aria-label="Interface Mode" title="Switch between Guided (step-by-step) and Advanced (full dashboard & logs)">
          <button type="button" class="mt-btn active" id="btnUiSimple" onclick="setUiMode('simple')" data-i18n="ui_simple">Guided</button>
          <button type="button" class="mt-btn" id="btnUiAdvanced" onclick="setUiMode('advanced')" data-i18n="ui_advanced">Advanced</button>
        </div>
        <select id="langSelect" onchange="setLanguage(this.value)" title="Language" style="padding: 6px 8px; font-size: 0.78rem;">
          <option value="en">EN • English</option>
          <option value="ja">JA • 日本語</option>
          <option value="es">ES • Español</option>
          <option value="fr">FR • Français</option>
          <option value="vi">VI • Tiếng Việt</option>
          <option value="zh">ZH • 简体中文</option>
        </select>
        <div class="cog-wrap" id="cogWrap">
          <button type="button" class="cog-btn" id="btnMenuCog" onclick="toggleCogMenu(event)" title="Menu (Welcome, Disclaimer, Feedback)" aria-label="Menu">&#9881;</button>
          <div class="cog-menu hidden" id="cogMenu">
            <button type="button" class="cog-item" id="btnViewDisclaimer" onclick="closeCogMenu(); openDisclaimerModal(true);"><span data-i18n="menu_welcome">Welcome &amp; Disclaimer</span></button>
            <a class="cog-item" id="btnFeedbackIssues" href="https://github.com/StormPrompt/PortALL/issues" target="_blank" rel="noopener" onclick="closeCogMenu();"><span data-i18n="menu_feedback">Feedback / Issues</span><span>&nearr;</span></a>
            <button type="button" class="cog-item" id="btnResetUiState" onclick="closeCogMenu(); resetUiState();"><span data-i18n="menu_reset_ui">Reset Welcome &amp; UI Choices</span></button>
          </div>
        </div>
        <div class="row hidden" id="resumeSessionWrap">
          <button onclick="showView('session')" data-i18n="return_session">Return to Active Session &rarr;</button>
        </div>
      </div>
    </div>
  </div>

  <!-- ======================================================== -->
  <!-- PAGE 1: PREPARE, DISCLAIMERS, MODES & TOOLS              -->
  <!-- ======================================================== -->
  <div id="viewHome" class="hidden">
    <div class="card">
      <!-- GUIDED WIZARD: SIDEBAR + SINGLE FOCUSED STEP -->
      <div class="guided-layout simple-only" id="feynmanGuideBox" style="margin-top: 0;">
        <aside class="guided-side" id="guidedSidebar">
          <div class="guided-side-title" data-i18n="g_your_setup">Your Setup</div>
          <div class="g-side-hint" data-i18n="g_click_back">Click any completed step to go back.</div>
          <div class="g-trail" id="guidedTrail"></div>
          <div class="g-needs" id="guidedNeedsBox"></div>
        </aside>
        <section class="guided-stage" id="guidedStage"></section>
      </div>

      <div class="top-notices adv-only" id="advNoticesWrap">
        <div class="notice-needs">
          <strong data-i18n="what_you_need">What You Need:</strong>
          <ul data-i18n-html="needs_list">
            <li>Original 16 GB Portal (<code>CFI-Y1000 / 1001 / 1016</code>) on firmware <strong>7.3.0 or earlier</strong></li>
            <li>At least <strong>60% battery</strong> for Permanent Unlock</li>
            <li><strong>~10 GB free disk space</strong> and a Wi-Fi card with AP mode (or same-LAN HTTP Proxy)</li>
            <li>Data-capable <strong>USB-C cable</strong> for Android 15 sideload &amp; USB tools</li>
          </ul>
        </div>
      </div>

      <div id="sysChecksSection">
        <hr class="divider" />

        <div class="sec-header" style="margin-bottom: 0;">
          <div class="sec-title" style="font-size: 0.94rem;"><span data-i18n="sys_checks">System Checks &amp; Preparation</span></div>
          <span class="subtitle adv-only" id="workDirLabel" style="margin: 0; font-size: 0.76rem;"></span>
        </div>
        <div class="status-grid" id="preflightPills">Loading checks...</div>
        <div class="row" style="margin-top: 10px;">
          <button class="small" id="btnFirstSetup" onclick="firstTimeSetup()">1. First-Time Linux Setup (~1–2m)</button>
          <button class="small" id="btnPrepareCache" onclick="prepareCache()">2. Prepare Offline Cache (~3–6m)</button>
          <button class="secondary small hidden" id="btnDesktopShortcut" onclick="createDesktopShortcut()">Desktop Shortcut</button>
          <button class="secondary small hidden adv-only" id="btnUpdateUpstream" onclick="updateUpstream()" data-i18n="btn_update_upstream">Update Upstream</button>
          <button class="secondary small hidden" id="btnBackupZip" onclick="downloadDecryptedZip()" data-i18n="btn_backup_zip">Backup 8.0.0.zip</button>
          <button class="secondary small adv-only" id="btnRefreshChecks" onclick="refreshPreflight(true)" data-i18n="btn_refresh">Refresh Checks</button>
        </div>
        <div class="prep-bar hidden" id="prepBarHome">
          <span class="prep-text"></span>
          <button class="danger small hidden prep-cancel" onclick="cancelPrep()" data-i18n="cancel">Cancel</button>
        </div>
      </div>
    </div>

    <!-- MODES: SAFE UPDATE 6.0.0 | TEMPORARY ROOT | PERMANENT UNLOCK -->
    <div class="card" id="modesCard">
      <div class="sec-header">
        <div class="sec-title"><span data-i18n="sec_modes">Modes</span></div>
        <span class="subtitle" style="margin: 0;" data-i18n="sec_modes_sub">For stock Portals (firmware &le;7.3.0)</span>
      </div>

      <div class="grid-3">
        <div class="panel">
          <div>
            <h3 data-i18n="m_safe_title">Safe Update to 6.0.0</h3>
            <p data-i18n="m_safe_desc">For factory Portals below 6.0.0. Proxies Sony's update capped at 6.0.0 and blocks 8.0.0+. Skip if already 6.0.0&ndash;7.3.0.</p>
          </div>
          <div class="panel-foot">
            <div class="panel-tags">
              <div class="row" style="gap:5px;">
                <span class="badge usb">FW &lt;6.0.0</span>
                <span class="badge untested" id="tag-safe_update_600">Untested</span>
              </div>
              <span class="eta-tag">~5–10 min</span>
            </div>
            <button class="secondary" onclick="openSetup('safe_update_600')" data-i18n="m_safe_btn">Configure Safe Update &rarr;</button>
          </div>
        </div>

        <div class="panel safe-panel">
          <div>
            <h3 data-i18n="m_temp_title">Temporary Root</h3>
            <p data-i18n="m_temp_desc">qLiteOut-style RAM-only root on 6.0.0&ndash;7.3.0 over offline Wi-Fi with built-in app install &amp; launch. Reverts cleanly on reboot.</p>
          </div>
          <div class="panel-foot">
            <div class="panel-tags">
              <div class="row" style="gap:5px;">
                <span class="badge safe">Zero Brick Risk</span>
                <span class="badge untested" id="tag-temp_root">Untested</span>
              </div>
              <span class="eta-tag">~3–5 min</span>
            </div>
            <button class="secondary" onclick="openSetup('temp_root')" data-i18n="m_temp_btn">Configure Temporary Root &rarr;</button>
          </div>
        </div>

        <div class="panel perm-panel">
          <div>
            <h3 data-i18n="m_unlock_title">Permanent Unlock</h3>
            <p data-i18n="m_unlock_desc">Unlocks the bootloader on 6.0.0&ndash;7.3.0 and installs Android 15 via offline 8.0.0 decrypt and a mandatory Safety Gate.</p>
          </div>
          <div class="panel-foot">
            <div class="panel-tags">
              <div class="row" style="gap:5px;">
                <span class="badge perm">Bootloader</span>
                <span class="badge untested" id="tag-unlock">Untested</span>
              </div>
              <span class="eta-tag">~15–25 min</span>
            </div>
            <button class="secondary" onclick="openSetup('unlock')" data-i18n="m_unlock_btn">Configure Permanent Unlock &rarr;</button>
          </div>
        </div>
      </div>
    </div>

    <!-- ANDROID 15 TOOLS (USB) -->
    <div class="card" id="toolsCard">
      <div class="sec-header">
        <div>
          <div class="sec-title"><span data-i18n="sec_tools">Android 15 Tools</span></div>
          <span class="subtitle" style="margin: 0;" data-i18n="sec_tools_sub">USB utilities for permanently unlocked Portals only</span>
        </div>
        <button type="button" class="secondary small simple-only" id="btnToggleTools" onclick="toggleAndroidTools()">Show 5 Android 15 Tools &blacktriangledown;</button>
      </div>

      <div class="grid-3" id="androidToolsGrid">
        <div class="panel">
          <div>
            <h3 data-i18n="t_apps_title">Install Apps</h3>
            <p data-i18n="t_apps_desc">Batch-install free Remote Play clients, F-Droid, or local APKs over USB Debugging with a storage budget tracker.</p>
          </div>
          <div class="panel-foot">
            <div class="panel-tags">
              <div class="row" style="gap:5px;">
                <span class="badge usb">Safe</span>
                <span class="badge untested" id="tag-usb_apps">Untested</span>
              </div>
              <span class="eta-tag">~1–2 min</span>
            </div>
            <button class="secondary" onclick="openSetup('usb_apps')" data-i18n="t_apps_btn">Choose Apps to Install &rarr;</button>
          </div>
        </div>

        <div class="panel">
          <div>
            <h3 data-i18n="t_upd_title">Update Android 15</h3>
            <p data-i18n="t_upd_desc">Update an existing Android 15 GSI install via Fastbootd Quick Update or Full Recovery OTA without wiping user data.</p>
          </div>
          <div class="panel-foot">
            <div class="panel-tags">
              <div class="row" style="gap:5px;">
                <span class="badge usb">Keeps Data</span>
                <span class="badge untested" id="tag-update">Untested</span>
              </div>
              <span class="eta-tag">~3–8 min</span>
            </div>
            <button class="secondary" onclick="openSetup('update')" data-i18n="t_upd_btn">Configure Update &rarr;</button>
          </div>
        </div>

        <div class="panel">
          <div>
            <h3 data-i18n="t_stock_title">Revert to Stock Firmware</h3>
            <p data-i18n="t_stock_desc">Rebuild and sideload signed Sony 8.0.0 stock firmware while keeping Q-HEN recovery and unlock chain intact.</p>
          </div>
          <div class="panel-foot">
            <div class="panel-tags">
              <div class="row" style="gap:5px;">
                <span class="badge usb">Wipes Data</span>
                <span class="badge untested" id="tag-stock">Untested</span>
              </div>
              <span class="eta-tag">~5–8 min</span>
            </div>
            <button class="secondary" onclick="openSetup('stock')" data-i18n="t_stock_btn">Configure Revert &rarr;</button>
          </div>
        </div>

        <div class="panel">
          <div>
            <h3 data-i18n="t_pp_title">Play Protect Certification</h3>
            <p data-i18n="t_pp_desc">Read your Portal's GSF ID for Google Play certification on GMS builds, then refresh check-in and compliance cache.</p>
          </div>
          <div class="panel-foot">
            <div class="panel-tags">
              <div class="row" style="gap:5px;">
                <span class="badge usb">Safe</span>
                <span class="badge untested" id="tag-play_protect">Untested</span>
              </div>
              <span class="eta-tag">~2–3 min</span>
            </div>
            <button class="secondary" onclick="openSetup('play_protect')" data-i18n="t_pp_btn">Certify Play Protect &rarr;</button>
          </div>
        </div>

        <div class="panel">
          <div>
            <h3 data-i18n="t_extra_title">Extra Storage</h3>
            <p data-i18n="t_extra_desc">Create or remove an optional ~2.5 GB <code>/sdcard/Extra</code> partition from unused <code>super</code> space via <code>fastbootd</code>.</p>
          </div>
          <div class="panel-foot">
            <div class="panel-tags">
              <div class="row" style="gap:5px;">
                <span class="badge usb">+~2.5 GB</span>
                <span class="badge untested" id="tag-extra_storage">Untested</span>
              </div>
              <span class="eta-tag">~2–3 min</span>
            </div>
            <button class="secondary" onclick="openSetup('extra_storage')" data-i18n="t_extra_btn">Manage Extra Storage &rarr;</button>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- ======================================================== -->
  <!-- PAGE 2: MODE / TOOL SETUP, PACKAGES & STEP PREVIEW       -->
  <!-- ======================================================== -->
  <div id="viewSetup" class="hidden">
    <div class="card setup-sheet">
      <div class="hero-top">
        <div>
          <h1 id="setupTitle">Configure</h1>
          <div class="subtitle" id="setupDesc"></div>
          <div class="row" style="margin-top: 8px; gap: 6px;">
            <span class="badge safe" id="setupBadge">Mode</span>
            <span class="badge untested hidden" id="setupUntested">Untested</span>
            <span class="eta-tag" id="setupEta">Est. ...</span>
          </div>
        </div>
        <div class="row">
          <button class="secondary" id="btnSetupBack" onclick="showView('home')" data-i18n="back_setup">&larr; Back to Setup</button>
        </div>
      </div>

      <!-- NATIVE WINDOWS / MACOS MODE NOTICE (shown only when a Linux/WSL2 mode is opened on Native Win/Mac) -->
      <div class="setup-sec hidden" id="nativeModeNotice">
        <div style="padding: 11px 13px; border-radius: 10px; border: 1px solid var(--amber-border); background: var(--amber-bg);">
          <div style="font-size: 0.9rem; font-weight: 700; color: var(--amber-text); margin-bottom: 6px;">Requires Linux Q-HEN Tools (WSL2 or Live USB)</div>
          <div style="font-size: 0.83rem; color: #f8e5ba; line-height: 1.5;" id="nativeModeNoticeBody"></div>
        </div>
      </div>

      <!-- PACKAGES PANEL (shown for temp_root and usb_apps) -->
      <div class="setup-sec hidden" id="setupAppsCard">
        <div class="sec-header" style="margin-bottom: 8px;">
          <div>
            <strong id="appsCardHeading">Free &amp; Open-Source Apps</strong>
            <div class="subtitle" style="font-size: 0.79rem;" data-i18n="apps_sub">Downloads fetch directly from each author's official release page.</div>
          </div>
          <div class="row" id="appsHeaderActions">
            <button class="secondary small" id="btnRefreshSizes" onclick="refreshLiveSizes()" data-i18n="refresh_sizes">Refresh Sizes</button>
            <button class="small" id="btnCacheChecked" onclick="cacheSelectedApps()" data-i18n="cache_checked">Cache Checked Online</button>
          </div>
        </div>

        <div class="prep-bar hidden" id="prepBarSetup" style="margin: 0 0 11px;">
          <span class="prep-text"></span>
          <button class="danger small hidden prep-cancel" onclick="cancelPrep()" data-i18n="cancel">Cancel</button>
        </div>

        <div class="app-list" id="catalogList"></div>
        <div class="subtitle hidden" id="noAppHint" style="margin-top: 8px; font-size: 0.78rem; color: #f8e5ba;" data-i18n="cfg_no_app_hint">No app checked: Temporary Root will still enable wireless root ADB, and you can install apps on the next screen.</div>

        <details class="layer-drawer hidden" id="moreAppsDrawer" style="margin-top: 10px;">
          <summary id="moreAppsSummary">Show more free apps &amp; custom .apk</summary>
          <div class="layer-body">
            <div class="app-list" id="moreCatalogList"></div>
            <div id="moreAppsExtrasMount"></div>
          </div>
        </details>

        <div id="localApkWrap" style="margin-top: 12px;">
          <label for="localApkStart" style="font-size: 0.81rem; color: var(--muted); display: block; margin-bottom: 5px;">
            Custom local <code>.apk</code> <span id="apkDirLabel"></span>:
          </label>
          <div class="row" style="flex-wrap: nowrap; gap: 8px;">
            <select id="localApkStart" style="flex: 1; min-width: 0;" onchange="updateStorageBudget()"></select>
            <input type="file" id="apkUploadInput" accept=".apk" class="hidden" onchange="uploadLocalApk(this)" />
            <button class="secondary small" id="btnAddApk" style="flex-shrink: 0; padding: 8px 12px;" onclick="document.getElementById('apkUploadInput').click()" data-i18n="cfg_add_apk">Add .apk File&hellip;</button>
          </div>
        </div>

        <div class="budget-box" id="budgetBoxWrap">
          <div class="row" style="justify-content: space-between; font-size: 0.83rem;">
            <strong id="budgetSummary">Selected: 0 apps</strong>
            <span class="subtitle" style="margin: 0; font-size: 0.77rem;">Portal usable space: ~6.3 GB (~8.8 GB with /sdcard/Extra)</span>
          </div>
          <div class="budget-bar"><div class="budget-fill" id="budgetFill" style="width: 0%;"></div></div>
          <div class="subtitle" style="font-size: 0.75rem; margin-top: 5px;">Installed apps expand to ~2.2&times; their raw APK size.</div>
        </div>
      </div>

      <!-- MODE-SPECIFIC OPTIONS PANEL -->
      <div class="setup-sec hidden" id="setupOptionsCard">
        <div class="hidden" id="optSafeUpdateWrap">
          <div class="guided-conn-bar hidden" id="guidedSafeConnBar">
            <div>
              <strong id="guidedSafeConnTitle" style="color: #bbf7d0;">&#10003; Using Online Wi-Fi Hotspot</strong>
              <span id="guidedSafeConnSub" style="color: #cbd5e1; font-size: 0.79rem; margin-left: 6px;">Safest (requires Ethernet + Wi-Fi)</span>
            </div>
            <button type="button" class="secondary small" id="btnToggleGuidedSafeConn" onclick="toggleGuidedSafeConn()">Use LAN Proxy instead</button>
          </div>
          <div id="safeChoiceWrap">
            <div style="font-size:0.84rem; font-weight:600; margin-bottom:8px;">Connection Mode <span class="subtitle" style="font-size:0.77rem; font-weight:400;">(PC internet required to fetch 6.0.0)</span></div>
            <div class="choice-grid">
              <div class="choice-card selected" id="choice-safe-proxy" onclick="setSafeUpdateConn('proxy')">
                <span class="choice-radio"></span>
                <div>
                  <div class="choice-title">LAN HTTP Proxy <span class="badge safe">Recommended</span></div>
                  <div class="choice-desc">Runs <code>qhen_serve --proxy</code> on port 8080. PC stays online on Wi-Fi; no <code>sudo</code> or second NIC needed.</div>
                </div>
              </div>
              <div class="choice-card" id="choice-safe-ap" onclick="setSafeUpdateConn('ap')">
                <span class="choice-radio"></span>
                <div>
                  <div class="choice-title">Online Wi-Fi AP</div>
                  <div class="choice-desc">Hosts Wi-Fi <code>PortALL</code> via <code>sudo</code>. Portal never sees home Wi-Fi; requires Ethernet + AP Wi-Fi card.</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="hidden" id="optProxyWrap">
          <div class="guided-conn-bar hidden" id="guidedConnBar">
            <div>
              <strong id="guidedConnTitle" style="color: #bbf7d0;">&#10003; Using Offline Wi-Fi Hotspot</strong>
              <span id="guidedConnSub" style="color: #cbd5e1; font-size: 0.79rem; margin-left: 6px;">100% offline &amp; safest for your Portal</span>
            </div>
            <button type="button" class="secondary small" id="btnToggleGuidedConn" onclick="setUseProxy(!optUseProxy)">Use LAN Proxy instead</button>
          </div>
          <div id="proxyChoiceWrap">
            <div style="font-size:0.84rem; font-weight:600; margin-bottom:8px;">Portal Connection Mode</div>
            <div class="choice-grid">
              <div class="choice-card selected" id="choice-conn-ap" onclick="setUseProxy(false)">
                <span class="choice-radio"></span>
                <div>
                  <div class="choice-title">Offline Wi-Fi AP <span class="badge safe">Recommended</span></div>
                  <div class="choice-desc">100% air-gapped <code>PortALL</code> hotspot on your PC. Blocks all internet traffic; requires AP Wi-Fi card &amp; <code>sudo</code>.</div>
                </div>
              </div>
              <div class="choice-card" id="choice-conn-proxy" onclick="setUseProxy(true)">
                <span class="choice-radio"></span>
                <div>
                  <div class="choice-title">LAN HTTP Proxy</div>
                  <div class="choice-desc">Fallback if your PC lacks AP Wi-Fi (no <code>sudo</code>). Portal routes through your router using your PC as proxy.</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="hidden" id="optUpdateMethodWrap">
          <div style="font-size:0.84rem; font-weight:600; margin-bottom:8px;">Update Method</div>
          <div class="choice-grid">
            <div class="choice-card selected" id="choice-upd-fastboot" onclick="setUpdateMethod('fastboot')">
              <span class="choice-radio"></span>
              <div>
                <div class="choice-title">Fastbootd Quick Update <span class="badge safe">Recommended</span></div>
                <div class="choice-desc">Fastest (~3–4 min) via <code>--gsi --images</code>. Flashes only <code>system</code> &amp; <code>vbmeta_system</code>; preserves <code>/sdcard/Extra</code>.</div>
              </div>
            </div>
            <div class="choice-card" id="choice-upd-sideload" onclick="setUpdateMethod('sideload')">
              <span class="choice-radio"></span>
              <div>
                <div class="choice-title">Full Recovery OTA</div>
                <div class="choice-desc">Builds and sideloads full OTA via <code>--gsi --no-wipe</code> in Android Recovery. Wipes <code>/sdcard/Extra</code> if present.</div>
              </div>
            </div>
          </div>
        </div>

        <div class="hidden" id="optExtraActionWrap">
          <div style="font-size:0.84rem; font-weight:600; margin-bottom:8px;">Action</div>
          <div class="choice-grid">
            <div class="choice-card selected" id="choice-extra-create" onclick="setExtraAction('create')">
              <span class="choice-radio"></span>
              <div>
                <div class="choice-title">Create /sdcard/Extra <span class="badge usb">+~2.5 GB</span></div>
                <div class="choice-desc">Carves out unused <code>super</code> space (keeping a 256 MiB reserve), formats <code>ext4</code>, and auto-mounts on boot.</div>
              </div>
            </div>
            <div class="choice-card" id="choice-extra-remove" onclick="setExtraAction('remove')">
              <span class="choice-radio"></span>
              <div>
                <div class="choice-title">Remove /sdcard/Extra</div>
                <div class="choice-desc">Cleanly deletes logical partition <code>extra</code> in <code>fastbootd</code> without touching <code>/data</code> or installed apps.</div>
              </div>
            </div>
          </div>
        </div>

        <div class="hidden" id="wslFirewallBox" style="margin-top: 12px; padding: 11px 13px; border-radius: 10px; border: 1px solid var(--amber-border); background: var(--amber-bg);">
          <div class="row" style="justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 6px;">
            <strong id="wslFirewallHeading" style="font-size: 0.85rem; color: var(--amber-text);">Windows Proxy &amp; Firewall Setup (TCP 8080)</strong>
            <div class="row" style="gap: 6px;">
              <button class="small" id="btnAutoWinNet" type="button" onclick="autoConfigureWinNetwork()">Allow Proxy &amp; Firewall (1-Click)</button>
              <button class="secondary small adv-only" type="button" onclick="copyWslFirewallCmd()">Copy PowerShell</button>
            </div>
          </div>
          <div id="wslFirewallSub" style="font-size: 0.8rem; color: #f8e5ba; line-height: 1.45;">
            Click <strong>Allow Proxy &amp; Firewall (1-Click)</strong> and accept the Windows Admin prompt so your Portal can connect to PortALL on port <code>8080</code> (works on Windows 10 &amp; 11 with zero reboot).
          </div>
          <pre id="wslFirewallCmdText" class="adv-only" style="margin: 8px 0 0; padding: 8px; border-radius: 8px; background: rgba(7, 13, 25, 0.75); color: #cbd5e1; font-size: 0.72rem; overflow-x: auto; white-space: pre-wrap; word-break: break-all;"></pre>
        </div>

        <div class="hidden adv-only" id="optWidevineWrap" style="margin-top: 12px; padding-top: 11px; border-top: 1px solid var(--border);">
          <div style="font-size:0.84rem; font-weight:600; margin-bottom:4px;">Widevine L3 DRM Binary (Optional, Q-HEN <code>db83966+</code>)</div>
          <div class="subtitle" style="font-size:0.77rem; margin-bottom:8px;">
            Passes <code>--widevine &lt;PATH&gt;</code> to <code>qhen_ota_build --gsi</code> for software L3 DRM (e.g. Crunchyroll). Supply your own arm64 Widevine AIDL binary (not included or downloaded by PortALL). Rebuild without it to remove.
          </div>
          <div class="row" style="flex-wrap: nowrap; gap: 8px;">
            <select id="widevineSelect" style="flex: 1; min-width: 0;"></select>
            <input type="file" id="widevineUploadInput" class="hidden" onchange="uploadWidevineBin(this)" />
            <button class="secondary small" id="btnAddWidevine" type="button" style="flex-shrink: 0; padding: 8px 12px;" onclick="document.getElementById('widevineUploadInput').click()">Choose Binary&hellip;</button>
          </div>
        </div>
      </div>

      <!-- OPTIONAL QREMOTELAN PANEL (shown for temp_root in Advanced Mode) -->
      <div class="setup-sec hidden" id="setupQRemoteLanCard">
        <div class="sec-header" style="margin-bottom: 6px;">
          <div>
            <strong>qRemoteLan: Native LAN Remote Play (Optional)</strong>
            <div class="subtitle" style="font-size: 0.79rem;">
              Use stock Qmaster with a homebrew PS5 over local LAN (no PSN, full native triggers &amp; haptics). Downloads directly from
              <a href="https://github.com/hydraxis0/qRemoteLan" target="_blank" rel="noopener">hydraxis0/qRemoteLan</a>.
            </div>
          </div>
          <span class="badge untested" id="qrlSetupBadge">Not Cached</span>
        </div>
        <div class="row">
          <button class="small" id="btnCacheQrl" onclick="cacheQRemoteLan()">Cache qRemoteLan (~1m)</button>
        </div>
        <div class="subtitle hidden" id="qrlPayloadPathSetup" style="font-size: 0.76rem; margin-top: 7px;"></div>
        <div class="prep-bar hidden" id="prepBarQrl" style="margin-top: 9px;">
          <span class="prep-text"></span>
          <button class="danger small hidden prep-cancel" onclick="cancelPrep()" data-i18n="cancel">Cancel</button>
        </div>
        <div class="hidden" id="qrlStandaloneRow" style="margin-top: 11px; padding-top: 10px; border-top: 1px solid var(--border);">
          <div class="subtitle" style="font-size: 0.78rem; margin-bottom: 7px;">
            Already ran <strong>Prepare Portal</strong> (or already rooted on Home Wi-Fi)? Connect straight to your PS5:
          </div>
          <div class="row" style="gap: 8px;">
            <input type="text" id="qrlSetupPs5Ip" placeholder="PS5 IP (optional)" style="max-width: 190px; padding: 7px 10px; font-size: 0.82rem; border-radius: 8px; border: 1px solid var(--border); background: var(--inner); color: var(--text);" />
            <label style="font-size: 0.81rem; color: var(--muted); display: inline-flex; align-items: center; gap: 5px;">
              <input type="checkbox" id="qrlSetupSkipInject" /> Skip inject (repeat boot)
            </label>
            <button class="sage small" onclick="launchQRemoteLan('connect')">Connect to PS5 (Home LAN) &rarr;</button>
            <button class="secondary small" onclick="launchQRemoteLan('status')">Status</button>
          </div>
        </div>
      </div>

      <!-- PERMANENT / OTA TOOL OPTIONS & STEP PREVIEW PANEL (Advanced Mode only) -->
      <div class="setup-sec hidden adv-only" id="setupPermCard">
        <strong id="permCardHeading">Pre-Flight Check</strong>
        <div class="status-grid" id="setupPermPills"></div>
        <details class="layer-drawer adv-flat" id="setupStepDetails" style="margin-top: 11px;">
          <summary>Show step-by-step preview</summary>
          <div style="margin-top: 2px;">
            <strong class="adv-only">What Will Happen Step-by-Step:</strong>
            <ol class="step-preview" id="setupStepList"></ol>
          </div>
        </details>
      </div>

      <!-- MODE-SPECIFIC NOTES & LAUNCH -->
      <div class="setup-sec">
        <div class="messup-box hidden" id="setupMessupBox" style="margin-top: 0; margin-bottom: 10px;"></div>
        <details class="layer-drawer warn-drawer adv-flat adv-only" id="setupNotesDetails">
          <summary id="setupNotesSummary" data-i18n="cfg_extra_notes">Show extra notes &amp; safety details</summary>
          <div class="disclaimer-box" id="setupDisclaimers"></div>
        </details>
        <div class="guard-box hidden" id="setupGuardBox">
          <div class="row" style="justify-content: space-between; align-items: center; gap: 8px;">
            <span id="setupGuardText"></span>
            <button class="small" id="btnSetupGuardAction" type="button" onclick="runGuardAction()">Run Setup First</button>
          </div>
          <div class="prep-bar hidden" id="prepBarGuard" style="margin: 8px 0 0;">
            <span class="prep-text"></span>
            <button class="danger small hidden prep-cancel" onclick="cancelPrep()" data-i18n="cancel">Cancel</button>
          </div>
        </div>
        <div class="row" style="justify-content: flex-end; align-items: center; gap: 10px; margin-top: 14px;">
          <button type="button" class="secondary hidden" id="btnDryPreviewSetup" onclick="openDryPreview(setupMode)" style="margin-right: auto;" data-i18n="g_preview_steps">Preview Steps</button>
          <button class="sage" id="btnLaunchMode" onclick="launchConfiguredMode()">Start &rarr;</button>
        </div>
      </div>
    </div>
  </div>

  <!-- ======================================================== -->
  <!-- PAGE 3: UNIFIED ACTIVE SESSION VIEW                      -->
  <!-- ======================================================== -->
  <div id="viewSession" class="hidden">
    <div class="card session-hero-card setup-sheet">
      <div class="hero-top">
        <div>
          <h1 id="sessTitle">Active Session</h1>
          <div class="row" style="margin-top: 8px; gap: 6px;">
            <span class="eta-tag" id="sessEstimate">Est. ...</span>
            <span class="eta-tag" id="sessElapsed">Elapsed: 0:00</span>
            <span class="eta-tag" id="sessRisk"></span>
            <span class="stat ok hidden" id="sessFreeSpace"><span class="dot"></span><span id="sessFreeText"></span></span>
          </div>
        </div>
        <div class="row" style="gap: 8px;">
          <button class="danger small hidden" id="btnStopSession" onclick="requestStopSession()">Cancel</button>
          <button class="secondary hidden" id="btnBackHome" onclick="backToHome()" data-i18n="back_setup">&larr; Back to Setup</button>
        </div>
      </div>

      <div class="sess-prog-wrap hidden" id="sessionProgWrap">
        <div class="sess-prog-head">
          <strong id="sessionProgLabel">Working...</strong>
          <span id="sessionProgPct" style="color: var(--muted); font-family: ui-monospace, monospace;">0%</span>
        </div>
        <div class="sess-prog-track"><div class="sess-prog-fill" id="sessionProgFill" style="width: 15%;"></div></div>
        <div class="steps adv-only" id="milestoneRow"></div>
      </div>

      <div class="banner info" id="bannerBox">
        <strong id="bannerTitle">Starting...</strong>
        <div id="bannerMsg">Preparing environment...</div>
        <div class="banner-see hidden" id="bannerSeeBox"><b data-i18n="sess_what_see">What you should see:</b> <span id="bannerSeeText"></span></div>
        <div class="error-help-box hidden" id="bannerErrorHelp">
          <div class="row" style="justify-content: space-between; align-items: center; gap: 10px;">
            <span id="bannerErrorTip"></span>
            <div class="row" style="gap: 6px; flex-shrink: 0;">
              <button class="small sage hidden" id="btnRetrySession" type="button" onclick="retryLastSession()" data-i18n="btn_try_again">Try Again &rarr;</button>
              <button class="small secondary" type="button" onclick="saveLogDownloads()" data-i18n="save_downloads">Save to Downloads</button>
            </div>
          </div>
        </div>
      </div>

      <div class="live-stage-card hidden" id="proxyCheatCard">
        <div class="live-stage-head">
          <strong class="live-stage-title" data-i18n="px_title">Connect Your Portal via Set Up Manually</strong>
          <span class="badge safe" style="font-size: 0.72rem;" id="pcBadge" data-i18n="px_saved">Saved Across Reboots</span>
        </div>
        <div class="live-stage-body" style="font-size: 0.91rem;" data-i18n-html="px_sub">
          On your Portal: <strong>Settings &rarr; Network &rarr; Set Up Internet Connection &rarr; scroll to the bottom &rarr; Set Up Manually</strong>.
        </div>
        <div class="portal-field-list" id="portalFieldList">
          <div class="portal-field-row hi">
            <span class="pfr-lbl" data-i18n="px_ssid_lbl">SSID</span>
            <span class="pfr-val" id="pcSsid">PortALL</span>
          </div>
          <div class="portal-field-row">
            <span class="pfr-lbl" data-i18n="px_sec_lbl">Security Method</span>
            <span class="pfr-val" id="pcSec">WPA-Personal/WPA2-Personal</span>
          </div>
          <div class="portal-field-row hi">
            <span class="pfr-lbl" data-i18n="px_pwd_only_lbl">Password</span>
            <span class="pfr-val" id="pcPwdInfo">12345678</span>
          </div>
          <div class="portal-field-row def">
            <span class="pfr-lbl" data-i18n="px_ip_lbl">IP Address Settings</span>
            <span class="pfr-val" data-i18n="px_ip_def">Automatic (default)</span>
          </div>
          <div class="portal-field-row hi">
            <span class="pfr-lbl" data-i18n="px_srv_lbl">Proxy Server</span>
            <span class="pfr-val">Use</span>
          </div>
          <div class="portal-field-row hi">
            <span class="pfr-lbl" data-i18n="px_addr_only_lbl">Address</span>
            <span class="pfr-val" id="pcHostIp">192.168.137.1</span>
          </div>
          <div class="portal-field-row hi">
            <span class="pfr-lbl" data-i18n="px_port_lbl">Port Number</span>
            <span class="pfr-val" id="pcPort">8080</span>
          </div>
          <div class="portal-field-row def">
            <span class="pfr-lbl" data-i18n="px_extra_lbl">Hidden Network &amp; Randomised MAC</span>
            <span class="pfr-val" data-i18n="px_extra_def">Leave defaults (ON / OFF)</span>
          </div>
        </div>
        <div class="live-stage-sub" style="color: #dbeafe; margin-top: 11px; line-height: 1.55;" data-i18n-html="px_finish_line">
          Then: dismiss keyboard &rarr; scroll down &rarr; tap <strong>Connect</strong>.
        </div>
        <div class="live-stage-sub" style="color: var(--amber-text); margin-top: 6px;" data-i18n-html="px_tap_warn">
          <strong>Tip:</strong> Do not tap the Wi-Fi name directly in the scan list. Always scroll to the bottom and use <strong>Set Up Manually</strong> so the proxy is saved.
        </div>
      </div>

      <div class="live-stage-card hidden" id="apCheatCard">
        <div class="live-stage-head">
          <strong class="live-stage-title" id="apCardHeading" data-i18n="ap_title">Connect Your PlayStation Portal to Wi-Fi PortALL</strong>
          <span class="badge safe" style="font-size: 0.72rem;" id="apCardBadge" data-i18n="ap_badge_off">100% Offline &bull; No Password</span>
        </div>
        <div class="live-stage-body" id="apSingleStep"></div>
        <div class="live-stage-sub" id="apSingleSub"></div>
        <ol class="ap-steps-list hidden" id="apStepsList"></ol>
      </div>

      <div class="live-stage-card hidden" id="liveStageCard">
        <div class="live-stage-head">
          <strong class="live-stage-title" id="liveStageTitle">Open the Jailbreak Page</strong>
          <span class="badge safe" id="liveStageBadge">Step 2</span>
        </div>
        <div class="live-stage-body" id="liveStageBody"></div>
        <div class="live-stage-sub hidden" id="liveStageSub"></div>
        <details class="live-stage-help hidden" id="psnSignoutHelper">
          <summary data-i18n="jit_psn_summary">Jailbreak page didn't open?</summary>
          <div data-i18n-html="jit_psn_body">If your Portal is already signed into PSN, sign out first (<strong>Settings &rarr; Users and Accounts &rarr; Sign Out</strong>), or open <strong>Settings &rarr; Legal Notices &rarr; Other Documents</strong> (or tap <strong>Sign In Manually</strong> if a QR code appears).</div>
        </details>
      </div>

      <div class="session-inner-box hidden" id="tempRootBox" style="border-color: var(--sage-border);">
        <div>
          <strong data-i18n="tr_done_finish_title">Finished Playing?</strong>
          <div class="subtitle" id="trFinishSub" style="margin-top: 2px;">Portal IP: <code id="trIp"></code> &bull; <span id="trFinishHint" data-i18n-html="tr_done_finish_sub">Hold <strong>Power (~3s) &rarr; Turn Off</strong> on your Portal first, wait for the screen to go black, then click Stop Hotspot above.</span></div>
        </div>
        <details class="layer-drawer" id="tempRootAppsDrawer" style="margin-top: 12px;">
          <summary data-i18n="tr_manage_apps">Manage Apps (Install, Launch, or Uninstall APKs)</summary>
          <div class="layer-body">
            <div class="row" style="margin-bottom: 10px;">
              <select id="localApkSelect" style="min-width: 240px;"></select>
              <button class="sage small" onclick="tempRootAction('install_apk')" data-i18n="tr_install_btn">Install &amp; Launch APK</button>
              <button class="secondary small" onclick="tempRootAction('refresh_pkgs')" data-i18n="tr_refresh_btn">Refresh Installed Apps</button>
            </div>
            <div class="row" style="margin-bottom: 10px;">
              <select id="installedPkgSelect" style="min-width: 240px;"></select>
              <button class="sage small" onclick="tempRootAction('launch_pkg')" data-i18n="tr_launch_btn">Launch Selected App</button>
              <button class="secondary small" onclick="tempRootAction('uninstall_pkg')" data-i18n="tr_uninstall_btn">Uninstall Selected</button>
              <button class="danger small" onclick="tempRootAction('uninstall_all_pkgs')" data-i18n="tr_clear_all_btn">Remove All Installed Apps</button>
            </div>
            <details id="qrlSessionDetails" class="adv-only" style="margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border);">
              <summary style="cursor: pointer; font-size: 0.86rem;">
                <strong>qRemoteLan: Native LAN Remote Play (Optional)</strong>
                <span class="badge untested" id="qrlSessionBadge" style="margin-left: 6px;">Not Cached</span>
              </summary>
              <p class="subtitle" style="margin: 6px 0 9px; font-size: 0.78rem;">
                Offline AP mode: click <strong>1. Prepare Portal</strong>, switch your Portal to Home Wi-Fi (do not reboot), click <strong>Stop Hotspot</strong>, then use <strong>Connect to PS5</strong> on the Temporary Root page. LAN Proxy mode: click <strong>Connect to PS5</strong> directly below.
              </p>
              <div class="subtitle hidden" id="qrlPayloadPathSess" style="font-size: 0.76rem; margin-bottom: 8px;"></div>
              <div class="row" style="margin-bottom: 8px; gap: 7px;">
                <button class="sage small qrl-btn" onclick="tempRootQRemoteLan('prepare-portal')">1. Prepare Portal (AP &rarr; Home LAN)</button>
                <button class="secondary small qrl-btn" onclick="tempRootQRemoteLan('status')">Status</button>
                <button class="secondary small qrl-btn" onclick="tempRootQRemoteLan('clean')">Clean</button>
              </div>
              <div class="row" style="gap: 8px;">
                <input type="text" id="qrlLivePs5Ip" placeholder="PS5 IP (optional)" style="max-width: 190px; padding: 6px 10px; font-size: 0.82rem; border-radius: 8px; border: 1px solid var(--border); background: var(--inner); color: var(--text);" />
                <label style="font-size: 0.81rem; color: var(--muted); display: inline-flex; align-items: center; gap: 5px;">
                  <input type="checkbox" id="qrlLiveSkipInject" /> Skip inject (repeat boot)
                </label>
                <button class="small qrl-btn" onclick="tempRootQRemoteLan('connect')">Connect to PS5 (Home LAN)</button>
              </div>
            </details>
          </div>
        </details>
      </div>

      <div class="session-inner-box hidden" id="playProtectBox" style="border-color: var(--amber-border); background: rgba(251, 191, 36, 0.06);">
        <strong>Step 3: Register Your GSF Android ID With Google</strong>
        <p class="subtitle" style="margin: 4px 0 10px;">GMS GSI builds must register their decimal Google Services Framework (GSF) ID once per factory reset.</p>
        <div class="row" style="margin-bottom: 10px;">
          <span style="font-size: 0.85rem;">Decimal GSF ID:</span>
          <code id="gsfIdText" style="font-size: 0.98rem; padding: 4px 9px; background: var(--inner); border: 1px solid var(--border); border-radius: 6px; user-select: all;">-</code>
          <button class="secondary small" onclick="copyGsfId()">Copy GSF ID</button>
          <a href="https://www.google.com/android/uncertified/" target="_blank" rel="noopener" style="font-size: 0.84rem; font-weight: 600;">Open google.com/android/uncertified/ &nearr;</a>
        </div>
        <div class="row">
          <button class="sage" onclick="applyPlayProtect()">I Registered It, Apply Certification Now</button>
        </div>
      </div>

      <div class="gate hidden" id="unlockGate">
        <div class="row" style="justify-content: space-between; align-items: center;">
          <strong style="color: #fca5a5; font-size: 1.08rem;" data-i18n="gate_title">Step 7 Safety Gate: Verify Before Unlocking</strong>
          <span class="badge safe" style="font-size: 0.7rem;" data-i18n="gate_no_changes">No Changes Made Yet</span>
        </div>
        <div class="gate-checks">
          <div class="gate-tile" id="gateTileModel">
            <div class="gate-tile-lbl" data-i18n="gate_lbl_model">Detected Portal Model</div>
            <div class="gate-tile-val" id="gateModel">-</div>
          </div>
          <div class="gate-tile" id="gateTileBat">
            <div class="gate-tile-lbl" data-i18n="gate_lbl_bat">Battery Level (Need &ge;60%)</div>
            <div class="gate-tile-val"><span id="gateBat">-</span>%</div>
          </div>
          <div class="gate-tile" id="gateTileDry">
            <div class="gate-tile-lbl" data-i18n="gate_lbl_dry">Q-HEN Read-Only Dry-Run</div>
            <div class="gate-tile-val" id="gateDryRun">-</div>
          </div>
        </div>
        <div id="gateBlockBox" class="hidden" style="margin-top: 10px; padding: 10px; background: #7f1d1d; border-radius: 8px;"></div>
        <ul style="margin: 8px 0 11px 18px; color: #fee2e2; font-size: 0.85rem; line-height: 1.55;">
          <li data-i18n-html="gate_b1"><strong>Point of no return:</strong> Permanently unlocks the bootloader and wipes all Portal data.</li>
          <li data-i18n-html="gate_b2"><strong>Keep hands off Power:</strong> Your Portal will reboot <strong>3 times</strong> on its own (~3–5 min) and show an <em>"unlocked / different OS"</em> notice before Android Recovery opens.</li>
          <li data-i18n-html="gate_b3"><strong>Next step:</strong> Wait until PortALL tells you to plug in USB-C to install Android 15.</li>
        </ul>
        <label id="gateCheckLabel">
          <input type="checkbox" id="gateAck" onchange="syncGateBtn()" />
          <span data-i18n="gate_ack">I verified the model and battery above, and understand this permanently unlocks and wipes the Portal.</span>
        </label>
        <div class="row" style="justify-content: space-between; margin-top: 4px;">
          <button class="sage" onclick="unlockDecision(false)" data-i18n="gate_cancel">Cancel Safely (No Changes)</button>
          <button class="danger" id="btnConfirmUnlock" disabled onclick="unlockDecision(true)" data-i18n="gate_proceed">Proceed With Permanent Unlock</button>
        </div>
      </div>

      <div class="session-inner-box hidden" id="successReportCard" style="border-color: var(--sage-border); background: rgba(58, 125, 96, 0.12);">
        <div class="row" style="justify-content: space-between; align-items: center; gap: 10px;">
          <div style="flex: 1; min-width: 220px;">
            <strong id="successReportTitle" style="color: #bfe8cd; font-size: 0.94rem;">Help Verify This Tool on Real Hardware!</strong>
            <div id="successReportMsg" class="subtitle" style="margin-top: 3px; color: #d6f2e2; font-size: 0.81rem;"></div>
          </div>
          <a class="footer-link" id="btnReportSuccessGithub" href="https://github.com/StormPrompt/PortALL/issues/new" target="_blank" rel="noopener" style="background: var(--sage-btn); border-color: var(--sage-border); color: #fff; padding: 7px 12px; flex-shrink: 0;" data-i18n="btn_report_gh">Report Success on GitHub &nearr;</a>
        </div>
      </div>

      <div class="session-log-sec">
        <div class="row" style="justify-content: space-between; margin-bottom: 8px;">
          <strong data-i18n="live_log">Live Activity Log</strong>
          <div class="row">
            <span class="status-pill" id="statusLabel">Idle</span>
            <button class="secondary small hidden" id="btnToggleLog" onclick="toggleLogBox()">Show Technical Log</button>
            <button class="secondary small hidden" id="btnJumpLatest" onclick="jumpLogLatest()">&darr; Latest</button>
            <button class="secondary small" onclick="copyLog()" data-i18n="copy_log">Copy Log</button>
            <button class="secondary small" id="btnSaveDownloads" onclick="saveLogDownloads()" data-i18n="save_downloads">Save to Downloads</button>
            <button class="secondary small adv-only" id="btnSaveLog" onclick="downloadSessionLog()" data-i18n="save_log">Save Log</button>
          </div>
        </div>
        <div class="live-prog hidden" id="liveProgBox">
          <div class="live-prog-text" id="liveProgText"></div>
          <div class="live-prog-track hidden" id="liveProgTrack"><div class="live-prog-fill" id="liveProgFill"></div></div>
        </div>
        <div class="console" id="logBox"></div>
      </div>
    </div>
  </div>

  <!-- ======================================================== -->
  <!-- PAGE 4: FULL-PAGE STEP PREVIEW (ZERO POPUPS)             -->
  <!-- ======================================================== -->
  <div id="viewPreview" class="hidden">
    <div class="card" style="border-color: #3b6cb7;">
      <div class="hero-top" style="margin-bottom: 10px;">
        <div>
          <span class="dry-banner" style="margin-bottom: 7px;" data-i18n="prev_banner">Preview &bull; Nothing Is Running &bull; Zero Changes Made</span>
          <h1 id="dryPreviewTitle" style="font-size: 1.32rem;">Step 1</h1>
        </div>
        <div class="row">
          <button type="button" class="secondary" onclick="closeDryPreview()" data-i18n="btn_back">&larr; Back</button>
        </div>
      </div>

      <div class="row" style="justify-content: space-between; align-items: center; margin-bottom: 12px;">
        <div class="mode-toggle" role="group" aria-label="Preview Flow">
          <button type="button" class="mt-btn" id="dryTabSafe" onclick="openDryPreview('safe_update_600', 0)" data-i18n="prev_tab_safe">Safe Update 6.0.0 (4 steps)</button>
          <button type="button" class="mt-btn active" id="dryTabTemp" onclick="openDryPreview('temp_root', 0)" data-i18n="prev_tab_temp">Try Apps Safely (5 steps)</button>
          <button type="button" class="mt-btn" id="dryTabUnlock" onclick="openDryPreview('unlock', 0)" data-i18n="prev_tab_unlock">Install Android 15 (6 steps)</button>
        </div>
        <div class="dry-dots" id="dryDots"></div>
      </div>

      <div class="dry-step-do" id="dryStepDo"></div>
      <div class="preview-mock hidden" id="dryStepMock"></div>
      <div class="checkpoint-box" id="dryStepSee"></div>
      <div class="messup-box" id="dryStepMessup"></div>

      <div class="row" style="justify-content: space-between; margin-top: 16px;">
        <button type="button" class="secondary" id="dryBtnPrev" onclick="stepDryPreview(-1)" data-i18n="prev_prev">&larr; Previous Step</button>
        <span class="subtitle" id="dryStepCount" style="margin: 0;">Step 1 of 5</span>
        <button type="button" class="sage" id="dryBtnNext" onclick="stepDryPreview(1)" data-i18n="prev_next">Next Step &rarr;</button>
      </div>
    </div>
  </div>

  <!-- COMPACT CREDITS FOOTER (SHARED ACROSS HOME, CONFIGURE, SESSION & PREVIEW) -->
  <div class="card hidden" id="appCreditsBar" style="padding: 11px 16px; margin-top: 12px;">
    <details>
      <summary data-i18n="credits_summary">Credits &amp; Upstream Projects (all tools and APKs download directly from their original authors)</summary>
      <div class="credits-grid" id="creditsGrid"></div>
    </details>
  </div>

</div>

<!-- MODAL 1: OFFLINE HOTSPOT WI-FI PAUSE CONFIRMATION -->
<div class="modal-backdrop hidden" id="hotspotStartModal" onclick="if(event.target===this)closeHotspotStartModal()">
  <div class="modal-card" style="border-color: var(--amber-border); max-width: 490px;">
    <h2 style="color: var(--amber-text);" data-i18n="modal_hs_title">Start Offline Wi-Fi Hotspot?</h2>
    <p id="hotspotModalBody" class="subtitle" style="font-size: 0.88rem; color: #e2e8f0; margin-top: 8px; line-height: 1.55;" data-i18n-html="modal_hs_body">
      Starting the <strong><code>PortALL</code></strong> hotspot will temporarily pause this PC's regular Wi-Fi while the hotspot runs. Your regular Wi-Fi reconnects automatically as soon as you stop it.
    </p>
    <div class="row" style="justify-content: flex-end; gap: 8px; margin-top: 16px;">
      <button type="button" class="secondary" onclick="closeHotspotStartModal()" data-i18n="cancel">Cancel</button>
      <button type="button" class="sage" onclick="confirmStartHotspot()" data-i18n="cfg_start_hotspot">Start Offline Hotspot &rarr;</button>
    </div>
  </div>
</div>

<!-- MODAL 2: STOP HOTSPOT SAFETY WARNING -->
<div class="modal-backdrop hidden" id="stopHotspotModal" onclick="if(event.target===this)closeStopHotspotModal()">
  <div class="modal-card" style="border-color: var(--amber-border); max-width: 520px;">
    <h2 style="color: var(--amber-text);" data-i18n="modal_stop_title">Wait: Is Your Portal Turned Off?</h2>
    <p class="subtitle" style="font-size: 0.88rem; color: #e2e8f0; margin-top: 8px; line-height: 1.55;" data-i18n-html="modal_stop_body">
      Stopping the hotspot while your Portal is still awake can let it auto-reconnect to saved home Wi-Fi and download Sony <code>8.0.0+</code>. Turn off your Portal first (hold <strong>Power ~3s &rarr; Turn Off</strong> and wait for the screen to go black).
    </p>
    <div id="stopModalLiveStatus" class="hidden" style="margin-top: 10px; padding: 8px 11px; border-radius: 8px; font-size: 0.82rem;"></div>
    <div class="row" style="justify-content: flex-end; gap: 8px; margin-top: 16px; flex-wrap: wrap;">
      <button type="button" class="secondary" onclick="closeStopHotspotModal()" data-i18n="modal_keep_running">Keep Running</button>
      <button type="button" class="danger" id="btnModalConfirmStop" onclick="confirmStopAnyway()" data-i18n="modal_stop_anyway">Stop Hotspot Anyway</button>
    </div>
  </div>
</div>

<script>
const TOKEN = "__TOKEN__";
let currentView = "home";
let setupMode = null;
let logCursor = 0;
let pollBusy = false;
let preflight = null;
let selectedAppIds = new Set(); // Populated automatically with Portal Launcher in Guided Temporary Root
let userTouchedPortalLauncher = false;
let userPickedSafeConn = false;
let lastLaunchPayload = null;
let pendingLaunchPayload = null;
let latestSessionSnap = null;
let psnHelperAutoOpened = false;
let lastExploitStage = "";
let lastPrepBusy = false;
let lastSizesBusy = false;
let optSafeUpdateConn = "proxy";
let optUseProxy = false;
let optUpdateMethod = "fastboot";
let optExtraAction = "create";
let currentUiMode = "simple";
let logExpandedSimple = false;
let simpleToolsExpanded = false;
let guidedShowAllModes = false;
let guardActionKind = "";
let guidedState = { stage: "model", model: "", ver: "", path: "" };
let userOpenedWelcome = false;
let previewReturnView = "home";
let dryMode = "temp_root";
let dryIdx = 0;

const MODEL_DIAGRAM_SVG = `<svg viewBox="0 0 560 190" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Back of PlayStation Portal showing where the CFI-Y1000 model label is printed">
  <rect x="0" y="0" width="560" height="190" rx="10" fill="#0b1324"/>
  <!-- Left & right DualSense grips -->
  <path d="M55 46 C26 52 18 96 28 138 C36 164 64 166 84 148 L108 118 L108 46 Z" fill="#1e293b" stroke="#475569" stroke-width="2"/>
  <path d="M505 46 C534 52 542 96 532 138 C524 164 496 166 476 148 L452 118 L452 46 Z" fill="#1e293b" stroke="#475569" stroke-width="2"/>
  <!-- Center rear screen housing -->
  <rect x="104" y="34" width="352" height="110" rx="12" fill="#162238" stroke="#64748b" stroke-width="2"/>
  <text x="280" y="60" text-anchor="middle" fill="#64748b" font-size="11" font-family="system-ui, sans-serif" letter-spacing="1.5">BACK OF PLAYSTATION PORTAL</text>
  <!-- Highlighted regulatory label zone -->
  <rect x="195" y="106" width="170" height="28" rx="6" fill="rgba(59,130,246,0.18)" stroke="#60a5fa" stroke-width="2" stroke-dasharray="4 3"/>
  <text x="280" y="124" text-anchor="middle" fill="#dbeafe" font-size="11" font-weight="700" font-family="ui-monospace, monospace">MODEL: CFI-Y1000</text>
  <!-- Callout text at bottom -->
  <text x="155" y="172" text-anchor="middle" fill="#86efac" font-size="11" font-weight="700" font-family="system-ui, sans-serif">&#10003; 16 GB: CFI-Y1000 / 1001 / 1016</text>
  <text x="410" y="172" text-anchor="middle" fill="#fca5a5" font-size="11" font-weight="700" font-family="system-ui, sans-serif">&#10007; 128 GB: CFI-Y2100 / 2105 / CFIJ-18100</text>
</svg>`;

const FIRMWARE_DIAGRAM_SVG = `<svg viewBox="0 0 560 175" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Portal Settings path to System Software Information">
  <rect x="0" y="0" width="560" height="175" rx="10" fill="#0b1324"/>
  <!-- Portal screen bezel -->
  <rect x="24" y="16" width="512" height="143" rx="10" fill="#131f38" stroke="#475569" stroke-width="2"/>
  <text x="42" y="39" fill="#93c5fd" font-size="11" font-weight="700" font-family="system-ui, sans-serif">ON YOUR PORTAL SCREEN:</text>
  <!-- 4 step boxes -->
  <rect x="38" y="52" width="110" height="50" rx="7" fill="#1e293b" stroke="#60a5fa" stroke-width="1.5"/>
  <text x="93" y="73" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="700" font-family="system-ui, sans-serif">1. Settings</text>
  <text x="93" y="90" text-anchor="middle" fill="#94a3b8" font-size="10" font-family="system-ui, sans-serif">Gear icon top-right</text>

  <text x="159" y="81" text-anchor="middle" fill="#60a5fa" font-size="14" font-weight="700">&#8594;</text>

  <rect x="170" y="52" width="95" height="50" rx="7" fill="#1e293b" stroke="#60a5fa" stroke-width="1.5"/>
  <text x="217" y="81" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="700" font-family="system-ui, sans-serif">2. System</text>

  <text x="276" y="81" text-anchor="middle" fill="#60a5fa" font-size="14" font-weight="700">&#8594;</text>

  <rect x="287" y="52" width="108" height="50" rx="7" fill="#1e293b" stroke="#60a5fa" stroke-width="1.5"/>
  <text x="341" y="73" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="700" font-family="system-ui, sans-serif">3. System</text>
  <text x="341" y="89" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="700" font-family="system-ui, sans-serif">Software</text>

  <text x="406" y="81" text-anchor="middle" fill="#60a5fa" font-size="14" font-weight="700">&#8594;</text>

  <rect x="417" y="52" width="105" height="50" rx="7" fill="rgba(58,125,96,0.22)" stroke="#6ee7b7" stroke-width="1.8"/>
  <text x="469" y="73" text-anchor="middle" fill="#d6f2e2" font-size="10.5" font-weight="700" font-family="system-ui, sans-serif">4. Device</text>
  <text x="469" y="89" text-anchor="middle" fill="#d6f2e2" font-size="10.5" font-weight="700" font-family="system-ui, sans-serif">Information</text>

  <!-- Sample readout bar -->
  <rect x="38" y="114" width="484" height="32" rx="7" fill="#0f172a" stroke="#2e3f5b"/>
  <text x="280" y="134" text-anchor="middle" fill="#cbd5e1" font-size="10.2" font-family="ui-monospace, monospace">Top-right shows System Software: e.g. 7.3.0 (7.3.0 or earlier supported)</text>
</svg>`;

const DRY_FLOWS = {
  safe_update_600: [
    {
      title: "Step 1 of 4: Start PortALL's Safe 6.0.0 Proxy",
      doHtml: "<strong>What you do:</strong> Keep your PC connected to the internet and click <strong>Start Safe 6.0.0 Proxy</strong> (or Online Hotspot on Linux with Ethernet + AP Wi-Fi).",
      seeHtml: "<strong>What you'll see:</strong> PortALL starts Q-HEN's update proxy on port <code>8080</code> and displays the exact Proxy Address to enter on your Portal.",
      messupHtml: "<strong class='messup-head'>Watch out (where people mess up)</strong>Never connect a <code>&lt;6.0.0</code> Portal directly to your home Wi-Fi without the proxy, or Sony will update it straight to <code>8.0.0+</code>.",
    },
    {
      title: "Step 2 of 4: Enter Proxy Settings on Your Portal",
      doHtml: "<strong>What you do:</strong> On your Portal open <strong>Settings &rarr; Network &rarr; Set Up Internet Connection</strong>, scroll to the <strong>bottom</strong>, tap <strong>Set Up Manually</strong>, set <strong>Proxy = Use</strong>, enter the PC IP and port <code>8080</code>, dismiss the keyboard, and tap <strong>Connect</strong>.",
      mockHtml: `<strong style="color:#dbeafe; display:block; margin-bottom:6px;">Sample PortALL Screen (What You Will See Here):</strong>
        <div class="proxy-grid" style="margin-top:0;">
          <div class="proxy-field"><div class="pf-lbl">Proxy Server</div><div class="pf-val">Use</div></div>
          <div class="proxy-field hi"><div class="pf-lbl">Proxy Address</div><div class="pf-val">192.168.1.50</div></div>
          <div class="proxy-field hi"><div class="pf-lbl">Port Number</div><div class="pf-val">8080</div></div>
        </div>`,
      seeHtml: "<strong>What you'll see:</strong> Your Portal connects through PortALL's proxy and PortALL logs <code>Portal connected</code>.",
      messupHtml: "<strong class='messup-head'>Watch out (#1 spot people mess up)</strong>Do not tap your Wi-Fi name directly in the scan list. Scroll to the bottom and tap <strong>Set Up Manually</strong>.",
    },
    {
      title: "Step 3 of 4: Confirm Proxy Intercept Before Downloading",
      doHtml: "<strong>What you do:</strong> Trigger <strong>System Software Update</strong> on your Portal, then look at PortALL's log <strong>BEFORE</strong> tapping Download.",
      mockHtml: `<strong style="color:#86efac; display:block; margin-bottom:4px;">What You Must See in PortALL Before Clicking Download:</strong>
        <code>[+] Fetching info.json: serving capped 6.0.0 update manifest (8.0.0+ blocked)</code>`,
      seeHtml: "<strong>What you'll see:</strong> PortALL confirms <code>Fetching info.json:</code> and serves Sony's <code>6.0.0</code> update while blocking <code>8.0.0+</code>.",
      messupHtml: "<strong class='messup-head'>Watch out (critical safety check)</strong>Never tap <strong>Download</strong> on the Portal until PortALL confirms <code>Fetching info.json:</code>. If PortALL logs <code>Blocked PUP targeting firmware 8.0.0</code>, your Portal is already on <code>6.0.0+</code>.",
    },
    {
      title: "Step 4 of 4: Reboot Into 6.0.0 & Continue",
      doHtml: "<strong>What you do:</strong> Let the <code>6.0.0</code> update install and reboot. Afterwards, forget your home Wi-Fi (or keep the proxy enabled) so the Portal stays on <code>6.0.0</code>, then click <strong>Stop Proxy</strong>.",
      seeHtml: "<strong>What you'll see:</strong> Your Portal now shows version <code>6.0.0</code> in <strong>Device Information</strong> and is ready for <strong>Try Apps Safely</strong> or <strong>Install Android 15</strong>.",
      messupHtml: "<strong class='messup-head'>Watch out after updating</strong>Do not leave the Portal on unproxied home Wi-Fi afterwards or Sony may push <code>8.0.0+</code>.",
    },
  ],
  temp_root: [
    {
      title: "Step 1 of 5: Start PortALL's Offline Hotspot",
      doHtml: "<strong>What you do:</strong> Keep <strong>Portal Launcher</strong> checked (or pick extra apps) and click <strong>Start Offline Hotspot</strong>. PortALL creates a 100% air-gapped <code>PortALL</code> hotspot straight from your PC's Wi-Fi card.",
      seeHtml: "<strong>What you'll see:</strong> PortALL starts the offline hotspot and shows the exact connection details for your Portal.",
      messupHtml: "<strong class='messup-head'>Watch out (good to know)</strong>On Linux, your PC's regular Wi-Fi pauses while the hotspot runs and auto-restores on Stop. On Windows, pause any VPN like Tailscale first.",
    },
    {
      title: "Step 2 of 5: Connect Your Portal Offline",
      doHtml: "<strong>What you do:</strong> On Linux, just tap <strong><code>PortALL</code></strong> in your Portal's Wi-Fi list (no password, no proxy). On Windows, open <strong>Set Up Manually</strong> at the bottom of the Wi-Fi list and enter the <code>PortALL</code> / <code>12345678</code> / <code>192.168.137.1:8080</code> values shown.",
      mockHtml: `<strong style="color:#dbeafe; display:block; margin-bottom:6px;">Sample PortALL Screen (Windows Set Up Manually):</strong>
        <div class="portal-field-list" style="margin-top:0;">
          <div class="portal-field-row hi"><span class="pfr-lbl">SSID</span><span class="pfr-val">PortALL</span></div>
          <div class="portal-field-row hi"><span class="pfr-lbl">Password</span><span class="pfr-val">12345678</span></div>
          <div class="portal-field-row hi"><span class="pfr-lbl">Proxy Server</span><span class="pfr-val">Use</span></div>
          <div class="portal-field-row hi"><span class="pfr-lbl">Address / Port</span><span class="pfr-val">192.168.137.1 : 8080</span></div>
        </div>`,
      seeHtml: "<strong>What you'll see:</strong> \"No internet\" on the Portal is completely normal. PortALL automatically advances to the next step as soon as your Portal joins.",
      messupHtml: "<strong class='messup-head'>Watch out (#1 spot on Windows / Proxy)</strong>When using Windows Hotspot or LAN Proxy, scroll all the way to the <strong>bottom</strong> and use <strong>Set Up Manually</strong> so Proxy = Use is saved.",
    },
    {
      title: "Step 3 of 5: Open the Jailbreak Page & Tap Once",
      doHtml: "<strong>What you do:</strong> Press <strong>Circle (&cir;)</strong> back to the start screen (<em>\"To unlock, press the PS button\"</em>), press the <strong>PS button</strong> (or tap the PS icon), and tap <strong>Jailbreak</strong> once.",
      seeHtml: "<strong>What you'll see:</strong> Instead of Sony's sign-in screen, you'll see a <strong>Jailbreak</strong> button. After ~30 seconds PortALL connects over wireless ADB and restores your DualSense controls automatically.",
      messupHtml: "<strong class='messup-head'>Watch out (where people mess up)</strong>Tap <strong>Jailbreak</strong> only <strong>ONCE</strong> and keep hands off. If the browser stalls after 60s, hold Power (~3s) &rarr; Restart and click Try Again.",
    },
    {
      title: "Step 4 of 5: Launch Your Apps on Stock Firmware",
      doHtml: "<strong>What you do:</strong> PortALL installs and launches your chosen apps automatically (like <strong>Portal Launcher</strong> for a controller-friendly home screen, plus streaming apps or emulators). You can install or uninstall apps anytime under <strong>Manage Apps</strong>.",
      seeHtml: "<strong>What you'll see:</strong> Your app opens on the Portal with working DualSense buttons, triggers, and PlayStation Link audio.",
      messupHtml: "<strong class='messup-head'>Watch out (good to know)</strong>Stock <code>6.0.0-7.3.0</code> has no Android home bar. Installing <strong>Portal Launcher</strong> makes switching apps effortless with the DualSense.",
    },
    {
      title: "Step 5 of 5: Turn Off Cleanly When Done",
      doHtml: "<strong>What you do:</strong> When finished playing, hold the Portal's <strong>Power</strong> button (~3 seconds) and tap <strong>Turn Off</strong>. Wait for the screen to go black (PortALL detects it and turns the Stop button green), then click <strong>Stop Hotspot</strong>.",
      seeHtml: "<strong>What you'll see:</strong> Next time you power on the Portal, root is completely gone and Sony's stock software boots normally.",
      messupHtml: "<strong class='messup-head'>Watch out before clicking Stop</strong>Always turn off the Portal <strong>BEFORE</strong> stopping PortALL's hotspot/proxy, so the Portal cannot auto-join saved home Wi-Fi and download Sony <code>8.0.0+</code>.",
    },
  ],
  unlock: [
    {
      title: "Step 1 of 6: Prepare Offline Files While Online",
      doHtml: "<strong>What you do:</strong> Click <strong>1. First-Time Setup</strong> and <strong>2. Prepare Offline Cache</strong> while your PC has internet. PortALL downloads Q-HEN, Sony's <code>8.0.0.pup</code>, and Google's Android 15 GSI directly from their official sources.",
      seeHtml: "<strong>What you'll see:</strong> Both Setup buttons turn green with checkmarks (<code>✓ Ready</code>). After this, you don't need internet for the unlock itself.",
      messupHtml: "<strong class='messup-head'>Watch out (where people mess up)</strong>Original <strong>16 GB</strong> Portals on <strong>7.3.0 or earlier</strong> only. Check <em>Settings &rarr; System &rarr; System Software &rarr; Device Information</em> first.",
    },
    {
      title: "Step 2 of 6: Connect Portal Offline & Trigger Jailbreak",
      doHtml: "<strong>What you do:</strong> Connect your Portal to PortALL's offline hotspot, press <strong>Circle (&cir;)</strong> back to the start screen, press the <strong>PS button</strong> (or tap the PS icon), and tap <strong>Jailbreak</strong> ONCE.",
      seeHtml: "<strong>What you'll see:</strong> PortALL advances automatically through each step, connects over wireless root ADB, and starts the offline decrypt.",
      messupHtml: "<strong class='messup-head'>Watch out (where people mess up)</strong>Tap <strong>Jailbreak</strong> only <strong>ONCE</strong> and keep hands off. On Windows/Proxy mode, always use <strong>Set Up Manually</strong> at the bottom of the Wi-Fi list.",
    },
    {
      title: "Step 3 of 6: Automatic Offline Decrypt (~5-10 min)",
      doHtml: "<strong>What you do:</strong> Sit back and keep your Portal awake while PortALL streams <code>8.0.0.pup</code> over your local connection and decrypts it offline into <code>PS_Portal_remote_player_8.0.0.zip</code>.",
      seeHtml: "<strong>What you'll see:</strong> A live progress bar climbing to 100%. <strong>Still zero permanent changes have been made to your Portal!</strong>",
      messupHtml: "<strong class='messup-head'>Watch out (good to know)</strong>If you want to back out after decrypt, you can still click <strong>Cancel Safely</strong> at Step 7 with zero permanent changes.",
    },
    {
      title: "Step 4 of 6: Mandatory Step 7 Safety Gate (Pause)",
      doHtml: "<strong>What you do:</strong> PortALL pauses automatically and shows a red Safety Gate card with your Portal's live detected <strong>Model</strong>, <strong>Battery %</strong>, and <strong>Q-HEN Dry-Run</strong> result. Check the box only if everything looks right, or click <strong>Cancel Safely</strong>.",
      mockHtml: `<strong style="color:#fca5a5; display:block; margin-bottom:4px;">Sample Safety Gate (Real Screen Pauses Here Automatically):</strong>
        Detected Hardware: <strong>CFI-Y1000</strong> &nbsp;|&nbsp; Battery: <strong>84%</strong> &nbsp;|&nbsp; Q-HEN Dry-Run: <strong style="color:#86efac;">Passed (16 GB verified)</strong><br>
        <span style="color:var(--muted); font-size:0.78rem;">Buttons shown: [Proceed With Permanent Unlock] (locked until checked) and [Cancel Safely (No Changes)].</span>`,
      seeHtml: "<strong>What you'll see:</strong> 128 GB models, battery below 60%, or failed dry-runs are <strong>hard-blocked automatically</strong> so you cannot proceed unsafely.",
      messupHtml: "<strong class='messup-head'>Watch out: Point of no return</strong>Keep battery at or above <strong>60%</strong> (plug into a charger if close) before clicking Proceed.",
    },
    {
      title: "Step 5 of 6: Bootloader Unlock & 3 Automatic Reboots (~3-5 min)",
      doHtml: "<strong>What you do:</strong> <strong>HANDS OFF THE PORTAL!</strong> PortALL runs <code>qhen_unlock --install</code> while building your Android 15 zip on the PC.",
      seeHtml: "<strong>What you'll see:</strong> Your Portal wipes user data, reboots <strong>3 times automatically</strong>, shows an <em>\"unlocked / different operating system\"</em> notice, and boots into Android Recovery.",
      messupHtml: "<strong class='messup-head'>Watch out (where people mess up)</strong>Do <strong>NOT</strong> press Power, force-shutdown, or factory-reset during the 3 automatic reboots.",
    },
    {
      title: "Step 6 of 6: Sideload Android 15 Over USB-C (~3-5 min)",
      doHtml: "<strong>What you do:</strong> Plug in a data USB-C cable when prompted, pick <strong>Apply update from ADB</strong> in Android Recovery, let PortALL sideload Android 15 automatically, then select <strong>Reboot system now</strong>.",
      seeHtml: "<strong>What you'll see:</strong> Your Portal boots straight into full <strong>Android 15</strong>! Later, use PortALL's <strong>Android 15 Tools</strong> for Play Protect, Extra Storage, and installing apps.",
      messupHtml: "<strong class='messup-head'>Watch out (where people mess up)</strong>If you ever need to enter Recovery manually, <strong>unplug USB-C first</strong>, hold <strong>Volume Up + Power</strong>, then plug USB-C back in. Inside Android 15, flip Quick Settings <strong>USB Hub &rarr; USB-C</strong> whenever using USB tools.",
    },
  ],
};

function toggleCogMenu(ev) {
  if (ev) ev.stopPropagation();
  const m = document.getElementById("cogMenu");
  if (m) m.classList.toggle("hidden");
}

function closeCogMenu() {
  const m = document.getElementById("cogMenu");
  if (m) m.classList.add("hidden");
}

document.addEventListener("click", (ev) => {
  const wrap = document.getElementById("cogWrap");
  if (wrap && !wrap.contains(ev.target)) closeCogMenu();
});

function openDisclaimerModal(userOpened=false) {
  userOpenedWelcome = !!userOpened;
  const s1 = document.getElementById("onboardStep1");
  const s2 = document.getElementById("onboardStep2");
  const btnClose = document.getElementById("btnCloseDisclaimer");
  if (s1) s1.classList.remove("hidden");
  if (s2) s2.classList.add("hidden");
  if (btnClose) btnClose.classList.toggle("hidden", !userOpened);
  showView("welcome");
}

function closeDisclaimerModal() {
  userOpenedWelcome = false;
  showView("home");
}

function backToDisclaimerStep() {
  const s1 = document.getElementById("onboardStep1");
  const s2 = document.getElementById("onboardStep2");
  if (s1) s1.classList.remove("hidden");
  if (s2) s2.classList.add("hidden");
}

function advanceOnboardingToRoute() {
  const s1 = document.getElementById("onboardStep1");
  const s2 = document.getElementById("onboardStep2");
  if (s1) s1.classList.add("hidden");
  if (s2) s2.classList.remove("hidden");
}

function finishOnboarding(chosenMode) {
  userOpenedWelcome = false;
  try { localStorage.setItem("portall_disclaimer_ok", "1"); } catch {}
  api("/api/accept_disclaimer", "POST", {}).catch(() => {});
  setUiMode(chosenMode === "advanced" ? "advanced" : "simple");
  showView("home");
}

async function resetUiState() {
  try {
    localStorage.removeItem("portall_disclaimer_ok");
    localStorage.removeItem("portall_ui_mode");
    localStorage.removeItem("portall_lang");
  } catch {}
  try { await api("/api/reset_ui_state", "POST", {}); } catch {}
  guidedState = { stage: "model", model: "", ver: "", path: "" };
  guidedShowAllModes = false;
  simpleToolsExpanded = false;
  currentLang = "en";
  currentUiMode = "simple";
  applyI18n();
  openDisclaimerModal(false);
}

function toggleGuidedAllModes() {
  guidedShowAllModes = !guidedShowAllModes;
  syncGuidedHomeVisibility();
}

function getSetupReadiness() {
  if (!preflight) return { setupReady: false, cacheReady: false, pmode: "linux", isNative: false };
  const p = preflight;
  const pmode = p.platform_mode || "linux";
  const isNative = (pmode === "windows" || pmode === "macos");
  const setupReady = isNative
    ? !!(p.adb_installed && p.fastboot_installed && p.mitmproxy_ok && p.exploit_repo)
    : (pmode === "wsl2"
      ? !!(p.offline_airgapped && p.exploit_repo && p.adb_installed && p.win_adb_installed && p.win_fastboot_installed && p.mitmproxy_ok && p.e2fsprogs_ok)
      : !!(p.offline_airgapped && p.exploit_repo && p.adb_installed && p.fastboot_installed && p.mitmproxy_ok && p.e2fsprogs_ok));
  const cacheReady = !!((p.pup_cached || p.decrypted_zip) && p.gsi_cached && p.exploit_repo);
  return { setupReady, cacheReady, pmode, isNative };
}

function syncGuidedHomeVisibility() {
  const isSimple = (currentUiMode !== "advanced");
  const sysEl = document.getElementById("sysChecksSection");
  const modesEl = document.getElementById("modesCard");
  const toolsEl = document.getElementById("toolsCard");
  const btnAll = document.getElementById("btnGuidedToggleAll");

  if (!isSimple) {
    if (sysEl) sysEl.classList.remove("hidden");
    if (modesEl) modesEl.classList.remove("hidden");
    if (toolsEl) toolsEl.classList.remove("hidden");
    const bSetupBack = document.getElementById("btnSetupBack");
  if (bSetupBack) bSetupBack.textContent = isSimple ? t("back_setup") : t("back_home");
  const bSessBack = document.getElementById("btnBackHome");
  if (bSessBack) bSessBack.textContent = isSimple ? t("back_setup") : t("back_home");
  syncAndroidToolsCollapse();
    return;
  }

  if (sysEl) sysEl.classList.add("hidden");
  if (modesEl) modesEl.classList.add("hidden");
  if (toolsEl) toolsEl.classList.add("hidden");
  const bSetupBack = document.getElementById("btnSetupBack");
  if (bSetupBack) bSetupBack.textContent = isSimple ? t("back_setup") : t("back_home");
  const bSessBack = document.getElementById("btnBackHome");
  if (bSessBack) bSessBack.textContent = isSimple ? t("back_setup") : t("back_home");
  syncAndroidToolsCollapse();
}

function guidedJump(stage) {
  if (stage === "model") {
    guidedState = { stage: "model", model: "", ver: "", path: "" };
  } else if (stage === "version" && guidedState.model === "16gb") {
    guidedState.stage = "version";
    guidedState.ver = "";
    guidedState.path = "";
  } else if (stage === "path" && guidedState.model === "16gb" && guidedState.ver === "600_730") {
    guidedState.stage = "path";
    guidedState.path = "";
  } else if (stage === "launchpad" && guidedState.path) {
    guidedState.stage = (guidedState.path === "android15") ? "android15_tools" : "launchpad";
  }
  renderGuidedWizard();
}

function pickGuidedModel(val) {
  guidedState.model = val;
  guidedState.ver = "";
  guidedState.path = "";
  if (val === "16gb") {
    guidedState.stage = "version";
  } else {
    guidedState.stage = "model_info";
  }
  renderGuidedWizard();
}

function pickGuidedVersion(val) {
  guidedState.ver = val;
  guidedState.path = "";
  if (val === "600_730") {
    guidedState.stage = "path";
  } else if (val === "lt600") {
    guidedState.path = "safe_update_600";
    guidedState.stage = "launchpad";
  } else if (val === "android15") {
    guidedState.path = "android15";
    guidedState.stage = "android15_tools";
  } else {
    guidedState.stage = "version_stop";
  }
  renderGuidedWizard();
}

function pickGuidedPath(val) {
  guidedState.path = val;
  guidedState.stage = "launchpad";
  renderGuidedWizard();
}

function renderGuidedWizard() {
  const trailEl = document.getElementById("guidedTrail");
  const needsEl = document.getElementById("guidedNeedsBox");
  const stageEl = document.getElementById("guidedStage");
  if (!trailEl || !needsEl || !stageEl) return;

  const modelLabels = { "16gb": t("g_m16"), "128gb": `${t("g_m128")} (${t("g_unsupported")})`, "unsure": t("g_munsure") };
  const verLabels = { "lt600": t("g_vlt6"), "600_730": t("g_v673"), "800plus": `${t("g_v800")} (${t("g_unsupported")})`, "android15": t("g_va15") };
  const pathLabels = { "temp_root": t("g_ptemp"), "unlock": t("g_punlock"), "safe_update_600": t("g_psafe"), "android15": t("g_pa15") };

  const st = guidedState.stage;
  const trailItems = [
    {
      key: "model", lbl: t("g_s1_lbl"),
      val: modelLabels[guidedState.model] || t("g_choose_model"),
      cls: (st === "model" || st === "model_info") ? "active" : (guidedState.model === "16gb" ? "done" : ""),
      enabled: true,
    },
    {
      key: "version", lbl: t("g_s2_lbl"),
      val: verLabels[guidedState.ver] || ((st === "version" || st === "version_stop" || st === "version_help") ? t("g_choose_ver") : t("g_wait_1")),
      cls: (st === "version" || st === "version_stop" || st === "version_help") ? "active" : (guidedState.ver && guidedState.ver !== "800plus" ? "done" : ""),
      enabled: guidedState.model === "16gb",
    },
    {
      key: "path", lbl: t("g_s3_lbl"),
      val: pathLabels[guidedState.path] || (st === "path" ? t("g_choose_path") : t("g_wait_2")),
      cls: (st === "path") ? "active" : (guidedState.path ? "done" : ""),
      enabled: guidedState.model === "16gb" && guidedState.ver === "600_730",
    },
    {
      key: "launchpad", lbl: t("g_s4_lbl"),
      val: (st === "launchpad" || st === "android15_tools") ? t("g_active") : t("g_next"),
      cls: (st === "launchpad" || st === "android15_tools") ? "active" : "",
      enabled: !!guidedState.path,
    },
  ];
  trailEl.innerHTML = trailItems.map(it =>
    `<button type="button" class="g-trail-item ${it.cls}" ${it.enabled ? "" : "disabled"} onclick="guidedJump('${it.key}')">
      <span class="g-trail-lbl">${esc(it.lbl)}</span>
      <span class="g-trail-val">${esc(it.val)}</span>
    </button>`
  ).join("");

  // Dynamic OS-aware "What You Need" (prioritizes offline Wi-Fi hotspot/AP mode first; strictly relevant)
  const rInfo = getSetupReadiness();
  const netReqLine = (rInfo.pmode === "windows" || rInfo.pmode === "wsl2")
    ? t("g_net_win")
    : (rInfo.pmode === "macos" ? t("g_net_mac") : t("g_net_linux"));

  let needsHtml = `<strong>${esc(t("g_what_need"))}</strong>`;
  if (st === "model" || st === "model_info") {
    needsHtml += `<ul><li>${t("g_need_portal")}</li></ul>`;
  } else if (st === "version" || st === "version_stop" || st === "version_help") {
    needsHtml += `<ul><li>${t("g_need_power")}</li></ul>`;
  } else if (st === "path") {
    needsHtml += `<ul><li>${t("g_need_16gb")}</li></ul>`;
  } else if (guidedState.path === "temp_root") {
    needsHtml += `<ul><li>${netReqLine}</li><li>${t("g_need_200mb")}</li></ul>`;
  } else if (guidedState.path === "unlock") {
    needsHtml += `<ul><li>${t("g_need_bat60")}</li><li>${t("g_need_10gb")}</li><li>${netReqLine}</li><li>${t("g_need_usbc")}</li></ul>`;
  } else if (guidedState.path === "safe_update_600") {
    needsHtml += `<ul><li>${rInfo.pmode === "linux" ? t("g_need_safe_linux") : t("g_need_safe_other")}</li></ul>`;
  } else if (guidedState.path === "android15") {
    needsHtml += `<ul><li>${t("g_need_usbc")}</li><li>${t("g_need_usbhub")}</li></ul>`;
  }
  needsEl.innerHTML = needsHtml;

  const isModeTested = (mId) => !!(preflight && preflight.mode_meta && preflight.mode_meta[mId] && preflight.mode_meta[mId].tested);
  const testedBadgeHtml = (mId) => isModeTested(mId)
    ? `<span class="badge safe">${esc(t("g_tested"))}</span>`
    : `<span class="badge untested">${esc(t("g_untested"))}</span>`;

  // Render ONLY the active stage in the main panel
  if (st === "model") {
    stageEl.innerHTML = `
      <h2>${esc(t("g_q1_title"))}</h2>
      <div class="subtitle">${esc(t("g_q1_sub"))}</div>
      <div class="g-big-grid cols-2">
        <button type="button" class="g-big-btn rec" onclick="pickGuidedModel('16gb')">
          <div class="row" style="justify-content: space-between; width: 100%;"><strong>${esc(t("g_m16"))}</strong><span class="badge safe">${esc(t("g_supported"))}</span></div>
          <span style="line-height: 1.65;"><code>CFI-Y1000</code><br><code>CFI-Y1001</code><br><code>CFI-Y1016</code></span>
        </button>
        <button type="button" class="g-big-btn warn-card" onclick="pickGuidedModel('128gb')">
          <div class="row" style="justify-content: space-between; width: 100%;"><strong>${esc(t("g_m128"))}</strong><span class="badge perm">${esc(t("g_unsupported"))}</span></div>
          <span style="line-height: 1.65;"><code>CFI-Y2100</code><br><code>CFI-Y2105</code><br><code>CFIJ-18100</code></span>
        </button>
      </div>
      <details class="g-help-drawer" id="btnHelpModel">
        <summary><span>?</span><span>${esc(t("g_help_model"))}</span></summary>
        <div class="g-help-body">
          <div class="subtitle" style="margin-bottom: 9px;">${esc(t("g_model_help_sub"))}</div>
          <div class="diagram-box" style="margin-top: 0;">${MODEL_DIAGRAM_SVG}</div>
        </div>
      </details>`;
  } else if (st === "model_info" && guidedState.model === "128gb") {
    stageEl.innerHTML = `
      <div class="row" style="justify-content: space-between; align-items: center; gap: 8px;">
        <h2 style="color: #fca5a5;">${esc(t("g_stop_128_title"))}</h2>
        <button type="button" class="secondary small" onclick="guidedJump('model')">${esc(t("btn_back"))}</button>
      </div>
      <div class="messup-box" style="margin-top: 10px;">
        <strong class="messup-head">${esc(t("g_stop_128_head"))}</strong>
        ${t("g_stop_128_body")}
      </div>`;
  } else if (st === "model_info") {
    guidedState.stage = "model";
    renderGuidedWizard();
    return;
  } else if (st === "version") {
    stageEl.innerHTML = `
      <div class="row" style="justify-content: space-between; align-items: center; gap: 8px;">
        <h2>${esc(t("g_q2_title"))}</h2>
        <button type="button" class="secondary small" onclick="guidedJump('model')">${esc(t("btn_back"))}</button>
      </div>
      <div class="subtitle">${t("g_q2_sub")}</div>
      <div class="messup-box" style="margin-top: 9px; margin-bottom: 2px;">
        <strong class="messup-head">${esc(t("g_q2_off_head"))}</strong>
        ${t("g_q2_off_body")}
      </div>
      <div class="g-big-grid cols-2">
        <button type="button" class="g-big-btn" onclick="pickGuidedVersion('lt600')">
          <div class="row" style="justify-content: space-between; width: 100%;">
            <strong>${esc(t("g_vlt6"))}</strong>
            <div class="row" style="gap:4px;"><span class="badge usb">${esc(t("g_update_first"))}</span>${testedBadgeHtml("safe_update_600")}</div>
          </div>
          <span>${esc(t("g_vlt6_desc"))}</span>
        </button>
        <button type="button" class="g-big-btn rec" onclick="pickGuidedVersion('600_730')">
          <div class="row" style="justify-content: space-between; width: 100%;"><strong>${esc(t("g_v673"))}</strong><span class="badge safe">${esc(t("g_supported"))}</span></div>
          <span>${esc(t("g_v673_desc"))}</span>
        </button>
        <button type="button" class="g-big-btn warn-card" onclick="pickGuidedVersion('800plus')">
          <div class="row" style="justify-content: space-between; width: 100%;"><strong>${esc(t("g_v800"))}</strong><span class="badge perm">${esc(t("g_unsupported"))}</span></div>
          <span>${esc(t("g_v800_desc"))}</span>
        </button>
        <button type="button" class="g-big-btn" onclick="pickGuidedVersion('android15')">
          <div class="row" style="justify-content: space-between; width: 100%;"><strong>${esc(t("g_va15"))}</strong><span class="badge usb">${esc(t("g_usb_tools"))}</span></div>
          <span>${esc(t("g_va15_desc"))}</span>
        </button>
      </div>
      <details class="g-help-drawer" id="btnHelpVersion">
        <summary><span>?</span><span>${esc(t("g_help_ver"))}</span></summary>
        <div class="g-help-body">
          <div class="subtitle" style="margin-bottom: 9px;">${esc(t("g_ver_help_sub"))}</div>
          <div class="diagram-box" style="margin-top: 0;">${FIRMWARE_DIAGRAM_SVG}</div>
        </div>
      </details>`;
  } else if (st === "version_help") {
    guidedState.stage = "version";
    renderGuidedWizard();
    return;
  } else if (st === "version_stop") {
    stageEl.innerHTML = `
      <div class="row" style="justify-content: space-between; align-items: center; gap: 8px;">
        <h2 style="color: #fca5a5;">${esc(t("g_stop_800_title"))}</h2>
        <button type="button" class="secondary small" onclick="guidedJump('version')">${esc(t("btn_back"))}</button>
      </div>
      <div class="messup-box" style="margin-top: 10px;">
        <strong class="messup-head">${esc(t("g_stop_800_head"))}</strong>
        ${t("g_stop_800_body")}
      </div>`;
  } else if (st === "path") {
    stageEl.innerHTML = `
      <div class="row" style="justify-content: space-between; align-items: center; gap: 8px;">
        <h2>${esc(t("g_q3_title"))}</h2>
        <button type="button" class="secondary small" onclick="guidedJump('version')">${esc(t("btn_back"))}</button>
      </div>
      <div class="subtitle">${esc(t("g_q3_sub"))}</div>
      <div class="g-big-grid cols-2">
        <button type="button" class="g-big-btn rec" onclick="pickGuidedPath('temp_root')">
          <div class="row" style="justify-content: space-between; width: 100%;">
            <strong>${esc(t("g_ptemp"))}</strong>
            <div class="row" style="gap:4px;"><span class="badge safe">${esc(t("badge_rec"))}</span>${testedBadgeHtml("temp_root")}</div>
          </div>
          <span>${esc(t("g_ptemp_desc"))}</span>
        </button>
        <button type="button" class="g-big-btn" onclick="pickGuidedPath('unlock')">
          <div class="row" style="justify-content: space-between; width: 100%;">
            <strong>${esc(t("g_skip_perm"))}</strong>
            <div class="row" style="gap:4px;"><span class="badge perm">${esc(t("g_permanent"))}</span>${testedBadgeHtml("unlock")}</div>
          </div>
          <span>${esc(t("g_punlock_desc"))}</span>
        </button>
      </div>
      <div class="g-reassure">${esc(t("g_q3_reassure"))}</div>`;
  } else if (st === "android15_tools") {
    const a15Tools = [
      { id: "usb_apps", title: t("t_apps_title"), desc: t("g_a15_apps_short"), tag: "Safe", tagCls: "safe" },
      { id: "update", title: t("t_upd_title"), desc: t("g_a15_upd_short"), tag: "Keeps Data", tagCls: "usb" },
      { id: "stock", title: t("t_stock_title"), desc: t("g_a15_stock_short"), tag: "Wipes Data", tagCls: "perm" },
      { id: "play_protect", title: t("t_pp_title"), desc: t("g_a15_pp_short"), tag: "Safe", tagCls: "safe" },
      { id: "extra_storage", title: t("t_extra_title"), desc: t("g_a15_extra_short"), tag: "+~2.5 GB", tagCls: "usb", spanFull: true },
    ];
    stageEl.innerHTML = `
      <div class="row" style="justify-content: space-between; align-items: center; gap: 8px;">
        <h2>${esc(t("g_pa15"))}</h2>
        <button type="button" class="secondary small" onclick="guidedJump('version')">${esc(t("btn_back"))}</button>
      </div>
      <div class="subtitle">${esc(t("g_a15_pick_short"))}</div>
      <div class="g-big-grid cols-2">
        ${a15Tools.map(item => `
          <button type="button" class="g-big-btn ${item.spanFull ? "span-full" : ""}" onclick="openSetup('${item.id}')">
            <div class="row" style="justify-content: space-between; width: 100%;">
              <strong>${esc(item.title)}</strong>
              <div class="row" style="gap: 4px;"><span class="badge ${item.tagCls}">${esc(item.tag)}</span>${testedBadgeHtml(item.id)}</div>
            </div>
            <span>${esc(item.desc)}</span>
          </button>`).join("")}
      </div>`;
  } else if (st === "launchpad") {
    const r = getSetupReadiness();
    const p = guidedState.path;
    const isUnlock = (p === "unlock");
    const isSafeUpd = (p === "safe_update_600");
    const nativeBlocked = r.isNative && (isUnlock || isSafeUpd);
    const needCache = isUnlock && !r.isNative;
    const prepReady = nativeBlocked ? false : (r.setupReady && (!needCache || r.cacheReady));
    const titleMap = {
      temp_root: t("g_ptemp"),
      unlock: t("g_punlock"),
      safe_update_600: t("m_safe_title"),
    };
    const previewHtml = `<button type="button" class="secondary small" id="btnGuidedPreview" onclick="openDryPreview('${p}')">${esc(t("g_preview_steps"))}</button>`;

    const setupBtnLbl = r.isNative
      ? (r.setupReady ? t("btn_setup_native_ready") : t("btn_setup_native"))
      : (r.pmode === "wsl2"
        ? (r.setupReady ? t("btn_setup_wsl_ready") : t("btn_setup_wsl"))
        : (r.setupReady ? t("btn_setup_ready") : t("btn_setup")));
    const cacheBtnLbl = r.cacheReady ? t("btn_cache_ready") : t("btn_cache");

    const setupBtnHtml = `<button type="button" class="${r.setupReady ? "small sage" : "small"}" id="btnGuidedSetup" onclick="firstTimeSetup()">${esc(setupBtnLbl)}</button>`;
    const cacheBtnHtml = `<button type="button" class="${r.cacheReady ? "small sage" : "small"}" id="btnGuidedCache" onclick="prepareCache()" ${r.setupReady ? "" : "disabled"}>${esc(cacheBtnLbl)}</button>`;
    const nativeBlockBox = `<div class="guard-box" style="margin:0;">This path requires Linux Q-HEN tools. Double-click <code>Start-PortALL.cmd</code> and pick <strong>[2] Full Mode (WSL2)</strong> on Windows, or boot a Linux Mint Live USB.</div>`;

    const step2BodyHtml = needCache ? `
        <div class="g-phase ${prepReady ? "ready" : ""}">
          <div class="g-phase-head">
            <div class="row" style="gap: 8px; align-items: center;">
              <span class="g-phase-num">2</span>
              <strong>${esc(t("g_prepare"))}</strong>
              <span class="subtitle" style="margin:0;">(${esc(prepReady ? t("g_ready") : t("g_onetime"))})</span>
            </div>
            ${setupBtnHtml}
          </div>
          <div class="g-phase-subrow">
            <span class="subtitle" style="margin:0; padding-left: 30px;"><strong>${esc(t("g_offline_files"))}</strong> (${esc(r.cacheReady ? t("g_ready") : t("g_offline_files_sub"))})</span>
            ${cacheBtnHtml}
          </div>
        </div>` : `
        <div class="g-phase ${r.setupReady && !nativeBlocked ? "ready" : ""}">
          <div class="g-phase-head">
            <div class="row" style="gap: 8px; align-items: center;">
              <span class="g-phase-num">2</span>
              <strong>${esc(t("g_prepare"))}</strong>
              <span class="subtitle" style="margin:0;">(${esc(r.setupReady ? t("g_ready") : t("g_onetime"))})</span>
            </div>
            ${nativeBlocked ? "" : setupBtnHtml}
          </div>
          ${nativeBlocked ? nativeBlockBox : ""}
        </div>`;

    const backActionBtn = guidedState.ver === "600_730"
      ? `<button type="button" class="secondary small" onclick="guidedJump('path')">${esc(t("btn_back"))}</button>`
      : `<button type="button" class="secondary small" onclick="guidedJump('version')">${esc(t("btn_back"))}</button>`;

    stageEl.innerHTML = `
      <div class="row" style="justify-content: space-between; align-items: center;">
        <div class="row" style="gap: 8px; align-items: center;">
          <h2>${esc(titleMap[p] || "Ready")}</h2>
          ${testedBadgeHtml(p)}
        </div>
        ${backActionBtn}
      </div>
      <div class="subtitle">${esc(t("g_follow_3"))}</div>
      <div class="g-phase-list">
        <div class="g-phase">
          <div class="g-phase-head">
            <div class="row" style="gap: 8px; align-items: center;">
              <span class="g-phase-num">1</span>
              <strong>${esc(t("g_preview"))}</strong>
              <span class="subtitle" style="margin:0;">(${esc(t("g_optional"))})</span>
            </div>
            ${previewHtml}
          </div>
        </div>
        ${step2BodyHtml}
        <div class="prep-bar hidden" id="prepBarGuided" style="margin: 0;">
          <span class="prep-text"></span>
          <button class="danger small hidden prep-cancel" onclick="cancelPrep()">${esc(t("cancel"))}</button>
        </div>
        <div class="subtitle hidden" id="guidedPreviewTip" style="margin: -2px 2px 0; font-size: 0.8rem; color: #93c5fd;">${t("g_preview_while_dl")}</div>
        <div class="g-phase ${prepReady ? "ready" : ""}">
          <div class="g-phase-head">
            <div class="row" style="gap: 8px; align-items: center;">
              <span class="g-phase-num">3</span>
              <strong>${esc(t("g_start"))}</strong>
              <span class="subtitle" style="margin:0;">(${esc(prepReady ? t("g_cfg_begin") : t("g_finish_prep_first"))})</span>
            </div>
            <button type="button" class="sage" id="btnGuidedContinue" onclick="openSetup('${p}')" ${(nativeBlocked || !prepReady) ? "disabled" : ""}>${esc(t("g_continue"))}</button>
          </div>
        </div>
      </div>`;
  }
  syncGuidedHomeVisibility();
}

function openDryPreview(mode, stepIdx=0) {
  if (currentView !== "preview") {
    previewReturnView = currentView || "home";
  }
  dryMode = DRY_FLOWS[mode] ? mode : "temp_root";
  dryIdx = Math.max(0, Math.min(stepIdx, DRY_FLOWS[dryMode].length - 1));
  renderDryPreview();
  showView("preview");
}

function closeDryPreview() {
  showView(previewReturnView || "home");
}

function stepDryPreview(delta) {
  const steps = DRY_FLOWS[dryMode] || [];
  if (dryIdx + delta >= steps.length) {
    closeDryPreview();
    return;
  }
  dryIdx = Math.max(0, Math.min(dryIdx + delta, steps.length - 1));
  renderDryPreview();
}

function renderDryPreview() {
  const steps = DRY_FLOWS[dryMode] || [];
  let st = steps[dryIdx];
  if (!st) return;
  const pmode = (preflight && preflight.platform_mode) || "linux";
  if (dryMode === "temp_root" && dryIdx === 1 && pmode === "linux") {
    st = {
      title: "Step 2 of 5: Tap 'PortALL' Wi-Fi on Your Portal",
      doHtml: "<strong>What you do:</strong> On your Portal open <strong>Settings &rarr; Network &rarr; Set Up Internet Connection</strong> and tap <strong><code>PortALL</code></strong> (no password and no proxy needed on Linux).",
      mockHtml: `<strong style="color:#dbeafe; display:block; margin-bottom:4px;">Sample PortALL Screen (Linux Offline Hotspot):</strong>
        On your Portal: open <strong>Settings &rarr; Network &rarr; Set Up Internet Connection</strong> and tap <strong><code>PortALL</code></strong>.`,
      seeHtml: "<strong>What you'll see:</strong> \"No internet\" on the Portal is completely normal. PortALL automatically advances to the next step as soon as your Portal joins.",
      messupHtml: "<strong class='messup-head'>Watch out (good to know)</strong>Your PC's regular Wi-Fi pauses while <code>PortALL</code> runs and reconnects automatically as soon as you stop it.",
    };
  }
  const tabS = document.getElementById("dryTabSafe");
  const tabT = document.getElementById("dryTabTemp");
  const tabU = document.getElementById("dryTabUnlock");
  if (tabS) tabS.classList.toggle("active", dryMode === "safe_update_600");
  if (tabT) tabT.classList.toggle("active", dryMode === "temp_root");
  if (tabU) tabU.classList.toggle("active", dryMode === "unlock");
  document.getElementById("dryPreviewTitle").textContent = st.title;
  document.getElementById("dryStepDo").innerHTML = st.doHtml;
  const mockEl = document.getElementById("dryStepMock");
  if (mockEl) {
    if (st.mockHtml) {
      mockEl.innerHTML = st.mockHtml;
      mockEl.classList.remove("hidden");
    } else {
      mockEl.classList.add("hidden");
    }
  }
  document.getElementById("dryStepSee").innerHTML = st.seeHtml;
  document.getElementById("dryStepMessup").innerHTML = st.messupHtml;
  document.getElementById("dryStepCount").textContent = t("prev_step_of").replace("{i}", String(dryIdx + 1)).replace("{n}", String(steps.length));
  document.getElementById("dryBtnPrev").disabled = (dryIdx === 0);
  document.getElementById("dryBtnNext").textContent = (dryIdx === steps.length - 1) ? t("prev_done") : t("prev_next");
  const dots = document.getElementById("dryDots");
  if (dots) {
    dots.innerHTML = steps.map((_, i) => `<span class="dry-dot ${i === dryIdx ? "active" : (i < dryIdx ? "done" : "")}"></span>`).join("");
  }
}

const SIMPLE_MODE_TEXT_EN = {
  sec_modes_sub: "Start here if your Portal is still on Sony's software (version 7.3.0 or earlier)",
  m_safe_title: "Update Old Portal to 6.0.0",
  m_safe_desc: "Only for older Portals below 6.0.0. Safely updates to 6.0.0 while blocking 8.0.0+. Skip this if you are already on 6.0.0–7.3.0.",
  m_safe_btn: "Set Up 6.0.0 Update →",
  m_temp_title: "Try Apps Safely (Temporary)",
  m_temp_desc: "Safely try extra streaming apps (PXPlay, Chiaki, Moonlight) and emulators on 6.0.0–7.3.0. Zero brick risk; rebooting returns your Portal to normal.",
  m_temp_btn: "Set Up Safe Try →",
  m_unlock_title: "Install Android 15 (Permanent)",
  m_unlock_desc: "Replace Sony's system with full Android 15 on 6.0.0–7.3.0. Automatically checks your Portal model and battery before anything permanent happens.",
  m_unlock_btn: "Set Up Android 15 →",
  t_apps_desc: "Install free streaming apps, launchers, and emulators onto your unlocked Android 15 Portal over USB-C.",
  t_upd_desc: "Update Android 15 on your unlocked Portal without erasing your apps or games.",
  t_stock_desc: "Switch an unlocked Portal back to Sony's official 8.0.0 software while keeping recovery intact.",
  t_pp_desc: "Fix the 'device is not certified' Google Play Store message on unlocked Android 15 Portals.",
  t_extra_desc: "Unlock ~2.5 GB of bonus internal storage (/sdcard/Extra) for extra apps and games on Android 15.",
};

const SIMPLE_MODE_HTML_EN = {
  needs_list: "<li>Original 16 GB Portal (<code>CFI-Y1000 / 1001 / 1016</code>) on version <strong>7.3.0 or earlier</strong> (8.0.0+ is not supported yet)</li><li>At least <strong>60% battery</strong> before installing Android 15 permanently</li><li><strong>~10 GB free space</strong> on this computer and Wi-Fi</li><li>A data-capable <strong>USB-C cable</strong> (not charge-only) for installing Android 15 or USB apps</li>",
};

function syncLayeredDrawers() {
  const isSimple = (currentUiMode !== "advanced");
  const reqs = document.getElementById("reqsDrawer");
  if (reqs) reqs.open = !isSimple;
  const guide = document.getElementById("feynmanGuideBox");
  if (guide && !isSimple) guide.open = false;
  const stepDet = document.getElementById("setupStepDetails");
  if (stepDet) stepDet.open = !isSimple;
  const notesDet = document.getElementById("setupNotesDetails");
  if (notesDet) {
    notesDet.open = !isSimple;
  }
}

function syncAndroidToolsCollapse() {
  const grid = document.getElementById("androidToolsGrid");
  const btn = document.getElementById("btnToggleTools");
  const isSimple = (currentUiMode !== "advanced");
  if (!grid || !btn) return;
  if (!isSimple) {
    grid.classList.remove("hidden");
  } else {
    grid.classList.toggle("hidden", !simpleToolsExpanded);
    btn.innerHTML = simpleToolsExpanded
      ? "Hide Android 15 Tools &blacktriangle;"
      : "Already on Android 15? Show 5 Tools &blacktriangledown;";
  }
}

function toggleAndroidTools() {
  simpleToolsExpanded = !simpleToolsExpanded;
  const bSetupBack = document.getElementById("btnSetupBack");
  if (bSetupBack) bSetupBack.textContent = isSimple ? t("back_setup") : t("back_home");
  const bSessBack = document.getElementById("btnBackHome");
  if (bSessBack) bSessBack.textContent = isSimple ? t("back_setup") : t("back_home");
  syncAndroidToolsCollapse();
  syncLayeredDrawers();
  renderGuidedWizard();
}

function applyUiMode(persist=false) {
  const isSimple = (currentUiMode !== "advanced");
  document.body.classList.toggle("ui-simple", isSimple);
  document.body.classList.toggle("ui-advanced", !isSimple);
  const bS = document.getElementById("btnUiSimple");
  const bA = document.getElementById("btnUiAdvanced");
  if (bS) bS.classList.toggle("active", isSimple);
  if (bA) bA.classList.toggle("active", !isSimple);

  // Use plain-English titles/descriptions on Home in Simple mode (English); restore full i18n in Advanced or other languages
  for (const [key, simpleTxt] of Object.entries(SIMPLE_MODE_TEXT_EN)) {
    const el = document.querySelector(`[data-i18n="${key}"]`);
    if (el) {
      el.textContent = (isSimple && currentLang === "en") ? simpleTxt : t(key);
    }
  }
  for (const [key, simpleHtml] of Object.entries(SIMPLE_MODE_HTML_EN)) {
    const el = document.querySelector(`[data-i18n-html="${key}"]`);
    if (el) {
      el.innerHTML = (isSimple && currentLang === "en") ? simpleHtml : t(key);
    }
  }
  const bSetupBack = document.getElementById("btnSetupBack");
  if (bSetupBack) bSetupBack.textContent = isSimple ? t("back_setup") : t("back_home");
  const bSessBack = document.getElementById("btnBackHome");
  if (bSessBack) bSessBack.textContent = isSimple ? t("back_setup") : t("back_home");
  syncAndroidToolsCollapse();
  syncLayeredDrawers();
  renderGuidedWizard();

  // Collapse raw terminal console by default in Simple mode (expandable anytime + auto-expands on error)
  const logBox = document.getElementById("logBox");
  const btnTgl = document.getElementById("btnToggleLog");
  if (logBox && btnTgl) {
    if (isSimple) {
      btnTgl.classList.remove("hidden");
      logBox.classList.toggle("hidden", !logExpandedSimple);
      btnTgl.textContent = logExpandedSimple ? t("hide_log") : t("show_log");
    } else {
      btnTgl.classList.add("hidden");
      logBox.classList.remove("hidden");
    }
  }

  if (preflight) {
    renderPreflightPills();
    if (currentView === "setup" && setupMode) {
      openSetup(setupMode);
    }
  }
  if (persist) {
    try { localStorage.setItem("portall_ui_mode", currentUiMode); } catch {}
    api("/api/ui_mode", "POST", { ui_mode: currentUiMode }).catch(() => {});
  }
}

function setUiMode(mode) {
  currentUiMode = (mode === "advanced") ? "advanced" : "simple";
  applyUiMode(true);
}

function toggleLogBox() {
  logExpandedSimple = !logExpandedSimple;
  applyUiMode(false);
}

async function autoConfigureWinNetwork() {
  const btn = document.getElementById("btnAutoWinNet");
  const orig = btn ? btn.textContent : "";
  if (btn) { btn.disabled = true; btn.textContent = "Waiting for Windows UAC..."; }
  try {
    const res = await api("/api/win_configure_network", "POST", {});
    await refreshPreflight(false);
    if (res.win_net && !res.win_net.needs_fix) {
      alert("Windows Proxy & Firewall configured cleanly for port 8080!");
    } else {
      alert("Windows command finished. Click Refresh or re-check if your firewall rule is active.");
    }
  } catch (e) {
    alert("Could not auto-configure Windows network: " + e.message);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = orig; }
  }
}

async function createDesktopShortcut() {
  try {
    const res = await api("/api/create_desktop_shortcut", "POST", {});
    alert("Desktop shortcut created!\n" + res.path + "\n\nNext time, just double-click PortALL.cmd on your Desktop.");
  } catch (e) {
    alert("Could not create Desktop shortcut: " + e.message);
  }
}

async function saveLogDownloads() {
  try {
    const res = await api("/api/save_log_downloads", "POST", {});
    alert("Log saved to:\n" + res.path);
  } catch (e) {
    downloadSessionLog();
  }
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function fmtElapsed(sec) {
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return m + ":" + String(s).padStart(2, "0");
}

function showView(view) {
  currentView = view;
  const vw = document.getElementById("viewWelcome");
  if (vw) vw.classList.toggle("hidden", view !== "welcome");
  const topBar = document.getElementById("appTopBar");
  if (topBar) topBar.classList.toggle("hidden", view === "welcome");
  const credBar = document.getElementById("appCreditsBar");
  if (credBar) credBar.classList.toggle("hidden", view === "welcome");
  document.getElementById("viewHome").classList.toggle("hidden", view !== "home");
  document.getElementById("viewSetup").classList.toggle("hidden", view !== "setup");
  document.getElementById("viewSession").classList.toggle("hidden", view !== "session");
  const vp = document.getElementById("viewPreview");
  if (vp) vp.classList.toggle("hidden", view !== "preview");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function backToHome() {
  refreshPreflight();
  showView("home");
}

async function api(path, method="GET", body=null) {
  const opts = { method, headers: { "X-Qhen-Token": TOKEN } };
  if (body !== null) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(path, opts);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || ("HTTP " + res.status));
  return data;
}

function statChip(text, cls) {
  return `<span class="stat ${cls}"><span class="dot"></span>${esc(text)}</span>`;
}

function toggleAppSelection(id, checked) {
  if (id === "portal_launcher") userTouchedPortalLauncher = true;
  if (checked) selectedAppIds.add(id);
  else selectedAppIds.delete(id);
  updateStorageBudget();
}

function updateStorageBudget() {
  if (!preflight) return;
  const catalog = preflight.catalog || [];
  const exp = preflight.install_expansion || 2.2;
  const usable = preflight.portal_usable_mb || 6300;

  let count = 0;
  let apkMb = 0;
  for (const app of catalog) {
    if (selectedAppIds.has(app.id)) {
      count += 1;
      apkMb += (app.known_mb != null ? app.known_mb : app.est_mb);
    }
  }
  const localSel = document.getElementById("localApkStart");
  if (localSel && localSel.value) {
    count += 1;
    apkMb += (preflight.apk_sizes && preflight.apk_sizes[localSel.value]) ? preflight.apk_sizes[localSel.value] : 20;
  }
  const noAppHint = document.getElementById("noAppHint");
  if (noAppHint) {
    noAppHint.classList.toggle("hidden", !(setupMode === "temp_root" && count === 0));
  }
  const rawInst = apkMb * exp;
  const instMb = rawInst > 0 && rawInst < 1 ? rawInst.toFixed(1) : String(Math.round(rawInst));
  const pct = Math.min(100, Math.round((rawInst / usable) * 1000) / 10);
  document.getElementById("budgetSummary").textContent =
    `Selected: ${count} app${count === 1 ? "" : "s"} (~${apkMb.toFixed(1)} MB APK · ~${instMb} MB est. on Portal, ${pct}% of ~6.3 GB)`;
  document.getElementById("budgetFill").style.width = Math.max(count ? 2 : 0, Math.min(100, pct)) + "%";
}

function renderAppRowHtml(app, exp) {
  const checked = selectedAppIds.has(app.id);
  const hasExact = app.size_exact && app.known_mb != null;
  const rawMb = hasExact ? app.known_mb : app.est_mb;
  const rawInst = rawMb * exp;
  const instMb = rawInst > 0 && rawInst < 1 ? rawInst.toFixed(1) : String(Math.round(rawInst));
  const sizeLabel = hasExact
    ? `${rawMb} MB APK · ~${instMb} MB installed`
    : `~${rawMb} MB APK · ~${instMb} MB installed`;
  const tagTxt = app.release_tag ? ` (${app.release_tag})` : "";
  const recBadge = app.recommended
    ? ` <span class="badge safe" style="margin-left:4px;padding:1px 6px;font-size:0.66rem;vertical-align:middle;">${esc(t("badge_rec"))}</span>`
    : "";
  const updBadge = app.update_available
    ? ` <span class="badge usb" style="margin-left:4px;padding:1px 6px;font-size:0.66rem;vertical-align:middle;">Update</span>`
    : "";
  let cacheBtn = "";
  if (app.update_available) {
    const tip = app.cached_tag
      ? `Cached ${app.cached_tag}, latest is ${app.release_tag}. Click to update`
      : `Newer release ${app.release_tag} available. Click to update`;
    cacheBtn = `<button class="small" title="${esc(tip)}" onclick="cacheSingleApp('${esc(app.id)}', true)">Update (${esc(app.release_tag)})</button>`;
  } else if (app.cached_file) {
    cacheBtn = `<button class="sage small" title="Cached locally (${esc(app.cached_file)}). Click to re-download latest" onclick="cacheSingleApp('${esc(app.id)}', true)">&#10003; ${esc(t("cfg_cached_btn"))}</button>`;
  } else {
    cacheBtn = `<button class="secondary small" onclick="cacheSingleApp('${esc(app.id)}', false)">${esc(t("cfg_cache_btn"))}</button>`;
  }
  return `
    <div class="app-row">
      <label>
        <input type="checkbox" ${checked ? "checked" : ""} onchange="toggleAppSelection('${esc(app.id)}', this.checked)" />
        <span>
          <strong>${esc(app.name)}</strong>${recBadge}${updBadge}<span style="color:#9aa9bf;font-size:0.77rem;">${esc(tagTxt)} &middot; ${esc(app.category)}</span>
          <span class="app-meta">${esc(app.desc)}</span>
        </span>
      </label>
      <div class="row" style="gap:6px; flex-shrink:0;">
        <span class="size-tag">${esc(sizeLabel)}</span>
        ${cacheBtn}
      </div>
    </div>`;
}

function renderCatalog() {
  if (!preflight) return;
  const exp = preflight.install_expansion || 2.2;
  const catalog = preflight.catalog || [];
  const box = document.getElementById("catalogList");
  const moreDrawer = document.getElementById("moreAppsDrawer");
  const moreList = document.getElementById("moreCatalogList");
  const moreSummary = document.getElementById("moreAppsSummary");
  const moreMount = document.getElementById("moreAppsExtrasMount");
  const hdrActions = document.getElementById("appsHeaderActions");
  const appsCard = document.getElementById("setupAppsCard");
  const localWrap = document.getElementById("localApkWrap");
  const budgetWrap = document.getElementById("budgetBoxWrap");

  const guidedTempSimple = (currentUiMode !== "advanced" && setupMode === "temp_root" && catalog.length > 1);
  if (guidedTempSimple && moreDrawer && moreList && moreMount) {
    const primary = catalog.filter(a => a.id === "portal_launcher");
    const featured = primary.length ? primary : [catalog[0]];
    const extras = catalog.filter(a => !featured.includes(a));
    box.innerHTML = featured.map(a => renderAppRowHtml(a, exp)).join("");
    moreList.innerHTML = extras.map(a => renderAppRowHtml(a, exp)).join("");
    if (moreSummary) {
      moreSummary.textContent = t("cfg_more_apps").replace("{n}", String(extras.length));
    }
    moreDrawer.classList.remove("hidden");
    if (hdrActions) hdrActions.classList.add("hidden");
    if (localWrap && localWrap.parentElement !== moreMount) moreMount.appendChild(localWrap);
    if (budgetWrap && budgetWrap.parentElement !== moreMount) moreMount.appendChild(budgetWrap);
  } else {
    box.innerHTML = catalog.map(a => renderAppRowHtml(a, exp)).join("");
    if (moreList) moreList.innerHTML = "";
    if (moreDrawer) moreDrawer.classList.add("hidden");
    if (hdrActions) hdrActions.classList.remove("hidden");
    if (appsCard && localWrap && localWrap.parentElement !== appsCard) appsCard.appendChild(localWrap);
    if (appsCard && budgetWrap && budgetWrap.parentElement !== appsCard) appsCard.appendChild(budgetWrap);
  }
  updateStorageBudget();
}

function renderCredits() {
  if (!preflight) return;
  const items = [
    ...(preflight.core_credits || []).map(c => ({ title: c.name, sub: "by " + c.author, url: c.url })),
    ...(preflight.catalog || []).map(a => ({ title: a.name + " (" + a.category + ")", sub: "by " + a.author, url: a.url_home })),
  ];
  document.getElementById("creditsGrid").innerHTML = items.map(it => `
    <div class="credit-item">
      <strong><a href="${esc(it.url)}" target="_blank" rel="noopener">${esc(it.title)}</a></strong>
      <span>${esc(it.sub)}</span>
    </div>`).join("");
}

function syncTestedBadges() {
  if (!preflight || !preflight.mode_meta) return;
  const pmode = preflight.platform_mode || "linux";
  const isNativeWinMac = (pmode === "windows" || pmode === "macos");
  const nativeModes = preflight.native_supported_modes || ["usb_apps", "play_protect", "extra_storage"];
  for (const [id, meta] of Object.entries(preflight.mode_meta)) {
    const el = document.getElementById("tag-" + id);
    if (!el) continue;
    if (meta.tested) {
      el.className = "badge safe";
      el.textContent = "Tested";
    } else {
      el.className = "badge untested";
      el.textContent = "Untested";
    }
    const tagsWrap = el.parentElement && el.parentElement.parentElement;
    if (tagsWrap) {
      const etaEl = tagsWrap.querySelector(".eta-tag");
      let platPill = tagsWrap.querySelector(".plat-req-pill");
      const needsLinux = isNativeWinMac && !nativeModes.includes(id);
      if (needsLinux) {
        if (etaEl) etaEl.classList.add("hidden");
        if (!platPill) {
          platPill = document.createElement("span");
          platPill.className = "badge perm plat-req-pill";
          tagsWrap.appendChild(platPill);
        }
        platPill.textContent = pmode === "windows" ? "WSL2 / Linux" : "Linux USB";
      } else {
        if (etaEl) etaEl.classList.remove("hidden");
        if (platPill) platPill.remove();
      }
    }
  }
}

function renderSetupPermPills() {
  if (!preflight || !setupMode) return;
  const p = preflight;
  const chips = [];
  if (setupMode === "safe_update_600") {
    chips.push(statChip(p.qhen_serve ? `qhen_serve: Ready (${p.qhen_layout})` : "qhen_serve: Missing / Needs Setup", p.qhen_serve ? "ok" : "bad"));
    chips.push(statChip(p.mitmproxy_ok ? "mitmproxy 12.3+: Ready" : "mitmproxy 12.3+: Missing", p.mitmproxy_ok ? "ok" : "bad"));
    chips.push(statChip(p.ap_capable === true ? "Wi-Fi AP: Supported" : "Wi-Fi AP: Use LAN Proxy", p.ap_capable === true ? "ok" : "warn"));
  } else if (setupMode === "unlock") {
    chips.push(statChip(p.offline_airgapped ? `qhen_serve: Offline Air-Gap Ready (${p.qhen_layout})` : (p.offline_patched ? `qhen_serve: Needs Air-Gap Rebuild (${p.qhen_layout})` : "qhen_serve: Missing / Needs Build"), p.offline_airgapped ? "ok" : (p.offline_patched ? "warn" : "bad")));
    chips.push(statChip(p.mitmproxy_ok ? "mitmproxy 12.3+: Ready" : "mitmproxy 12.3+: Missing", p.mitmproxy_ok ? "ok" : "bad"));
    chips.push(statChip(p.exploit_repo ? "Browser Exploit: Ready" : "Browser Exploit: Missing", p.exploit_repo ? "ok" : "bad"));
    chips.push(statChip(p.decrypted_zip ? "Decrypted 8.0.0.zip: Ready (skips decrypt)" : (p.pup_cached ? "8.0.0.pup: Cached" : "8.0.0.pup: Missing"), (p.decrypted_zip || p.pup_cached) ? "ok" : "bad"));
    chips.push(statChip(p.gsi_cached ? "Android 15 GSI: Cached" : "Android 15 GSI: Missing", p.gsi_cached ? "ok" : "bad"));
  } else if (setupMode === "update") {
    chips.push(statChip(p.ota_build ? "qhen_ota_build: Ready" : "qhen_ota_build: Missing", p.ota_build ? "ok" : "bad"));
    chips.push(statChip(p.fastboot_installed ? "Fastboot: Ready" : "Fastboot: Missing", p.fastboot_installed ? "ok" : "warn"));
    chips.push(statChip(p.e2fsprogs_ok ? "e2fsprogs: Ready" : "e2fsprogs: Missing", p.e2fsprogs_ok ? "ok" : "warn"));
    chips.push(statChip(p.decrypted_zip ? "Decrypted 8.0.0.zip: Ready" : "Decrypted 8.0.0.zip: Missing", p.decrypted_zip ? "ok" : "bad"));
    chips.push(statChip(p.gsi_cached ? "Android 15 GSI: Cached" : "Android 15 GSI: Missing", p.gsi_cached ? "ok" : "bad"));
  } else if (setupMode === "stock") {
    chips.push(statChip(p.ota_build ? "qhen_ota_build: Ready" : "qhen_ota_build: Missing", p.ota_build ? "ok" : "bad"));
    chips.push(statChip(p.e2fsprogs_ok ? "e2fsprogs: Ready" : "e2fsprogs: Missing", p.e2fsprogs_ok ? "ok" : "warn"));
    chips.push(statChip(p.decrypted_zip ? "Decrypted 8.0.0.zip: Ready" : "Decrypted 8.0.0.zip: Missing", p.decrypted_zip ? "ok" : "bad"));
  } else if (setupMode === "play_protect") {
    const usbAdbOk = (p.platform_mode === "wsl2") ? p.win_adb_installed : p.adb_installed;
    chips.push(statChip(usbAdbOk ? (p.platform_mode === "wsl2" ? "Windows USB ADB: Ready" : "ADB: Ready") : "ADB: Missing", usbAdbOk ? "ok" : "bad"));
  } else if (setupMode === "extra_storage") {
    const usbAdbOk = (p.platform_mode === "wsl2") ? p.win_adb_installed : p.adb_installed;
    const usbFbOk = (p.platform_mode === "wsl2") ? p.win_fastboot_installed : p.fastboot_installed;
    chips.push(statChip(usbAdbOk ? (p.platform_mode === "wsl2" ? "Windows USB ADB: Ready" : "ADB: Ready") : "ADB: Missing", usbAdbOk ? "ok" : "bad"));
    chips.push(statChip(usbFbOk ? (p.platform_mode === "wsl2" ? "Windows USB Fastboot: Ready" : "Fastboot: Ready") : "Fastboot: Missing", usbFbOk ? "ok" : "bad"));
  }
  document.getElementById("setupPermPills").innerHTML = chips.join("");
}

async function copyWslFirewallCmd() {
  const txt = (preflight && preflight.wsl_firewall_cmd) || "";
  if (!txt) return;
  try {
    await navigator.clipboard.writeText(txt);
    alert("PowerShell firewall command copied to clipboard. Paste it into PowerShell and click Yes on the Admin UAC prompt.");
  } catch {
    alert("Select the command text in the box and press Ctrl+C.");
  }
}

async function copyWslMirroredCmd() {
  const txt = (preflight && preflight.wsl_mirrored_cmd) || "";
  if (!txt) return;
  try {
    await navigator.clipboard.writeText(txt);
    alert("Mirrored networking command copied! Paste it into Windows PowerShell, then relaunch PortALL.");
  } catch {
    alert("Select the command text in the box and press Ctrl+C.");
  }
}

function syncGuidedSafeConnBar() {
  const bar = document.getElementById("guidedSafeConnBar");
  const wrap = document.getElementById("safeChoiceWrap");
  if (!bar || !wrap) return;
  const isSimple = (currentUiMode !== "advanced");
  const pmode = (preflight && preflight.platform_mode) || "linux";
  const canAp = (pmode === "linux");
  if (!isSimple) {
    bar.classList.add("hidden");
    wrap.classList.remove("hidden");
    return;
  }
  bar.classList.remove("hidden");
  wrap.classList.add("hidden");
  const useAp = (canAp && optSafeUpdateConn === "ap");
  bar.classList.toggle("proxy-active", !useAp);
  const titleEl = document.getElementById("guidedSafeConnTitle");
  const subEl = document.getElementById("guidedSafeConnSub");
  const btnEl = document.getElementById("btnToggleGuidedSafeConn");
  if (useAp) {
    if (titleEl) { titleEl.style.color = "#bbf7d0"; titleEl.textContent = "✓ " + t("cfg_safe_ap"); }
    if (subEl) subEl.textContent = t("cfg_safe_ap_sub");
    if (btnEl) { btnEl.classList.remove("hidden"); btnEl.textContent = t("cfg_use_proxy"); }
  } else {
    if (titleEl) { titleEl.style.color = "#bfdbfe"; titleEl.textContent = t("cfg_safe_px"); }
    if (subEl) subEl.textContent = t("cfg_safe_px_sub");
    if (btnEl) {
      btnEl.classList.toggle("hidden", !canAp);
      btnEl.textContent = t("cfg_use_safe_ap");
    }
  }
}

function toggleGuidedSafeConn() {
  userPickedSafeConn = true;
  setSafeUpdateConn(optSafeUpdateConn === "ap" ? "proxy" : "ap");
}

function syncWifiDropNotice() {
  const btn = document.getElementById("btnLaunchMode");
  const pmode = (preflight && preflight.platform_mode) || "linux";
  const isHotspot = (
    ((pmode === "linux" || pmode === "windows" || pmode === "wsl2") && (setupMode === "temp_root" || setupMode === "unlock") && !optUseProxy) ||
    (pmode === "linux" && setupMode === "safe_update_600" && optSafeUpdateConn === "ap")
  );
  if (btn && (setupMode === "temp_root" || setupMode === "unlock")) {
    if (isHotspot) {
      btn.textContent = t("cfg_start_hotspot");
    } else {
      btn.textContent = (setupMode === "temp_root") ? t("cfg_start_temp") : t("cfg_start_unlock");
    }
  }
}

function setSafeUpdateConn(val) {
  optSafeUpdateConn = (val === "ap") ? "ap" : "proxy";
  document.getElementById("choice-safe-proxy").classList.toggle("selected", optSafeUpdateConn === "proxy");
  document.getElementById("choice-safe-ap").classList.toggle("selected", optSafeUpdateConn === "ap");
  syncGuidedSafeConnBar();
  refreshSafeUpdatePreview();
  renderSetupMessupBox();
  syncWifiDropNotice();
}

function syncGuidedConnBar() {
  const bar = document.getElementById("guidedConnBar");
  const wrap = document.getElementById("proxyChoiceWrap");
  if (!bar || !wrap) return;
  const isSimple = (currentUiMode !== "advanced");
  const pmode = (preflight && preflight.platform_mode) || "linux";
  const forceProxy = (pmode === "macos");
  if (!isSimple || forceProxy) {
    bar.classList.add("hidden");
    wrap.classList.remove("hidden");
    return;
  }
  bar.classList.remove("hidden");
  wrap.classList.add("hidden");
  bar.classList.toggle("proxy-active", !!optUseProxy);
  const titleEl = document.getElementById("guidedConnTitle");
  const subEl = document.getElementById("guidedConnSub");
  const btnEl = document.getElementById("btnToggleGuidedConn");
  const isWin = (pmode === "windows" || pmode === "wsl2");
  if (!optUseProxy) {
    if (titleEl) {
      titleEl.style.color = "#bbf7d0";
      titleEl.textContent = "✓ " + (isWin ? t("cfg_hotspot_win") : t("cfg_hotspot_linux"));
    }
    if (subEl) subEl.textContent = isWin ? t("cfg_hotspot_sub_win") : t("cfg_hotspot_sub");
    if (btnEl) btnEl.textContent = t("cfg_use_proxy");
  } else {
    if (titleEl) {
      titleEl.style.color = "#bfdbfe";
      titleEl.textContent = t("cfg_proxy_using");
    }
    if (subEl) subEl.textContent = t("cfg_proxy_sub");
    if (btnEl) btnEl.textContent = t("cfg_use_hotspot");
  }
}

function syncWinFirewallBox() {
  const winNet = (preflight && preflight.win_net) || {};
  const wslFwBox = document.getElementById("wslFirewallBox");
  const wslFwTxt = document.getElementById("wslFirewallCmdText");
  const wslFwHead = document.getElementById("wslFirewallHeading");
  const wslFwSub = document.getElementById("wslFirewallSub");
  const btnAutoWin = document.getElementById("btnAutoWinNet");
  const pmode = (preflight && preflight.platform_mode) || "linux";
  const isSimple = (currentUiMode !== "advanced");
  const proxyModes = (pmode === "windows") ? ["temp_root"] : ["safe_update_600", "temp_root", "unlock"];
  const baseApplicable = !!winNet.applicable && proxyModes.includes(setupMode);
  const usingNativeWinHotspot = (pmode === "windows" && !optUseProxy);
  const showWinNet = baseApplicable && (!isSimple || (!!winNet.needs_fix && !usingNativeWinHotspot));
  if (!wslFwBox || !wslFwTxt) return;
  wslFwBox.classList.toggle("hidden", !showWinNet);
  if (!showWinNet) return;
  wslFwTxt.textContent = winNet.fix_cmd || (preflight && preflight.wsl_firewall_cmd) || "";
  if (!winNet.needs_fix) {
    wslFwBox.style.borderColor = "var(--sage-border)";
    wslFwBox.style.background = "var(--sage-bg)";
    if (wslFwHead) {
      wslFwHead.style.color = "var(--sage-text)";
      wslFwHead.textContent = "✓ Windows Proxy & Firewall Ready (TCP 8080)";
    }
    if (wslFwSub) {
      wslFwSub.style.color = "#d6f2e2";
      wslFwSub.innerHTML = winNet.nat_mode
        ? `Windows Firewall and WSL2 NAT port-forwarding (<code>${esc(winNet.win_lan_ip || "LAN")}:8080</code> &rarr; WSL) are active. Ready to connect your Portal!`
        : `Windows Firewall allows local-network Portal connections on TCP port <code>8080</code>.`;
    }
    if (btnAutoWin) {
      btnAutoWin.className = "secondary small";
      btnAutoWin.textContent = "Re-apply (UAC)";
    }
  } else {
    wslFwBox.style.borderColor = "var(--amber-border)";
    wslFwBox.style.background = "var(--amber-bg)";
    if (wslFwHead) {
      wslFwHead.style.color = "var(--amber-text)";
      wslFwHead.textContent = winNet.nat_mode
        ? "One-Time Windows Setup Needed (Proxy Port-Forward & Firewall 8080)"
        : "One-Time Windows Firewall Rule Needed (TCP 8080)";
    }
    if (wslFwSub) {
      wslFwSub.style.color = "#f8e5ba";
      wslFwSub.innerHTML = winNet.nat_mode
        ? `Click <strong>Allow Proxy &amp; Firewall (1-Click)</strong> and accept the Windows Admin prompt so your Portal can reach WSL2 over Wi-Fi (works on Windows 10 &amp; 11 with zero reboot).`
        : `Click <strong>Allow Proxy &amp; Firewall (1-Click)</strong> and accept the Windows Admin prompt so your Portal can connect to PortALL on port <code>8080</code>.`;
    }
    if (btnAutoWin) {
      btnAutoWin.className = "small";
      btnAutoWin.textContent = "Allow Proxy & Firewall (1-Click)";
    }
  }
}

function setUseProxy(flag) {
  optUseProxy = !!flag;
  document.getElementById("choice-conn-ap").classList.toggle("selected", !optUseProxy);
  document.getElementById("choice-conn-proxy").classList.toggle("selected", optUseProxy);
  syncGuidedConnBar();
  syncWinFirewallBox();
  refreshProxyPreview();
  renderSetupMessupBox();
  syncWifiDropNotice();
}

function setUpdateMethod(val) {
  optUpdateMethod = (val === "sideload") ? "sideload" : "fastboot";
  document.getElementById("choice-upd-fastboot").classList.toggle("selected", optUpdateMethod === "fastboot");
  document.getElementById("choice-upd-sideload").classList.toggle("selected", optUpdateMethod === "sideload");
  refreshUpdatePreview();
  renderSetupMessupBox();
}

function setExtraAction(val) {
  optExtraAction = (val === "remove") ? "remove" : "create";
  document.getElementById("choice-extra-create").classList.toggle("selected", optExtraAction === "create");
  document.getElementById("choice-extra-remove").classList.toggle("selected", optExtraAction === "remove");
  refreshExtraPreview();
  renderSetupMessupBox();
}

function refreshSafeUpdatePreview() {
  if (setupMode !== "safe_update_600") return;
  const conn = optSafeUpdateConn;
  const stepList = document.getElementById("setupStepList");
  const disc = document.getElementById("setupDisclaimers");
  const btn = document.getElementById("btnLaunchMode");
  if (conn === "ap") {
    stepList.innerHTML = `
      <li>Start online <code>PortALL</code> Wi-Fi hotspot sharing your PC's Ethernet internet.</li>
      <li>Connect your Portal to Wi-Fi <code>PortALL</code> and trigger <strong>System Software Update</strong> (or initial setup).</li>
      <li>Wait until PortALL confirms <code>Fetching info.json:</code> in the log, then download, install, and reboot into <code>6.0.0</code>.</li>
      <li>Stop the hotspot and continue to <strong>Temporary Root</strong> or <strong>Permanent Unlock</strong>.</li>`;
    disc.innerHTML = `<strong>Safety Rules:</strong><ul>
      <li><strong>Never click Download</strong> until PortALL confirms <code>Fetching info.json:</code> in the log.</li>
      <li>If PortALL logs <code>Blocked PUP targeting firmware 8.0.0</code>, your Portal is already on <code>6.0.0+</code>, so skip straight to Temporary Root or Permanent Unlock.</li>
    </ul>`;
    btn.textContent = t("cfg_start_safe_ap");
  } else {
    stepList.innerHTML = `
      <li>Start <code>qhen_serve --proxy</code> on port <code>8080</code>.</li>
      <li>On Portal: <strong>Settings &rarr; Network &rarr; Set Up Internet Connection &rarr; scroll to the bottom &rarr; Set Up Manually</strong> (do <em>not</em> tap your Wi-Fi name directly; enter SSID/password, IP/DNS Auto, <strong>Proxy = Use</strong>, PC IP, port <code>8080</code>, then dismiss the keyboard &amp; scroll down to Connect).</li>
      <li>Trigger <strong>System Software Update</strong> and wait until PortALL confirms <code>Fetching info.json:</code> in the log.</li>
      <li>Download, install, and reboot into <code>6.0.0</code>, then stop the proxy.</li>`;
    disc.innerHTML = `<strong>Safety Rules:</strong><ul>
      <li><strong>Never click Download</strong> until PortALL confirms <code>Fetching info.json:</code> in the log.</li>
      <li>If PortALL logs <code>Blocked PUP targeting firmware 8.0.0</code>, your Portal is already on <code>6.0.0+</code>, so skip straight to Temporary Root or Permanent Unlock.</li>
      <li><strong>LAN Proxy tip:</strong> After updating, forget your home Wi-Fi on the Portal (or keep the proxy enabled) so it cannot auto-update to <code>8.0.0+</code>.</li>
    </ul>`;
    btn.textContent = t("cfg_start_safe_proxy");
  }
}

function refreshProxyPreview() {
  const useProxy = optUseProxy;
  if (setupMode === "temp_root") {
    const disc = document.getElementById("setupDisclaimers");
    const openStep = useProxy
      ? `Scroll to the bottom of the Wi-Fi list &rarr; <strong>Set Up Manually</strong> (do <em>not</em> tap your SSID directly) with Proxy pointing to your PC's IP, tap <strong>PS icon &rarr; Sign In Manually</strong> (or Legal Notices &rarr; Other Documents), and tap <strong>Jailbreak</strong>.`
      : `Connect to Wi-Fi <code>PortALL</code>, tap <strong>PS icon &rarr; Sign In Manually</strong> (or Legal Notices &rarr; Other Documents), and tap <strong>Jailbreak</strong>.`;
    disc.innerHTML = `<strong>Notes:</strong><ul>
      <li><strong>Open Browser:</strong> ${openStep}</li>
      <li><strong>Switching Apps:</strong> Check <strong>Portal Launcher</strong> above for a controller-driven home screen right on stock <code>6.0.0&ndash;7.3.0</code>, or use Page 3's <em>Install &amp; Launch APK</em> / <em>Launch Selected App</em> controls.</li>
      <li><strong>Before Stopping:</strong> Hold <strong>Power (~2–3s) &rarr; Turn Off</strong> on the Portal first so it cannot reconnect to saved home Wi-Fi.</li>
      <li><strong>Reversible:</strong> Root and wireless ADB run in RAM only and vanish on reboot.</li>
    </ul>`;
    return;
  }
  if (setupMode !== "unlock") return;
  const stepList = document.getElementById("setupStepList");
  if (useProxy) {
    stepList.innerHTML = `
      <li>Start <code>qhen_serve --proxy</code> on port <code>8080</code>.</li>
      <li>Scroll to the bottom of the Portal's Wi-Fi list &rarr; <strong>Set Up Manually</strong> (do <em>not</em> tap your SSID directly) with Proxy pointing to your PC's IP, open <strong>PS icon &rarr; Sign In Manually</strong>, and tap <strong>Jailbreak</strong> once.</li>
      <li>Stream &amp; decrypt <code>8.0.0.pup</code> offline via <code>adb reverse</code> (~5–10 min).</li>
      <li><strong>Safety Gate Pause:</strong> Verify 16 GB model, battery &ge;60%, and <code>qhen_unlock --dry-run</code> before confirming.</li>
      <li>Unlock bootloader (3 automatic reboots), build Android 15 GSI, and sideload over USB Recovery.</li>`;
  } else {
    stepList.innerHTML = `
      <li>Start 100% offline air-gapped <code>PortALL</code> Wi-Fi hotspot.</li>
      <li>Connect Portal to <code>PortALL</code>, open <strong>PS icon &rarr; Sign In Manually</strong>, and tap <strong>Jailbreak</strong> once.</li>
      <li>Stream &amp; decrypt <code>8.0.0.pup</code> offline via <code>adb reverse</code> (~5–10 min).</li>
      <li><strong>Safety Gate Pause:</strong> Verify 16 GB model, battery &ge;60%, and <code>qhen_unlock --dry-run</code> before confirming.</li>
      <li>Unlock bootloader (3 automatic reboots), build Android 15 GSI, and sideload over USB Recovery.</li>`;
  }
}

function refreshUpdatePreview() {
  if (setupMode !== "update") return;
  const method = optUpdateMethod;
  const stepList = document.getElementById("setupStepList");
  const disc = document.getElementById("setupDisclaimers");
  const btn = document.getElementById("btnLaunchMode");
  if (method === "fastboot") {
    stepList.innerHTML = `
      <li>Detect your Android 15 Portal over USB ADB.</li>
      <li>Build <code>system.img</code> and <code>vbmeta_system.img</code> with <code>qhen_ota_build --gsi --images</code> (~2 min).</li>
      <li>Reboot into <code>fastbootd</code>, flash <strong>only</strong> <code>system</code> and <code>vbmeta_system</code>, and reboot to Android 15.</li>`;
    disc.innerHTML = `<strong>Notes:</strong><ul>
      <li>Requires USB Debugging ON and Quick Settings <strong>USB Hub &rarr; USB-C</strong> (switch back to <strong>DualSense</strong> afterwards to restore the built-in controller).</li>
      <li>Use only on an existing Q-HEN Android 15 GSI install on the same base firmware, never when switching from stock to GSI.</li>
      <li>Preserves user data and <code>/sdcard/Extra</code>; never touches A/B slots or bootloader/AVB partitions.</li>
    </ul>`;
    btn.textContent = "Build & Flash via Fastbootd →";
  } else {
    stepList.innerHTML = `
      <li>Build <code>PS_Portal_remote_player_8.0.0_gsi_nowipe.zip</code> (~2–3 min).</li>
      <li>Unplug USB-C, hold <strong>Volume Up + Power</strong> for Recovery, plug back in, and pick <strong>Apply update from ADB</strong>.</li>
      <li>Sideload automatically, then select <strong>Reboot system now</strong>.</li>`;
    disc.innerHTML = `<strong>Notes:</strong><ul>
      <li>Use only on an existing Q-HEN Android 15 install. Never pass <code>--no-wipe</code> when switching from stock to GSI.</li>
      <li>Full OTA sideloads wipe <code>/sdcard/Extra</code>; back it up and remove it first (or use Fastbootd Quick Update).</li>
    </ul>`;
    btn.textContent = "Build & Sideload Full OTA →";
  }
}

function refreshExtraPreview() {
  if (setupMode !== "extra_storage") return;
  const action = optExtraAction;
  const stepList = document.getElementById("setupStepList");
  const disc = document.getElementById("setupDisclaimers");
  const btn = document.getElementById("btnLaunchMode");
  if (action === "remove") {
    stepList.innerHTML = `
      <li>Detect your Android 15 Portal over USB ADB.</li>
      <li>Reboot into <code>fastbootd</code>, delete logical partition <code>extra</code>, and reboot to Android 15.</li>`;
    disc.innerHTML = `<strong>Notes:</strong><ul>
      <li><strong>Back up <code>/sdcard/Extra</code> first.</strong> Deleting the partition erases its contents permanently.</li>
      <li>Your Android apps and <code>/data</code> are untouched.</li>
    </ul>`;
    btn.textContent = "Remove /sdcard/Extra →";
  } else {
    stepList.innerHTML = `
      <li>Query <code>lpdump --json</code> over USB ADB to compute the 1 MiB-aligned free space in <code>super</code>.</li>
      <li>Create logical partition <code>extra</code> in <code>fastbootd</code> and reboot to Android 15.</li>
      <li>Format <code>extra</code> as <code>ext4</code> and mount at <code>/sdcard/Extra</code> (auto-mounts on boot via <code>qhen.sh</code>).</li>`;
    disc.innerHTML = `<strong>Notes:</strong><ul>
      <li>Requires Q-HEN Android 15 (<code>db108a0+</code>) with USB Debugging ON and Quick Settings <strong>USB Hub &rarr; USB-C</strong> (switch back to <strong>DualSense</strong> afterwards).</li>
      <li>Preserved by Fastbootd Quick Updates, but wiped by Full Recovery OTA sideloads. Back up and remove it before a full OTA.</li>
      <li>Unencrypted and not counted inside Android's default Storage total.</li>
    </ul>`;
    btn.textContent = "Create & Mount /sdcard/Extra →";
  }
}

function openSetup(mode) {
  setupMode = mode;
  const meta = (preflight && preflight.mode_meta && preflight.mode_meta[mode]) || {};
  const badge = document.getElementById("setupBadge");
  const unt = document.getElementById("setupUntested");
  const eta = document.getElementById("setupEta");
  const title = document.getElementById("setupTitle");
  const desc = document.getElementById("setupDesc");
  const appsCard = document.getElementById("setupAppsCard");
  const optCard = document.getElementById("setupOptionsCard");
  const optSafeUpd = document.getElementById("optSafeUpdateWrap");
  const optProxy = document.getElementById("optProxyWrap");
  const optUpd = document.getElementById("optUpdateMethodWrap");
  const optExtra = document.getElementById("optExtraActionWrap");
  const optWv = document.getElementById("optWidevineWrap");
  const qrlCard = document.getElementById("setupQRemoteLanCard");
  const permCard = document.getElementById("setupPermCard");
  const stepList = document.getElementById("setupStepList");
  const disc = document.getElementById("setupDisclaimers");
  const btn = document.getElementById("btnLaunchMode");

  appsCard.classList.add("hidden");
  optCard.classList.add("hidden");
  optSafeUpd.classList.add("hidden");
  optProxy.classList.add("hidden");
  optUpd.classList.add("hidden");
  optExtra.classList.add("hidden");
  if (optWv) optWv.classList.add("hidden");
  qrlCard.classList.add("hidden");
  permCard.classList.add("hidden");
  unt.classList.toggle("hidden", !!meta.tested);

  const pmode = (preflight && preflight.platform_mode) || "linux";
  const isSimple = (currentUiMode !== "advanced");
  const nativeSupported = (preflight && preflight.native_supported_modes) || ["temp_root", "usb_apps", "play_protect", "extra_storage"];
  const isNativeBlocked = (pmode === "windows" || pmode === "macos") && !nativeSupported.includes(mode);
  const nativeBox = document.getElementById("nativeModeNotice");
  const nativeBody = document.getElementById("nativeModeNoticeBody");
  if (nativeBox && nativeBody) {
    nativeBox.classList.toggle("hidden", !isNativeBlocked);
    if (isNativeBlocked) {
      nativeBody.innerHTML = pmode === "windows"
        ? `<strong>Temporary Root</strong>, <strong>Install Apps</strong>, <strong>Play Protect</strong>, and <strong>Extra Storage</strong> all work right here on Native Windows! For <strong>Permanent Unlock</strong>, <strong>Safe Update to 6.0.0</strong>, <strong>Android 15 Updates</strong>, or <strong>Revert to Stock</strong>, double-click <code>Start-PortALL.cmd</code> and pick <strong>[2] Full Mode (Windows 10/11 WSL2)</strong> (zero reboot, automatic USB bridging), or boot a Linux Mint Live USB.`
        : `<strong>Temporary Root</strong>, <strong>Install Apps</strong>, <strong>Play Protect</strong>, and <strong>Extra Storage</strong> all work right here on Native macOS! For <strong>Permanent Unlock</strong>, <strong>Safe Update to 6.0.0</strong>, or Android 15 OTA builds, boot a <strong>Linux Mint 27 Live USB</strong> (or Linux VM with bridged networking + USB passthrough).`;
    }
  }
  btn.disabled = isNativeBlocked;

  const winNet = (preflight && preflight.win_net) || {};
  const proxyModes = (pmode === "windows") ? ["temp_root"] : ["safe_update_600", "temp_root", "unlock"];
  const showWinNet = !!winNet.applicable && proxyModes.includes(mode) && (!isSimple || (!!winNet.needs_fix && !(pmode === "windows" && !optUseProxy)));
  syncWinFirewallBox();
  const isWinHotspotPlatform = (pmode === "windows" || pmode === "wsl2");
  const forceProxyPlatform = (pmode === "macos");
  if (pmode === "wsl2" && mode === "safe_update_600") {
    optSafeUpdateConn = "proxy";
  }
  if (forceProxyPlatform && ["safe_update_600", "temp_root", "unlock"].includes(mode)) {
    optSafeUpdateConn = "proxy";
    optUseProxy = true;
  }
  const apCard = document.getElementById("choice-conn-ap");
  const pxCard = document.getElementById("choice-conn-proxy");
  const safeApCard = document.getElementById("choice-safe-ap");
  if (apCard && pxCard) {
    apCard.style.opacity = forceProxyPlatform ? "0.45" : "";
    apCard.style.pointerEvents = forceProxyPlatform ? "none" : "";
    const apTitle = apCard.querySelector(".choice-title");
    const apDesc = apCard.querySelector(".choice-desc");
    const pxTitle = pxCard.querySelector(".choice-title");
    const pxDesc = pxCard.querySelector(".choice-desc");
    if (isWinHotspotPlatform) {
      if (apTitle) apTitle.innerHTML = `Offline Windows Hotspot <span class="badge safe">Recommended</span>`;
      if (apDesc) apDesc.innerHTML = `100% air-gapped hotspot straight from your Windows Wi-Fi card (internet sharing disabled). Your PC stays on Wi-Fi or Ethernet while your Portal stays 100% offline.`;
      if (pxTitle) pxTitle.innerHTML = `LAN HTTP Proxy (Router)`;
      if (pxDesc) pxDesc.innerHTML = `Use your existing Wi-Fi router (or offline router) instead of Windows Mobile Hotspot.`;
    } else if (forceProxyPlatform) {
      if (apTitle) apTitle.innerHTML = `Offline Wi-Fi AP <span class="badge untested">Windows / Linux only</span>`;
      if (pxTitle) pxTitle.innerHTML = `LAN HTTP Proxy <span class="badge safe">Recommended</span>`;
    } else {
      if (apTitle) apTitle.innerHTML = `Offline Wi-Fi AP <span class="badge safe">Recommended</span>`;
      if (apDesc) apDesc.innerHTML = `100% air-gapped <code>PortALL</code> hotspot on your PC. Blocks all internet traffic; requires AP Wi-Fi card &amp; <code>sudo</code>.`;
      if (pxTitle) pxTitle.innerHTML = `LAN HTTP Proxy`;
      if (pxDesc) pxDesc.innerHTML = `Fallback if your PC lacks AP Wi-Fi (no <code>sudo</code>). Portal routes through your router using your PC as proxy.`;
    }
  }
  if (safeApCard) {
    const disableSafeAp = (pmode === "wsl2" || pmode === "windows" || pmode === "macos");
    safeApCard.style.opacity = disableSafeAp ? "0.45" : "";
    safeApCard.style.pointerEvents = disableSafeAp ? "none" : "";
    const sTitle = safeApCard.querySelector(".choice-title");
    if (sTitle) sTitle.innerHTML = disableSafeAp
      ? `Online Wi-Fi AP <span class="badge untested">Linux / Live USB only</span>`
      : `Online Wi-Fi AP`;
  }

  if (mode === "safe_update_600") {
    badge.className = "badge usb"; badge.textContent = "FW <6.0.0 Only";
    eta.textContent = "~5–10 min";
    title.textContent = t("m_safe_title");
    desc.textContent = t("m_safe_desc");
    if (isSimple && pmode === "linux" && preflight && preflight.ap_capable === true && !userPickedSafeConn) {
      optSafeUpdateConn = "ap";
    }
    optCard.classList.remove("hidden");
    optSafeUpd.classList.remove("hidden");
    permCard.classList.remove("hidden");
    document.getElementById("permCardHeading").textContent = "Readiness";
    btn.className = "sage";
    setSafeUpdateConn(optSafeUpdateConn);
  } else if (mode === "temp_root") {
    badge.className = "badge safe"; badge.textContent = "Zero Brick Risk";
    eta.textContent = "~3–5 min";
    title.textContent = t("m_temp_title");
    desc.textContent = (isSimple && currentLang === "en")
      ? "Try extra streaming apps and emulators on stock 6.0.0–7.3.0 with zero permanent changes (reverts when you reboot)."
      : t("m_temp_desc");
    document.getElementById("appsCardHeading").textContent = isSimple
      ? t("cfg_starter_app")
      : t("cfg_free_apps_opt");
    if (isSimple && selectedAppIds.size === 0 && !userTouchedPortalLauncher && preflight && (preflight.catalog || []).some(a => a.id === "portal_launcher")) {
      selectedAppIds.add("portal_launcher");
    }
    appsCard.classList.remove("hidden");
    renderCatalog();
    const showConnWrap = !(isSimple && forceProxyPlatform);
    if (showConnWrap || showWinNet) optCard.classList.remove("hidden");
    if (showConnWrap) optProxy.classList.remove("hidden");
    if (!isSimple) qrlCard.classList.remove("hidden");
    btn.className = "sage"; btn.textContent = t("cfg_start_temp");
    setUseProxy(optUseProxy);
  } else if (mode === "usb_apps") {
    badge.className = "badge usb"; badge.textContent = "Android 15 USB • Safe";
    eta.textContent = "~1–2 min";
    title.textContent = t("t_apps_title");
    desc.textContent = t("t_apps_desc");
    document.getElementById("appsCardHeading").textContent = t("cfg_free_apps");
    appsCard.classList.remove("hidden");
    renderCatalog();
    disc.innerHTML = `<strong>Notes:</strong><ul>
      <li>Enable <strong>Developer Options &rarr; USB Debugging</strong> on Android 15, swipe down Quick Settings and switch <strong>USB Hub &rarr; USB-C</strong>, plug in USB-C, and tap <strong>Allow</strong> on the RSA prompt (switch <strong>USB Hub</strong> back to <strong>DualSense</strong> afterwards for controller input).</li>
      <li><em>Emulator tip:</em> Download TheOfficialFloW's <a href="https://github.com/TheOfficialFloW/mesa/releases/latest" target="_blank" rel="noopener">Mesa Turnip Adreno 610 Vulkan driver</a> for supported Android emulators.</li>
    </ul>`;
    btn.className = "sage"; btn.textContent = t("cfg_start_usb_apps");
  } else if (mode === "unlock") {
    badge.className = "badge perm"; badge.textContent = "Bootloader";
    eta.textContent = "~15–25 min";
    title.textContent = t("m_unlock_title");
    desc.textContent = (isSimple && currentLang === "en")
      ? "Installs full Android 15 on your 16 GB Portal (6.0.0–7.3.0) with automatic hardware & battery checks before unlocking."
      : t("m_unlock_desc");
    const showConnWrap = !(isSimple && forceProxyPlatform);
    if (showConnWrap || showWinNet || !isSimple) optCard.classList.remove("hidden");
    if (showConnWrap) optProxy.classList.remove("hidden");
    if (optWv) optWv.classList.remove("hidden");
    permCard.classList.remove("hidden");
    document.getElementById("permCardHeading").textContent = "Readiness";
    disc.innerHTML = `<strong>Critical Brick Warnings:</strong><ul>
      <li><strong>16 GB Models Only (<code>CFI-Y1000 / 1001 / 1016</code> on <code>6.0.0&ndash;7.3.0</code>):</strong> 128 GB models (<code>CFI-Y2100 / 2105 / CFIJ-18100</code>) are unsupported and hard-blocked at the Safety Gate.</li>
      <li><strong>Power &amp; Stability:</strong> Keep battery &ge;60% (plug in if close) and never force-shutdown or factory-reset mid-process.</li>
      <li><strong>No EDL / No Bootloader Fastboot:</strong> Once unlocked, never switch A/B slots (<code>set_active</code> / <code>bootctl</code>), flash non-system partitions (<code>vbmeta</code>, <code>init_boot</code>, <code>boot</code>), or install official Sony <code>8.0.0+</code> OTAs.</li>
    </ul>`;
    btn.className = "sage"; btn.textContent = t("cfg_start_unlock");
    setUseProxy(optUseProxy);
  } else if (mode === "update") {
    badge.className = "badge usb"; badge.textContent = "Android 15 USB • Keeps Data";
    eta.textContent = "~3–8 min";
    title.textContent = t("t_upd_title");
    desc.textContent = t("t_upd_desc");
    optCard.classList.remove("hidden");
    optUpd.classList.remove("hidden");
    if (optWv) optWv.classList.remove("hidden");
    permCard.classList.remove("hidden");
    document.getElementById("permCardHeading").textContent = "Readiness";
    btn.className = "sage";
    setUpdateMethod(optUpdateMethod);
  } else if (mode === "stock") {
    badge.className = "badge usb"; badge.textContent = "Android 15 USB • Wipes Data";
    eta.textContent = "~5–8 min";
    title.textContent = t("t_stock_title");
    desc.textContent = t("t_stock_desc");
    permCard.classList.remove("hidden");
    document.getElementById("permCardHeading").textContent = "Readiness";
    stepList.innerHTML = `
      <li>Build signed <code>PS_Portal_remote_player_8.0.0_stock.zip</code> (~2–3 min).</li>
      <li>Unplug USB-C, hold <strong>Volume Up + Power</strong> for Recovery, plug back in, and pick <strong>Apply update from ADB</strong>.</li>
      <li>Sideload automatically, then select <strong>Reboot system now</strong>.</li>`;
    disc.innerHTML = `<strong>Notes:</strong><ul>
      <li><strong>Wipes User Data:</strong> Switching back to Sony stock intentionally wipes <code>/data</code> to prevent bootloops.</li>
      <li>Uses <code>--stock</code> (never exposes <code>--unpatched</code>) so Q-HEN recovery stays intact. Do not install official Sony OTAs over it.</li>
    </ul>`;
    btn.className = "sage"; btn.textContent = "Build & Sideload Signed Stock →";
  } else if (mode === "play_protect") {
    badge.className = "badge usb"; badge.textContent = "Android 15 USB • Safe";
    eta.textContent = "~2–3 min";
    title.textContent = "Play Protect Certification";
    desc.textContent = "Certify Google Play on GMS builds by registering your Portal's GSF Android ID.";
    permCard.classList.remove("hidden");
    document.getElementById("permCardHeading").textContent = "Readiness";
    stepList.innerHTML = `
      <li>Connect via USB ADB and obtain temporary <code>adb root</code>.</li>
      <li>Read your decimal <code>android_id</code> from GMS <code>Checkin.xml</code>.</li>
      <li>Pause while you submit it at <code>google.com/android/uncertified/</code>.</li>
      <li>Trigger GMS check-in, clear stale compliance caches, and run <code>adb unroot</code>.</li>`;
    disc.innerHTML = `<strong>Notes:</strong><ul>
      <li>Enable USB Debugging, switch Quick Settings <strong>USB Hub &rarr; USB-C</strong>, connect the Portal to Wi-Fi, and open the Play Store once beforehand so <code>Checkin.xml</code> exists.</li>
      <li>Registration persists across GSI updates until a factory reset.</li>
    </ul>`;
    btn.className = "sage"; btn.textContent = "Read GSF ID & Start →";
  } else if (mode === "extra_storage") {
    badge.className = "badge usb"; badge.textContent = "Android 15 USB • +~2.5 GB";
    eta.textContent = "~2–3 min";
    title.textContent = "Extra Storage";
    desc.textContent = "Create or remove an optional ~2.5 GB /sdcard/Extra partition in unused super space via fastbootd.";
    optCard.classList.remove("hidden");
    optExtra.classList.remove("hidden");
    permCard.classList.remove("hidden");
    document.getElementById("permCardHeading").textContent = "Readiness";
    btn.className = "sage";
    setExtraAction(optExtraAction);
  }

  renderCatalog();
  renderSetupPermPills();
  renderSetupMessupBox();
  syncWifiDropNotice();
  syncLayeredDrawers();
  syncSetupGuard();
  const btnDry = document.getElementById("btnDryPreviewSetup");
  if (btnDry) btnDry.classList.toggle("hidden", !["temp_root", "unlock", "safe_update_600"].includes(mode));
  showView("setup");
  if ((mode === "temp_root" || mode === "usb_apps") && preflight && preflight.sizes_stale) {
    api("/api/refresh_sizes", "POST", { silent: true }).catch(() => {});
  }
}

function renderPreflightPills() {
  if (!preflight) return;
  const p = preflight;
  const pmode = p.platform_mode || "linux";
  const isNativeWinMac = (pmode === "windows" || pmode === "macos");
  const isSimple = (currentUiMode !== "advanced");
  const minGb = p.min_disk_gb || 10;
  const winNet = p.win_net || {};

  const setupReady = isNativeWinMac
    ? !!(p.adb_installed && p.fastboot_installed && p.mitmproxy_ok && p.exploit_repo)
    : (pmode === "wsl2"
      ? !!(p.offline_airgapped && p.exploit_repo && p.adb_installed && p.win_adb_installed && p.win_fastboot_installed && p.mitmproxy_ok && p.e2fsprogs_ok)
      : !!(p.offline_airgapped && p.exploit_repo && p.adb_installed && p.fastboot_installed && p.mitmproxy_ok && p.e2fsprogs_ok));
  const cacheReady = !!((p.pup_cached || p.decrypted_zip) && p.gsi_cached && p.exploit_repo);

  let chips = [];
  if (isSimple) {
    const platName = pmode === "windows"
      ? "Native Windows (Temp Root + USB Tools)"
      : (pmode === "macos"
        ? "Native macOS (Temp Root + USB Tools)"
        : (pmode === "wsl2" ? "Windows WSL2 (Full Mode)" : "Linux (Full Mode)"));
    chips.push(statChip(platName, "ok"));
    chips.push(statChip(setupReady ? "First-Time Setup: Ready" : "Step 1 Needed: Click First-Time Setup", setupReady ? "ok" : "warn"));
    if (!isNativeWinMac) {
      chips.push(statChip(cacheReady ? "Offline Android 15 Files: Ready" : "Step 2 Needed for Android 15: Prepare Offline Cache", cacheReady ? "ok" : "warn"));
    }
    if (winNet.applicable) {
      chips.push(statChip(winNet.needs_fix ? "Windows Proxy/Firewall: Click 1-Click Fix in Mode" : "Windows Proxy/Firewall: Ready", winNet.needs_fix ? "warn" : "ok"));
    }
    if (p.disk_free_gb < minGb) {
      chips.push(statChip(`Low Disk Space: ${p.disk_free_gb} GB free (need ${minGb}+ GB)`, "bad"));
    }
    if (p.live_usb) {
      chips.push(statChip("Live USB (back up 8.0.0.zip before rebooting)", "warn"));
    }
  } else if (isNativeWinMac) {
    const osLabel = pmode === "windows" ? "Native Windows Mode (Temp Root + USB)" : "Native macOS Mode (Temp Root + USB)";
    chips = [
      statChip(osLabel, "ok"),
      statChip(p.adb_installed ? "ADB: Ready" : "ADB: Missing", p.adb_installed ? "ok" : "bad"),
      statChip(p.fastboot_installed ? "Fastboot: Ready" : "Fastboot: Missing", p.fastboot_installed ? "ok" : "warn"),
      statChip(p.mitmproxy_ok ? "mitmproxy 12.3+: Ready" : "mitmproxy 12.3+: Missing", p.mitmproxy_ok ? "ok" : "warn"),
      statChip(p.exploit_repo ? "Temp Root Exploit: Ready" : "Temp Root Exploit: Missing", p.exploit_repo ? "ok" : "warn"),
      ...(winNet.applicable ? [statChip(winNet.firewall_ok ? "Firewall 8080: Ready" : "Firewall 8080: Needs 1-Click Rule", winNet.firewall_ok ? "ok" : "warn")] : []),
      statChip(`Free Disk: ${p.disk_free_gb} GB`, p.disk_free_gb >= minGb ? "ok" : "bad"),
    ];
  } else {
    chips = [
      ...(pmode === "wsl2" ? [statChip("Windows WSL2 Full Mode (LAN Proxy + Windows USB)", "ok")] : []),
      ...(pmode === "wsl2" && winNet.applicable ? [
        statChip(winNet.firewall_ok ? "Win Firewall 8080: Ready" : "Win Firewall 8080: Needs Rule", winNet.firewall_ok ? "ok" : "warn"),
        ...(winNet.nat_mode ? [statChip(winNet.portproxy_ok ? "WSL NAT Port-Forward: Ready" : "WSL NAT Port-Forward: Needs 1-Click Fix", winNet.portproxy_ok ? "ok" : "warn")] : []),
      ] : []),
      statChip(p.qhen_serve ? (p.offline_airgapped ? "qhen_serve: Air-Gap Ready" : (p.offline_patched ? "qhen_serve: Rebuild Needed" : "qhen_serve: Needs Patch")) : "qhen_serve: Missing", p.offline_airgapped ? "ok" : (p.qhen_serve ? "warn" : "bad")),
      statChip(p.exploit_repo ? "Exploit: Ready" : "Exploit: Missing", p.exploit_repo ? "ok" : "warn"),
      statChip(p.adb_installed ? "ADB: Ready" : "ADB: Missing", p.adb_installed ? "ok" : "bad"),
      ...(pmode === "wsl2" ? [
        statChip(p.win_adb_installed ? "Win USB ADB: Ready" : "Win USB ADB: Missing", p.win_adb_installed ? "ok" : "warn"),
        statChip(p.win_fastboot_installed ? "Win USB Fastboot: Ready" : "Win USB Fastboot: Missing", p.win_fastboot_installed ? "ok" : "warn"),
      ] : [
        statChip(p.fastboot_installed ? "Fastboot: Ready" : "Fastboot: Missing", p.fastboot_installed ? "ok" : "warn"),
      ]),
      statChip(p.mitmproxy_ok ? "mitmproxy: Ready" : "mitmproxy: Missing", p.mitmproxy_ok ? "ok" : "bad"),
      statChip(p.e2fsprogs_ok ? "e2fsprogs: Ready" : "e2fsprogs: Missing", p.e2fsprogs_ok ? "ok" : "warn"),
      ...(pmode === "linux" && !p.offline_airgapped ? [statChip(p.docker_installed ? "Docker: Ready" : "Docker: Fallback Only", p.docker_installed ? "ok" : "warn")] : []),
      statChip(p.pup_cached ? "8.0.0.pup: Cached" : "8.0.0.pup: Missing", p.pup_cached ? "ok" : "warn"),
      statChip(p.gsi_cached ? "Android 15 GSI: Cached" : "Android 15 GSI: Missing", p.gsi_cached ? "ok" : "warn"),
      statChip(p.decrypted_zip ? `8.0.0.zip: Ready${p.decrypted_zip_mb ? " (" + Math.round(p.decrypted_zip_mb) + " MB)" : ""}` : "8.0.0.zip: Not Yet", p.decrypted_zip ? "ok" : "warn"),
      ...(p.live_usb ? [statChip("Live USB (RAM: back up 8.0.0.zip!)", "warn")] : []),
      ...(pmode === "linux" ? [statChip(p.ap_capable === true ? "Wi-Fi AP: Supported" : (p.ap_capable === false ? "Wi-Fi AP: Unsupported" : "Wi-Fi AP: Unknown"), p.ap_capable === true ? "ok" : "warn")] : []),
      statChip(`Free Disk: ${p.disk_free_gb} GB`, p.disk_free_gb >= minGb ? "ok" : "bad"),
    ];
  }
  document.getElementById("preflightPills").innerHTML = chips.join("");
}

let uiModeInitialized = false;

async function refreshPreflight(userClicked=false) {
  try {
    preflight = await api("/api/preflight");
    if (!uiModeInitialized) {
      uiModeInitialized = true;
      let savedMode = preflight.ui_mode || "simple";
      try {
        const ls = localStorage.getItem("portall_ui_mode");
        if (ls === "simple" || ls === "advanced") savedMode = ls;
      } catch {}
      currentUiMode = savedMode;
      applyUiMode(false);
      let discOk = !!(preflight.ui_meta && preflight.ui_meta.disclaimer_accepted_at);
      try {
        if (localStorage.getItem("portall_disclaimer_ok") === "1") discOk = true;
      } catch {}
      if (!discOk) {
        openDisclaimerModal(false);
      } else if (!userOpenedWelcome && currentView === "welcome") {
        showView("home");
      }
    }
    if (userClicked) {
      const now = new Date();
      lastCheckedAt = String(now.getHours()).padStart(2, "0") + ":" + String(now.getMinutes()).padStart(2, "0");
    }
    const p = preflight;
    const pmode = p.platform_mode || "linux";
    const isNativeWinMac = (pmode === "windows" || pmode === "macos");
    document.getElementById("workDirLabel").textContent = "Workspace: " + p.work_dir;
    const apkDirEl = document.getElementById("apkDirLabel");
    if (apkDirEl && p.apk_dir) apkDirEl.innerHTML = `(saved in <code>${esc(p.apk_dir)}</code>)`;

    renderPreflightPills();
    if (pmode === "macos") {
      optUseProxy = true;
    }

    const btnPrep = document.getElementById("btnPrepareCache");
    if (btnPrep) btnPrep.classList.toggle("hidden", isNativeWinMac);
    const btnDesk = document.getElementById("btnDesktopShortcut");
    if (btnDesk) btnDesk.classList.toggle("hidden", !p.desktop_shortcut_supported);
    const btnUpd = document.getElementById("btnUpdateUpstream");
    if (btnUpd) btnUpd.classList.toggle("hidden", isNativeWinMac || !p.qhen_dir);
    const btnBkp = document.getElementById("btnBackupZip");
    if (btnBkp) btnBkp.classList.toggle("hidden", isNativeWinMac || !p.decrypted_zip);
    syncPrepButtons();
    renderGuidedWizard();

    const qrl = p.qremotelan || {};
    const qrlFull = !!(qrl.installed && qrl.frida_cached && qrl.venv_ready);
    const qrlReady = !!(qrl.installed && qrl.frida_cached);
    const qrlLabel = qrlFull
      ? `✓ ${qrl.tag || "Cached"} Ready`
      : (qrlReady ? `${qrl.tag || "Cached"} (needs venv)` : (qrl.installed ? `${qrl.tag || "Installed"} (incomplete)` : "Not Cached"));
    const qrlSetupBadge = document.getElementById("qrlSetupBadge");
    if (qrlSetupBadge) {
      qrlSetupBadge.className = qrlFull ? "badge safe" : "badge untested";
      qrlSetupBadge.textContent = qrlLabel;
    }
    const qrlSessBadge = document.getElementById("qrlSessionBadge");
    if (qrlSessBadge) {
      qrlSessBadge.className = qrlFull ? "badge safe" : "badge untested";
      qrlSessBadge.textContent = qrlLabel;
    }
    const btnQrl = document.getElementById("btnCacheQrl");
    if (btnQrl) {
      btnQrl.className = qrlFull ? "small sage" : "small";
      btnQrl.textContent = qrlFull
        ? `✓ qRemoteLan Ready (${qrl.tag || "cached"})`
        : (qrlReady ? "Finish qRemoteLan Setup (.venv)" : "Cache qRemoteLan (~1m)");
    }
    const qrlStand = document.getElementById("qrlStandaloneRow");
    if (qrlStand) qrlStand.classList.toggle("hidden", !qrl.installed);
    for (const pid of ["qrlPayloadPathSetup", "qrlPayloadPathSess"]) {
      const pel = document.getElementById(pid);
      if (pel) {
        if (qrl.installed && qrl.ps5_payload) {
          pel.classList.remove("hidden");
          pel.innerHTML = `PS5 payload file: <code>${esc(qrl.ps5_payload)}</code> (load on your homebrew PS5)`;
        } else {
          pel.classList.add("hidden");
        }
      }
    }

    syncTestedBadges();
    renderCredits();

    const apks = p.apks || [];
    const sizes = p.apk_sizes || {};
    const startSel = document.getElementById("localApkStart");
    const prevStart = startSel.value;
    startSel.innerHTML = `<option value="">None</option>` +
      apks.map(n => `<option value="${esc(n)}">${esc(n)} (${sizes[n] ?? "?"} MB)</option>`).join("");
    if ([...startSel.options].some(o => o.value === prevStart)) startSel.value = prevStart;

    const localSel = document.getElementById("localApkSelect");
    const prevLocal = localSel.value;
    localSel.innerHTML = apks.length
      ? apks.map(n => `<option value="${esc(n)}">${esc(n)} (${sizes[n] ?? "?"} MB)</option>`).join("")
      : `<option value="">No .apk files in apks/</option>`;
    if ([...localSel.options].some(o => o.value === prevLocal)) localSel.value = prevLocal;

    const wvSel = document.getElementById("widevineSelect");
    if (wvSel) {
      const wvFiles = p.widevine_files || [];
      const prevWv = wvSel.value;
      wvSel.innerHTML = `<option value="">None (ClearKey only, default)</option>` +
        wvFiles.map(n => `<option value="${esc(n)}">${esc(n)}</option>`).join("");
      if ([...wvSel.options].some(o => o.value === prevWv)) wvSel.value = prevWv;
    }

    renderCatalog();
    renderSetupPermPills();
    syncSetupGuard();
  } catch (e) {
    document.getElementById("preflightPills").textContent = "Preflight error: " + e.message;
  }
}

async function firstTimeSetup() {
  try { await api("/api/first_setup", "POST", {}); } catch (e) { alert(e.message); }
}

async function prepareCache() {
  try { await api("/api/prepare_cache", "POST", {}); } catch (e) { alert(e.message); }
}

async function updateUpstream() {
  try { await api("/api/update_upstream", "POST", {}); } catch (e) { alert(e.message); }
}

async function cacheQRemoteLan() {
  try { await api("/api/cache_qremotelan", "POST", {}); } catch (e) { alert(e.message); }
}

async function launchQRemoteLan(subcmd) {
  const ps5Ip = (document.getElementById("qrlSetupPs5Ip")?.value || "").trim();
  const skipInject = !!document.getElementById("qrlSetupSkipInject")?.checked;
  logCursor = 0;
  document.getElementById("logBox").innerHTML = "";
  try {
    await api("/api/start", "POST", {
      mode: "qremotelan",
      options: { subcmd, ps5_ip: ps5Ip, skip_inject: skipInject },
    });
    showView("session");
  } catch (e) {
    alert(e.message);
  }
}

async function tempRootQRemoteLan(subcmd) {
  const ps5Ip = (document.getElementById("qrlLivePs5Ip")?.value || "").trim();
  const skipInject = !!document.getElementById("qrlLiveSkipInject")?.checked;
  try {
    await api("/api/temp_root_action", "POST", {
      action: "qremotelan",
      subcmd,
      ps5_ip: ps5Ip,
      skip_inject: skipInject,
    });
  } catch (e) {
    alert(e.message);
  }
}

async function cancelPrep() {
  try { await api("/api/cancel_prep", "POST", {}); } catch (e) { alert(e.message); }
}

async function refreshLiveSizes() {
  try { await api("/api/refresh_sizes", "POST", {}); } catch (e) { alert(e.message); }
}

async function cacheSingleApp(appId, force=false) {
  try { await api("/api/cache_apps", "POST", { app_ids: [appId], force }); } catch (e) { alert(e.message); }
}

async function cacheSelectedApps() {
  const ids = [...selectedAppIds];
  if (!ids.length) { alert("Check at least one app first."); return; }
  try { await api("/api/cache_apps", "POST", { app_ids: ids }); } catch (e) { alert(e.message); }
}

async function uploadLocalApk(input) {
  const file = input.files && input.files[0];
  if (!file) return;
  const btn = document.getElementById("btnAddApk");
  const origTxt = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Adding...";
  try {
    const resp = await fetch("/api/upload_apk?name=" + encodeURIComponent(file.name), {
      method: "POST",
      headers: { "X-Qhen-Token": TOKEN },
      body: file,
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || ("HTTP " + resp.status));
    await refreshPreflight();
    const sel = document.getElementById("localApkStart");
    if (sel && data.filename) {
      sel.value = data.filename;
      updateStorageBudget();
    }
  } catch (e) {
    alert("Could not add APK: " + e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = origTxt;
    input.value = "";
  }
}

function renderSetupMessupBox() {
  const box = document.getElementById("setupMessupBox");
  if (!box || !setupMode) return;
  const isSimple = (currentUiMode !== "advanced");
  const pmode = (preflight && preflight.platform_mode) || "linux";
  const isDirectLinuxAp = (pmode === "linux" && !optUseProxy);
  const isGuidedHotspot = ((pmode === "linux" || pmode === "windows" || pmode === "wsl2") && !optUseProxy);
  let tempRootTip = "";
  if (isSimple) {
    // Just-in-time: Offline Hotspot steps & Stop warning appear right when needed on Page 3.
    tempRootTip = isGuidedHotspot
      ? ""
      : `<strong class="messup-head">${esc(t("cfg_watch_out"))}</strong>
        <ul><li>${t("cfg_tr_px_1")}</li></ul>`;
  } else {
    tempRootTip = isDirectLinuxAp
      ? `<strong class="messup-head">${esc(t("cfg_watch_out_2"))}</strong>
        <ul>
          <li>${t("cfg_tr_ap_1")}</li>
          <li>${t("cfg_tr_ap_2")}</li>
        </ul>`
      : `<strong class="messup-head">${esc(t("cfg_watch_out_2"))}</strong>
        <ul>
          <li>${t("cfg_tr_px_1")}</li>
          <li>${t("cfg_tr_px_2")}</li>
        </ul>`;
  }
  const unlockConnLine = isDirectLinuxAp
    ? `<li>${t("cfg_ul_ap")}</li>`
    : `<li>${t("cfg_ul_px")}</li>`;
  const unlockTip = isSimple
    ? `<strong class="messup-head">${esc(t("cfg_watch_out"))}</strong>
      <ul>
        <li>${t("cfg_ul_jit_pre")}</li>
        ${isDirectLinuxAp ? "" : `<li>${t("cfg_tr_px_1")}</li>`}
      </ul>`
    : `<strong class="messup-head">${esc(t("cfg_watch_out"))}</strong>
      <ul>
        <li>${t("cfg_ul_16gb")}</li>
        ${unlockConnLine}
        <li>${t("cfg_ul_bat")}</li>
        <li>${t("cfg_ul_rec")}</li>
      </ul>`;
  const updateTip = (optUpdateMethod === "sideload")
    ? `<strong class="messup-head">Watch out: Full Recovery OTA order</strong>
      <strong>Unplug USB-C first</strong> before holding <strong>Volume Up + Power</strong> to enter Android Recovery, then plug USB-C back in. Never use <code>--no-wipe</code> when switching from stock to Android 15.`
    : `<strong class="messup-head">Watch out: #1 reason Fastbootd doesn't see your Portal</strong>
      Swipe down Quick Settings on the Portal and switch <strong>USB Hub &rarr; USB-C</strong> (using a data USB-C cable, not charge-only) before clicking Start.`;
  const extraTip = (optExtraAction === "remove")
    ? `<strong class="messup-head">Watch out: Back up /sdcard/Extra first</strong>
      Deleting <code>/sdcard/Extra</code> erases everything inside that extra partition (your apps in <code>/data</code> stay intact). Flip Quick Settings <strong>USB Hub &rarr; USB-C</strong> before plugging in.`
    : `<strong class="messup-head">Watch out: #1 reason USB tools fail on Android 15</strong>
      Flip Quick Settings <strong>USB Hub &rarr; USB-C</strong> and use a data USB-C cable (not charge-only) before plugging in.`;
  const tips = {
    safe_update_600: `<strong class="messup-head">${esc(t("cfg_watch_out"))}</strong>
      ${t("cfg_safe_watch")}`,
    temp_root: tempRootTip,
    unlock: unlockTip,
    usb_apps: `<strong class="messup-head">Watch out: #1 reason PC doesn't see an Android 15 Portal</strong>
      Swipe down Quick Settings on the Portal and switch <strong>USB Hub &rarr; USB-C</strong> (and use a data USB-C cable, not charge-only) before plugging in.`,
    update: updateTip,
    stock: `<strong class="messup-head">Watch out: This is where you can mess up</strong>
      To enter Recovery, <strong>unplug USB-C first</strong>, hold <strong>Volume Up + Power</strong>, then plug USB-C back in. This intentionally wipes Android user data, and you should never install official Sony <code>8.0.0+</code> OTAs over it afterwards.`,
    play_protect: `<strong class="messup-head">Watch out: Two things to do on the Portal first</strong>
      Open the <strong>Google Play Store once</strong> while on Wi-Fi (so your GSF ID file exists), then flip Quick Settings <strong>USB Hub &rarr; USB-C</strong> before plugging in.`,
    extra_storage: extraTip,
  };
  const html = tips[setupMode] || "";
  if (html) {
    box.innerHTML = html;
    box.classList.remove("hidden");
  } else {
    box.classList.add("hidden");
  }
}

function syncSetupGuard() {
  const box = document.getElementById("setupGuardBox");
  const txt = document.getElementById("setupGuardText");
  const actBtn = document.getElementById("btnSetupGuardAction");
  const launchBtn = document.getElementById("btnLaunchMode");
  if (!box || !txt || !actBtn || !launchBtn || !setupMode || !preflight) return;

  const p = preflight;
  const pmode = p.platform_mode || "linux";
  const isNativeWinMac = (pmode === "windows" || pmode === "macos");
  const nativeSupported = p.native_supported_modes || ["temp_root", "usb_apps", "play_protect", "extra_storage"];
  const isNativeBlocked = isNativeWinMac && !nativeSupported.includes(setupMode);
  if (isNativeBlocked) {
    box.classList.add("hidden");
    launchBtn.disabled = true;
    guardActionKind = "";
    return;
  }

  const setupReady = isNativeWinMac
    ? !!(p.adb_installed && p.fastboot_installed && p.mitmproxy_ok && p.exploit_repo)
    : (pmode === "wsl2"
      ? !!(p.offline_airgapped && p.exploit_repo && p.adb_installed && p.win_adb_installed && p.win_fastboot_installed && p.mitmproxy_ok && p.e2fsprogs_ok)
      : !!(p.offline_airgapped && p.exploit_repo && p.adb_installed && p.fastboot_installed && p.mitmproxy_ok && p.e2fsprogs_ok));
  const cacheReady = !!((p.pup_cached || p.decrypted_zip) && p.gsi_cached && p.exploit_repo);
  const usbAdbOk = (pmode === "wsl2") ? !!p.win_adb_installed : !!p.adb_installed;
  const usbFbOk = (pmode === "wsl2") ? !!p.win_fastboot_installed : !!p.fastboot_installed;

  let msg = "";
  let btnLabel = "";
  guardActionKind = "";

  if (["temp_root", "safe_update_600", "unlock"].includes(setupMode) && !setupReady) {
    msg = "One quick step first: click Run Step 1 Setup so PortALL can download its tools before starting.";
    btnLabel = "Run Step 1 Setup Now";
    guardActionKind = "setup";
  } else if (setupMode === "unlock" && !cacheReady) {
    msg = "Almost ready: click Download Offline Cache once while online so PortALL has the Sony 8.0.0 and Android 15 files ready.";
    btnLabel = "Download Offline Cache Now";
    guardActionKind = "cache";
  } else if ((setupMode === "update" || setupMode === "stock") && !p.ota_build) {
    msg = "Run Step 1 Setup first so PortALL has the Q-HEN OTA builder ready.";
    btnLabel = "Run Step 1 Setup Now";
    guardActionKind = "setup";
  } else if (setupMode === "update" && !p.gsi_cached) {
    msg = "Download the Offline Cache first so PortALL has the latest Android 15 GSI file.";
    btnLabel = "Download Offline Cache Now";
    guardActionKind = "cache";
  } else if ((setupMode === "update" || setupMode === "stock") && !p.decrypted_zip) {
    msg = "Missing decrypted PS_Portal_remote_player_8.0.0.zip (created automatically during Permanent Unlock).";
    guardActionKind = "info_only";
  } else if (["usb_apps", "play_protect"].includes(setupMode) && !usbAdbOk) {
    msg = "Run Step 1 Setup first to install Android USB tools (ADB).";
    btnLabel = "Run Step 1 Setup Now";
    guardActionKind = "setup";
  } else if (setupMode === "extra_storage" && (!usbAdbOk || !usbFbOk)) {
    msg = "Run Step 1 Setup first to install Android USB tools (ADB & Fastboot).";
    btnLabel = "Run Step 1 Setup Now";
    guardActionKind = "setup";
  }

  if (msg) {
    txt.textContent = msg;
    actBtn.classList.toggle("hidden", !btnLabel);
    if (btnLabel) actBtn.textContent = btnLabel;
    box.classList.remove("hidden");
    launchBtn.disabled = true;
  } else {
    box.classList.add("hidden");
    launchBtn.disabled = false;
  }
}

async function runGuardAction() {
  if (guardActionKind === "setup") {
    await firstTimeSetup();
  } else if (guardActionKind === "cache") {
    await prepareCache();
  }
}

async function uploadWidevineBin(input) {
  const file = input.files && input.files[0];
  if (!file) return;
  const btn = document.getElementById("btnAddWidevine");
  const origTxt = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Adding...";
  try {
    const resp = await fetch("/api/upload_widevine?name=" + encodeURIComponent(file.name), {
      method: "POST",
      headers: { "X-Qhen-Token": TOKEN },
      body: file,
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || ("HTTP " + resp.status));
    await refreshPreflight();
    const sel = document.getElementById("widevineSelect");
    if (sel && data.filename) sel.value = data.filename;
  } catch (e) {
    alert("Could not add Widevine binary: " + e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = origTxt;
    input.value = "";
  }
}

async function _executeLaunchPayload(payload, isRetry=false) {
  lastLaunchPayload = JSON.parse(JSON.stringify(payload));
  logCursor = 0;
  psnHelperAutoOpened = false;
  lastExploitStage = "";
  const logBox = document.getElementById("logBox");
  if (logBox) {
    if (isRetry && logBox.childElementCount > 0) {
      const div = document.createElement("div");
      div.className = "log-line log-warn";
      div.textContent = "--- Retry ---";
      logBox.appendChild(div);
      logBox.scrollTop = logBox.scrollHeight;
    } else {
      logBox.innerHTML = "";
    }
  }
  document.getElementById("gateAck").checked = false;
  const helper = document.getElementById("psnSignoutHelper");
  if (helper) helper.open = false;
  try {
    await api("/api/start", "POST", payload);
    showView("session");
  } catch (e) {
    alert(e.message);
  }
}

function closeHotspotStartModal() {
  pendingLaunchPayload = null;
  const m = document.getElementById("hotspotStartModal");
  if (m) m.classList.add("hidden");
}

async function confirmStartHotspot() {
  const payload = pendingLaunchPayload;
  closeHotspotStartModal();
  if (payload) await _executeLaunchPayload(payload);
}

async function launchConfiguredMode() {
  if (!setupMode) return;
  const payload = { mode: setupMode, options: {} };
  if (setupMode === "temp_root" || setupMode === "usb_apps") {
    payload.apk_ids = [...selectedAppIds];
    payload.local_apk = document.getElementById("localApkStart").value;
    if (setupMode === "usb_apps" && payload.apk_ids.length === 0 && !payload.local_apk) {
      alert("Select at least one app (or local .apk) to install first.");
      return;
    }
  }
  if (setupMode === "safe_update_600") {
    payload.options.use_proxy = (optSafeUpdateConn !== "ap");
  }
  if (setupMode === "temp_root" || setupMode === "unlock") {
    payload.options.use_proxy = !!optUseProxy;
  }
  if (setupMode === "update") {
    payload.options.update_method = optUpdateMethod;
  }
  if (setupMode === "unlock" || setupMode === "update") {
    const wvVal = (document.getElementById("widevineSelect")?.value || "").trim();
    if (wvVal) payload.options.widevine_path = wvVal;
  }
  if (setupMode === "extra_storage") {
    payload.options.extra_action = optExtraAction;
  }
  const pmode = (preflight && preflight.platform_mode) || "linux";
  const willStartLinuxAp = (pmode === "linux") && (
    ((setupMode === "temp_root" || setupMode === "unlock") && !payload.options.use_proxy) ||
    (setupMode === "safe_update_600" && !payload.options.use_proxy)
  );
  const willStartWinHotspot = (pmode === "windows" || pmode === "wsl2") &&
    (setupMode === "temp_root" || setupMode === "unlock") && !payload.options.use_proxy;
  if (willStartLinuxAp || willStartWinHotspot) {
    pendingLaunchPayload = payload;
    const m = document.getElementById("hotspotStartModal");
    const mBody = document.getElementById("hotspotModalBody");
    if (mBody) mBody.innerHTML = willStartWinHotspot ? t("modal_hs_win_body") : t("modal_hs_body");
    if (m) {
      m.classList.remove("hidden");
      return;
    }
  }
  await _executeLaunchPayload(payload);
}

async function retryLastSession() {
  if (!lastLaunchPayload) {
    showView("setup");
    return;
  }
  await _executeLaunchPayload(lastLaunchPayload, true);
}

async function copyGsfId() {
  const txt = document.getElementById("gsfIdText").textContent;
  try {
    await navigator.clipboard.writeText(txt);
    alert("GSF ID copied to clipboard.");
  } catch {
    alert("Select the GSF ID and press Ctrl+C.");
  }
}

async function applyPlayProtect() {
  try { await api("/api/play_protect_apply", "POST", {}); } catch (e) { alert(e.message); }
}

function closeStopHotspotModal() {
  const m = document.getElementById("stopHotspotModal");
  if (m) m.classList.add("hidden");
}

function requestStopSession() {
  const s = latestSessionSnap;
  const portalAlreadyOff = !!(s && s.portal_wifi_connected === false);
  const portalRisky = !!(
    s && !portalAlreadyOff && ["temp_root", "unlock"].includes(s.mode) &&
    (s.status === "temp_root_ready" || s.status === "confirm_unlock" || !!s.portal_ip)
  );
  if (portalRisky) {
    const m = document.getElementById("stopHotspotModal");
    if (m) {
      m.classList.remove("hidden");
      syncStopModalLiveStatus(s);
      return;
    }
  }
  stopAll();
}

function syncStopModalLiveStatus(s) {
  const el = document.getElementById("stopModalLiveStatus");
  const btn = document.getElementById("btnModalConfirmStop");
  if (!el || !s) return;
  if (s.portal_wifi_connected === false) {
    el.classList.remove("hidden");
    el.style.background = "var(--sage-bg)";
    el.style.border = "1px solid var(--sage-border)";
    el.style.color = "#d6f2e2";
    el.textContent = t("portal_off_safe");
    if (btn) { btn.className = "sage"; btn.textContent = t("btn_stop_safe_now"); }
  } else if (s.portal_wifi_connected === true) {
    el.classList.remove("hidden");
    el.style.background = "var(--amber-bg)";
    el.style.border = "1px solid var(--amber-border)";
    el.style.color = "#f8e5ba";
    el.textContent = t("portal_still_on");
    if (btn) { btn.className = "danger"; btn.textContent = t("modal_stop_anyway"); }
  } else {
    el.classList.add("hidden");
    if (btn) { btn.className = "danger"; btn.textContent = t("modal_stop_anyway"); }
  }
}

async function confirmStopAnyway() {
  closeStopHotspotModal();
  await stopAll();
}

async function stopAll() {
  try { await api("/api/stop", "POST", {}); } catch (e) { alert(e.message); }
}

function syncGateBtn() {
  const blocked = document.getElementById("unlockGate").dataset.blocked === "1";
  document.getElementById("btnConfirmUnlock").disabled = blocked || !document.getElementById("gateAck").checked;
}

async function unlockDecision(proceed) {
  try { await api("/api/unlock_decision", "POST", { proceed }); } catch (e) { alert(e.message); }
}

async function tempRootAction(action) {
  let target = "";
  if (action === "install_apk") target = document.getElementById("localApkSelect").value;
  if (action === "launch_pkg" || action === "uninstall_pkg") target = document.getElementById("installedPkgSelect").value;
  if (action === "uninstall_pkg") {
    if (!target) { alert("Select an installed app first."); return; }
    if (!confirm(`Uninstall "${target}" from your Portal?`)) return;
  }
  if (action === "uninstall_all_pkgs") {
    if (!confirm("Remove ALL installed 3rd-party apps from your Portal? (Stock Sony system is untouched.)")) return;
  }
  try { await api("/api/temp_root_action", "POST", { action, target }); } catch (e) { alert(e.message); }
}

async function copyLog() {
  const text = document.getElementById("logBox").innerText;
  try {
    await navigator.clipboard.writeText(text);
    alert("Log copied to clipboard.");
  } catch {
    alert("Select text in the log box and press Ctrl+C.");
  }
}

function downloadSessionLog() {
  window.location.href = "/api/download_log?token=" + encodeURIComponent(TOKEN);
}

function downloadDecryptedZip() {
  window.location.href = "/api/download_decrypted_zip?token=" + encodeURIComponent(TOKEN);
  setTimeout(() => refreshPreflight(false), 1500);
  setTimeout(() => refreshPreflight(false), 4500);
}

let lastCheckedAt = "";

function shortTs(ts) {
  if (!ts) return "";
  return ts.length >= 16 ? ts.slice(5, 16) : ts;
}

function syncPrepButtons() {
  if (!preflight) return;
  const p = preflight;
  const pmode = p.platform_mode || "linux";
  const isNativeWinMac = (pmode === "windows" || pmode === "macos");
  const ui = p.ui_meta || {};
  const setupReady = isNativeWinMac
    ? !!(p.adb_installed && p.fastboot_installed && p.mitmproxy_ok && p.exploit_repo)
    : (pmode === "wsl2"
      ? !!(p.offline_airgapped && p.exploit_repo && p.adb_installed && p.win_adb_installed && p.win_fastboot_installed && p.mitmproxy_ok && p.e2fsprogs_ok)
      : !!(p.offline_airgapped && p.exploit_repo && p.adb_installed && p.fastboot_installed && p.mitmproxy_ok && p.e2fsprogs_ok));
  const cacheReady = !!((p.pup_cached || p.decrypted_zip) && p.gsi_cached && p.exploit_repo);
  const btnSetup = document.getElementById("btnFirstSetup");
  if (btnSetup) {
    btnSetup.className = setupReady ? "small sage" : "small";
    if (isNativeWinMac) {
      btnSetup.textContent = setupReady ? t("btn_setup_native_ready") : t("btn_setup_native");
    } else if (pmode === "wsl2") {
      btnSetup.textContent = setupReady ? t("btn_setup_wsl_ready") : t("btn_setup_wsl");
    } else {
      btnSetup.textContent = setupReady ? t("btn_setup_ready") : t("btn_setup");
    }
  }
  const btnPrep = document.getElementById("btnPrepareCache");
  if (btnPrep) {
    btnPrep.className = (cacheReady ? "small sage" : "small") + (isNativeWinMac ? " hidden" : "");
    btnPrep.textContent = cacheReady ? t("btn_cache_ready") : t("btn_cache");
  }
  const btnUpd = document.getElementById("btnUpdateUpstream");
  if (btnUpd) {
    const showUpd = !isNativeWinMac && !!p.qhen_dir;
    if (ui.upstream_updated_at) {
      btnUpd.className = "small sage adv-only" + (showUpd ? "" : " hidden");
      btnUpd.textContent = `✓ ${t("btn_updated_short")} (${shortTs(ui.upstream_updated_at)})`;
      btnUpd.title = `Last updated: ${ui.upstream_updated_at}`;
    } else {
      btnUpd.className = "secondary small adv-only" + (showUpd ? "" : " hidden");
      btnUpd.textContent = t("btn_update_upstream");
      btnUpd.title = "";
    }
  }
  const btnBkp = document.getElementById("btnBackupZip");
  if (btnBkp) {
    const showBkp = !isNativeWinMac && !!p.decrypted_zip;
    if (ui.backup_800_at) {
      btnBkp.className = "small sage" + (showBkp ? "" : " hidden");
      btnBkp.textContent = `✓ ${t("btn_backed_up_short")} (${shortTs(ui.backup_800_at)})`;
      btnBkp.title = `Last backed up: ${ui.backup_800_at}`;
    } else {
      btnBkp.className = "secondary small" + (showBkp ? "" : " hidden");
      btnBkp.textContent = t("btn_backup_zip");
      btnBkp.title = "";
    }
  }
  const btnRef = document.getElementById("btnRefreshChecks");
  if (btnRef) {
    if (lastCheckedAt) {
      btnRef.className = "small sage adv-only";
      btnRef.textContent = `✓ ${t("btn_checked_short")} (${lastCheckedAt})`;
    } else {
      btnRef.className = "secondary small adv-only";
      btnRef.textContent = t("btn_refresh");
    }
  }
}

const I18N = {
  en: {
    ui_simple: "Guided",
    ui_advanced: "Advanced",
    show_log: "Show Technical Log",
    hide_log: "Hide Technical Log",
    save_downloads: "Save to Downloads",
    subtitle: "Everything for your PS Portal in one place.",
    welcome_title: "Welcome to PortALL",
    welcome_intro: "Safely try extra streaming apps and emulators on your PlayStation Portal,<br>or install full <strong>Android 15</strong> step by step with built-in safety checks.",
    welcome_continue: "I Understand, Continue →",
    welcome_return: "← Return to Home",
    route_title: "Choose How You Want to Start",
    route_sub: "You can switch between Guided and Advanced anytime in the top-right bar.",
    route_guided_title: "Guided Setup",
    route_guided_desc: "Walks you one step at a time, checks your Portal first, and follows a clean path:<br><strong>Preview → Prepare → Start</strong>.",
    route_adv_title: "Advanced Dashboard",
    route_adv_desc: "Skips the guide and opens all 8 modes & tools immediately with full system checks, <code>qRemoteLan</code>, Widevine L3, and live logs.",
    badge_rec: "Recommended",
    badge_power: "Power Users",
    btn_back: "← Back",
    menu_welcome: "Welcome & Disclaimer",
    menu_feedback: "Feedback / Issues",
    menu_reset_ui: "Reset Welcome & UI Choices",
    g_your_setup: "Your Setup",
    g_click_back: "Click any completed step to go back.",
    g_s1_lbl: "1. Portal Model",
    g_s2_lbl: "2. Firmware",
    g_s3_lbl: "3. Path",
    g_s4_lbl: "4. Preview / Prepare / Start",
    g_choose_model: "Choose model",
    g_choose_ver: "Choose version",
    g_choose_path: "Choose path",
    g_wait_1: "Waiting for Step 1",
    g_wait_2: "Waiting for Step 2",
    g_active: "Active step",
    g_next: "Next",
    g_what_need: "What You Need",
    g_show_all: "Show all modes",
    g_hide_all: "Hide full mode grid",
    g_m16: "Original 16 GB",
    g_m128: "Newer 128 GB",
    g_munsure: "Not sure where to look",
    g_vlt6: "Below 6.0.0",
    g_v673: "6.0.0 to 7.3.0",
    g_v800: "8.0.0 or newer",
    g_va15: "Already on Android 15",
    g_ptemp: "Try Apps Safely (Temporary)",
    g_punlock: "Install Android 15 (Permanent)",
    g_psafe: "Safe Update 6.0.0",
    g_pa15: "Android 15 Tools",
    g_supported: "Supported",
    g_unsupported: "Unsupported",
    g_tested: "Tested",
    g_untested: "Untested",
    g_update_first: "Update First",
    g_usb_tools: "USB Tools",
    g_permanent: "Permanent",
    g_needed: "Needed",
    g_ready: "Ready",
    g_q1_title: "Step 1: Which PlayStation Portal do you have?",
    g_q1_sub: "Check the small printed model code on the back of your Portal or on the retail box.",
    g_q1_unsure_desc: "Show diagram of where to find the model number.",
    g_stop_128_title: "Stop Here: 128 GB Models Are Unsupported",
    g_stop_128_head: "Do not attempt to unlock a 128 GB PlayStation Portal",
    g_stop_128_body: "<code>CFI-Y2100</code>, <code>CFI-Y2105</code>, and <code>CFIJ-18100</code> units use different hardware and will brick if unlocked. PortALL automatically blocks them at Step 7.",
    g_model_help_title: "Where to Find Your Model Number",
    g_model_help_sub: "Flip your PlayStation Portal over and look at the small printed label on the lower back housing (or the retail box sticker).",
    g_mine_16gb: "Mine is Original 16 GB →",
    g_q2_title: "Step 2: What software version is your Portal on?",
    g_q2_sub: "On your Portal open <strong>Settings &rarr; System &rarr; System Software &rarr; Device Information</strong> (check <strong>System Software</strong> at the top-right).",
    g_q2_off_head: "Before turning on a powered-off Portal:",
    g_q2_off_body: "If your Portal already has home Wi-Fi saved, <strong>turn off your router/Wi-Fi first</strong> (or walk far out of range) before powering it on, then forget saved Wi-Fi networks so Sony cannot auto-update it to <code>8.0.0+</code>.",
    g_how_check: "How do I check?",
    g_vlt6_desc: "Uses PortALL's Safe Update to 6.0.0 first.",
    g_v673_desc: "Works with Safe Try (Temporary) and Permanent Android 15.",
    g_v800_desc: "Patched by Sony in firmware 8.0.0.",
    g_va15_desc: "Jump straight to USB apps, updates, Play Protect & Extra Storage.",
    g_ver_help_title: "How to Check Your Portal's Software Version",
    g_ver_help_sub: "Follow these 4 taps on your PlayStation Portal screen:",
    g_ver_help_done: "Got It, Pick My Version →",
    g_stop_800_title: "Stop Here: Version 8.0.0+ Is Unsupported",
    g_stop_800_head: "Sony patched the exploit in firmware 8.0.0",
    g_stop_800_body: "PortALL requires firmware <strong>7.3.0 or earlier</strong>. Keep your Portal offline and avoid updating further in case a new exploit is released later.",
    g_q3_title: "Step 3: Choose Your Path",
    g_q3_sub: "We recommend trying Temporary Root first (zero risk), or you can skip straight to permanent Android 15.",
    g_ptemp_desc: "Zero brick risk. Try Portal Launcher, streaming apps, and emulators now; rebooting returns to Sony.",
    g_skip_perm: "Skip Temporary → Android 15",
    g_punlock_desc: "Unlock the bootloader and install full Android 15 permanently. Includes automatic model, battery, and dry-run safety checks.",
    g_a15_ready_title: "Android 15 Tools Ready Below",
    g_a15_ready_sub: "Pick any USB tool below (Install Apps, Update Android 15, Revert to Stock, Play Protect, or Extra Storage).",
    g_a15_usb_head: "Watch out before plugging in USB-C",
    g_a15_usb_body: "Swipe down Quick Settings on your Portal and switch <strong>USB Hub &rarr; USB-C</strong> so your PC can see it (switch back to <strong>DualSense</strong> afterwards).",
    g_preview: "Preview",
    g_prepare: "Prepare",
    g_start: "Start",
    g_optional: "Optional",
    g_onetime: "One-time tool setup",
    g_offline_files: "Offline Files",
    g_offline_files_sub: "Sony 8.0.0 + Android 15",
    g_cfg_begin: "Configure & begin",
    g_finish_prep_first: "Complete Step 2 Prepare first",
    g_preview_steps: "Preview Steps",
    g_preview_while_dl: "Tip: Great time to click <strong>Preview Steps</strong> above while files download (your download keeps running in the background).",
    g_continue: "Continue →",
    g_switch_path: "← Switch Path",
    g_follow_3: "Follow these 3 steps in order: Preview, Prepare, then Start.",
    g_net_linux: "Linux PC that can create its own offline Wi-Fi hotspot (safest), or same network via proxy.",
    g_net_win: "Windows PC with Wi-Fi for PortALL's offline hotspot (safest), or same router via proxy.",
    g_net_mac: "Mac on the same Wi-Fi/LAN network as your Portal.",
    g_need_portal: "Your PlayStation Portal<br>(or retail box).",
    g_need_power: "Your Portal powered on.",
    g_need_16gb: "Your 16 GB Portal on <strong>6.0.0 to 7.3.0</strong>.",
    g_need_200mb: "~200 MB free disk space.",
    g_need_bat60: "At least <strong>60% battery</strong> on your Portal.",
    g_need_10gb: "<strong>~10 GB free disk space</strong> on this PC.",
    g_need_usbc: "Data-capable <strong>USB-C cable</strong>.",
    g_need_safe_linux: "Internet on this PC (Ethernet + Wi-Fi hotspot is safest, or same network via proxy).",
    g_need_safe_other: "Internet on this PC on the same network as your Portal.",
    g_need_usbhub: "Portal Quick Settings <strong>USB Hub &rarr; USB-C</strong> + USB Debugging ON.",
    return_session: "Return to Active Session →",
    what_you_need: "What You Need:",
    sys_checks: "System Checks & Preparation",
    btn_setup: "1. First-Time Linux Setup (~1–2m)",
    btn_setup_ready: "✓ 1. Linux Setup Ready",
    btn_setup_wsl: "1. First-Time WSL2 Setup (~1–2m)",
    btn_setup_wsl_ready: "✓ 1. WSL2 Setup Ready",
    btn_setup_native: "1. First-Time Setup (~1m)",
    btn_setup_native_ready: "✓ 1. Setup Ready",
    btn_cache: "2. Prepare Offline Cache (~3–6m)",
    btn_cache_ready: "✓ 2. Offline Cache Ready",
    btn_update_upstream: "Update Upstream",
    btn_updated_short: "Updated",
    btn_backup_zip: "Backup 8.0.0.zip",
    btn_backed_up_short: "Backed up",
    btn_refresh: "Refresh Checks",
    btn_checked_short: "Checked",
    cancel: "Cancel",
    sec_modes: "Modes",
    sec_modes_sub: "For stock Portals (firmware ≤7.3.0)",
    m_safe_title: "Safe Update to 6.0.0",
    m_safe_desc: "For factory Portals below 6.0.0. Proxies Sony's update capped at 6.0.0 and blocks 8.0.0+. Skip if already 6.0.0–7.3.0.",
    m_safe_btn: "Configure Safe Update →",
    m_temp_title: "Temporary Root",
    m_temp_desc: "qLiteOut-style RAM-only root on 6.0.0–7.3.0 over offline Wi-Fi with built-in app install & launch. Reverts cleanly on reboot.",
    m_temp_btn: "Configure Temporary Root →",
    m_unlock_title: "Permanent Unlock",
    m_unlock_desc: "Unlocks the bootloader on 6.0.0–7.3.0 and installs Android 15 via offline 8.0.0 decrypt and a mandatory Safety Gate.",
    m_unlock_btn: "Configure Permanent Unlock →",
    sec_tools: "Android 15 Tools",
    sec_tools_sub: "USB utilities for permanently unlocked Portals only",
    t_apps_title: "Install Apps",
    t_apps_desc: "Batch-install free Remote Play clients, F-Droid, or local APKs over USB Debugging with a storage budget tracker.",
    t_apps_btn: "Choose Apps to Install →",
    t_upd_title: "Update Android 15",
    t_upd_desc: "Update an existing Android 15 GSI install via Fastbootd Quick Update or Full Recovery OTA without wiping user data.",
    t_upd_btn: "Configure Update →",
    t_stock_title: "Revert to Stock Firmware",
    t_stock_desc: "Rebuild and sideload signed Sony 8.0.0 stock firmware while keeping Q-HEN recovery and unlock chain intact.",
    t_stock_btn: "Configure Revert →",
    t_pp_title: "Play Protect Certification",
    t_pp_desc: "Read your Portal's GSF ID for Google Play certification on GMS builds, then refresh check-in and compliance cache.",
    t_pp_btn: "Certify Play Protect →",
    t_extra_title: "Extra Storage",
    t_extra_desc: "Create or remove an optional ~2.5 GB /sdcard/Extra partition from unused super space via fastbootd.",
    t_extra_btn: "Manage Extra Storage →",
    credits_summary: "Credits & Upstream Projects (all tools and APKs download directly from their original authors)",
    back_home: "← Back to Home",
    apps_sub: "Downloads fetch directly from each author's official release page.",
    refresh_sizes: "Refresh Sizes",
    cache_checked: "Cache Checked Online",
    live_log: "Live Activity Log",
    copy_log: "Copy Log",
    save_log: "Save Log",
    disclaimer: "<strong>Disclaimer:</strong><br>Unofficial community tool, not affiliated with Sony or PlayStation.<br>Provided as-is.<br>Unlocking or flashing firmware risks data loss or bricking (128 GB models are unsupported and will brick).<br>No Sony firmware or paid APKs are bundled; all files download directly from their original authors.<br>Items marked <strong>Untested</strong> have not yet been verified end-to-end on real hardware.",
    g_help_model: "Not sure? Help me check my model number (show diagram)",
    g_help_ver: "Not sure? Help me check my software version (show diagram)",
    g_a15_pick_short: "Pick a USB tool below:",
    g_a15_apps_short: "Install free apps & emulators over USB-C.",
    g_a15_upd_short: "Update Android 15 without losing apps or data.",
    g_a15_stock_short: "Switch back to Sony 8.0.0 while keeping recovery.",
    g_a15_pp_short: "Fix the Google Play 'not certified' notice.",
    g_a15_extra_short: "Add or remove ~2.5 GB bonus storage (/sdcard/Extra).",
    cfg_starter_app: "Recommended Starter App (Optional)",
    cfg_free_apps_opt: "Free & Open-Source Apps (Optional)",
    cfg_free_apps: "Free & Open-Source Apps",
    cfg_more_apps: "Show {n} more free apps & custom .apk",
    cfg_no_app_hint: "No app checked: Temporary Root will still enable wireless root ADB, and you can install apps on the next screen.",
    cfg_hotspot_linux: "Using Offline Wi-Fi Hotspot",
    cfg_hotspot_win: "Using Offline Windows Hotspot",
    cfg_hotspot_sub: "100% offline & safest (temporarily pauses this PC's regular Wi-Fi until you click Stop Hotspot)",
    cfg_hotspot_sub_win: "100% offline for your Portal (keeps this PC connected to its Wi-Fi or Ethernet)",
    cfg_proxy_using: "Using LAN HTTP Proxy",
    cfg_proxy_sub: "Fallback via your router (requires manual proxy on Portal)",
    cfg_use_proxy: "Use LAN Proxy instead",
    cfg_use_hotspot: "Switch back to Offline Hotspot",
    cfg_extra_notes: "Show extra notes & safety details",
    cfg_watch_out: "Watch out: This is where you can mess up",
    cfg_watch_out_2: "Watch out: Two spots people mess up",
    cfg_tr_ap_1: "Just tap <strong><code>PortALL</code></strong> directly in your Portal's Wi-Fi list (no password, no proxy settings, and no manual typing needed).",
    cfg_tr_ap_2: "Tap <strong>Jailbreak</strong> only <strong>ONCE</strong> and wait ~20-60s. When finished, hold <strong>Power (~3s) &rarr; Turn Off</strong> on the Portal <strong>before</strong> clicking Stop Hotspot.",
    cfg_tr_px_1: "When entering Wi-Fi on the Portal, scroll to the <strong>bottom</strong> and tap <strong>Set Up Manually</strong> (never tap your Wi-Fi name directly) so Proxy settings apply.",
    cfg_tr_px_2: "When finished, hold <strong>Power (~3s) &rarr; Turn Off</strong> on the Portal <strong>before</strong> clicking Stop Hotspot / Stop Proxy.",
    cfg_ul_16gb: "Original <strong>16 GB</strong> Portal on <strong>7.3.0 or earlier</strong> only (128 GB models are blocked automatically at Step 7).",
    cfg_ul_ap: "Connect directly to Wi-Fi <strong><code>PortALL</code></strong> (no password or proxy needed) and tap <strong>Jailbreak</strong> only <strong>ONCE</strong>.",
    cfg_ul_px: "Scroll to the <strong>bottom</strong> of Wi-Fi and use <strong>Set Up Manually</strong> with the Proxy shown on the next screen, then tap <strong>Jailbreak</strong> only <strong>ONCE</strong>.",
    cfg_ul_bat: "Keep battery <strong>&ge;60%</strong> and keep <strong>hands off Power</strong> during the 3 automatic unlock reboots.",
    cfg_ul_rec: "To enter Android Recovery for USB sideload, <strong>unplug USB-C first</strong>, hold <strong>Volume Up + Power</strong>, then plug USB-C back in.",
    cfg_start_temp: "Start Temporary Root →",
    cfg_start_unlock: "Start Permanent Unlock →",
    cfg_start_safe_proxy: "Start Safe 6.0.0 Proxy →",
    cfg_start_safe_ap: "Start Safe 6.0.0 Hotspot →",
    cfg_start_usb_apps: "Install Selected Apps via USB →",
    gate_title: "Step 7 Safety Gate: Verify Before Unlocking",
    gate_no_changes: "No Changes Made Yet",
    gate_cancel: "Cancel Safely (No Changes)",
    gate_proceed: "Proceed With Permanent Unlock",
    back_setup: "← Back to Setup",
    g_q3_reassure: "Temporary Root vanishes completely on reboot. Permanent Android 15 permanently unlocks the bootloader.",
    cfg_add_apk: "Add .apk File…",
    cfg_cache_btn: "Cache",
    cfg_cached_btn: "Cached",
    cfg_safe_ap: "Using Online Wi-Fi Hotspot",
    cfg_safe_ap_sub: "Safest (Portal never sees home Wi-Fi; requires Ethernet + Wi-Fi)",
    cfg_safe_px: "Using LAN HTTP Proxy",
    cfg_safe_px_sub: "Works on single Wi-Fi (PC stays online; enter proxy on Portal)",
    cfg_use_safe_ap: "Switch to Online Hotspot",
    cfg_safe_watch: "Never tap <strong>Download</strong> on the Portal until PortALL logs <code>Fetching info.json:</code>. Never connect a <code>&lt;6.0.0</code> Portal directly to home Wi-Fi without the proxy, or Sony will update it past <code>7.3.0</code>.",
    sess_what_see: "What you should see:",
    btn_try_again: "Try Again →",
    btn_report_gh: "Report Success on GitHub ↗",
    btn_stop_ap: "Stop Hotspot / Cancel",
    btn_stop_px: "Stop Proxy / Cancel",
    btn_stop_ap_done: "Stop Hotspot / Done",
    btn_stop_px_done: "Stop Proxy / Done",
    st_idle: "Idle",
    st_running: "Working...",
    st_waiting_portal: "Waiting for Portal",
    st_confirm_unlock: "Paused at Safety Gate",
    st_temp_root: "Temporary Root Active",
    st_waiting_sideload: "Waiting for USB Recovery",
    st_play_protect: "Waiting for Google Registration",
    st_done: "Complete",
    st_stopped: "Stopped",
    st_error: "Stopped (Error)",
    px_title: "Connect Your Portal via Set Up Manually",
    px_saved: "Saved Across Reboots",
    px_badge_win_hs: "100% Offline (Air-Gapped)",
    px_sub: "On your Portal: <strong>Settings &rarr; Network &rarr; Set Up Internet Connection &rarr; scroll to the bottom &rarr; Set Up Manually</strong>.",
    px_ssid_lbl: "SSID",
    px_pwd_only_lbl: "Password",
    px_addr_only_lbl: "Address",
    px_sec_lbl: "Security Method",
    px_ip_lbl: "IP Address Settings",
    px_ip_def: "Automatic (default)",
    px_pwd_lbl: "Password & IP / DNS",
    px_srv_lbl: "Proxy Server",
    px_addr_lbl: "Proxy Address",
    px_port_lbl: "Port Number",
    px_extra_lbl: "Hidden Network & Randomised MAC",
    px_extra_def: "Leave defaults (ON / OFF)",
    px_finish_line: "Then: dismiss keyboard &rarr; scroll down &rarr; tap <strong>Connect</strong>.",
    px_portal_order: "Set <strong>Security Method &rarr; WPA-Personal/WPA2-Personal</strong> and <strong>Proxy Server &rarr; Use</strong> (leave IP, Hidden Network, and MAC at defaults), dismiss keyboard, scroll down, and tap <strong>Connect</strong>.",
    px_tap_warn: "<strong>Tip:</strong> Do not tap the Wi-Fi name directly in the scan list. Always scroll to the bottom and use <strong>Set Up Manually</strong> so the proxy is saved.",
    ap_title: "Connect Your PlayStation Portal to This Hotspot",
    ap_badge_off: "100% Offline • No Password",
    ap_badge_safe: "Safe 6.0.0 Proxy • No Password",
    ap_ssid_lbl: "Wi-Fi Name (SSID)",
    ap_pass_lbl: "Password",
    ap_pass_val: "None (Open Network)",
    ap_proxy_lbl: "Proxy Settings",
    ap_proxy_val: "None needed (just tap it)",
    ap_step_1: "On your Portal: open <strong>Settings &rarr; Network &rarr; Set Up Internet Connection</strong> and tap <strong><code>PortALL</code></strong> (<em>\"No internet\"</em> is normal).",
    ap_step_2: "Press <strong>Circle (&cir;)</strong> back to the start screen, then press the <strong>PS button</strong> (or tap the <strong>PS icon</strong> in the center) &rarr; <strong>Sign In Manually</strong> (already signed into PSN? Sign out first, or open <em>Settings &rarr; Legal Notices &rarr; Other Documents</em>).",
    cfg_start_hotspot: "Start Offline Hotspot →",
    cfg_wifi_drop_pill: "Pauses this PC's Wi-Fi while hotspot runs · auto-restores on Stop",
    cfg_ul_jit_pre: "Charge your Portal to <strong>60% or higher</strong> and have a <strong>data USB-C cable</strong> nearby. PortALL will pause and check your Portal automatically before anything permanent happens.",
    modal_hs_title: "Start Offline Wi-Fi Hotspot?",
    modal_hs_body: "Starting the <strong><code>PortALL</code></strong> hotspot will temporarily pause this PC's regular Wi-Fi while the hotspot runs. Your regular Wi-Fi reconnects automatically as soon as you stop it.",
    modal_hs_win_body: "Starting the <strong><code>PortALL</code></strong> Windows Hotspot (100% offline, internet sharing disabled). If you run a VPN like <strong>Tailscale</strong>, pause it first so your Portal gets a local IP cleanly.",
    modal_stop_title: "Wait: Is Your Portal Turned Off?",
    modal_stop_body: "Stopping the hotspot while your Portal is still awake can let it auto-reconnect to saved home Wi-Fi and download Sony <code>8.0.0+</code>. Turn off your Portal first (hold <strong>Power ~3s &rarr; Turn Off</strong> and wait for the screen to go black).",
    modal_keep_running: "Keep Running",
    modal_stop_anyway: "Stop Hotspot Anyway",
    btn_stop_safe_now: "Stop Hotspot & Restore Wi-Fi",
    btn_stop_hs_safe_win: "Stop Hotspot",
    portal_off_safe: "✓ Portal disconnected (safe to stop hotspot now).",
    portal_still_on: "Portal is still connected to PortALL Wi-Fi. Turn it off first, or stop anyway.",
    tr_done_finish_title: "Finished Playing?",
    tr_done_finish_sub: "Hold <strong>Power (~3s) &rarr; Turn Off</strong> on your Portal first, wait for the screen to go black, then click Stop Hotspot.",
    tr_manage_apps: "Manage Apps (Install, Launch, or Uninstall APKs)",
    tr_uninstall_btn: "Uninstall Selected",
    tr_clear_all_btn: "Remove All Installed Apps",
    jit_ap_step1: "On your Portal: open <strong>Settings &rarr; Network &rarr; Set Up Internet Connection</strong> and tap <strong><code>PortALL</code></strong>.",
    jit_ap_sub1: "\"No internet\" is completely normal. Waiting for your Portal to join...",
    jit_s2_title: "Portal Joined! Now Open the Jailbreak Page",
    jit_s2_badge: "Step 2",
    jit_s2_steps: "<ol><li>Press <strong>Circle (&cir;)</strong> back to the start screen (<em>\"To unlock, press the PS button\"</em>).</li><li>Press the <strong>PS button</strong> (or tap the <strong>PS icon</strong> in the center) to open the Jailbreak page.</li></ol>",
    jit_psn_summary: "Jailbreak page didn't open?",
    jit_psn_body: "If your Portal is already signed into PSN, sign out first (<strong>Settings &rarr; Users and Accounts &rarr; Sign Out</strong>), or open <strong>Settings &rarr; Legal Notices &rarr; Other Documents</strong> (or tap <strong>Sign In Manually</strong> if a QR code appears).",
    jit_s3_title: "Jailbreak Page Ready!",
    jit_s3_badge: "Step 3",
    jit_s3_body: "Tap the <strong>Jailbreak</strong> button <strong>ONCE</strong> on your Portal, then keep hands off.",
    jit_s3_sub: "Waiting for your tap...",
    jit_s4_title: "Jailbreak Running (~30 sec)",
    jit_s4_badge: "Running",
    jit_s4_body: "Your tap worked! Keep hands off your Portal while PortALL finishes connecting.",
    ap_step_3: "Tap <strong>Jailbreak ONCE</strong> and wait ~20-60s until the screen switches to <em>\"Connected to PortALL\"</em>.",
    ap_safe_1: "On your Portal: open <strong>Settings &rarr; Network &rarr; Set Up Internet Connection</strong> and tap <strong><code>PortALL</code></strong> directly (no password or proxy needed).",
    ap_safe_2: "Trigger <strong>System Software Update</strong> (or initial setup) and wait until PortALL logs <code>Fetching info.json:</code>.",
    ap_safe_3: "Download, install, and reboot into <code>6.0.0</code>, then click <strong>Stop Hotspot / Done</strong>.",
    ap_see_box: "<strong>What you should see on your Portal:</strong> Instead of Sony's normal sign-in screen, you will see a <strong>Jailbreak</strong> button. Tap it <strong>ONCE</strong> (do not tap repeatedly) and wait for the screen to switch to <em>\"Connected to PortALL\"</em>.",
    tr_active_title: "Active Temporary Root Session",
    tr_active_sub: "Zero permanent changes made. Install more APKs or switch between installed apps below.",
    tr_stop_warn_head: "Watch out before clicking Stop Hotspot / Stop Proxy",
    tr_stop_warn_body: "Hold <strong>Power (~2–3s) &rarr; Turn Off</strong> on your Portal <strong>FIRST</strong> before stopping PortALL. Otherwise your Portal can auto-reconnect to saved home Wi-Fi and download Sony <code>8.0.0+</code>.",
    tr_install_btn: "Install & Launch APK",
    tr_refresh_btn: "Refresh Installed Apps",
    tr_launch_btn: "Launch Selected App",
    gate_lbl_model: "Detected Portal Model",
    gate_lbl_bat: "Battery Level (Need ≥60%)",
    gate_lbl_dry: "Q-HEN Read-Only Dry-Run",
    gate_b1: "<strong>Point of no return:</strong> Permanently unlocks the bootloader and wipes all Portal data.",
    gate_b2: "<strong>Keep hands off Power:</strong> Your Portal will reboot <strong>3 times</strong> on its own (~3–5 min) and show an <em>\"unlocked / different OS\"</em> notice before Android Recovery opens.",
    gate_b3: "<strong>Next step:</strong> Wait until PortALL tells you to plug in USB-C to install Android 15.",
    gate_ack: "I verified the model and battery above, and understand this permanently unlocks and wipes the Portal.",
    prev_banner: "Preview • Nothing Is Running • Zero Changes Made",
    prev_tab_safe: "Safe Update 6.0.0 (4 steps)",
    prev_tab_temp: "Try Apps Safely (5 steps)",
    prev_tab_unlock: "Install Android 15 (6 steps)",
    prev_prev: "← Previous Step",
    prev_next: "Next Step →",
    prev_done: "Done (Return)",
    prev_step_of: "Step {i} of {n}",
    needs_list: "<li>Original 16 GB Portal (<code>CFI-Y1000 / 1001 / 1016</code>) on firmware <strong>7.3.0 or earlier</strong></li><li>At least <strong>60% battery</strong> for Permanent Unlock</li><li><strong>~10 GB free disk space</strong> and a Wi-Fi card with AP mode (or same-LAN HTTP Proxy)</li><li>Data-capable <strong>USB-C cable</strong> for Android 15 sideload &amp; USB tools</li>",
  },
  ja: {
    ui_simple: "ガイド",
    ui_advanced: "詳細",
    show_log: "詳細ログを表示",
    hide_log: "詳細ログを隠す",
    save_downloads: "ダウンロードに保存",
    subtitle: "PS Portal に必要なすべてをひとつに。",
    welcome_title: "PortALL へようこそ",
    welcome_intro: "PlayStation Portal で追加のストリーミングアプリやエミュレーターを安全に試すか、安全確認付きで <strong>Android 15</strong> をステップごとに導入できます。",
    welcome_continue: "理解して進む →",
    welcome_return: "← ホームへ戻る",
    route_title: "開始方法を選択してください",
    route_sub: "右上の切替ボタンでいつでもガイド表示と詳細表示を切り替えられます。",
    route_guided_title: "ガイド付きセットアップ",
    route_guided_desc: "1ステップずつ Portal のモデルとバージョンを確認し、プレビュー → 準備 → 開始 の順に進みます。",
    route_adv_title: "詳細ダッシュボード",
    route_adv_desc: "ガイドをスキップして全8機能、詳細チェック、<code>qRemoteLan</code>、Widevine L3、ライブログを表示します。",
    badge_rec: "おすすめ",
    badge_power: "上級者向け",
    btn_back: "← 戻る",
    menu_welcome: "ようこそ・免責事項",
    menu_feedback: "フィードバック / Issues",
    menu_reset_ui: "ようこそ画面・UI設定をリセット",
    g_your_setup: "現在の設定",
    g_click_back: "完了したステップをクリックすると戻れます。",
    g_s1_lbl: "1. モデル確認",
    g_s2_lbl: "2. ファームウェア",
    g_s3_lbl: "3. 方法選択",
    g_s4_lbl: "4. プレビュー / 準備 / 開始",
    g_choose_model: "モデルを選択",
    g_choose_ver: "バージョンを選択",
    g_choose_path: "方法を選択",
    g_wait_1: "ステップ1待ち",
    g_wait_2: "ステップ2待ち",
    g_active: "現在のステップ",
    g_next: "次へ",
    g_what_need: "必要なもの",
    g_show_all: "全モードを表示",
    g_hide_all: "全モード表示を隠す",
    g_m16: "初期 16 GB モデル",
    g_m128: "新型 128 GB モデル",
    g_munsure: "確認場所がわからない",
    g_vlt6: "6.0.0 未満",
    g_v673: "6.0.0 〜 7.3.0",
    g_v800: "8.0.0 以上",
    g_va15: "すでに Android 15",
    g_ptemp: "アプリを安全に試す (一時ルート)",
    g_punlock: "Android 15 を導入 (永久解除)",
    g_psafe: "6.0.0 へ安全更新",
    g_pa15: "Android 15 ツール",
    g_supported: "対応",
    g_unsupported: "非対応",
    g_tested: "検証済み",
    g_untested: "未検証",
    g_update_first: "先に更新",
    g_usb_tools: "USBツール",
    g_permanent: "永久変更",
    g_needed: "要準備",
    g_ready: "準備完了",
    g_q1_title: "ステップ 1: お持ちの PlayStation Portal のモデルは？",
    g_q1_sub: "本体背面または外箱に記載されているモデル番号を確認してください。",
    g_q1_unsure_desc: "モデル番号の場所を図で確認する。",
    g_stop_128_title: "ここで停止: 128 GB モデルは非対応です",
    g_stop_128_head: "128 GB モデルのアンロックは絶対に行わないでください",
    g_stop_128_body: "<code>CFI-Y2100</code> / <code>CFI-Y2105</code> / <code>CFIJ-18100</code> はハードウェアが異なり文鎮化します。PortALL はステップ7で自動ブロックします。",
    g_model_help_title: "モデル番号の確認場所",
    g_model_help_sub: "Portal の背面下部または外箱のステッカーに記載されています。",
    g_mine_16gb: "初期 16 GB モデルです →",
    g_q2_title: "ステップ 2: Portal のシステムバージョンは？",
    g_q2_sub: "Portal で <strong>設定 &rarr; システム &rarr; システムソフトウェア &rarr; デバイス情報</strong> を開き、右上の <strong>システムソフトウェア</strong> を確認してください。",
    g_q2_off_head: "電源オフの Portal を起動する前に:",
    g_q2_off_body: "自宅 Wi-Fi が保存済みの場合は、電源を入れる<strong>前にルーター／Wi-Fi を切る</strong>（または電波の届かない場所へ移動する）ことで <code>8.0.0+</code> への自動更新を防げます。",
    g_how_check: "確認方法を見る",
    g_vlt6_desc: "出荷時の古いバージョン。先に 6.0.0 へ安全に更新します。",
    g_v673_desc: "一時ルート・Android 15 の両方に対応しています。",
    g_v800_desc: "Sony により 8.0.0 で修正済みです。",
    g_va15_desc: "アプリ導入・更新・Playプロテクト・拡張ストレージへ直行。",
    g_ver_help_title: "バージョンの確認手順",
    g_ver_help_sub: "Portal の画面で次の4つをタップしてください:",
    g_ver_help_done: "確認したので選択へ →",
    g_stop_800_title: "ここで停止: 8.0.0 以上は非対応です",
    g_stop_800_head: "8.0.0 で脆弱性が修正されています",
    g_stop_800_body: "PortALL は <strong>7.3.0 以下</strong>が必要です。今後の対応に備えてオフラインのまま更新を控えてください。",
    g_q3_title: "ステップ 3: 進め方を選択",
    g_q3_sub: "まずは文鎮化リスクゼロの一時ルートがおすすめです。直接 Android 15 へ進むこともできます。",
    g_ptemp_desc: "文鎮化リスクゼロ。再起動で純正に戻るため安心してアプリを試せます。",
    g_skip_perm: "一時ルートを飛ばして Android 15 へ →",
    g_punlock_desc: "ブートローダーを解除して Android 15 を導入します（モデル・バッテリー安全確認付き）。",
    g_a15_ready_title: "Android 15 ツールを下に表示しました",
    g_a15_ready_sub: "下から USB ツールを選択してください。",
    g_a15_usb_head: "USB-C 接続前の注意点",
    g_a15_usb_body: "クイック設定で <strong>USB Hub &rarr; USB-C</strong> に切り替えてください（終了後は <strong>DualSense</strong> に戻します）。",
    g_preview: "プレビュー",
    g_prepare: "準備",
    g_start: "開始",
    g_optional: "任意",
    g_onetime: "初回ツール導入",
    g_offline_files: "オフラインファイル",
    g_offline_files_sub: "Sony 8.0.0 + Android 15",
    g_cfg_begin: "設定して開始",
    g_finish_prep_first: "先にステップ2の準備を完了してください",
    g_preview_steps: "手順をプレビュー",
    g_preview_while_dl: "ヒント：ダウンロード中に上の <strong>手順をプレビュー</strong> を確認できます（ダウンロードは裏で続行されます）。",
    g_continue: "次へ進む →",
    g_switch_path: "← 方法を変更",
    g_follow_3: "プレビュー → 準備 → 開始 の順に進めてください。",
    g_net_linux: "独自のオフライン Wi-Fi ホットスポットを作れる Linux PC（最も安全）、または同一LANプロキシ。",
    g_net_win: "PortALL オフラインホットスポット用の Wi-Fi 付き Windows PC（最も安全）、または同一ルーター。",
    g_net_mac: "Portal と同じ Wi-Fi/LAN ネットワーク上の Mac。",
    g_need_portal: "PlayStation Portal 本体（または外箱）。",
    g_need_power: "電源を入れた状態の Portal。",
    g_need_16gb: "<strong>6.0.0 〜 7.3.0</strong> の 16 GB Portal。",
    g_need_200mb: "約 200 MB の空き容量。",
    g_need_bat60: "Portal のバッテリー <strong>60% 以上</strong>。",
    g_need_10gb: "PC に <strong>約 10 GB の空き容量</strong>。",
    g_need_usbc: "データ転送対応 <strong>USB-C ケーブル</strong>。",
    g_need_safe_linux: "インターネット接続済みの Linux PC（有線LAN＋Wi-Fiホットスポットが最も安全、または同一LANプロキシ）。",
    g_need_safe_other: "Portal と同じネットワーク上のインターネット接続済み PC。",
    g_need_usbhub: "Portal クイック設定 <strong>USB Hub &rarr; USB-C</strong> ＋ USBデバッグ ON。",
    return_session: "実行中のセッションに戻る →",
    what_you_need: "必要なもの:",
    sys_checks: "システム確認と準備",
    btn_setup: "1. 初回Linuxセットアップ (~1–2分)",
    btn_setup_ready: "✓ 1. Linuxセットアップ完了",
    btn_setup_wsl: "1. 初回WSL2セットアップ (~1–2分)",
    btn_setup_wsl_ready: "✓ 1. WSL2セットアップ完了",
    btn_setup_native: "1. 初回セットアップ (~30秒)",
    btn_setup_native_ready: "✓ 1. Platform-Tools準備完了",
    btn_cache: "2. オフラインキャッシュ準備 (~3–6分)",
    btn_cache_ready: "✓ 2. オフラインキャッシュ準備完了",
    btn_update_upstream: "上流リポジトリを更新",
    btn_updated_short: "更新済み",
    btn_backup_zip: "8.0.0.zipをバックアップ",
    btn_backed_up_short: "保存済み",
    btn_refresh: "再チェック",
    btn_checked_short: "確認済み",
    cancel: "キャンセル",
    sec_modes: "モード",
    sec_modes_sub: "純正ファームウェア機向け (7.3.0以下)",
    m_safe_title: "6.0.0へ安全にアップデート",
    m_safe_desc: "6.0.0未満の工場出荷機向け。8.0.0以上をブロックしつつ6.0.0まで更新します。6.0.0–7.3.0なら不要。",
    m_safe_btn: "安全アップデートを設定 →",
    m_temp_title: "一時ルート (Temporary Root)",
    m_temp_desc: "6.0.0–7.3.0向けのRAM限定ルート。オフラインWi-Fi経由でアプリ導入やqRemoteLanに対応。再起動で元に戻ります。",
    m_temp_btn: "一時ルートを設定 →",
    m_unlock_title: "永久アンロック (Android 15)",
    m_unlock_desc: "6.0.0–7.3.0のブートローダーを解除し、安全ゲート確認後にAndroid 15 GSIを導入します。",
    m_unlock_btn: "永久アンロックを設定 →",
    sec_tools: "Android 15 ツール",
    sec_tools_sub: "永久アンロック済みPortal専用のUSBツール",
    t_apps_title: "アプリをインストール",
    t_apps_desc: "USBデバッグ経由で無料のリモートプレイアプリやローカルAPKを一括導入します。",
    t_apps_btn: "インストールするアプリを選択 →",
    t_upd_title: "Android 15 を更新",
    t_upd_desc: "データを消去せずにFastbootd高速更新またはリカバリOTAでAndroid 15を更新します。",
    t_upd_btn: "更新を設定 →",
    t_stock_title: "純正ファームウェアへ戻す",
    t_stock_desc: "Q-HENリカバリを維持したまま署名済みSony 8.0.0純正ファームを再導入します。",
    t_stock_btn: "純正復元を設定 →",
    t_pp_title: "Playプロテクト認定",
    t_pp_desc: "GMSビルドのGSF IDを取得し、Google認定登録とキャッシュ更新を行います。",
    t_pp_btn: "Playプロテクト認定を実行 →",
    t_extra_title: "拡張ストレージ",
    t_extra_desc: "fastbootdで空きsuper領域から約2.5 GBの /sdcard/Extra を作成または削除します。",
    t_extra_btn: "拡張ストレージを管理 →",
    credits_summary: "クレジット・上流プロジェクト（すべてのツールとAPKは各開発元から直接取得）",
    back_home: "← ホームに戻る",
    apps_sub: "各開発者の公式リリースページから直接ダウンロードします。",
    refresh_sizes: "サイズを更新",
    cache_checked: "選択済みアプリをキャッシュ",
    live_log: "ライブ実行ログ",
    copy_log: "ログをコピー",
    save_log: "ログを保存",
    disclaimer: "<strong>免責事項:</strong> Sony/PlayStation非公式のコミュニティツールです。解除や書き換えはデータ消失や文鎮化のリスクがあります（128 GBモデルは非対応で文鎮化します）。純正FWや有料APKは同梱せず各公式元から取得します。<strong>Untested</strong>は実機未検証です。",
    g_help_model: "わからない場合はこちら（型番の調べ方を図で見る）",
    g_help_ver: "わからない場合はこちら（バージョンの調べ方を図で見る）",
    g_a15_pick_short: "下のUSBツールを選択してください:",
    g_a15_apps_short: "USB-C経由で無料アプリやエミュレーターを導入。",
    g_a15_upd_short: "アプリやデータを消さずに Android 15 を更新。",
    g_a15_stock_short: "リカバリを残したまま純正 8.0.0 に戻す。",
    g_a15_pp_short: "Google Play の未認定エラーを解消。",
    g_a15_extra_short: "約2.5 GBの追加領域 (/sdcard/Extra) を作成/削除。",
    cfg_starter_app: "おすすめの基本アプリ（任意）",
    cfg_free_apps_opt: "無料・オープンソースアプリ（任意）",
    cfg_free_apps: "無料・オープンソースアプリ",
    cfg_more_apps: "他 {n} 個の無料アプリとローカル .apk を表示",
    cfg_no_app_hint: "アプリ未選択でも無線 root ADB は有効になり、次の画面から導入できます。",
    cfg_hotspot_linux: "オフライン Wi-Fi ホットスポットを使用",
    cfg_hotspot_win: "Windows オフラインホットスポットを使用",
    cfg_hotspot_sub: "完全オフラインで最も安全（停止するまでこの PC の通常 Wi-Fi は一時停止します）",
    cfg_hotspot_sub_win: "Portal 側は完全オフライン（この PC の Wi-Fi / 有線接続は維持されます）",
    cfg_proxy_using: "LAN HTTP プロキシを使用",
    cfg_proxy_sub: "ルーター経由の予備方式（Portal側で手動プロキシ設定が必要）",
    cfg_use_proxy: "代わりに LAN プロキシを使う",
    cfg_use_hotspot: "オフラインホットスポットに戻す",
    cfg_extra_notes: "追加の注意事項・詳細を表示",
    cfg_watch_out: "注意: ここで失敗しやすいポイントです",
    cfg_watch_out_2: "注意: 失敗しやすい2つのポイント",
    cfg_tr_ap_1: "Portal の Wi-Fi 一覧で <strong><code>PortALL</code></strong> をそのままタップしてください（パスワード・プロキシ不要）。",
    cfg_tr_ap_2: "<strong>Jailbreak</strong> は<strong>1回だけ</strong>タップして 20〜60秒待ちます。終了時はホットスポットを止める<strong>前に</strong> Portal の電源を切ってください。",
    cfg_tr_px_1: "Wi-Fi 設定では一番下の<strong>手動設定</strong>を開いてプロキシを入力してください（SSIDを直接タップしない）。",
    cfg_tr_px_2: "終了時はホットスポット／プロキシを止める<strong>前に</strong> Portal の電源を切ってください。",
    cfg_ul_16gb: "初代 <strong>16 GB</strong> モデル（<strong>7.3.0 以下</strong>）専用です（128 GB はステップ7で自動ブロック）。",
    cfg_ul_ap: "Wi-Fi <strong><code>PortALL</code></strong> にそのまま接続し、<strong>Jailbreak</strong> を<strong>1回だけ</strong>タップします。",
    cfg_ul_px: "Wi-Fi の一番下から<strong>手動設定</strong>でプロキシを入力し、<strong>Jailbreak</strong> を<strong>1回だけ</strong>タップします。",
    cfg_ul_bat: "バッテリー <strong>60%以上</strong>を保ち、3回の自動再起動中は<strong>電源に触れない</strong>でください。",
    cfg_ul_rec: "リカバリ起動時は<strong>先に USB-C を抜き</strong>、<strong>音量上 + 電源</strong>を長押ししてから再接続してください。",
    cfg_start_temp: "一時 Root を開始 →",
    cfg_start_unlock: "恒久アンロックを開始 →",
    cfg_start_safe_proxy: "安全な 6.0.0 プロキシを開始 →",
    cfg_start_safe_ap: "安全な 6.0.0 ホットスポットを開始 →",
    cfg_start_usb_apps: "選択したアプリを USB で導入 →",
    gate_title: "ステップ7 安全確認ゲート: アンロック前の確認",
    gate_no_changes: "まだ変更されていません",
    gate_cancel: "安全に中止（変更なし）",
    gate_proceed: "恒久アンロックを実行",
    back_setup: "← セットアップに戻る",
    g_q3_reassure: "一時 Root は再起動で完全に元に戻ります。Android 15 はブートローダーを恒久アンロックします。",
    cfg_add_apk: ".apk を追加…",
    cfg_cache_btn: "保存",
    cfg_cached_btn: "保存済み",
    cfg_safe_ap: "オンライン Wi-Fi ホットスポットを使用",
    cfg_safe_ap_sub: "最も安全（有線LAN + Wi-Fi が必要）",
    cfg_safe_px: "LAN HTTP プロキシを使用",
    cfg_safe_px_sub: "Wi-Fi 1系統で動作（Portal側で手動プロキシ入力）",
    cfg_use_safe_ap: "オンラインホットスポットに切替",
    cfg_safe_watch: "ログに <code>Fetching info.json:</code> が出るまで Portal で<strong>ダウンロードを押さない</strong>でください。プロキシなしで自宅 Wi-Fi に繋ぐと <code>8.0.0+</code> へ更新されます。",
    sess_what_see: "画面に表示される内容:",
    btn_try_again: "もう一度試す →",
    btn_report_gh: "GitHubで動作報告 ↗",
    btn_stop_ap: "ホットスポット停止 / 中止",
    btn_stop_px: "プロキシ停止 / 中止",
    btn_stop_ap_done: "ホットスポット停止 / 完了",
    btn_stop_px_done: "プロキシ停止 / 完了",
    st_idle: "待機中",
    st_running: "実行中...",
    st_waiting_portal: "Portal 接続待ち",
    st_confirm_unlock: "安全確認ゲートで一時停止中",
    st_temp_root: "一時 Root 有効",
    st_waiting_sideload: "USB リカバリ接続待ち",
    st_play_protect: "Google 登録待ち",
    st_done: "完了",
    st_stopped: "停止",
    st_error: "エラーで停止",
    px_title: "Portal の「手動設定」で接続してください",
    px_saved: "再起動後も保持",
    px_badge_win_hs: "完全オフライン（エアギャップ）",
    px_sub: "Portal で <strong>設定 &rarr; ネットワーク &rarr; インターネット接続を設定 &rarr; 一番下の「手動設定」</strong> を開いてください。",
    px_ssid_lbl: "SSID",
    px_pwd_only_lbl: "パスワード",
    px_addr_only_lbl: "アドレス",
    px_sec_lbl: "セキュリティ方式",
    px_ip_lbl: "IP アドレス設定",
    px_ip_def: "自動（初期値）",
    px_pwd_lbl: "パスワード・IP / DNS",
    px_srv_lbl: "プロキシサーバー",
    px_addr_lbl: "プロキシアドレス",
    px_port_lbl: "ポート番号",
    px_extra_lbl: "非公開ネットワーク・ランダム MAC",
    px_extra_def: "初期値のまま（ON / OFF）",
    px_finish_line: "入力後：キーボードを閉じる &rarr; 下へスクロール &rarr; <strong>接続</strong> をタップ。",
    px_portal_order: "<strong>セキュリティ方式 &rarr; WPA-Personal/WPA2-Personal</strong>、<strong>プロキシサーバー &rarr; 使う</strong> に設定し（IP・非公開ネットワーク・MAC は初期値のまま）、キーボードを閉じて下へスクロールし <strong>接続</strong> をタップしてください。",
    px_tap_warn: "<strong>ヒント：</strong> 一覧から Wi-Fi 名を直接タップせず、必ず一番下の <strong>手動設定</strong> から入力してプロキシを適用してください。",
    ap_title: "PlayStation Portal をこのホットスポットに接続してください",
    ap_badge_off: "完全オフライン • パスワード不要",
    ap_badge_safe: "安全な 6.0.0 プロキシ • パスワード不要",
    ap_ssid_lbl: "Wi-Fi名 (SSID)",
    ap_pass_lbl: "パスワード",
    ap_pass_val: "なし（オープン接続）",
    ap_proxy_lbl: "プロキシ設定",
    ap_proxy_val: "不要（そのままタップ）",
    ap_step_1: "Portal の <strong>設定 &rarr; ネットワーク &rarr; インターネット接続を設定</strong> で <strong><code>PortALL</code></strong> をタップします（未接続表示は正常）。",
    ap_step_2: "<strong>○ボタン</strong>でスタート画面へ戻り、<strong>PS ボタン</strong>（または中央の PS アイコン）&rarr; <strong>手動でサインイン</strong>を選びます（すでに PSN にサインイン済みの場合は先にサインアウトするか、<em>法的情報 &rarr; その他の文書</em> を開いてください）。",
    cfg_start_hotspot: "オフラインホットスポットを開始 →",
    cfg_wifi_drop_pill: "稼働中は PC の通常 Wi-Fi を一時停止（停止で自動復帰）",
    cfg_ul_jit_pre: "Portal を <strong>60% 以上</strong>に充電し、<strong>データ通信対応 USB-C ケーブル</strong>を手元に用意してください。恒久的な変更の前に PortALL が自動で安全確認のため一時停止します。",
    modal_hs_title: "オフライン Wi-Fi ホットスポットを開始しますか？",
    modal_hs_body: "<strong><code>PortALL</code></strong> ホットスポットを開始すると、稼働中は PC の通常 Wi-Fi が一時停止します。ホットスポットを停止すると自動で元の Wi-Fi に再接続します。",
    modal_hs_win_body: "<strong><code>PortALL</code></strong> Windows ホットスポットを開始します（完全オフライン、インターネット共有は無効）。<strong>Tailscale</strong> などの VPN を使っている場合は、Portal がローカル IP を取得できるよう先に一時停止してください。",
    modal_stop_title: "確認：Portal の電源を切りましたか？",
    modal_stop_body: "Portal の電源が入ったままホットスポットを停止すると、自宅 Wi-Fi に自動接続して Sony <code>8.0.0+</code> をダウンロードする恐れがあります。先に Portal の電源を切り（<strong>電源長押し ~3秒 &rarr; 電源を切る</strong>）、画面が消えるのを待ってください。",
    modal_keep_running: "そのまま続ける",
    modal_stop_anyway: "このまま停止する",
    btn_stop_safe_now: "ホットスポットを停止して Wi-Fi 復帰",
    btn_stop_hs_safe_win: "ホットスポットを停止",
    portal_off_safe: "✓ Portal の切断を確認しました（安全に停止できます）。",
    portal_still_on: "Portal はまだ PortALL Wi-Fi に接続中です。先に電源を切るか、このまま停止してください。",
    tr_done_finish_title: "遊び終わりましたか？",
    tr_done_finish_sub: "先に Portal の<strong>電源長押し (~3秒) &rarr; 電源を切る</strong>で画面が消えてから、ホットスポットを停止してください。",
    tr_manage_apps: "アプリ管理（APK のインストール・起動・削除）",
    tr_uninstall_btn: "選択を削除",
    tr_clear_all_btn: "追加アプリをすべて削除",
    jit_ap_step1: "Portal で <strong>設定 &rarr; ネットワーク &rarr; インターネット接続を設定</strong> を開き、<strong><code>PortALL</code></strong> をタップしてください。",
    jit_ap_sub1: "「インターネットなし」と表示されて正常です。Portal の接続を待っています...",
    jit_s2_title: "接続完了！Jailbreak ページを開いてください",
    jit_s2_badge: "ステップ 2",
    jit_s2_steps: "<ol><li><strong>○ボタン</strong>でスタート画面（<em>PS ボタンを押してロック解除</em>）に戻ります。</li><li><strong>PS ボタン</strong>（または中央の <strong>PS アイコン</strong>）を押して Jailbreak ページを開きます。</li></ol>",
    jit_psn_summary: "Jailbreak ページが開かない場合",
    jit_psn_body: "すでに PSN にサインイン済みの場合は先にサインアウトするか（<strong>設定 &rarr; ユーザーとアカウント &rarr; サインアウト</strong>）、<strong>設定 &rarr; 法的通知 &rarr; その他のドキュメント</strong>を開いてください（QR コード画面では<strong>手動でサインイン</strong>を選択）。",
    jit_s3_title: "Jailbreak ページの準備完了！",
    jit_s3_badge: "ステップ 3",
    jit_s3_body: "Portal の <strong>Jailbreak</strong> ボタンを <strong>1回だけ</strong>タップし、そのまま触らずにお待ちください。",
    jit_s3_sub: "タップを待っています...",
    jit_s4_title: "Jailbreak 実行中（約 30 秒）",
    jit_s4_badge: "実行中",
    jit_s4_body: "タップを検知しました！接続完了まで Portal に触らずお待ちください。",
    ap_step_3: "<strong>Jailbreak を1回だけ</strong>タップして 20〜60 秒待ち、<em>\"Connected to PortALL\"</em> に変わるのを待ちます。",
    ap_safe_1: "Portal の Wi-Fi 設定で <strong><code>PortALL</code></strong> をそのままタップします（パスワード・プロキシ不要）。",
    ap_safe_2: "<strong>システムソフトウェアアップデート</strong>を実行し、ログに <code>Fetching info.json:</code> が出るのを待ちます。",
    ap_safe_3: "<code>6.0.0</code> を適用して再起動したら <strong>ホットスポット停止 / 完了</strong> を押します。",
    ap_see_box: "<strong>Portal 画面の見え方:</strong> 通常のサインイン画面の代わりに <strong>Jailbreak</strong> ボタンが表示されます。<strong>1回だけ</strong>タップして <em>\"Connected to PortALL\"</em> に変わるのを待ってください。",
    tr_active_title: "一時 Root セッション稼働中",
    tr_active_sub: "恒久的な変更はありません。下のボタンから APK の導入やアプリ起動ができます。",
    tr_stop_warn_head: "ホットスポット／プロキシを止める前の注意",
    tr_stop_warn_body: "PortALL を止める<strong>前に</strong> Portal の<strong>電源を長押し（約2〜3秒）&rarr; 電源を切る</strong>を選んでください。自宅 Wi-Fi に自動接続して <code>8.0.0+</code> を受信するのを防ぎます。",
    tr_install_btn: "APK を導入して起動",
    tr_refresh_btn: "導入済みアプリを更新",
    tr_launch_btn: "選択したアプリを起動",
    gate_lbl_model: "検出された Portal モデル",
    gate_lbl_bat: "バッテリー残量（60%以上必須）",
    gate_lbl_dry: "Q-HEN 事前チェック (Dry-Run)",
    gate_b1: "<strong>ここから先が恒久変更です:</strong> ブートローダーをアンロックし、Portal の全データを初期化します。",
    gate_b2: "<strong>電源に触れないでください:</strong> 自動で<strong>3回再起動</strong>（約3〜5分）し、Android リカバリが開きます。",
    gate_b3: "<strong>次の手順:</strong> PortALL の指示が出たら USB-C を接続して Android 15 を導入します。",
    gate_ack: "上記のモデルとバッテリーを確認し、恒久アンロックとデータ初期化を理解しました。",
    prev_banner: "プレビュー • 実行なし • 変更なし",
    prev_tab_safe: "6.0.0 安全更新 (4手順)",
    prev_tab_temp: "安全に試す (5手順)",
    prev_tab_unlock: "Android 15 導入 (6手順)",
    prev_prev: "← 前の手順",
    prev_next: "次の手順 →",
    prev_done: "完了（戻る）",
    prev_step_of: "手順 {i} / {n}",
    needs_list: "<li>初期16 GB Portal (<code>CFI-Y1000 / 1001 / 1016</code>) ファームウェア <strong>7.3.0以下</strong></li><li>永久アンロックには<strong>バッテリー60%以上</strong>が必要</li><li><strong>空き容量10 GB以上</strong>とAPモード対応Wi-Fi（または同一LANプロキシ）</li><li>Android 15導入・USBツール用の<strong>データ転送対応USB-Cケーブル</strong></li>",
  },
  es: {
    ui_simple: "Guiado",
    ui_advanced: "Avanzado",
    show_log: "Ver registro técnico",
    hide_log: "Ocultar registro",
    save_downloads: "Guardar en Descargas",
    subtitle: "Todo para tu PS Portal en un solo lugar.",
    welcome_title: "Bienvenido a PortALL",
    welcome_intro: "Prueba apps de streaming y emuladores de forma segura en tu PlayStation Portal, o instala <strong>Android 15</strong> completo paso a paso con controles de seguridad.",
    welcome_continue: "Entiendo, continuar →",
    welcome_return: "← Volver al inicio",
    route_title: "Elige cómo quieres empezar",
    route_sub: "Puedes cambiar entre Guiado y Avanzado en cualquier momento arriba a la derecha.",
    route_guided_title: "Modo guiado",
    route_guided_desc: "Te guía paso a paso, comprueba tu Portal primero y sigue el orden Vista previa → Preparar → Empezar.",
    route_adv_title: "Panel avanzado",
    route_adv_desc: "Omite la guía y abre los 8 modos y herramientas con comprobaciones completas, <code>qRemoteLan</code>, Widevine L3 y registros en vivo.",
    badge_rec: "Recomendado",
    badge_power: "Avanzados",
    btn_back: "← Atrás",
    menu_welcome: "Bienvenida y aviso",
    menu_feedback: "Comentarios / Issues",
    menu_reset_ui: "Restablecer bienvenida y UI",
    g_your_setup: "Tu configuración",
    g_click_back: "Haz clic en cualquier paso completado para volver.",
    g_s1_lbl: "1. Modelo",
    g_s2_lbl: "2. Versión",
    g_s3_lbl: "3. Ruta",
    g_s4_lbl: "4. Vista previa / Preparar / Empezar",
    g_choose_model: "Elegir modelo",
    g_choose_ver: "Elegir versión",
    g_choose_path: "Elegir ruta",
    g_wait_1: "Esperando paso 1",
    g_wait_2: "Esperando paso 2",
    g_active: "Paso actual",
    g_next: "Siguiente",
    g_what_need: "Qué necesitas",
    g_show_all: "Ver todos los modos",
    g_hide_all: "Ocultar todos los modos",
    g_m16: "Original 16 GB",
    g_m128: "Nuevo 128 GB",
    g_munsure: "No sé dónde mirarlo",
    g_vlt6: "Inferior a 6.0.0",
    g_v673: "6.0.0 a 7.3.0",
    g_v800: "8.0.0 o superior",
    g_va15: "Ya en Android 15",
    g_ptemp: "Probar apps seguro (Temporal)",
    g_punlock: "Instalar Android 15 (Permanente)",
    g_psafe: "Actualizar a 6.0.0",
    g_pa15: "Herramientas Android 15",
    g_supported: "Compatible",
    g_unsupported: "No compatible",
    g_tested: "Probado",
    g_untested: "Sin probar",
    g_update_first: "Actualizar primero",
    g_usb_tools: "Herramientas USB",
    g_permanent: "Permanente",
    g_needed: "Falta preparar",
    g_ready: "Listo",
    g_q1_title: "Paso 1: ¿Qué PlayStation Portal tienes?",
    g_q1_sub: "Mira el código impreso en la parte trasera de tu Portal o en la caja.",
    g_q1_unsure_desc: "Ver diagrama de dónde encontrar el modelo.",
    g_stop_128_title: "Detente aquí: los modelos de 128 GB no son compatibles",
    g_stop_128_head: "No intentes desbloquear una Portal de 128 GB",
    g_stop_128_body: "<code>CFI-Y2100</code>, <code>CFI-Y2105</code> y <code>CFIJ-18100</code> usan hardware distinto y quedarán inservibles. PortALL los bloquea automáticamente en el paso 7.",
    g_model_help_title: "Dónde encontrar el número de modelo",
    g_model_help_sub: "Da la vuelta a tu Portal y mira la etiqueta inferior trasera (o la caja).",
    g_mine_16gb: "La mía es Original 16 GB →",
    g_q2_title: "Paso 2: ¿Qué versión de sistema tiene tu Portal?",
    g_q2_sub: "En la Portal ve a <strong>Ajustes &rarr; Sistema &rarr; Software del sistema &rarr; Información del dispositivo</strong> (mira <strong>Software del sistema</strong> arriba a la derecha).",
    g_q2_off_head: "Antes de encender una Portal apagada:",
    g_q2_off_body: "Si tiene tu Wi-Fi guardado, <strong>apaga primero tu router/Wi-Fi</strong> (o aléjate fuera de alcance) antes de encenderla y olvida todas las redes para evitar que Sony actualice a <code>8.0.0+</code>.",
    g_how_check: "¿Cómo lo compruebo?",
    g_vlt6_desc: "Unidad de fábrica. Usa primero la actualización segura a 6.0.0.",
    g_v673_desc: "Funciona con prueba temporal y con Android 15 permanente.",
    g_v800_desc: "Parcheado por Sony en la versión 8.0.0.",
    g_va15_desc: "Ir directo a apps USB, actualizaciones, Play Protect y espacio extra.",
    g_ver_help_title: "Cómo ver la versión en tu Portal",
    g_ver_help_sub: "Sigue estos 4 toques en la pantalla de tu Portal:",
    g_ver_help_done: "Listo, elegir mi versión →",
    g_stop_800_title: "Detente aquí: la versión 8.0.0+ no es compatible",
    g_stop_800_head: "Sony parcheó el exploit en 8.0.0",
    g_stop_800_body: "PortALL requiere <strong>7.3.0 o anterior</strong>. Mantén la Portal sin conexión por si sale un exploit futuro.",
    g_q3_title: "Paso 3: Elige tu ruta",
    g_q3_sub: "Recomendamos probar primero el modo temporal (sin riesgo) o saltar directo a Android 15 permanente.",
    g_ptemp_desc: "Cero riesgo de brick. Prueba apps ahora y al reiniciar vuelve a Sony.",
    g_skip_perm: "Saltar temporal → Android 15",
    g_punlock_desc: "Desbloquea el bootloader e instala Android 15 permanente con comprobación automática de modelo y batería.",
    g_a15_ready_title: "Herramientas de Android 15 listas abajo",
    g_a15_ready_sub: "Elige cualquier herramienta USB debajo.",
    g_a15_usb_head: "Cuidado antes de conectar USB-C",
    g_a15_usb_body: "En Ajustes rápidos cambia <strong>USB Hub &rarr; USB-C</strong> (y vuelve a <strong>DualSense</strong> al terminar).",
    g_preview: "Vista previa",
    g_prepare: "Preparar",
    g_start: "Empezar",
    g_optional: "Opcional",
    g_onetime: "Instalación única",
    g_offline_files: "Archivos offline",
    g_offline_files_sub: "Sony 8.0.0 + Android 15",
    g_cfg_begin: "Configurar e iniciar",
    g_finish_prep_first: "Completa el Paso 2 Preparar primero",
    g_preview_steps: "Ver pasos",
    g_preview_while_dl: "Consejo: Buen momento para abrir <strong>Ver pasos</strong> arriba mientras se descargan los archivos (la descarga sigue en segundo plano).",
    g_continue: "Continuar →",
    g_switch_path: "← Cambiar ruta",
    g_follow_3: "Sigue estos 3 pasos en orden: Vista previa, Preparar y Empezar.",
    g_net_linux: "PC Linux capaz de crear su propio punto Wi-Fi offline (lo más seguro), o misma red con proxy.",
    g_net_win: "PC Windows con Wi-Fi para el hotspot offline de PortALL (lo más seguro), o mismo router con proxy.",
    g_net_mac: "Mac en la misma red Wi-Fi/LAN que tu Portal.",
    g_need_portal: "Tu PlayStation Portal (o la caja).",
    g_need_power: "Tu Portal encendida.",
    g_need_16gb: "Tu Portal 16 GB en <strong>6.0.0 a 7.3.0</strong>.",
    g_need_200mb: "~200 MB libres en disco.",
    g_need_bat60: "Al menos <strong>60% de batería</strong> en la Portal.",
    g_need_10gb: "<strong>~10 GB libres</strong> en este PC.",
    g_need_usbc: "Cable <strong>USB-C de datos</strong>.",
    g_need_safe_linux: "Internet en este PC (Ethernet + hotspot Wi-Fi es lo más seguro, o misma red con proxy).",
    g_need_safe_other: "Internet en este PC en la misma red que tu Portal.",
    g_need_usbhub: "Ajustes rápidos <strong>USB Hub &rarr; USB-C</strong> + Depuración USB activa.",
    return_session: "Volver a la sesión activa →",
    what_you_need: "Qué necesitas:",
    sys_checks: "Comprobaciones y preparación",
    btn_setup: "1. Configuración inicial Linux (~1–2m)",
    btn_setup_ready: "✓ 1. Linux listo",
    btn_setup_wsl: "1. Configuración inicial WSL2 (~1–2m)",
    btn_setup_wsl_ready: "✓ 1. WSL2 listo",
    btn_setup_native: "1. Configuración inicial (~30s)",
    btn_setup_native_ready: "✓ 1. Platform-Tools listo",
    btn_cache: "2. Preparar caché offline (~3–6m)",
    btn_cache_ready: "✓ 2. Caché offline lista",
    btn_update_upstream: "Actualizar repositorios",
    btn_updated_short: "Actualizado",
    btn_backup_zip: "Respaldar 8.0.0.zip",
    btn_backed_up_short: "Respaldado",
    btn_refresh: "Actualizar estado",
    btn_checked_short: "Verificado",
    cancel: "Cancelar",
    sec_modes: "Modos",
    sec_modes_sub: "Para Portal con firmware oficial (≤7.3.0)",
    m_safe_title: "Actualización segura a 6.0.0",
    m_safe_desc: "Para Portal de fábrica inferior a 6.0.0. Limita la actualización a 6.0.0 y bloquea 8.0.0+. Omítelo si ya tienes 6.0.0–7.3.0.",
    m_safe_btn: "Configurar actualización segura →",
    m_temp_title: "Root temporal",
    m_temp_desc: "Root solo en RAM en 6.0.0–7.3.0 vía Wi-Fi offline con instalador de APKs y qRemoteLan. Se revierte al reiniciar.",
    m_temp_btn: "Configurar root temporal →",
    m_unlock_title: "Desbloqueo permanente",
    m_unlock_desc: "Desbloquea el bootloader en 6.0.0–7.3.0 e instala Android 15 con descifrado offline y control de seguridad obligatorio.",
    m_unlock_btn: "Configurar desbloqueo permanente →",
    sec_tools: "Herramientas Android 15",
    sec_tools_sub: "Utilidades USB solo para Portal desbloqueada",
    t_apps_title: "Instalar aplicaciones",
    t_apps_desc: "Instala apps gratuitas de Remote Play, F-Droid o APKs locales por USB con control de espacio.",
    t_apps_btn: "Elegir apps para instalar →",
    t_upd_title: "Actualizar Android 15",
    t_upd_desc: "Actualiza una instalación GSI de Android 15 por Fastbootd rápido u OTA sin borrar tus datos.",
    t_upd_btn: "Configurar actualización →",
    t_stock_title: "Volver al firmware oficial",
    t_stock_desc: "Reconstruye e instala Sony 8.0.0 oficial manteniendo el recovery de Q-HEN intacto.",
    t_stock_btn: "Configurar restauración →",
    t_pp_title: "Certificación Play Protect",
    t_pp_desc: "Lee tu GSF ID para certificar Google Play en compilaciones GMS y actualiza la caché de GMS.",
    t_pp_btn: "Certificar Play Protect →",
    t_extra_title: "Almacenamiento extra",
    t_extra_desc: "Crea o elimina una partición opcional de ~2.5 GB en /sdcard/Extra usando fastbootd.",
    t_extra_btn: "Gestionar almacenamiento extra →",
    credits_summary: "Créditos y proyectos originales (todo se descarga directo de sus autores)",
    back_home: "← Volver al inicio",
    apps_sub: "Las descargas provienen directamente de las páginas oficiales de cada autor.",
    refresh_sizes: "Actualizar tamaños",
    cache_checked: "Descargar seleccionadas",
    live_log: "Registro en vivo",
    copy_log: "Copiar log",
    save_log: "Guardar log",
    disclaimer: "<strong>Aviso:</strong> Herramienta comunitaria no oficial, sin relación con Sony o PlayStation. Desbloquear o flashear conlleva riesgo de pérdida de datos o brick (modelos de 128 GB no son compatibles). No se incluyen firmwares de Sony ni APKs de pago. Lo marcado <strong>Untested</strong> aún no se verificó por completo en hardware real.",
    g_help_model: "¿No estás seguro? Ayúdame a ver mi modelo (diagrama)",
    g_help_ver: "¿No estás seguro? Ayúdame a ver mi versión (diagrama)",
    g_a15_pick_short: "Elige una herramienta USB abajo:",
    g_a15_apps_short: "Instala apps gratuitas y emuladores por USB-C.",
    g_a15_upd_short: "Actualiza Android 15 sin perder tus apps ni datos.",
    g_a15_stock_short: "Vuelve a Sony 8.0.0 manteniendo el recovery.",
    g_a15_pp_short: "Corrige el aviso de Google Play no certificado.",
    g_a15_extra_short: "Añade o quita ~2.5 GB extra (/sdcard/Extra).",
    cfg_starter_app: "App inicial recomendada (Opcional)",
    cfg_free_apps_opt: "Apps gratuitas y libres (Opcional)",
    cfg_free_apps: "Apps gratuitas y libres",
    cfg_more_apps: "Mostrar {n} apps gratuitas más y .apk local",
    cfg_no_app_hint: "Sin apps marcadas: Root Temporal igual activará ADB root inalámbrico y podrás instalar apps en la siguiente pantalla.",
    cfg_hotspot_linux: "Usando Hotspot Wi-Fi sin conexión",
    cfg_hotspot_win: "Usando Hotspot de Windows sin conexión",
    cfg_hotspot_sub: "100% sin internet y más seguro (pausa temporalmente el Wi-Fi de este PC hasta pulsar Detener Hotspot)",
    cfg_hotspot_sub_win: "100% sin internet para tu Portal (este PC mantiene su conexión Wi-Fi o Ethernet)",
    cfg_proxy_using: "Usando Proxy HTTP LAN",
    cfg_proxy_sub: "Alternativa por tu router (requiere proxy manual en la Portal)",
    cfg_use_proxy: "Usar Proxy LAN en su lugar",
    cfg_use_hotspot: "Volver al Hotspot sin conexión",
    cfg_extra_notes: "Mostrar notas adicionales y detalles de seguridad",
    cfg_watch_out: "Cuidado: Aquí es donde la gente suele equivocarse",
    cfg_watch_out_2: "Cuidado: Dos puntos donde la gente suele equivocarse",
    cfg_tr_ap_1: "Toca <strong><code>PortALL</code></strong> directamente en la lista Wi-Fi de tu Portal (sin contraseña, sin proxy y sin escribir nada manualmente).",
    cfg_tr_ap_2: "Toca <strong>Jailbreak</strong> solo <strong>UNA VEZ</strong> y espera ~20-60s. Al terminar, apaga la Portal (<strong>Power ~3s &rarr; Apagar</strong>) <strong>antes</strong> de detener el Hotspot.",
    cfg_tr_px_1: "En Wi-Fi de la Portal, baja hasta el <strong>final</strong> y toca <strong>Configurar manualmente</strong> (no toques el nombre del Wi-Fi directamente).",
    cfg_tr_px_2: "Al terminar, apaga la Portal (<strong>Power ~3s &rarr; Apagar</strong>) <strong>antes</strong> de detener el Hotspot / Proxy.",
    cfg_ul_16gb: "Solo Portal original de <strong>16 GB</strong> en <strong>7.3.0 o anterior</strong> (128 GB se bloquea automáticamente en el Paso 7).",
    cfg_ul_ap: "Conéctate directo a <strong><code>PortALL</code></strong> (sin contraseña ni proxy) y toca <strong>Jailbreak</strong> solo <strong>UNA VEZ</strong>.",
    cfg_ul_px: "Baja al <strong>final</strong> del Wi-Fi, usa <strong>Configurar manualmente</strong> con el Proxy y toca <strong>Jailbreak</strong> solo <strong>UNA VEZ</strong>.",
    cfg_ul_bat: "Mantén la batería <strong>&ge;60%</strong> y <strong>no toques Power</strong> durante los 3 reinicios automáticos.",
    cfg_ul_rec: "Para entrar en Recovery, <strong>desconecta el USB-C primero</strong>, mantén <strong>Volumen Arriba + Power</strong> y luego reconecta el USB-C.",
    cfg_start_temp: "Iniciar Root Temporal →",
    cfg_start_unlock: "Iniciar Desbloqueo Permanente →",
    cfg_start_safe_proxy: "Iniciar Proxy seguro 6.0.0 →",
    cfg_start_safe_ap: "Iniciar Hotspot seguro 6.0.0 →",
    cfg_start_usb_apps: "Instalar apps seleccionadas por USB →",
    gate_title: "Paso 7 Puerta de Seguridad: Verifica antes de desbloquear",
    gate_no_changes: "Aún sin cambios",
    gate_cancel: "Cancelar con seguridad (Sin cambios)",
    gate_proceed: "Continuar con el desbloqueo permanente",
    back_setup: "← Volver al asistente",
    g_q3_reassure: "El Root Temporal desaparece por completo al reiniciar. Android 15 desbloquea el bootloader permanentemente.",
    cfg_add_apk: "Añadir .apk…",
    cfg_cache_btn: "Guardar",
    cfg_cached_btn: "Guardado",
    cfg_safe_ap: "Usando Hotspot Wi-Fi en línea",
    cfg_safe_ap_sub: "Más seguro (requiere Ethernet + Wi-Fi)",
    cfg_safe_px: "Usando Proxy HTTP LAN",
    cfg_safe_px_sub: "Funciona con un solo Wi-Fi (configura proxy en la Portal)",
    cfg_use_safe_ap: "Cambiar a Hotspot en línea",
    cfg_safe_watch: "Nunca toques <strong>Descargar</strong> en la Portal hasta que PortALL muestre <code>Fetching info.json:</code>. Nunca conectes una Portal <code>&lt;6.0.0</code> directo al Wi-Fi sin proxy o Sony actualizará a <code>8.0.0+</code>.",
    sess_what_see: "Lo que deberías ver:",
    btn_try_again: "Intentar de nuevo →",
    btn_report_gh: "Reportar éxito en GitHub ↗",
    btn_stop_ap: "Detener Hotspot / Cancelar",
    btn_stop_px: "Detener Proxy / Cancelar",
    btn_stop_ap_done: "Detener Hotspot / Listo",
    btn_stop_px_done: "Detener Proxy / Listo",
    st_idle: "Inactivo",
    st_running: "Trabajando...",
    st_waiting_portal: "Esperando a la Portal",
    st_confirm_unlock: "Pausado en Puerta de Seguridad",
    st_temp_root: "Root Temporal Activo",
    st_waiting_sideload: "Esperando Recovery USB",
    st_play_protect: "Esperando registro de Google",
    st_done: "Completado",
    st_stopped: "Detenido",
    st_error: "Detenido (Error)",
    px_title: "Conecta tu Portal con Configurar manualmente",
    px_saved: "Se guarda al reiniciar",
    px_badge_win_hs: "100% Sin conexión (Aislado)",
    px_sub: "En tu Portal: <strong>Ajustes &rarr; Red &rarr; Configurar conexión a Internet &rarr; baja al final &rarr; Configurar manualmente</strong>.",
    px_ssid_lbl: "SSID",
    px_pwd_only_lbl: "Contraseña",
    px_addr_only_lbl: "Dirección",
    px_sec_lbl: "Método de seguridad",
    px_ip_lbl: "Ajustes de dirección IP",
    px_ip_def: "Automático (por defecto)",
    px_pwd_lbl: "Contraseña e IP / DNS",
    px_srv_lbl: "Servidor Proxy",
    px_addr_lbl: "Dirección Proxy",
    px_port_lbl: "Número de puerto",
    px_extra_lbl: "Red oculta y MAC aleatoria",
    px_extra_def: "Dejar por defecto (ON / OFF)",
    px_finish_line: "Luego: cierra el teclado &rarr; baja &rarr; toca <strong>Conectar</strong>.",
    px_portal_order: "Pon <strong>Método de seguridad &rarr; WPA-Personal/WPA2-Personal</strong> y <strong>Servidor proxy &rarr; Usar</strong> (deja IP, Red oculta y MAC por defecto), cierra el teclado, baja y toca <strong>Conectar</strong>.",
    px_tap_warn: "<strong>Consejo:</strong> No toques el nombre Wi-Fi directamente en la lista. Baja siempre hasta el final y usa <strong>Configurar manualmente</strong> para guardar el proxy.",
    ap_title: "Conecta tu PlayStation Portal a este Hotspot",
    ap_badge_off: "100% Sin conexión • Sin contraseña",
    ap_badge_safe: "Proxy seguro 6.0.0 • Sin contraseña",
    ap_ssid_lbl: "Nombre Wi-Fi (SSID)",
    ap_pass_lbl: "Contraseña",
    ap_pass_val: "Ninguna (Red abierta)",
    ap_proxy_lbl: "Ajustes de Proxy",
    ap_proxy_val: "Ninguno (solo tócalo)",
    ap_step_1: "En tu Portal: abre <strong>Ajustes &rarr; Red &rarr; Configurar conexión a Internet</strong> y toca <strong><code>PortALL</code></strong> (<em>\"Sin internet\"</em> es normal).",
    ap_step_2: "Pulsa <strong>Círculo (&cir;)</strong> para volver a la pantalla inicial, luego pulsa el <strong>botón PS</strong> (o el icono PS en el centro) &rarr; <strong>Iniciar sesión manualmente</strong> (si ya tenías sesión de PSN iniciada, cierra sesión primero o abre <em>Ajustes &rarr; Avisos legales &rarr; Otros documentos</em>).",
    cfg_start_hotspot: "Iniciar Hotspot sin conexión →",
    cfg_wifi_drop_pill: "Pausa el Wi-Fi de este PC mientras corre · se restaura al detener",
    cfg_ul_jit_pre: "Carga tu Portal al <strong>60% o más</strong> y ten cerca un <strong>cable USB-C de datos</strong>. PortALL hará una pausa de verificación automática antes de cualquier cambio permanente.",
    modal_hs_title: "¿Iniciar Hotspot Wi-Fi Offline?",
    modal_hs_body: "Al iniciar el hotspot <strong><code>PortALL</code></strong> se pausará temporalmente el Wi-Fi normal de este PC. Tu Wi-Fi volverá a conectarse automáticamente al detenerlo.",
    modal_hs_win_body: "Se iniciará el hotspot de Windows <strong><code>PortALL</code></strong> (100% sin conexión, internet compartido desactivado). Si usas una VPN como <strong>Tailscale</strong>, páusala primero para que tu Portal reciba una IP local.",
    modal_stop_title: "Espera: ¿Apagaste tu Portal?",
    modal_stop_body: "Si detienes el hotspot con el Portal encendido, podría reconectarse a tu Wi-Fi de casa y descargar Sony <code>8.0.0+</code>. Apaga tu Portal primero (mantén <strong>Power ~3s &rarr; Apagar</strong> y espera a que la pantalla se apague).",
    modal_keep_running: "Seguir activo",
    modal_stop_anyway: "Detener de todos modos",
    btn_stop_safe_now: "Detener Hotspot y Restaurar Wi-Fi",
    btn_stop_hs_safe_win: "Detener Hotspot",
    portal_off_safe: "✓ Portal desconectado (ya puedes detener el hotspot con seguridad).",
    portal_still_on: "El Portal sigue conectado al Wi-Fi PortALL. Apágalo primero o detén el hotspot de todos modos.",
    tr_done_finish_title: "¿Terminaste de jugar?",
    tr_done_finish_sub: "Mantén <strong>Power (~3s) &rarr; Apagar</strong> en tu Portal primero, espera a que la pantalla se apague y luego detén el hotspot.",
    tr_manage_apps: "Gestionar apps (Instalar, abrir o desinstalar APKs)",
    tr_uninstall_btn: "Desinstalar",
    tr_clear_all_btn: "Eliminar todas las apps",
    jit_ap_step1: "En tu Portal: abre <strong>Ajustes &rarr; Red &rarr; Configurar conexión a Internet</strong> y toca <strong><code>PortALL</code></strong>.",
    jit_ap_sub1: "Que diga \"Sin internet\" es completamente normal. Esperando a tu Portal...",
    jit_s2_title: "¡Portal conectado! Abre la página de Jailbreak",
    jit_s2_badge: "Paso 2",
    jit_s2_steps: "<ol><li>Pulsa <strong>Círculo (&cir;)</strong> para volver a la pantalla de inicio (<em>\"Para desbloquear, pulsa el botón PS\"</em>).</li><li>Pulsa el <strong>botón PS</strong> (o toca el <strong>icono PS</strong> en el centro) para abrir la página de Jailbreak.</li></ol>",
    jit_psn_summary: "¿No se abrió la página de Jailbreak?",
    jit_psn_body: "Si ya habías iniciado sesión en PSN, cierra sesión primero (<strong>Ajustes &rarr; Usuarios y cuentas &rarr; Cerrar sesión</strong>), abre <strong>Ajustes &rarr; Avisos legales &rarr; Otros documentos</strong>, o toca <strong>Iniciar sesión manualmente</strong> si aparece un QR.",
    jit_s3_title: "¡Página de Jailbreak lista!",
    jit_s3_badge: "Paso 3",
    jit_s3_body: "Toca el botón <strong>Jailbreak</strong> <strong>UNA SOLA VEZ</strong> en tu Portal y no toques nada más.",
    jit_s3_sub: "Esperando tu toque...",
    jit_s4_title: "Ejecutando Jailbreak (~30 seg)",
    jit_s4_badge: "En curso",
    jit_s4_body: "¡Toque detectado! No toques el Portal mientras PortALL termina de conectar.",
    ap_step_3: "Toca <strong>Jailbreak UNA VEZ</strong> y espera ~20-60s hasta ver <em>\"Connected to PortALL\"</em>.",
    ap_safe_1: "En tu Portal: abre Wi-Fi y toca <strong><code>PortALL</code></strong> directamente (sin contraseña ni proxy).",
    ap_safe_2: "Abre <strong>Actualización del software</strong> y espera hasta ver <code>Fetching info.json:</code>.",
    ap_safe_3: "Descarga, instala y reinicia en <code>6.0.0</code>, luego pulsa <strong>Detener Hotspot / Listo</strong>.",
    ap_see_box: "<strong>Lo que verás en la Portal:</strong> En lugar de la pantalla de Sony aparecerá el botón <strong>Jailbreak</strong>. Tócalo <strong>UNA VEZ</strong> y espera a que cambie a <em>\"Connected to PortALL\"</em>.",
    tr_active_title: "Sesión de Root Temporal Activa",
    tr_active_sub: "Sin cambios permanentes. Instala más APKs o cambia de app abajo.",
    tr_stop_warn_head: "Cuidado antes de detener el Hotspot / Proxy",
    tr_stop_warn_body: "Mantén <strong>Power (~2–3s) &rarr; Apagar</strong> en tu Portal <strong>PRIMERO</strong> antes de detener PortALL, para evitar que se reconecte a tu Wi-Fi y descargue <code>8.0.0+</code>.",
    tr_install_btn: "Instalar y abrir APK",
    tr_refresh_btn: "Actualizar lista de apps",
    tr_launch_btn: "Abrir app seleccionada",
    gate_lbl_model: "Modelo detectado",
    gate_lbl_bat: "Batería (Mínimo ≥60%)",
    gate_lbl_dry: "Prueba segura Q-HEN (Dry-Run)",
    gate_b1: "<strong>Punto sin retorno:</strong> Desbloquea el bootloader permanentemente y borra los datos de la Portal.",
    gate_b2: "<strong>No toques Power:</strong> La Portal se reiniciará <strong>3 veces</strong> sola (~3–5 min) hasta abrir Android Recovery.",
    gate_b3: "<strong>Siguiente paso:</strong> Espera a que PortALL te indique conectar el cable USB-C.",
    gate_ack: "Verifiqué el modelo y la batería arriba, y entiendo que esto desbloquea y borra la Portal.",
    prev_banner: "Vista previa • Nada en ejecución • Sin cambios",
    prev_tab_safe: "Actualizar a 6.0.0 (4 pasos)",
    prev_tab_temp: "Probar apps (5 pasos)",
    prev_tab_unlock: "Instalar Android 15 (6 pasos)",
    prev_prev: "← Paso anterior",
    prev_next: "Siguiente paso →",
    prev_done: "Listo (Volver)",
    prev_step_of: "Paso {i} de {n}",
    needs_list: "<li>Portal original de 16 GB (<code>CFI-Y1000 / 1001 / 1016</code>) en firmware <strong>7.3.0 o anterior</strong></li><li>Al menos <strong>60% de batería</strong> para el desbloqueo permanente</li><li><strong>~10 GB libres en disco</strong> y Wi-Fi con modo AP (o Proxy HTTP en la misma red)</li><li>Cable <strong>USB-C de datos</strong> para sideload y herramientas Android 15</li>",
  },
  fr: {
    ui_simple: "Guidé",
    ui_advanced: "Avancé",
    show_log: "Afficher le journal technique",
    hide_log: "Masquer le journal",
    save_downloads: "Enregistrer dans Téléchargements",
    subtitle: "Tout pour votre PS Portal au même endroit.",
    welcome_title: "Bienvenue sur PortALL",
    welcome_intro: "Testez sans risque des apps de streaming et émulateurs sur votre PlayStation Portal, ou installez <strong>Android 15</strong> complet étape par étape avec garde-fous.",
    welcome_continue: "J'ai compris, continuer →",
    welcome_return: "← Retour à l'accueil",
    route_title: "Choisissez comment commencer",
    route_sub: "Vous pouvez basculer entre Guidé et Avancé à tout moment en haut à droite.",
    route_guided_title: "Mode guidé",
    route_guided_desc: "Vérifie votre Portal étape par étape et suit un parcours clair Aperçu → Préparer → Démarrer.",
    route_adv_title: "Tableau avancé",
    route_adv_desc: "Affiche directement les 8 outils avec vérifications complètes, <code>qRemoteLan</code>, Widevine L3 et journaux en direct.",
    badge_rec: "Recommandé",
    badge_power: "Experts",
    btn_back: "← Retour",
    menu_welcome: "Accueil et avertissement",
    menu_feedback: "Retours / Issues",
    menu_reset_ui: "Réinitialiser l'accueil et l'UI",
    g_your_setup: "Votre parcours",
    g_click_back: "Cliquez sur une étape terminée pour revenir en arrière.",
    g_s1_lbl: "1. Modèle",
    g_s2_lbl: "2. Firmware",
    g_s3_lbl: "3. Choix",
    g_s4_lbl: "4. Aperçu / Préparer / Démarrer",
    g_choose_model: "Choisir le modèle",
    g_choose_ver: "Choisir la version",
    g_choose_path: "Choisir l'option",
    g_wait_1: "En attente étape 1",
    g_wait_2: "En attente étape 2",
    g_active: "Étape active",
    g_next: "Suivant",
    g_what_need: "Ce qu'il faut",
    g_show_all: "Voir tous les modes",
    g_hide_all: "Masquer la grille",
    g_m16: "Originale 16 Go",
    g_m128: "Nouvelle 128 Go",
    g_munsure: "Où trouver le modèle ?",
    g_vlt6: "Inférieure à 6.0.0",
    g_v673: "6.0.0 à 7.3.0",
    g_v800: "8.0.0 ou plus",
    g_va15: "Déjà sous Android 15",
    g_ptemp: "Essayer sans risque (Temporaire)",
    g_punlock: "Installer Android 15 (Permanent)",
    g_psafe: "Mise à jour 6.0.0",
    g_pa15: "Outils Android 15",
    g_supported: "Compatible",
    g_unsupported: "Incompatible",
    g_tested: "Testé",
    g_untested: "Non testé",
    g_update_first: "Mettre à jour d'abord",
    g_usb_tools: "Outils USB",
    g_permanent: "Permanent",
    g_needed: "Requis",
    g_ready: "Prêt",
    g_q1_title: "Étape 1 : Quelle PlayStation Portal avez-vous ?",
    g_q1_sub: "Vérifiez le code imprimé au dos de votre Portal ou sur la boîte.",
    g_q1_unsure_desc: "Afficher le schéma de l'emplacement du modèle.",
    g_stop_128_title: "Arrêt : les modèles 128 Go ne sont pas compatibles",
    g_stop_128_head: "Ne tentez pas de déverrouiller une Portal 128 Go",
    g_stop_128_body: "Les modèles <code>CFI-Y2100</code>, <code>CFI-Y2105</code> et <code>CFIJ-18100</code> ont un matériel différent et seront brickés. PortALL les bloque automatiquement à l'étape 7.",
    g_model_help_title: "Où trouver le numéro de modèle",
    g_model_help_sub: "Retournez votre Portal et regardez l'étiquette en bas au dos (ou la boîte).",
    g_mine_16gb: "J'ai une Originale 16 Go →",
    g_q2_title: "Étape 2 : Quelle version système est installée ?",
    g_q2_sub: "Sur la Portal : <strong>Paramètres &rarr; Système &rarr; Logiciel système &rarr; Informations sur le périphérique</strong> (regardez <strong>Logiciel système</strong> en haut à droite).",
    g_q2_off_head: "Avant d'allumer une Portal éteinte :",
    g_q2_off_body: "Si votre Wi-Fi y est enregistré, <strong>coupez d'abord votre routeur/Wi-Fi</strong> (ou éloignez-vous hors de portée) avant de l'allumer, puis oubliez les réseaux Wi-Fi pour éviter une mise à jour vers <code>8.0.0+</code>.",
    g_how_check: "Comment vérifier ?",
    g_vlt6_desc: "Console d'usine. Passe d'abord en 6.0.0 en toute sécurité.",
    g_v673_desc: "Compatible essai temporaire et Android 15 permanent.",
    g_v800_desc: "Corrigé par Sony dans la version 8.0.0.",
    g_va15_desc: "Accès direct aux outils USB Android 15.",
    g_ver_help_title: "Comment vérifier la version",
    g_ver_help_sub: "Suivez ces 4 étapes sur l'écran de votre Portal :",
    g_ver_help_done: "Compris, choisir ma version →",
    g_stop_800_title: "Arrêt : la version 8.0.0+ n'est pas compatible",
    g_stop_800_head: "Sony a corrigé la faille en 8.0.0",
    g_stop_800_body: "PortALL nécessite <strong>7.3.0 ou antérieure</strong>. Gardez votre Portal hors-ligne au cas où une future faille sortirait.",
    g_q3_title: "Étape 3 : Choisissez votre option",
    g_q3_sub: "Nous conseillons l'essai temporaire (sans risque), ou passez directement à Android 15 permanent.",
    g_ptemp_desc: "Zéro risque de brick. Testez vos apps maintenant ; un redémarrage remet Sony.",
    g_skip_perm: "Passer directement à Android 15 →",
    g_punlock_desc: "Déverrouille le bootloader et installe Android 15 avec vérifications automatiques modèle et batterie.",
    g_a15_ready_title: "Outils Android 15 affichés ci-dessous",
    g_a15_ready_sub: "Choisissez un outil USB ci-dessous.",
    g_a15_usb_head: "Attention avant de brancher en USB-C",
    g_a15_usb_body: "Passez la tuile <strong>USB Hub &rarr; USB-C</strong> (puis revenez sur <strong>DualSense</strong> après).",
    g_preview: "Aperçu",
    g_prepare: "Préparer",
    g_start: "Démarrer",
    g_optional: "Optionnel",
    g_onetime: "Installation unique",
    g_offline_files: "Fichiers hors-ligne",
    g_offline_files_sub: "Sony 8.0.0 + Android 15",
    g_cfg_begin: "Configurer et lancer",
    g_finish_prep_first: "Terminez d'abord l'étape 2 Préparer",
    g_preview_steps: "Aperçu des étapes",
    g_preview_while_dl: "Astuce : Profitez du téléchargement pour consulter <strong>Aperçu des étapes</strong> ci-dessus (le téléchargement continue en arrière-plan).",
    g_continue: "Continuer →",
    g_switch_path: "← Changer d'option",
    g_follow_3: "Suivez ces 3 étapes dans l'ordre : Aperçu, Préparer, puis Démarrer.",
    g_net_linux: "PC Linux pouvant créer son propre point d'accès Wi-Fi hors-ligne (le plus sûr), ou même réseau via proxy.",
    g_net_win: "PC Windows avec Wi-Fi pour le hotspot hors-ligne PortALL (le plus sûr), ou même routeur via proxy.",
    g_net_mac: "Mac sur le même réseau Wi-Fi/LAN que votre Portal.",
    g_need_portal: "Votre PlayStation Portal (ou sa boîte).",
    g_need_power: "Votre Portal allumée.",
    g_need_16gb: "Votre Portal 16 Go en <strong>6.0.0 à 7.3.0</strong>.",
    g_need_200mb: "~200 Mo d'espace libre.",
    g_need_bat60: "Au moins <strong>60% de batterie</strong> sur la Portal.",
    g_need_10gb: "<strong>~10 Go d'espace libre</strong> sur ce PC.",
    g_need_usbc: "Câble <strong>USB-C de données</strong>.",
    g_need_safe_linux: "Internet sur ce PC (Ethernet + hotspot Wi-Fi est le plus sûr, ou même réseau via proxy).",
    g_need_safe_other: "Internet sur ce PC sur le même réseau que votre Portal.",
    g_need_usbhub: "Tuile rapide <strong>USB Hub &rarr; USB-C</strong> + Débogage USB activé.",
    return_session: "Revenir à la session active →",
    what_you_need: "Prérequis :",
    sys_checks: "Vérifications et préparation",
    btn_setup: "1. Installation Linux (~1–2m)",
    btn_setup_ready: "✓ 1. Linux prêt",
    btn_setup_wsl: "1. Installation WSL2 (~1–2m)",
    btn_setup_wsl_ready: "✓ 1. WSL2 prêt",
    btn_setup_native: "1. Installation initiale (~30s)",
    btn_setup_native_ready: "✓ 1. Platform-Tools prêt",
    btn_cache: "2. Préparer le cache hors-ligne (~3–6m)",
    btn_cache_ready: "✓ 2. Cache hors-ligne prêt",
    btn_update_upstream: "Mettre à jour Q-HEN",
    btn_updated_short: "À jour",
    btn_backup_zip: "Sauvegarder 8.0.0.zip",
    btn_backed_up_short: "Sauvegardé",
    btn_refresh: "Actualiser",
    btn_checked_short: "Vérifié",
    cancel: "Annuler",
    sec_modes: "Modes",
    sec_modes_sub: "Pour Portal sous firmware d'origine (≤7.3.0)",
    m_safe_title: "Mise à jour sûre vers 6.0.0",
    m_safe_desc: "Pour Portal d'usine < 6.0.0. Plafonne la mise à jour à 6.0.0 et bloque 8.0.0+. Ignorez si déjà en 6.0.0–7.3.0.",
    m_safe_btn: "Configurer la mise à jour →",
    m_temp_title: "Root temporaire",
    m_temp_desc: "Root en RAM sur 6.0.0–7.3.0 via Wi-Fi hors-ligne avec installation d'APK et qRemoteLan. Annulé au redémarrage.",
    m_temp_btn: "Configurer le root temporaire →",
    m_unlock_title: "Déverrouillage permanent",
    m_unlock_desc: "Déverrouille le bootloader sur 6.0.0–7.3.0 et installe Android 15 avec déchiffrement hors-ligne et garde-fou.",
    m_unlock_btn: "Configurer le déverrouillage →",
    sec_tools: "Outils Android 15",
    sec_tools_sub: "Utilitaires USB uniquement pour Portal déverrouillée",
    t_apps_title: "Installer des applications",
    t_apps_desc: "Installez des clients Remote Play gratuits, F-Droid ou vos APK locaux par USB avec suivi de l'espace.",
    t_apps_btn: "Choisir les applications →",
    t_upd_title: "Mettre à jour Android 15",
    t_upd_desc: "Met à jour un Android 15 GSI existant via Fastbootd rapide ou OTA complet sans effacer vos données.",
    t_upd_btn: "Configurer la mise à jour →",
    t_stock_title: "Revenir au firmware d'origine",
    t_stock_desc: "Reconstruit et installe Sony 8.0.0 signé tout en conservant le recovery Q-HEN.",
    t_stock_btn: "Configurer le retour stock →",
    t_pp_title: "Certification Play Protect",
    t_pp_desc: "Lit l'ID GSF pour certifier Google Play sur les builds GMS puis rafraîchit le cache GMS.",
    t_pp_btn: "Certifier Play Protect →",
    t_extra_title: "Stockage supplémentaire",
    t_extra_desc: "Crée ou supprime une partition /sdcard/Extra d'environ 2,5 Go via fastbootd.",
    t_extra_btn: "Gérer le stockage extra →",
    credits_summary: "Crédits et projets amont (tout est téléchargé directement chez les auteurs)",
    back_home: "← Retour à l'accueil",
    apps_sub: "Les fichiers sont téléchargés directement depuis la page officielle de chaque auteur.",
    refresh_sizes: "Actualiser les tailles",
    cache_checked: "Mettre en cache la sélection",
    live_log: "Journal en direct",
    copy_log: "Copier le log",
    save_log: "Enregistrer le log",
    disclaimer: "<strong>Avertissement :</strong> Outil communautaire non officiel, non affilié à Sony ou PlayStation. Déverrouiller ou flasher comporte des risques de perte de données ou de brick (les modèles 128 Go ne sont pas compatibles). Aucun firmware Sony ni APK payant n'est inclus. Les fonctions marquées <strong>Untested</strong> n'ont pas encore été vérifiées de bout en bout.",
    g_help_model: "Pas sûr ? Aidez-moi à vérifier mon modèle (schéma)",
    g_help_ver: "Pas sûr ? Aidez-moi à vérifier ma version (schéma)",
    g_a15_pick_short: "Choisissez un outil USB ci-dessous :",
    g_a15_apps_short: "Installez des apps libres et émulateurs en USB-C.",
    g_a15_upd_short: "Mettez à jour Android 15 sans perdre vos apps.",
    g_a15_stock_short: "Revenez en Sony 8.0.0 en gardant le recovery.",
    g_a15_pp_short: "Corrigez l'avertissement Google Play non certifié.",
    g_a15_extra_short: "Ajoutez ou supprimez ~2,5 Go bonus (/sdcard/Extra).",
    cfg_starter_app: "Application de départ recommandée (Optionnel)",
    cfg_free_apps_opt: "Apps gratuites et open-source (Optionnel)",
    cfg_free_apps: "Apps gratuites et open-source",
    cfg_more_apps: "Afficher {n} autres apps gratuites et .apk local",
    cfg_no_app_hint: "Aucune app cochée : le Root Temporaire activera quand même ADB root sans fil pour installer ensuite.",
    cfg_hotspot_linux: "Hotspot Wi-Fi hors-ligne actif",
    cfg_hotspot_win: "Hotspot Windows hors-ligne actif",
    cfg_hotspot_sub: "100% hors-ligne et le plus sûr (coupe temporairement le Wi-Fi de ce PC jusqu'à l'arrêt du Hotspot)",
    cfg_hotspot_sub_win: "100% hors-ligne pour votre Portal (ce PC garde sa connexion Wi-Fi ou Ethernet)",
    cfg_proxy_using: "Proxy HTTP LAN sélectionné",
    cfg_proxy_sub: "Solution de secours via votre routeur (proxy manuel requis)",
    cfg_use_proxy: "Utiliser le Proxy LAN à la place",
    cfg_use_hotspot: "Revenir au Hotspot hors-ligne",
    cfg_extra_notes: "Afficher les notes et détails de sécurité",
    cfg_watch_out: "Attention : C'est ici que les erreurs arrivent",
    cfg_watch_out_2: "Attention : Deux points où l'on se trompe souvent",
    cfg_tr_ap_1: "Appuyez directement sur <strong><code>PortALL</code></strong> dans le Wi-Fi de la Portal (sans mot de passe ni proxy).",
    cfg_tr_ap_2: "Appuyez <strong>UNE SEULE FOIS</strong> sur <strong>Jailbreak</strong> et attendez ~20-60s. Éteignez la Portal (<strong>Power ~3s</strong>) <strong>avant</strong> d'arrêter le Hotspot.",
    cfg_tr_px_1: "Dans le Wi-Fi, descendez tout en <strong>bas</strong> et choisissez <strong>Configurer manuellement</strong> pour saisir le Proxy.",
    cfg_tr_px_2: "Éteignez la Portal (<strong>Power ~3s</strong>) <strong>avant</strong> d'arrêter le Hotspot / Proxy.",
    cfg_ul_16gb: "Portal <strong>16 Go</strong> en <strong>7.3.0 ou antérieure</strong> uniquement (128 Go bloqué à l'étape 7).",
    cfg_ul_ap: "Connectez-vous directement à <strong><code>PortALL</code></strong> (sans mot de passe ni proxy) puis appuyez <strong>UNE FOIS</strong> sur <strong>Jailbreak</strong>.",
    cfg_ul_px: "Utilisez <strong>Configurer manuellement</strong> avec le Proxy, puis appuyez <strong>UNE FOIS</strong> sur <strong>Jailbreak</strong>.",
    cfg_ul_bat: "Gardez la batterie <strong>&ge;60%</strong> et <strong>ne touchez pas à Power</strong> pendant les 3 redémarrages.",
    cfg_ul_rec: "Pour le Recovery, <strong>débranchez l'USB-C d'abord</strong>, maintenez <strong>Volume Haut + Power</strong>, puis rebranchez.",
    cfg_start_temp: "Lancer le Root Temporaire →",
    cfg_start_unlock: "Lancer le Déverrouillage Permanent →",
    cfg_start_safe_proxy: "Lancer le Proxy sûr 6.0.0 →",
    cfg_start_safe_ap: "Lancer le Hotspot sûr 6.0.0 →",
    cfg_start_usb_apps: "Installer les apps via USB →",
    gate_title: "Étape 7 Sécurité : Vérifiez avant de déverrouiller",
    gate_no_changes: "Aucune modification",
    gate_cancel: "Annuler en sécurité (Aucun changement)",
    gate_proceed: "Poursuivre le déverrouillage permanent",
    back_setup: "← Retour à l'assistant",
    g_q3_reassure: "Le Root Temporaire disparaît totalement au redémarrage. Android 15 déverrouille le bootloader de façon permanente.",
    cfg_add_apk: "Ajouter un .apk…",
    cfg_cache_btn: "Mettre en cache",
    cfg_cached_btn: "En cache",
    cfg_safe_ap: "Hotspot Wi-Fi en ligne actif",
    cfg_safe_ap_sub: "Le plus sûr (Ethernet + Wi-Fi requis)",
    cfg_safe_px: "Proxy HTTP LAN sélectionné",
    cfg_safe_px_sub: "Fonctionne sur un seul Wi-Fi (proxy manuel sur la Portal)",
    cfg_use_safe_ap: "Passer au Hotspot en ligne",
    cfg_safe_watch: "Ne cliquez jamais sur <strong>Télécharger</strong> avant que PortALL affiche <code>Fetching info.json:</code>. Ne connectez jamais une Portal <code>&lt;6.0.0</code> au Wi-Fi sans proxy.",
    sess_what_see: "Ce que vous devez voir :",
    btn_try_again: "Réessayer →",
    btn_report_gh: "Signaler le succès sur GitHub ↗",
    btn_stop_ap: "Arrêter Hotspot / Annuler",
    btn_stop_px: "Arrêter Proxy / Annuler",
    btn_stop_ap_done: "Arrêter Hotspot / Terminé",
    btn_stop_px_done: "Arrêter Proxy / Terminé",
    st_idle: "Inactif",
    st_running: "En cours...",
    st_waiting_portal: "En attente de la Portal",
    st_confirm_unlock: "En pause (Étape de sécurité)",
    st_temp_root: "Root Temporaire Actif",
    st_waiting_sideload: "En attente du Recovery USB",
    st_play_protect: "En attente de Google",
    st_done: "Terminé",
    st_stopped: "Arrêté",
    st_error: "Arrêté (Erreur)",
    px_title: "Connectez votre Portal via Configurer manuellement",
    px_saved: "Conservé au redémarrage",
    px_badge_win_hs: "100% Hors-ligne (Isolé)",
    px_sub: "Sur votre Portal : <strong>Paramètres &rarr; Réseau &rarr; Configurer la connexion Internet &rarr; tout en bas &rarr; Configurer manuellement</strong>.",
    px_ssid_lbl: "SSID",
    px_pwd_only_lbl: "Mot de passe",
    px_addr_only_lbl: "Adresse",
    px_sec_lbl: "Méthode de sécurité",
    px_ip_lbl: "Paramètres d'adresse IP",
    px_ip_def: "Automatique (par défaut)",
    px_pwd_lbl: "Mot de passe & IP / DNS",
    px_srv_lbl: "Serveur Proxy",
    px_addr_lbl: "Adresse Proxy",
    px_port_lbl: "Numéro de port",
    px_extra_lbl: "Réseau masqué et MAC aléatoire",
    px_extra_def: "Laisser par défaut (ON / OFF)",
    px_finish_line: "Ensuite : fermez le clavier &rarr; descendez &rarr; touchez <strong>Se connecter</strong>.",
    px_portal_order: "Réglez <strong>Méthode de sécurité &rarr; WPA-Personal/WPA2-Personal</strong> et <strong>Serveur proxy &rarr; Utiliser</strong> (laissez IP, Réseau masqué et MAC par défaut), fermez le clavier, descendez et touchez <strong>Se connecter</strong>.",
    px_tap_warn: "<strong>Astuce :</strong> Ne touchez pas directement le nom Wi-Fi dans la liste. Descendez toujours tout en bas et utilisez <strong>Configurer manuellement</strong> pour enregistrer le proxy.",
    ap_title: "Connectez votre PlayStation Portal à ce Hotspot",
    ap_badge_off: "100% Hors-ligne • Sans mot de passe",
    ap_badge_safe: "Proxy sûr 6.0.0 • Sans mot de passe",
    ap_ssid_lbl: "Nom Wi-Fi (SSID)",
    ap_pass_lbl: "Mot de passe",
    ap_pass_val: "Aucun (Réseau ouvert)",
    ap_proxy_lbl: "Proxy",
    ap_proxy_val: "Aucun requis (appuyez directement)",
    ap_step_1: "Sur la Portal : <strong>Paramètres &rarr; Réseau &rarr; Configurer la connexion</strong> et appuyez sur <strong><code>PortALL</code></strong> (<em>\"Pas d'internet\"</em> est normal).",
    ap_step_2: "Appuyez sur <strong>Rond (&cir;)</strong> pour revenir à l'accueil, puis appuyez sur le <strong>bouton PS</strong> (ou l'icône PS au centre) &rarr; <strong>Connexion manuelle</strong> (déjà connecté au PSN ? Déconnectez-vous d'abord, ou ouvrez <em>Mentions légales &rarr; Autres documents</em>).",
    cfg_start_hotspot: "Lancer le Hotspot hors-ligne →",
    cfg_wifi_drop_pill: "Met en pause le Wi-Fi de ce PC · rétabli automatiquement à l'arrêt",
    cfg_ul_jit_pre: "Chargez votre Portal à <strong>60% ou plus</strong> et gardez un <strong>câble USB-C de données</strong> à portée de main. PortALL fera une pause de vérification automatique avant toute modification permanente.",
    modal_hs_title: "Démarrer le Hotspot Wi-Fi Hors Ligne ?",
    modal_hs_body: "Le démarrage du hotspot <strong><code>PortALL</code></strong> mettra temporairement en pause le Wi-Fi normal de ce PC. Votre Wi-Fi se reconnectera automatiquement dès que vous l'arrêterez.",
    modal_hs_win_body: "Démarrage du hotspot Windows <strong><code>PortALL</code></strong> (100% hors-ligne, partage internet désactivé). Si vous utilisez un VPN comme <strong>Tailscale</strong>, mettez-le en pause d'abord pour que votre Portal obtienne une IP locale.",
    modal_stop_title: "Attendez : votre Portal est-il éteint ?",
    modal_stop_body: "Arrêter le hotspot alors que le Portal est encore allumé peut lui permettre de se reconnecter à votre Wi-Fi domestique et de télécharger Sony <code>8.0.0+</code>. Éteignez d'abord le Portal (<strong>Power ~3s &rarr; Éteindre</strong> et attendez l'écran noir).",
    modal_keep_running: "Laisser actif",
    modal_stop_anyway: "Arrêter quand même",
    btn_stop_safe_now: "Arrêter le Hotspot et Rétablir le Wi-Fi",
    btn_stop_hs_safe_win: "Arrêter le Hotspot",
    portal_off_safe: "✓ Portal déconnecté (vous pouvez arrêter le hotspot en toute sécurité).",
    portal_still_on: "Le Portal est encore connecté au Wi-Fi PortALL. Éteignez-le d'abord ou arrêtez quand même.",
    tr_done_finish_title: "Fini de jouer ?",
    tr_done_finish_sub: "Maintenez <strong>Power (~3s) &rarr; Éteindre</strong> sur le Portal, attendez que l'écran s'éteigne, puis arrêtez le hotspot.",
    tr_manage_apps: "Gérer les apps (Installer, lancer ou désinstaller)",
    tr_uninstall_btn: "Désinstaller",
    tr_clear_all_btn: "Supprimer toutes les apps",
    jit_ap_step1: "Sur le Portal : ouvrez <strong>Paramètres &rarr; Réseau &rarr; Configurer la connexion Internet</strong> et touchez <strong><code>PortALL</code></strong>.",
    jit_ap_sub1: "« Pas d'internet » est tout à fait normal. En attente du Portal...",
    jit_s2_title: "Portal connecté ! Ouvrez la page Jailbreak",
    jit_s2_badge: "Étape 2",
    jit_s2_steps: "<ol><li>Appuyez sur <strong>Rond (&cir;)</strong> pour revenir à l'écran d'accueil (<em>« Pour déverrouiller, appuyez sur la touche PS »</em>).</li><li>Appuyez sur la <strong>touche PS</strong> (ou touchez l'<strong>icône PS</strong> au centre) pour ouvrir la page Jailbreak.</li></ol>",
    jit_psn_summary: "La page Jailbreak ne s'est pas ouverte ?",
    jit_psn_body: "Si votre Portal est déjà connecté au PSN, déconnectez-vous d'abord (<strong>Paramètres &rarr; Utilisateurs et comptes &rarr; Se déconnecter</strong>), ouvrez <strong>Paramètres &rarr; Mentions légales &rarr; Autres documents</strong>, ou touchez <strong>Se connecter manuellement</strong> si un QR code apparaît.",
    jit_s3_title: "Page Jailbreak prête !",
    jit_s3_badge: "Étape 3",
    jit_s3_body: "Touchez le bouton <strong>Jailbreak</strong> <strong>UNE SEULE FOIS</strong> sur le Portal, puis ne touchez plus à rien.",
    jit_s3_sub: "En attente de votre clic...",
    jit_s4_title: "Jailbreak en cours (~30 s)",
    jit_s4_badge: "En cours",
    jit_s4_body: "Clic détecté ! Ne touchez plus au Portal pendant que PortALL termine la connexion.",
    ap_step_3: "Appuyez <strong>UNE FOIS sur Jailbreak</strong> et attendez ~20-60s jusqu'à <em>\"Connected to PortALL\"</em>.",
    ap_safe_1: "Dans le Wi-Fi de la Portal, appuyez directement sur <strong><code>PortALL</code></strong> (sans mot de passe ni proxy).",
    ap_safe_2: "Lancez la <strong>Mise à jour système</strong> et attendez <code>Fetching info.json:</code>.",
    ap_safe_3: "Installez <code>6.0.0</code>, redémarrez puis cliquez sur <strong>Arrêter Hotspot / Terminé</strong>.",
    ap_see_box: "<strong>Ce que vous devez voir :</strong> Le bouton <strong>Jailbreak</strong> remplace l'écran Sony. Appuyez <strong>UNE FOIS</strong> et attendez <em>\"Connected to PortALL\"</em>.",
    tr_active_title: "Session Root Temporaire Active",
    tr_active_sub: "Aucun changement permanent. Installez ou lancez vos apps ci-dessous.",
    tr_stop_warn_head: "Attention avant d'arrêter le Hotspot / Proxy",
    tr_stop_warn_body: "Éteignez d'abord la Portal (<strong>Power ~2–3s &rarr; Éteindre</strong>) <strong>AVANT</strong> d'arrêter PortALL pour éviter toute mise à jour <code>8.0.0+</code>.",
    tr_install_btn: "Installer et lancer l'APK",
    tr_refresh_btn: "Actualiser les apps",
    tr_launch_btn: "Lancer l'app choisie",
    gate_lbl_model: "Modèle détecté",
    gate_lbl_bat: "Batterie (≥60% requis)",
    gate_lbl_dry: "Vérification Q-HEN (Dry-Run)",
    gate_b1: "<strong>Point de non-retour :</strong> Déverrouille le bootloader et efface les données de la Portal.",
    gate_b2: "<strong>Ne touchez pas à Power :</strong> La Portal redémarrera <strong>3 fois</strong> (~3–5 min) jusqu'au Recovery Android.",
    gate_b3: "<strong>Étape suivante :</strong> Attendez l'invite de PortALL pour brancher l'USB-C.",
    gate_ack: "J'ai vérifié le modèle et la batterie ci-dessus et je comprends que la Portal sera effacée.",
    prev_banner: "Aperçu • Rien ne s'exécute • Aucun changement",
    prev_tab_safe: "Mise à jour 6.0.0 (4 étapes)",
    prev_tab_temp: "Essai sûr (5 étapes)",
    prev_tab_unlock: "Installer Android 15 (6 étapes)",
    prev_prev: "← Étape précédente",
    prev_next: "Étape suivante →",
    prev_done: "Terminé (Retour)",
    prev_step_of: "Étape {i} sur {n}",
    needs_list: "<li>Portal 16 Go d'origine (<code>CFI-Y1000 / 1001 / 1016</code>) en firmware <strong>7.3.0 ou antérieur</strong></li><li>Au moins <strong>60 % de batterie</strong> pour le déverrouillage permanent</li><li><strong>~10 Go d'espace libre</strong> et carte Wi-Fi avec mode AP (ou Proxy HTTP LAN)</li><li>Câble <strong>USB-C de données</strong> pour le sideload et les outils Android 15</li>",
  },
  vi: {
    ui_simple: "Hướng dẫn",
    ui_advanced: "Nâng cao",
    show_log: "Hiện nhật ký kỹ thuật",
    hide_log: "Ẩn nhật ký",
    save_downloads: "Lưu vào Downloads",
    subtitle: "Mọi thứ cho PS Portal của bạn ở cùng một nơi.",
    welcome_title: "Chào mừng đến với PortALL",
    welcome_intro: "Dùng thử an toàn các ứng dụng stream và giả lập trên PlayStation Portal, hoặc cài đặt <strong>Android 15</strong> đầy đủ từng bước với kiểm tra an toàn tự động.",
    welcome_continue: "Tôi hiểu, tiếp tục →",
    welcome_return: "← Quay lại Trang chủ",
    route_title: "Chọn cách bắt đầu",
    route_sub: "Bạn có thể chuyển đổi giữa Hướng dẫn và Nâng cao bất cứ lúc nào ở góc trên bên phải.",
    route_guided_title: "Chế độ hướng dẫn",
    route_guided_desc: "Đi từng bước một, kiểm tra máy Portal trước rồi theo trình tự Xem trước → Chuẩn bị → Bắt đầu.",
    route_adv_title: "Bảng điều khiển nâng cao",
    route_adv_desc: "Mở ngay cả 8 chế độ & công cụ với kiểm tra chi tiết, <code>qRemoteLan</code>, Widevine L3 và nhật ký trực tiếp.",
    badge_rec: "Khuyên dùng",
    badge_power: "Chuyên sâu",
    btn_back: "← Quay lại",
    menu_welcome: "Chào mừng & Lưu ý",
    menu_feedback: "Góp ý / Issues",
    menu_reset_ui: "Đặt lại màn hình chào & UI",
    g_your_setup: "Thiết lập của bạn",
    g_click_back: "Nhấp vào bất kỳ bước đã chọn nào để quay lại.",
    g_s1_lbl: "1. Phiên bản máy",
    g_s2_lbl: "2. Firmware",
    g_s3_lbl: "3. Lựa chọn",
    g_s4_lbl: "4. Xem trước / Chuẩn bị / Bắt đầu",
    g_choose_model: "Chọn mẫu máy",
    g_choose_ver: "Chọn phiên bản",
    g_choose_path: "Chọn lộ trình",
    g_wait_1: "Chờ bước 1",
    g_wait_2: "Chờ bước 2",
    g_active: "Đang thực hiện",
    g_next: "Tiếp theo",
    g_what_need: "Bạn cần có",
    g_show_all: "Hiện tất cả chế độ",
    g_hide_all: "Ẩn lưới chế độ",
    g_m16: "Bản gốc 16 GB",
    g_m128: "Bản mới 128 GB",
    g_munsure: "Không rõ xem ở đâu",
    g_vlt6: "Dưới 6.0.0",
    g_v673: "6.0.0 đến 7.3.0",
    g_v800: "8.0.0 trở lên",
    g_va15: "Đã cài Android 15",
    g_ptemp: "Dùng thử an toàn (Tạm thời)",
    g_punlock: "Cài Android 15 (Vĩnh viễn)",
    g_psafe: "Cập nhật 6.0.0",
    g_pa15: "Công cụ Android 15",
    g_supported: "Hỗ trợ",
    g_unsupported: "Không hỗ trợ",
    g_tested: "Đã thử nghiệm",
    g_untested: "Chưa thử",
    g_update_first: "Cập nhật trước",
    g_usb_tools: "Công cụ USB",
    g_permanent: "Vĩnh viễn",
    g_needed: "Cần cài",
    g_ready: "Sẵn sàng",
    g_q1_title: "Bước 1: Bạn đang dùng mẫu PlayStation Portal nào?",
    g_q1_sub: "Xem mã máy in ở mặt sau Portal hoặc trên vỏ hộp.",
    g_q1_unsure_desc: "Xem sơ đồ vị trí mã máy.",
    g_stop_128_title: "Dừng lại: Bản 128 GB không được hỗ trợ",
    g_stop_128_head: "Tuyệt đối không mở khóa PlayStation Portal 128 GB",
    g_stop_128_body: "Các mẫu <code>CFI-Y2100</code>, <code>CFI-Y2105</code> và <code>CFIJ-18100</code> có phần cứng khác và sẽ bị brick. PortALL tự động chặn ở bước 7.",
    g_model_help_title: "Vị trí xem mã máy",
    g_model_help_sub: "Lật mặt sau Portal xem phần chữ in ở cạnh dưới (hoặc tem vỏ hộp).",
    g_mine_16gb: "Máy tôi là bản gốc 16 GB →",
    g_q2_title: "Bước 2: Portal của bạn đang ở phiên bản nào?",
    g_q2_sub: "Trên Portal mở <strong>Settings &rarr; System &rarr; System Software &rarr; Device Information</strong> (xem mục <strong>System Software</strong> ở góc trên bên phải).",
    g_q2_off_head: "Trước khi bật một máy Portal đang tắt nguồn:",
    g_q2_off_body: "Nếu máy đã lưu Wi-Fi nhà, hãy <strong>tắt router/Wi-Fi trước</strong> (hoặc đi ra xa ngoài vùng phủ sóng) rồi mới bật máy và quên hết mạng đã lưu để tránh Sony tự cập nhật lên <code>8.0.0+</code>.",
    g_how_check: "Xem cách kiểm tra",
    g_vlt6_desc: "Máy xuất xưởng. Dùng cập nhật an toàn lên 6.0.0 trước.",
    g_v673_desc: "Hỗ trợ cả Dùng thử tạm thời và Android 15 vĩnh viễn.",
    g_v800_desc: "Sony đã vá lỗ hổng từ bản 8.0.0.",
    g_va15_desc: "Vào thẳng bộ công cụ USB Android 15.",
    g_ver_help_title: "Cách xem phiên bản trên Portal",
    g_ver_help_sub: "Thực hiện 4 chạm trên màn hình Portal:",
    g_ver_help_done: "Đã hiểu, chọn phiên bản →",
    g_stop_800_title: "Dừng lại: Phiên bản 8.0.0+ chưa được hỗ trợ",
    g_stop_800_head: "Sony đã vá lỗi trên 8.0.0",
    g_stop_800_body: "PortALL yêu cầu firmware <strong>7.3.0 trở xuống</strong>. Hãy giữ máy offline đề phòng có khai thác mới trong tương lai.",
    g_q3_title: "Bước 3: Chọn lộ trình",
    g_q3_sub: "Nên thử Root tạm thời trước (0 rủi ro), hoặc bỏ qua để cài Android 15 vĩnh viễn.",
    g_ptemp_desc: "Không lo brick. Thử app ngay, khởi động lại là về nguyên bản Sony.",
    g_skip_perm: "Bỏ qua tạm thời → Android 15",
    g_punlock_desc: "Mở khóa bootloader và cài Android 15 vĩnh viễn kèm kiểm tra máy và pin tự động.",
    g_a15_ready_title: "Công cụ Android 15 đã mở bên dưới",
    g_a15_ready_sub: "Chọn công cụ USB bạn cần ở bên dưới.",
    g_a15_usb_head: "Lưu ý trước khi cắm USB-C",
    g_a15_usb_body: "Kéo thanh Cài đặt nhanh chuyển <strong>USB Hub &rarr; USB-C</strong> (xong chuyển lại <strong>DualSense</strong>).",
    g_preview: "Xem trước",
    g_prepare: "Chuẩn bị",
    g_start: "Bắt đầu",
    g_optional: "Tùy chọn",
    g_onetime: "Cài công cụ 1 lần",
    g_offline_files: "Tệp offline",
    g_offline_files_sub: "Sony 8.0.0 + Android 15",
    g_cfg_begin: "Cấu hình & chạy",
    g_finish_prep_first: "Hoàn thành Bước 2 Chuẩn bị trước",
    g_preview_steps: "Xem các bước",
    g_preview_while_dl: "Mẹo: Bạn có thể bấm <strong>Xem các bước</strong> ở trên trong lúc tải (quá trình tải vẫn chạy ngầm bình thường).",
    g_continue: "Tiếp tục →",
    g_switch_path: "← Đổi lộ trình",
    g_follow_3: "Làm lần lượt 3 bước: Xem trước, Chuẩn bị, rồi Bắt đầu.",
    g_net_linux: "PC Linux tạo được Wi-Fi hotspot offline riêng (an toàn nhất), hoặc cùng mạng qua proxy.",
    g_net_win: "PC Windows có Wi-Fi cho hotspot offline của PortALL (an toàn nhất), hoặc cùng router qua proxy.",
    g_net_mac: "Máy Mac chung mạng Wi-Fi/LAN với Portal.",
    g_need_portal: "Máy PlayStation Portal (hoặc vỏ hộp).",
    g_need_power: "Portal đang bật nguồn.",
    g_need_16gb: "Portal 16 GB ở <strong>6.0.0 đến 7.3.0</strong>.",
    g_need_200mb: "Trống khoảng 200 MB ổ cứng.",
    g_need_bat60: "Pin Portal tối thiểu <strong>60%</strong>.",
    g_need_10gb: "Trống khoảng <strong>10 GB</strong> trên PC này.",
    g_need_usbc: "Cáp <strong>USB-C truyền dữ liệu</strong>.",
    g_need_safe_linux: "PC có Internet (mạng dây + Wi-Fi hotspot là an toàn nhất, hoặc chung mạng qua proxy).",
    g_need_safe_other: "PC có Internet chung mạng với Portal.",
    g_need_usbhub: "Cài đặt nhanh <strong>USB Hub &rarr; USB-C</strong> + Bật USB Debugging.",
    return_session: "Quay lại phiên đang chạy →",
    what_you_need: "Cần chuẩn bị:",
    sys_checks: "Kiểm tra hệ thống & Chuẩn bị",
    btn_setup: "1. Cài đặt Linux lần đầu (~1–2p)",
    btn_setup_ready: "✓ 1. Linux đã sẵn sàng",
    btn_setup_wsl: "1. Cài đặt WSL2 lần đầu (~1–2p)",
    btn_setup_wsl_ready: "✓ 1. WSL2 đã sẵn sàng",
    btn_setup_native: "1. Cài đặt lần đầu (~30g)",
    btn_setup_native_ready: "✓ 1. Platform-Tools sẵn sàng",
    btn_cache: "2. Tải sẵn bộ đệm offline (~3–6p)",
    btn_cache_ready: "✓ 2. Bộ đệm offline sẵn sàng",
    btn_update_upstream: "Cập nhật Q-HEN mới nhất",
    btn_updated_short: "Đã cập nhật",
    btn_backup_zip: "Sao lưu 8.0.0.zip",
    btn_backed_up_short: "Đã sao lưu",
    btn_refresh: "Kiểm tra lại",
    btn_checked_short: "Đã kiểm tra",
    cancel: "Hủy",
    sec_modes: "Chế độ",
    sec_modes_sub: "Cho máy Portal chạy firmware gốc (≤7.3.0)",
    m_safe_title: "Cập nhật an toàn lên 6.0.0",
    m_safe_desc: "Cho máy xuất xưởng dưới 6.0.0. Chặn 8.0.0+ và chỉ cho phép lên 6.0.0. Bỏ qua nếu máy đã ở 6.0.0–7.3.0.",
    m_safe_btn: "Thiết lập cập nhật 6.0.0 →",
    m_temp_title: "Root tạm thời (Temporary Root)",
    m_temp_desc: "Root tạm trên RAM cho 6.0.0–7.3.0 qua Wi-Fi offline, cài/mở APK và qRemoteLan. Khởi động lại sẽ về gốc.",
    m_temp_btn: "Thiết lập Root tạm thời →",
    m_unlock_title: "Mở khóa vĩnh viễn (Android 15)",
    m_unlock_desc: "Mở khóa bootloader trên 6.0.0–7.3.0 và cài Android 15 với giải mã offline cùng cổng kiểm tra an toàn.",
    m_unlock_btn: "Thiết lập mở khóa vĩnh viễn →",
    sec_tools: "Công cụ Android 15",
    sec_tools_sub: "Tiện ích USB chỉ dành cho máy đã mở khóa vĩnh viễn",
    t_apps_title: "Cài đặt ứng dụng",
    t_apps_desc: "Cài hàng loạt ứng dụng Remote Play miễn phí, F-Droid hoặc APK nội bộ qua USB kèm theo dõi dung lượng.",
    t_apps_btn: "Chọn ứng dụng để cài →",
    t_upd_title: "Cập nhật Android 15",
    t_upd_desc: "Cập nhật Android 15 GSI bằng Fastbootd nhanh hoặc OTA Recovery mà không mất dữ liệu.",
    t_upd_btn: "Thiết lập cập nhật →",
    t_stock_title: "Quay về firmware gốc",
    t_stock_desc: "Tạo lại và nạp Sony 8.0.0 gốc nhưng vẫn giữ nguyên recovery Q-HEN.",
    t_stock_btn: "Thiết lập về gốc →",
    t_pp_title: "Chứng nhận Play Protect",
    t_pp_desc: "Đọc mã GSF ID để đăng ký Google Play trên bản GMS và làm mới bộ đệm GMS.",
    t_pp_btn: "Chứng nhận Play Protect →",
    t_extra_title: "Bộ nhớ mở rộng",
    t_extra_desc: "Tạo hoặc xóa phân vùng /sdcard/Extra (~2.5 GB) từ dung lượng dư qua fastbootd.",
    t_extra_btn: "Quản lý bộ nhớ mở rộng →",
    credits_summary: "Ghi công & Dự án gốc (mọi công cụ và APK tải trực tiếp từ tác giả)",
    back_home: "← Quay lại Trang chủ",
    apps_sub: "Tải trực tiếp từ trang phát hành chính thức của từng tác giả.",
    refresh_sizes: "Cập nhật dung lượng",
    cache_checked: "Tải sẵn mục đã chọn",
    live_log: "Nhật ký hoạt động",
    copy_log: "Sao chép log",
    save_log: "Lưu file log",
    disclaimer: "<strong>Lưu ý:</strong> Công cụ cộng đồng không chính thức, không liên kết với Sony hay PlayStation. Mở khóa hoặc nạp firmware có rủi ro mất dữ liệu hoặc brick (bản 128 GB không được hỗ trợ và sẽ brick). Không đóng gói sẵn firmware Sony hay APK trả phí. Mục <strong>Untested</strong> chưa được kiểm chứng đầy đủ trên máy thật.",
    g_help_model: "Không chắc? Giúp tôi kiểm tra mã máy (xem hình)",
    g_help_ver: "Không chắc? Giúp tôi kiểm tra phiên bản (xem hình)",
    g_a15_pick_short: "Chọn một công cụ USB bên dưới:",
    g_a15_apps_short: "Cài ứng dụng miễn phí và giả lập qua USB-C.",
    g_a15_upd_short: "Cập nhật Android 15 mà không mất dữ liệu.",
    g_a15_stock_short: "Quay về Sony 8.0.0 vẫn giữ recovery.",
    g_a15_pp_short: "Sửa lỗi chứng nhận Google Play.",
    g_a15_extra_short: "Thêm hoặc xóa ~2.5 GB bộ nhớ phụ (/sdcard/Extra).",
    cfg_starter_app: "Ứng dụng khởi đầu khuyên dùng (Tùy chọn)",
    cfg_free_apps_opt: "Ứng dụng mã nguồn mở miễn phí (Tùy chọn)",
    cfg_free_apps: "Ứng dụng mã nguồn mở miễn phí",
    cfg_more_apps: "Xem thêm {n} ứng dụng miễn phí & .apk nội bộ",
    cfg_no_app_hint: "Chưa chọn ứng dụng: Root tạm thời vẫn bật ADB root không dây để bạn cài ở màn hình sau.",
    cfg_hotspot_linux: "Đang dùng Hotspot Wi-Fi Offline",
    cfg_hotspot_win: "Đang dùng Hotspot Windows Offline",
    cfg_hotspot_sub: "100% không internet và an toàn nhất (tạm ngắt Wi-Fi thường của PC cho đến khi bạn dừng Hotspot)",
    cfg_hotspot_sub_win: "100% không internet cho Portal (PC vẫn giữ kết nối Wi-Fi hoặc mạng dây)",
    cfg_proxy_using: "Đang dùng LAN HTTP Proxy",
    cfg_proxy_sub: "Dự phòng qua router (cần nhập proxy thủ công trên Portal)",
    cfg_use_proxy: "Dùng LAN Proxy thay thế",
    cfg_use_hotspot: "Quay lại Hotspot Offline",
    cfg_extra_notes: "Xem thêm ghi chú & chi tiết an toàn",
    cfg_watch_out: "Lưu ý: Đây là chỗ dễ thao tác nhầm",
    cfg_watch_out_2: "Lưu ý: Hai điểm dễ thao tác nhầm",
    cfg_tr_ap_1: "Chạm trực tiếp vào <strong><code>PortALL</code></strong> trong Wi-Fi Portal (không cần mật khẩu hay proxy).",
    cfg_tr_ap_2: "Chạm <strong>Jailbreak</strong> đúng <strong>1 LẦN</strong> và đợi ~20-60s. Xong việc hãy tắt nguồn Portal <strong>trước khi</strong> tắt Hotspot.",
    cfg_tr_px_1: "Kéo xuống <strong>cuối danh sách Wi-Fi</strong> chọn <strong>Thiết lập thủ công</strong> để nhập Proxy.",
    cfg_tr_px_2: "Xong việc hãy tắt nguồn Portal <strong>trước khi</strong> dừng Hotspot / Proxy.",
    cfg_ul_16gb: "Chỉ dành cho bản <strong>16 GB</strong> firmware <strong>7.3.0 trở xuống</strong> (bản 128 GB bị chặn ở Bước 7).",
    cfg_ul_ap: "Kết nối thẳng Wi-Fi <strong><code>PortALL</code></strong> và chạm <strong>Jailbreak</strong> đúng <strong>1 LẦN</strong>.",
    cfg_ul_px: "Dùng <strong>Thiết lập thủ công</strong> với Proxy rồi chạm <strong>Jailbreak</strong> đúng <strong>1 LẦN</strong>.",
    cfg_ul_bat: "Giữ pin <strong>&ge;60%</strong> và <strong>không bấm nút nguồn</strong> trong 3 lần tự khởi động lại.",
    cfg_ul_rec: "Vào Recovery: <strong>rút USB-C trước</strong>, giữ <strong>Tăng âm lượng + Nguồn</strong> rồi mới cắm lại.",
    cfg_start_temp: "Bắt đầu Root Tạm Thời →",
    cfg_start_unlock: "Bắt đầu Mở Khóa Vĩnh Viễn →",
    cfg_start_safe_proxy: "Bắt đầu Proxy 6.0.0 An Toàn →",
    cfg_start_safe_ap: "Bắt đầu Hotspot 6.0.0 An Toàn →",
    cfg_start_usb_apps: "Cài ứng dụng đã chọn qua USB →",
    gate_title: "Bước 7 Cổng An Toàn: Kiểm tra trước khi mở khóa",
    gate_no_changes: "Chưa có thay đổi nào",
    gate_cancel: "Hủy an toàn (Không thay đổi)",
    gate_proceed: "Tiếp tục mở khóa vĩnh viễn",
    back_setup: "← Quay lại hướng dẫn",
    g_q3_reassure: "Root Tạm Thời biến mất hoàn toàn khi khởi động lại. Android 15 mở khóa bootloader vĩnh viễn.",
    cfg_add_apk: "Thêm tệp .apk…",
    cfg_cache_btn: "Tải sẵn",
    cfg_cached_btn: "Đã lưu",
    cfg_safe_ap: "Đang dùng Hotspot Wi-Fi Online",
    cfg_safe_ap_sub: "An toàn nhất (cần dây mạng Ethernet + Wi-Fi)",
    cfg_safe_px: "Đang dùng LAN HTTP Proxy",
    cfg_safe_px_sub: "Chạy với 1 Wi-Fi (nhập proxy thủ công trên Portal)",
    cfg_use_safe_ap: "Chuyển sang Hotspot Online",
    cfg_safe_watch: "Tuyệt đối không bấm <strong>Tải xuống</strong> cho đến khi PortALL hiện <code>Fetching info.json:</code>. Không nối máy <code>&lt;6.0.0</code> thẳng vào Wi-Fi nhà.",
    sess_what_see: "Bạn sẽ thấy gì:",
    btn_try_again: "Thử lại →",
    btn_report_gh: "Báo cáo thành công trên GitHub ↗",
    btn_stop_ap: "Dừng Hotspot / Hủy",
    btn_stop_px: "Dừng Proxy / Hủy",
    btn_stop_ap_done: "Dừng Hotspot / Xong",
    btn_stop_px_done: "Dừng Proxy / Xong",
    st_idle: "Đang chờ",
    st_running: "Đang chạy...",
    st_waiting_portal: "Đang chờ Portal",
    st_confirm_unlock: "Tạm dừng tại Cổng An Toàn",
    st_temp_root: "Root Tạm Thời Đang Bật",
    st_waiting_sideload: "Đang chờ USB Recovery",
    st_play_protect: "Đang chờ đăng ký Google",
    st_done: "Hoàn tất",
    st_stopped: "Đã dừng",
    st_error: "Đã dừng (Lỗi)",
    px_title: "Kết nối Portal bằng Thiết lập thủ công",
    px_saved: "Tự lưu sau khi khởi động lại",
    px_badge_win_hs: "100% Offline (Cách ly hoàn toàn)",
    px_sub: "Trên Portal: <strong>Cài đặt &rarr; Mạng &rarr; Thiết lập kết nối Internet &rarr; kéo xuống cuối &rarr; Thiết lập thủ công</strong>.",
    px_ssid_lbl: "SSID",
    px_pwd_only_lbl: "Mật khẩu",
    px_addr_only_lbl: "Địa chỉ",
    px_sec_lbl: "Phương thức bảo mật",
    px_ip_lbl: "Cài đặt địa chỉ IP",
    px_ip_def: "Tự động (mặc định)",
    px_pwd_lbl: "Mật khẩu & IP / DNS",
    px_srv_lbl: "Máy chủ Proxy",
    px_addr_lbl: "Địa chỉ Proxy",
    px_port_lbl: "Số cổng",
    px_extra_lbl: "Mạng ẩn & Địa chỉ MAC ngẫu nhiên",
    px_extra_def: "Giữ mặc định (BẬT / TẮT)",
    px_finish_line: "Sau đó: ẩn bàn phím &rarr; kéo xuống &rarr; chạm <strong>Kết nối</strong>.",
    px_portal_order: "Chọn <strong>Phương thức bảo mật &rarr; WPA-Personal/WPA2-Personal</strong> và <strong>Máy chủ Proxy &rarr; Sử dụng</strong> (giữ nguyên mặc định IP, Mạng ẩn và MAC), ẩn bàn phím, kéo xuống rồi chạm <strong>Kết nối</strong>.",
    px_tap_warn: "<strong>Mẹo:</strong> Không chạm trực tiếp vào tên Wi-Fi trong danh sách. Luôn kéo xuống cuối và chọn <strong>Thiết lập thủ công</strong> để lưu proxy.",
    ap_title: "Kết nối PlayStation Portal vào Hotspot này",
    ap_badge_off: "100% Offline • Không mật khẩu",
    ap_badge_safe: "Proxy 6.0.0 An Toàn • Không mật khẩu",
    ap_ssid_lbl: "Tên Wi-Fi (SSID)",
    ap_pass_lbl: "Mật khẩu",
    ap_pass_val: "Không có (Mạng mở)",
    ap_proxy_lbl: "Cài đặt Proxy",
    ap_proxy_val: "Không cần (chạm thẳng)",
    ap_step_1: "Trên Portal: mở <strong>Cài đặt &rarr; Mạng &rarr; Thiết lập kết nối</strong> và chạm vào <strong><code>PortALL</code></strong> (báo không có internet là bình thường).",
    ap_step_2: "Bấm nút <strong>Tròn (&cir;)</strong> về màn hình chính, sau đó bấm <strong>nút PS</strong> (hoặc chạm biểu tượng PS ở giữa) &rarr; <strong>Đăng nhập thủ công</strong> (đã đăng nhập PSN từ trước? Hãy đăng xuất trước, hoặc mở <em>Thông báo pháp lý &rarr; Tài liệu khác</em>).",
    cfg_start_hotspot: "Bắt đầu Hotspot Offline →",
    cfg_wifi_drop_pill: "Tạm ngắt Wi-Fi PC khi hotspot chạy · tự khôi phục khi dừng",
    cfg_ul_jit_pre: "Sạc Portal từ <strong>60% trở lên</strong> và chuẩn bị sẵn <strong>cáp USB-C truyền dữ liệu</strong>. PortALL sẽ tự tạm dừng kiểm tra an toàn trước khi thay đổi vĩnh viễn.",
    modal_hs_title: "Bật Điểm Phát Wi-Fi Offline?",
    modal_hs_body: "Bật hotspot <strong><code>PortALL</code></strong> sẽ tạm ngắt Wi-Fi thường của máy tính này trong lúc chạy. Wi-Fi thường sẽ tự kết nối lại ngay khi bạn dừng hotspot.",
    modal_hs_win_body: "Đang bật điểm phát Windows <strong><code>PortALL</code></strong> (100% offline, đã tắt chia sẻ internet). Nếu bạn đang bật VPN như <strong>Tailscale</strong>, hãy tạm dừng trước để Portal nhận được IP nội bộ.",
    modal_stop_title: "Khoan: Bạn Đã Tắt Nguồn Portal Chưa?",
    modal_stop_body: "Dừng hotspot khi Portal vẫn đang bật có thể khiến máy tự kết nối lại Wi-Fi nhà và tải Sony <code>8.0.0+</code>. Hãy tắt Portal trước (giữ <strong>Nguồn ~3 giây &rarr; Tắt nguồn</strong> và chờ màn hình tắt hẳn).",
    modal_keep_running: "Tiếp tục chạy",
    modal_stop_anyway: "Vẫn dừng Hotspot",
    btn_stop_safe_now: "Dừng Hotspot & Khôi Phục Wi-Fi",
    btn_stop_hs_safe_win: "Dừng Hotspot",
    portal_off_safe: "✓ Portal đã ngắt kết nối (an toàn để dừng hotspot ngay).",
    portal_still_on: "Portal vẫn đang kết nối Wi-Fi PortALL. Hãy tắt Portal trước hoặc vẫn dừng.",
    tr_done_finish_title: "Chơi xong rồi?",
    tr_done_finish_sub: "Giữ <strong>Nguồn (~3 giây) &rarr; Tắt nguồn</strong> trên Portal trước, chờ màn hình tắt hẳn rồi bấm Dừng Hotspot.",
    tr_manage_apps: "Quản lý ứng dụng (Cài, mở hoặc gỡ APK)",
    tr_uninstall_btn: "Gỡ ứng dụng này",
    tr_clear_all_btn: "Gỡ toàn bộ ứng dụng đã cài",
    jit_ap_step1: "Trên Portal: mở <strong>Cài đặt &rarr; Mạng &rarr; Thiết lập kết nối Internet</strong> và chạm <strong><code>PortALL</code></strong>.",
    jit_ap_sub1: "Hiện \"Không có internet\" là hoàn toàn bình thường. Đang chờ Portal kết nối...",
    jit_s2_title: "Portal Đã Kết Nối! Hãy Mở Trang Jailbreak",
    jit_s2_badge: "Bước 2",
    jit_s2_steps: "<ol><li>Bấm <strong>Tròn (&cir;)</strong> về màn hình khóa (<em>\"Để mở khóa, hãy bấm nút PS\"</em>).</li><li>Bấm <strong>nút PS</strong> (hoặc chạm <strong>biểu tượng PS</strong> ở giữa) để mở trang Jailbreak.</li></ol>",
    jit_psn_summary: "Trang Jailbreak không mở?",
    jit_psn_body: "Nếu Portal đã đăng nhập PSN trước đó, hãy đăng xuất trước (<strong>Cài đặt &rarr; Người dùng &amp; tài khoản &rarr; Đăng xuất</strong>), mở <strong>Cài đặt &rarr; Thông báo pháp lý &rarr; Tài liệu khác</strong>, hoặc chọn <strong>Đăng nhập thủ công</strong> nếu hiện mã QR.",
    jit_s3_title: "Trang Jailbreak Đã Sẵn Sàng!",
    jit_s3_badge: "Bước 3",
    jit_s3_body: "Chạm nút <strong>Jailbreak</strong> <strong>ĐÚNG 1 LẦN</strong> trên Portal rồi không chạm thêm gì nữa.",
    jit_s3_sub: "Đang chờ bạn chạm...",
    jit_s4_title: "Đang Chạy Jailbreak (~30 giây)",
    jit_s4_badge: "Đang chạy",
    jit_s4_body: "Đã nhận thao tác chạm! Giữ nguyên Portal trong lúc PortALL hoàn tất kết nối.",
    ap_step_3: "Chạm <strong>Jailbreak 1 LẦN</strong> và đợi ~20-60s cho đến khi hiện <em>\"Connected to PortALL\"</em>.",
    ap_safe_1: "Mở Wi-Fi trên Portal và chạm thẳng vào <strong><code>PortALL</code></strong>.",
    ap_safe_2: "Mở <strong>Cập nhật phần mềm hệ thống</strong> và chờ dòng <code>Fetching info.json:</code>.",
    ap_safe_3: "Cài xong <code>6.0.0</code> thì bấm <strong>Dừng Hotspot / Xong</strong>.",
    ap_see_box: "<strong>Bạn sẽ thấy trên Portal:</strong> Nút <strong>Jailbreak</strong> thay cho màn hình Sony. Chạm đúng <strong>1 LẦN</strong> và đợi chuyển sang <em>\"Connected to PortALL\"</em>.",
    tr_active_title: "Phiên Root Tạm Thời Đang Hoạt Động",
    tr_active_sub: "Chưa có thay đổi vĩnh viễn. Cài thêm APK hoặc mở ứng dụng bên dưới.",
    tr_stop_warn_head: "Lưu ý trước khi bấm Dừng Hotspot / Proxy",
    tr_stop_warn_body: "Hãy tắt nguồn Portal (<strong>giữ Nguồn ~2–3s &rarr; Tắt nguồn</strong>) <strong>TRƯỚC</strong> khi dừng PortALL để tránh máy tự tải Sony <code>8.0.0+</code>.",
    tr_install_btn: "Cài & Mở APK",
    tr_refresh_btn: "Làm mới ứng dụng",
    tr_launch_btn: "Mở ứng dụng đã chọn",
    gate_lbl_model: "Mã máy phát hiện",
    gate_lbl_bat: "Mức pin (Cần ≥60%)",
    gate_lbl_dry: "Kiểm tra thử Q-HEN (Dry-Run)",
    gate_b1: "<strong>Điểm không quay đầu:</strong> Mở khóa bootloader vĩnh viễn và xóa toàn bộ dữ liệu trên Portal.",
    gate_b2: "<strong>Không chạm nút nguồn:</strong> Portal sẽ tự khởi động lại <strong>3 lần</strong> (~3–5 phút) rồi vào Android Recovery.",
    gate_b3: "<strong>Bước tiếp theo:</strong> Đợi PortALL báo rồi mới cắm cáp USB-C cài Android 15.",
    gate_ack: "Tôi đã kiểm tra mã máy & pin ở trên và hiểu rằng thao tác này sẽ xóa dữ liệu Portal.",
    prev_banner: "Xem trước • Chưa chạy gì • Không thay đổi máy",
    prev_tab_safe: "Cập nhật 6.0.0 (4 bước)",
    prev_tab_temp: "Dùng thử an toàn (5 bước)",
    prev_tab_unlock: "Cài Android 15 (6 bước)",
    prev_prev: "← Bước trước",
    prev_next: "Bước tiếp theo →",
    prev_done: "Xong (Quay lại)",
    prev_step_of: "Bước {i} / {n}",
    needs_list: "<li>PlayStation Portal bản 16 GB đời đầu (<code>CFI-Y1000 / 1001 / 1016</code>) ở firmware <strong>7.3.0 trở xuống</strong></li><li>Pin tối thiểu <strong>60%</strong> khi mở khóa vĩnh viễn</li><li>Trống khoảng <strong>10 GB ổ cứng</strong> và card Wi-Fi hỗ trợ chế độ AP (hoặc Proxy HTTP cùng mạng LAN)</li><li>Cáp <strong>USB-C truyền dữ liệu</strong> cho sideload &amp; công cụ Android 15</li>",
  },
  zh: {
    ui_simple: "引导",
    ui_advanced: "高级",
    show_log: "显示技术日志",
    hide_log: "隐藏技术日志",
    save_downloads: "保存到下载文件夹",
    subtitle: "PS Portal 所需的一切，尽在一处。",
    welcome_title: "欢迎使用 PortALL",
    welcome_intro: "在您的 PlayStation Portal 上安全体验串流应用与模拟器，或在自动安全校验下分步安装完整 <strong>Android 15</strong>。",
    welcome_continue: "我已了解，继续 →",
    welcome_return: "← 返回首页",
    route_title: "选择开始方式",
    route_sub: "您可以随时在右上角切换向导模式与高级模式。",
    route_guided_title: "向导模式",
    route_guided_desc: "逐步核对您的 Portal 型号与版本，按 预览 → 准备 → 开始 顺序引导操作。",
    route_adv_title: "高级面板",
    route_adv_desc: "跳过向导直接打开全部 8 项功能，包含完整检测、<code>qRemoteLan</code>、Widevine L3 与实时日志。",
    badge_rec: "推荐",
    badge_power: "高级用户",
    btn_back: "← 返回",
    menu_welcome: "欢迎页与免责声明",
    menu_feedback: "反馈 / Issues",
    menu_reset_ui: "重置欢迎页与界面选项",
    g_your_setup: "当前进度",
    g_click_back: "点击任意已完成步骤即可返回修改。",
    g_s1_lbl: "1. 型号确认",
    g_s2_lbl: "2. 系统版本",
    g_s3_lbl: "3. 选择方案",
    g_s4_lbl: "4. 预览 / 准备 / 开始",
    g_choose_model: "选择型号",
    g_choose_ver: "选择版本",
    g_choose_path: "选择方案",
    g_wait_1: "等待第 1 步",
    g_wait_2: "等待第 2 步",
    g_active: "当前步骤",
    g_next: "下一步",
    g_what_need: "当前所需",
    g_show_all: "显示全部模式",
    g_hide_all: "隐藏全部模式",
    g_m16: "初代 16 GB",
    g_m128: "新款 128 GB",
    g_munsure: "不确定在哪里看",
    g_vlt6: "低于 6.0.0",
    g_v673: "6.0.0 至 7.3.0",
    g_v800: "8.0.0 或更高",
    g_va15: "已是 Android 15",
    g_ptemp: "安全体验应用（临时）",
    g_punlock: "安装 Android 15（永久）",
    g_psafe: "安全升级至 6.0.0",
    g_pa15: "Android 15 工具",
    g_supported: "支持",
    g_unsupported: "不支持",
    g_tested: "已实机测试",
    g_untested: "未完全实测",
    g_update_first: "需先升级",
    g_usb_tools: "USB 工具",
    g_permanent: "永久修改",
    g_needed: "需准备",
    g_ready: "就绪",
    g_q1_title: "第 1 步：您的 PlayStation Portal 是哪个型号？",
    g_q1_sub: "查看机身背面印制的型号代码或外包装盒标签。",
    g_q1_unsure_desc: "查看型号位置示意图。",
    g_stop_128_title: "请停止：不支持 128 GB 型号",
    g_stop_128_head: "切勿尝试解锁 128 GB PlayStation Portal",
    g_stop_128_body: "<code>CFI-Y2100</code>、<code>CFI-Y2105</code> 和 <code>CFIJ-18100</code> 硬件不同，解锁会导致变砖。PortALL 会在第 7 步自动拦截。",
    g_model_help_title: "如何查找机身型号",
    g_model_help_sub: "翻转 Portal 查看背面底部的小字标签（或包装盒条码贴纸）。",
    g_mine_16gb: "我的是初代 16 GB →",
    g_q2_title: "第 2 步：您的 Portal 当前是什么系统版本？",
    g_q2_sub: "在 Portal 上打开 <strong>设置 &rarr; 系统 &rarr; 系统软件 &rarr; 设备信息</strong>（查看右上角的<strong>系统软件</strong>版本）。",
    g_q2_off_head: "开机前的重要防升级提示：",
    g_q2_off_body: "如果 Portal 处于关机状态且保存过家庭 Wi-Fi，请<strong>先关闭路由器/Wi-Fi</strong>（或走到信号范围外）再开机，然后忘记所有已保存网络，防止 Sony 自动更新至 <code>8.0.0+</code>。",
    g_how_check: "怎么查看？",
    g_vlt6_desc: "出厂旧版本，需先通过 PortALL 安全升级至 6.0.0。",
    g_v673_desc: "支持安全临时体验及永久安装 Android 15。",
    g_v800_desc: "Sony 已在 8.0.0 修复漏洞。",
    g_va15_desc: "直接使用 Android 15 的 USB 工具。",
    g_ver_help_title: "如何查看 Portal 系统版本",
    g_ver_help_sub: "在 Portal 屏幕上依次点击以下 4 项：",
    g_ver_help_done: "明白了，选择版本 →",
    g_stop_800_title: "请停止：不支持 8.0.0 及以上版本",
    g_stop_800_head: "Sony 已在 8.0.0 修复漏洞",
    g_stop_800_body: "PortALL 需要 <strong>7.3.0 或更低版本</strong>。请保持离线避免继续升级，等待未来新进展。",
    g_q3_title: "第 3 步：选择方案",
    g_q3_sub: "建议先试临时 Root（零变砖风险），也可直接跳过并永久安装 Android 15。",
    g_ptemp_desc: "零变砖风险。立即体验启动器、串流与模拟器，重启即恢复原厂。",
    g_skip_perm: "跳过临时 → 安装 Android 15",
    g_punlock_desc: "解锁引导程序并永久安装 Android 15，自带机型、电量与预检安全门。",
    g_a15_ready_title: "Android 15 工具已在下方展开",
    g_a15_ready_sub: "请在下方选择所需的 USB 工具。",
    g_a15_usb_head: "连接 USB-C 前请注意",
    g_a15_usb_body: "下拉快捷设置将 <strong>USB Hub &rarr; USB-C</strong>（完成后切回 <strong>DualSense</strong>）。",
    g_preview: "预览",
    g_prepare: "准备",
    g_start: "开始",
    g_optional: "可选",
    g_onetime: "一次性工具配置",
    g_offline_files: "离线文件",
    g_offline_files_sub: "Sony 8.0.0 + Android 15",
    g_cfg_begin: "配置并开始",
    g_finish_prep_first: "请先完成第 2 步准备",
    g_preview_steps: "预览步骤",
    g_preview_while_dl: "提示：下载期间正好可以点击上方 <strong>预览步骤</strong> 提前熟悉流程（下载会在后台继续运行）。",
    g_continue: "继续 →",
    g_switch_path: "← 切换方案",
    g_follow_3: "请按顺序完成这 3 步：预览、准备、开始。",
    g_net_linux: "可开启独立离线 Wi-Fi 热点的 Linux 电脑（最安全），或同一局域网代理。",
    g_net_win: "带 Wi-Fi 的 Windows 电脑用于 PortALL 离线热点（最安全），或同一路由器代理。",
    g_net_mac: "与 Portal 处于同一 Wi-Fi/局域网的 Mac。",
    g_need_portal: "您的 PlayStation Portal（或包装盒）。",
    g_need_power: "已开机的 Portal。",
    g_need_16gb: "<strong>6.0.0 至 7.3.0</strong> 的 16 GB Portal。",
    g_need_200mb: "约 200 MB 可用磁盘空间。",
    g_need_bat60: "Portal 电量至少 <strong>60%</strong>。",
    g_need_10gb: "本机约 <strong>10 GB 可用空间</strong>。",
    g_need_usbc: "支持数据传输的 <strong>USB-C 数据线</strong>。",
    g_need_safe_linux: "已联网的 Linux 电脑（有线网 + Wi-Fi 热点最安全，或同一局域网代理）。",
    g_need_safe_other: "与 Portal 同一网络的已联网电脑。",
    g_need_usbhub: "快捷设置 <strong>USB Hub &rarr; USB-C</strong> + 开启 USB 调试。",
    return_session: "返回当前任务 →",
    what_you_need: "准备条件：",
    sys_checks: "系统检测与准备",
    btn_setup: "1. 首次 Linux 环境配置 (~1–2分钟)",
    btn_setup_ready: "✓ 1. Linux 环境已就绪",
    btn_setup_wsl: "1. 首次 WSL2 环境配置 (~1–2分钟)",
    btn_setup_wsl_ready: "✓ 1. WSL2 环境已就绪",
    btn_setup_native: "1. 首次环境配置 (~30秒)",
    btn_setup_native_ready: "✓ 1. Platform-Tools 已就绪",
    btn_cache: "2. 准备离线缓存 (~3–6分钟)",
    btn_cache_ready: "✓ 2. 离线缓存已就绪",
    btn_update_upstream: "更新上游工具",
    btn_updated_short: "已更新",
    btn_backup_zip: "备份 8.0.0.zip",
    btn_backed_up_short: "已备份",
    btn_refresh: "重新检测",
    btn_checked_short: "已检测",
    cancel: "取消",
    sec_modes: "模式",
    sec_modes_sub: "适用于原厂固件 Portal (≤7.3.0)",
    m_safe_title: "安全升级至 6.0.0",
    m_safe_desc: "适用于出厂低于 6.0.0 的机器。代理限制最高升级到 6.0.0 并拦截 8.0.0+。已是 6.0.0–7.3.0 可跳过。",
    m_safe_btn: "配置安全升级 →",
    m_temp_title: "临时 Root",
    m_temp_desc: "6.0.0–7.3.0 纯内存临时 Root，支持离线热点安装/启动 APK 与 qRemoteLan，重启即恢复原厂。",
    m_temp_btn: "配置临时 Root →",
    m_unlock_title: "永久解锁 (Android 15)",
    m_unlock_desc: "解锁 6.0.0–7.3.0 引导程序，离线解密 8.0.0 并经安全门校验后安装 Android 15。",
    m_unlock_btn: "配置永久解锁 →",
    sec_tools: "Android 15 工具",
    sec_tools_sub: "仅限已永久解锁的 Portal（USB）",
    t_apps_title: "安装应用",
    t_apps_desc: "通过 USB 调试批量安装免费串流客户端、F-Droid 或本地 APK，带空间预算条。",
    t_apps_btn: "选择要安装的应用 →",
    t_upd_title: "更新 Android 15",
    t_upd_desc: "通过 Fastbootd 快速更新或 Recovery OTA 升级现有 Android 15，不清除用户数据。",
    t_upd_btn: "配置更新 →",
    t_stock_title: "恢复原厂固件",
    t_stock_desc: "重新打包并刷入签名 Sony 8.0.0 原厂固件，同时保留 Q-HEN Recovery。",
    t_stock_btn: "配置恢复原厂 →",
    t_pp_title: "Play Protect 认证",
    t_pp_desc: "读取 GMS GSF ID 进行 Google Play 认证，并刷新 GMS 合规缓存。",
    t_pp_btn: "开始 Play Protect 认证 →",
    t_extra_title: "扩展存储",
    t_extra_desc: "通过 fastbootd 利用 super 剩余空间创建或移除约 2.5 GB 的 /sdcard/Extra 分区。",
    t_extra_btn: "管理扩展存储 →",
    credits_summary: "致谢与上游项目（所有工具与 APK 均直接从原作者官方发布页下载）",
    back_home: "← 返回首页",
    apps_sub: "所有应用均直接从原作者官方发布页下载。",
    refresh_sizes: "刷新大小",
    cache_checked: "在线缓存已勾选应用",
    live_log: "实时运行日志",
    copy_log: "复制日志",
    save_log: "保存日志",
    disclaimer: "<strong>免责声明：</strong>非官方社区工具，与 Sony 或 PlayStation 无关。解锁或刷机存在数据丢失或变砖风险（不支持 128 GB 版本，强行解锁会变砖）。不内置任何 Sony 固件或付费 APK，全部直接从原作者下载。标注 <strong>Untested</strong> 的项目尚未在真机完成全流程验证。",
    g_help_model: "不确定？帮我查看型号（显示图示）",
    g_help_ver: "不确定？帮我查看系统版本（显示图示）",
    g_a15_pick_short: "请选择下方的 USB 工具：",
    g_a15_apps_short: "通过 USB-C 安装免费串流应用与模拟器。",
    g_a15_upd_short: "保留应用和数据更新 Android 15。",
    g_a15_stock_short: "恢复官方 8.0.0 系统并保留 Recovery。",
    g_a15_pp_short: "修复 Google Play 未认证提示。",
    g_a15_extra_short: "新增或移除约 2.5 GB 扩展空间 (/sdcard/Extra)。",
    cfg_starter_app: "推荐入门应用（可选）",
    cfg_free_apps_opt: "免费开源应用（可选）",
    cfg_free_apps: "免费开源应用",
    cfg_more_apps: "展开其余 {n} 个免费应用及本地 .apk",
    cfg_no_app_hint: "未勾选应用时仍会开启无线 Root ADB，您可在下一页继续安装应用。",
    cfg_hotspot_linux: "使用离线 Wi-Fi 热点",
    cfg_hotspot_win: "使用 Windows 离线热点",
    cfg_hotspot_sub: "100% 离线最安全（开启期间会暂时断开本机常规 Wi-Fi，停止热点后自动恢复）",
    cfg_hotspot_sub_win: "Portal 端 100% 离线（本机仍保持 Wi-Fi 或网线连接）",
    cfg_proxy_using: "使用局域网 HTTP 代理",
    cfg_proxy_sub: "通过路由器备用连接（需在 Portal 手动填代理）",
    cfg_use_proxy: "改用局域网代理",
    cfg_use_hotspot: "切回离线热点",
    cfg_extra_notes: "展开更多说明与安全细节",
    cfg_watch_out: "注意：以下位置最容易出错",
    cfg_watch_out_2: "注意：最容易出错的两个步骤",
    cfg_tr_ap_1: "在 Portal Wi-Fi 列表中直接点击 <strong><code>PortALL</code></strong>（无需密码、无需手动输入代理）。",
    cfg_tr_ap_2: "点击 <strong>Jailbreak</strong> 仅限<strong>一次</strong>并等待 20-60 秒。完成后请<strong>先关闭 Portal 电源</strong>再停止热点。",
    cfg_tr_px_1: "在 Portal Wi-Fi 列表滑到<strong>最底部</strong>点<strong>手动设置</strong>填写代理（切勿直接点 Wi-Fi 名称）。",
    cfg_tr_px_2: "完成后请<strong>先关闭 Portal 电源</strong>再停止热点或代理。",
    cfg_ul_16gb: "仅支持初代 <strong>16 GB</strong> Portal 且版本 <strong>7.3.0 或更低</strong>（128 GB 会在第 7 步自动拦截）。",
    cfg_ul_ap: "直接连接 Wi-Fi <strong><code>PortALL</code></strong>（无需密码与代理），点击 <strong>Jailbreak</strong> 仅<strong>一次</strong>。",
    cfg_ul_px: "在 Wi-Fi 底部用<strong>手动设置</strong>填入代理，然后点击 <strong>Jailbreak</strong> 仅<strong>一次</strong>。",
    cfg_ul_bat: "保持电量 <strong>&ge;60%</strong>，3 次自动重启期间<strong>切勿触碰电源键</strong>。",
    cfg_ul_rec: "进入 Recovery 时请<strong>先拔掉 USB-C</strong>，按住<strong>音量上 + 电源</strong>后再插回。",
    cfg_start_temp: "开始临时 Root →",
    cfg_start_unlock: "开始永久解锁 →",
    cfg_start_safe_proxy: "开始安全 6.0.0 代理 →",
    cfg_start_safe_ap: "开始安全 6.0.0 热点 →",
    cfg_start_usb_apps: "通过 USB 安装已选应用 →",
    gate_title: "第 7 步安全确认：解锁前核对",
    gate_no_changes: "尚未写入任何更改",
    gate_cancel: "安全取消（不做任何更改）",
    gate_proceed: "继续永久解锁",
    back_setup: "← 返回引导",
    g_q3_reassure: "临时 Root 重启后完全还原。永久 Android 15 会永久解锁 Bootloader。",
    cfg_add_apk: "添加本地 .apk…",
    cfg_cache_btn: "缓存",
    cfg_cached_btn: "已缓存",
    cfg_safe_ap: "使用在线 Wi-Fi 热点",
    cfg_safe_ap_sub: "最安全（需网线 + Wi-Fi 网卡）",
    cfg_safe_px: "使用局域网 HTTP 代理",
    cfg_safe_px_sub: "单 Wi-Fi 可用（需在 Portal 手动填代理）",
    cfg_use_safe_ap: "切换为在线热点",
    cfg_safe_watch: "在日志出现 <code>Fetching info.json:</code> 之前切勿点击<strong>下载</strong>。切勿将 <code>&lt;6.0.0</code> Portal 直接连家庭 Wi-Fi，否则会被更新至 <code>8.0.0+</code>。",
    sess_what_see: "预期画面：",
    btn_try_again: "重试 →",
    btn_report_gh: "去 GitHub 提交测试反馈 ↗",
    btn_stop_ap: "停止热点 / 取消",
    btn_stop_px: "停止代理 / 取消",
    btn_stop_ap_done: "停止热点 / 完成",
    btn_stop_px_done: "停止代理 / 完成",
    st_idle: "空闲",
    st_running: "运行中...",
    st_waiting_portal: "等待 Portal 连接",
    st_confirm_unlock: "已暂停于安全确认",
    st_temp_root: "临时 Root 已就绪",
    st_waiting_sideload: "等待 USB Recovery 连接",
    st_play_protect: "等待 Google 注册",
    st_done: "已完成",
    st_stopped: "已停止",
    st_error: "已停止（出错）",
    px_title: "通过「手动设置」连接您的 Portal",
    px_saved: "重启后仍会保留",
    px_badge_win_hs: "100% 离线（物理隔离）",
    px_sub: "在 Portal 上进入 <strong>设置 &rarr; 网络 &rarr; 设置互联网连接 &rarr; 滑到最底部 &rarr; 手动设置</strong>。",
    px_ssid_lbl: "SSID",
    px_pwd_only_lbl: "密码",
    px_addr_only_lbl: "地址",
    px_sec_lbl: "安全方式",
    px_ip_lbl: "IP 地址设置",
    px_ip_def: "自动（默认）",
    px_pwd_lbl: "密码与 IP / DNS",
    px_srv_lbl: "代理服务器",
    px_addr_lbl: "代理地址",
    px_port_lbl: "端口号",
    px_extra_lbl: "隐藏网络与随机 MAC 地址",
    px_extra_def: "保持默认（开 / 关）",
    px_finish_line: "然后：收起键盘 &rarr; 滑到底部 &rarr; 点击 <strong>连接</strong>。",
    px_portal_order: "将 <strong>安全方式 &rarr; WPA-Personal/WPA2-Personal</strong> 且 <strong>代理服务器 &rarr; 使用</strong>（IP、隐藏网络和 MAC 保持默认），收起键盘后滑到底部点击 <strong>连接</strong>。",
    px_tap_warn: "<strong>提示：</strong> 请勿在列表中直接点击 Wi-Fi 名称。务必滑到最底部使用 <strong>手动设置</strong>，代理才会生效。",
    ap_title: "请将 PlayStation Portal 连接到此热点",
    ap_badge_off: "100% 离线 • 无密码",
    ap_badge_safe: "安全 6.0.0 代理 • 无密码",
    ap_ssid_lbl: "Wi-Fi 名称 (SSID)",
    ap_pass_lbl: "密码",
    ap_pass_val: "无（开放网络）",
    ap_proxy_lbl: "代理设置",
    ap_proxy_val: "无需填写（直接点击）",
    ap_step_1: "在 Portal 上打开 <strong>设置 &rarr; 网络 &rarr; 设置互联网连接</strong>，点击 <strong><code>PortALL</code></strong>（提示无网络属正常）。",
    ap_step_2: "按 <strong>圆圈键 (&cir;)</strong> 返回主界面，再按 <strong>PS 键</strong>（或点击屏幕中央的 PS 图标）&rarr; <strong>手动登录</strong>（若离线前已登录 PSN，请先退出登录，或打开 <em>设置 &rarr; 法律声明 &rarr; 其他文档</em>）。",
    cfg_start_hotspot: "启动离线热点 →",
    cfg_wifi_drop_pill: "运行期间会暂停本机 Wi-Fi · 停止热点后自动恢复",
    cfg_ul_jit_pre: "请将 Portal 充电至 <strong>60% 以上</strong>，并准备一根<strong>支持数据传输的 USB-C 线</strong>。在执行任何永久更改前，PortALL 会自动暂停并进行安全检查。",
    modal_hs_title: "启动离线 Wi-Fi 热点？",
    modal_hs_body: "启动 <strong><code>PortALL</code></strong> 热点期间会暂时暂停本机的常规 Wi-Fi。停止热点后，本机常规 Wi-Fi 会自动重新连接。",
    modal_hs_win_body: "即将启动 <strong><code>PortALL</code></strong> Windows 热点（100% 离线，已禁用网络共享）。如果您正在运行 <strong>Tailscale</strong> 等 VPN，请先暂停，以确保 Portal 正常获取局域网 IP。",
    modal_stop_title: "确认：您的 Portal 已关机吗？",
    modal_stop_body: "如果在 Portal 仍开机的情况下停止热点，它可能会自动连回家中 Wi-Fi 并下载 Sony <code>8.0.0+</code>。请先关闭 Portal（长按<strong>电源键 ~3 秒 &rarr; 关机</strong>并等待黑屏）。",
    modal_keep_running: "保持运行",
    modal_stop_anyway: "仍然停止热点",
    btn_stop_safe_now: "停止热点并恢复 Wi-Fi",
    btn_stop_hs_safe_win: "停止热点",
    portal_off_safe: "✓ 已检测到 Portal 断开连接（现在可以安全停止热点）。",
    portal_still_on: "Portal 仍连接在 PortALL Wi-Fi 上。请先关机，或选择仍然停止。",
    tr_done_finish_title: "玩完了吗？",
    tr_done_finish_sub: "请先在 Portal 上长按<strong>电源键 (~3 秒) &rarr; 关机</strong>并等待黑屏，然后再点击停止热点。",
    tr_manage_apps: "管理应用（安装、启动或卸载 APK）",
    tr_uninstall_btn: "卸载所选",
    tr_clear_all_btn: "移除全部已装应用",
    jit_ap_step1: "在 Portal 上打开 <strong>设置 &rarr; 网络 &rarr; 设置互联网连接</strong>，直接点击 <strong><code>PortALL</code></strong>。",
    jit_ap_sub1: "提示“无互联网”完全正常，正在等待 Portal 加入...",
    jit_s2_title: "Portal 已连接！现在打开 Jailbreak 页面",
    jit_s2_badge: "第 2 步",
    jit_s2_steps: "<ol><li>按 <strong>圆圈键 (&cir;)</strong> 返回主界面（<em>“按 PS 键解锁”</em>）。</li><li>按 <strong>PS 键</strong>（或点屏幕中央的 <strong>PS 图标</strong>）打开 Jailbreak 页面。</li></ol>",
    jit_psn_summary: "没有打开 Jailbreak 页面？",
    jit_psn_body: "如果 Portal 之前已登录 PSN，请先退出登录（<strong>设置 &rarr; 用户和账号 &rarr; 退出登录</strong>），或者打开 <strong>设置 &rarr; 法律声明 &rarr; 其他文档</strong>（若出现二维码则点<strong>手动登录</strong>）。",
    jit_s3_title: "Jailbreak 页面已就绪！",
    jit_s3_badge: "第 3 步",
    jit_s3_body: "在 Portal 上<strong>仅点击一次</strong> <strong>Jailbreak</strong> 按钮，然后保持不要触碰。",
    jit_s3_sub: "正在等待您点击...",
    jit_s4_title: "正在运行 Jailbreak（约 30 秒）",
    jit_s4_badge: "运行中",
    jit_s4_body: "已检测到点击！请勿触碰 Portal，PortALL 正在完成连接。",
    ap_step_3: "点击 <strong>Jailbreak 一次</strong>，等待 20-60 秒直到屏幕切换为 <em>\"Connected to PortALL\"</em>。",
    ap_safe_1: "在 Portal Wi-Fi 列表中直接点击 <strong><code>PortALL</code></strong>（无密码、无需代理）。",
    ap_safe_2: "触发<strong>系统软件更新</strong>，等待日志出现 <code>Fetching info.json:</code>。",
    ap_safe_3: "下载安装并重启到 <code>6.0.0</code> 后点击<strong>停止热点 / 完成</strong>。",
    ap_see_box: "<strong>Portal 预期画面：</strong>界面会出现 <strong>Jailbreak</strong> 按钮。点击<strong>一次</strong>并等待其切换为 <em>\"Connected to PortALL\"</em>。",
    tr_active_title: "临时 Root 会话已激活",
    tr_active_sub: "未做任何永久修改。可在下方继续安装 APK 或切换已装应用。",
    tr_stop_warn_head: "停止热点 / 代理前请注意",
    tr_stop_warn_body: "停止 PortALL <strong>之前</strong>请先长按 Portal <strong>电源键约 2–3 秒 &rarr; 关机</strong>，防止自动连回家庭 Wi-Fi 并下载 Sony <code>8.0.0+</code>。",
    tr_install_btn: "安装并启动 APK",
    tr_refresh_btn: "刷新已安装应用",
    tr_launch_btn: "启动所选应用",
    gate_lbl_model: "检测到的 Portal 型号",
    gate_lbl_bat: "当前电量（需 ≥60%）",
    gate_lbl_dry: "Q-HEN 只读预检 (Dry-Run)",
    gate_b1: "<strong>不可逆节点：</strong>将永久解锁 Bootloader 并清空 Portal 数据。",
    gate_b2: "<strong>切勿触碰电源键：</strong>Portal 将自动重启 <strong>3 次</strong>（约 3–5 分钟）并进入 Android Recovery。",
    gate_b3: "<strong>下一步：</strong>等待 PortALL 提示后再插入 USB-C 安装 Android 15。",
    gate_ack: "我已核对上方型号与电量，并了解此操作将永久解锁并清空 Portal。",
    prev_banner: "预览模式 • 未运行任何操作 • 不修改设备",
    prev_tab_safe: "安全升级 6.0.0 (4步)",
    prev_tab_temp: "安全体验应用 (5步)",
    prev_tab_unlock: "安装 Android 15 (6步)",
    prev_prev: "← 上一步",
    prev_next: "下一步 →",
    prev_done: "完成（返回）",
    prev_step_of: "第 {i} / {n} 步",
    needs_list: "<li>初代 16 GB Portal (<code>CFI-Y1000 / 1001 / 1016</code>)，系统版本 <strong>7.3.0 或更低</strong></li><li>永久解锁需保持<strong>电量 ≥ 60%</strong></li><li><strong>约 10 GB 可用磁盘空间</strong>及支持 AP 模式的无线网卡（或同局域网 HTTP 代理）</li><li>支持数据传输的 <strong>USB-C 数据线</strong>（用于 Android 15 刷入与 USB 工具）</li>",
  },
};

let currentLang = "en";

function t(key) {
  const dict = I18N[currentLang] || I18N.en;
  return dict[key] || I18N.en[key] || key;
}

function applyI18n() {
  document.documentElement.lang = currentLang;
  const sel = document.getElementById("langSelect");
  if (sel && sel.value !== currentLang) sel.value = currentLang;
  const wSel = document.getElementById("welcomeLangSelect");
  if (wSel && wSel.value !== currentLang) wSel.value = currentLang;
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const key = el.getAttribute("data-i18n");
    if (key) el.textContent = t(key);
  });
  document.querySelectorAll("[data-i18n-html]").forEach(el => {
    const key = el.getAttribute("data-i18n-html");
    if (key) el.innerHTML = t(key);
  });
  applyUiMode(false);
  if (preflight) {
    syncPrepButtons();
    renderGuidedWizard();
    renderCatalog();
  }
  if (currentView === "preview") {
    renderDryPreview();
  }
}

document.addEventListener("keydown", (ev) => {
  if (ev.key === "Escape") {
    closeCogMenu();
    closeHotspotStartModal();
    closeStopHotspotModal();
  }
});

function setLanguage(lang) {
  currentLang = I18N[lang] ? lang : "en";
  try { localStorage.setItem("portall_lang", currentLang); } catch {}
  applyI18n();
}

(function initLanguage() {
  try {
    const saved = localStorage.getItem("portall_lang");
    if (saved && I18N[saved]) currentLang = saved;
  } catch {}
  applyI18n();
})();

function jumpLogLatest() {
  const box = document.getElementById("logBox");
  box.scrollTop = box.scrollHeight;
  document.getElementById("btnJumpLatest").classList.add("hidden");
}

document.getElementById("logBox").addEventListener("scroll", () => {
  const box = document.getElementById("logBox");
  const atBottom = (box.scrollHeight - box.scrollTop - box.clientHeight) <= 36;
  if (atBottom) document.getElementById("btnJumpLatest").classList.add("hidden");
});

function syncPrepBar(elId, msg, tone, busy) {
  const bar = document.getElementById(elId);
  if (!bar) return;
  if (msg) {
    bar.classList.remove("hidden");
    bar.className = "prep-bar " + (tone || "info");
    const txtEl = bar.querySelector(".prep-text");
    txtEl.textContent = msg;
    txtEl.title = msg;
    bar.querySelector(".prep-cancel").classList.toggle("hidden", !busy);
  } else {
    bar.classList.add("hidden");
  }
}

async function pollState() {
  if (pollBusy) return;
  pollBusy = true;
  try {
    const s = await api("/api/state?since=" + logCursor);

    syncPrepBar("prepBarHome", s.prep_msg, s.prep_tone, s.prep_busy);
    const isAppPrepMsg = /apk|app\(s\)|github release|sizes|caching|cached/i.test(String(s.prep_msg || ""));
    syncPrepBar("prepBarSetup", (s.prep_busy || isAppPrepMsg) ? s.prep_msg : "", s.prep_tone, s.prep_busy);
    syncPrepBar("prepBarGuard", s.prep_msg, s.prep_tone, s.prep_busy);
    const rGuided = getSetupReadiness();
    const guidedPrepDone = !s.prep_busy && guidedState.stage === "launchpad" && (
      guidedState.path === "unlock" ? (rGuided.setupReady && rGuided.cacheReady) : rGuided.setupReady
    );
    syncPrepBar("prepBarGuided", guidedPrepDone ? "" : s.prep_msg, s.prep_tone, s.prep_busy);
    const btnGPrev = document.getElementById("btnGuidedPreview");
    const tipGPrev = document.getElementById("guidedPreviewTip");
    const encouragePrev = !!(s.prep_busy && guidedState.stage === "launchpad");
    if (btnGPrev) btnGPrev.className = encouragePrev ? "small" : "secondary small";
    if (tipGPrev) tipGPrev.classList.toggle("hidden", !encouragePrev);
    syncPrepBar("prepBarQrl", s.prep_msg, s.prep_tone, s.prep_busy);
    const btnGuardAct = document.getElementById("btnSetupGuardAction");
    if (btnGuardAct) btnGuardAct.disabled = !!s.prep_busy;
    const btnGSetup = document.getElementById("btnGuidedSetup");
    if (btnGSetup) btnGSetup.disabled = !!s.prep_busy;
    const btnGCache = document.getElementById("btnGuidedCache");
    if (btnGCache) btnGCache.disabled = !!s.prep_busy;
    document.getElementById("btnFirstSetup").disabled = !!s.prep_busy;
    document.getElementById("btnPrepareCache").disabled = !!s.prep_busy;
    const btnUpd = document.getElementById("btnUpdateUpstream");
    if (btnUpd) btnUpd.disabled = !!s.prep_busy;
    const btnQrl = document.getElementById("btnCacheQrl");
    if (btnQrl) btnQrl.disabled = !!s.prep_busy;
    const btnCache = document.getElementById("btnCacheChecked");
    if (btnCache) btnCache.disabled = !!s.prep_busy;
    const btnSizes = document.getElementById("btnRefreshSizes");
    if (btnSizes) btnSizes.disabled = !!s.prep_busy;

    if ((lastPrepBusy && !s.prep_busy) || (lastSizesBusy && !s.sizes_busy)) {
      refreshPreflight();
    }
    lastPrepBusy = !!s.prep_busy;
    lastSizesBusy = !!s.sizes_busy;

    const active = ["running", "waiting_portal", "confirm_unlock", "temp_root_ready", "waiting_sideload", "play_protect_wait"].includes(s.status);
    document.getElementById("resumeSessionWrap").classList.toggle("hidden", !(active && currentView !== "session"));

    document.getElementById("sessTitle").textContent = s.mode_title || "Active Session";
    document.getElementById("sessEstimate").textContent = "Est. " + (s.mode_estimate || "...");
    document.getElementById("sessElapsed").textContent = "Elapsed: " + fmtElapsed(s.elapsed_sec || 0);
    document.getElementById("sessRisk").textContent = s.mode_risk || "";

    const freeEl = document.getElementById("sessFreeSpace");
    if (s.portal_free_mb != null) {
      freeEl.classList.remove("hidden");
      freeEl.className = "stat " + (s.portal_free_mb < 500 ? "warn" : "ok");
      document.getElementById("sessFreeText").textContent = "Portal Free: " + s.portal_free_mb + " MB";
    } else {
      freeEl.classList.add("hidden");
    }

    const liveStage = (s.status === "waiting_portal" && ["temp_root", "unlock"].includes(s.mode)) ? (s.exploit_stage || "") : "";
    const showLiveStageCard = ["open_page", "tap_jailbreak", "running_exploit"].includes(liveStage);

    const progEl = document.getElementById("liveProgBox");
    if (s.live_progress && !showLiveStageCard) {
      progEl.classList.remove("hidden");
      const txtEl = document.getElementById("liveProgText");
      txtEl.textContent = "Live progress: " + s.live_progress;
      txtEl.title = s.live_progress;
      const pctMatch = String(s.live_progress).match(/(\d+(?:\.\d+)?)\s*%/);
      const trackEl = document.getElementById("liveProgTrack");
      const fillEl = document.getElementById("liveProgFill");
      if (pctMatch) {
        const pct = Math.max(0, Math.min(100, parseFloat(pctMatch[1])));
        trackEl.classList.remove("hidden");
        fillEl.style.width = pct.toFixed(1) + "%";
      } else {
        trackEl.classList.add("hidden");
      }
    } else {
      progEl.classList.add("hidden");
    }

    const stopBtn = document.getElementById("btnStopSession");
    const isWinHs = !!(s.wifi_info && s.wifi_info.is_win_hotspot);
    const safeToStopAp = !!(s.status === "temp_root_ready" && (!s.use_proxy || isWinHs) && s.portal_wifi_connected === false);
    stopBtn.className = (safeToStopAp ? "sage small" : "danger small") + (active ? "" : " hidden");
    if (safeToStopAp) {
      stopBtn.textContent = "✓ " + t(isWinHs ? "btn_stop_hs_safe_win" : "btn_stop_safe_now");
    } else if (s.mode === "safe_update_600") {
      stopBtn.textContent = s.use_proxy ? t("btn_stop_px_done") : t("btn_stop_ap_done");
    } else if (s.mode === "temp_root" || s.mode === "unlock") {
      stopBtn.textContent = (s.use_proxy && !isWinHs) ? t("btn_stop_px") : t("btn_stop_ap");
    } else {
      stopBtn.textContent = t("cancel");
    }
    document.getElementById("btnBackHome").classList.toggle("hidden", active);
    latestSessionSnap = s;
    const stopModalEl = document.getElementById("stopHotspotModal");
    if (stopModalEl && !stopModalEl.classList.contains("hidden")) {
      syncStopModalLiveStatus(s);
    }
    const statusMap = {
      idle: [t("st_idle"), ""],
      running: [t("st_running"), "live"],
      waiting_portal: [t("st_waiting_portal"), "live"],
      confirm_unlock: [t("st_confirm_unlock"), "warn"],
      temp_root_ready: [t("st_temp_root"), "ok"],
      waiting_sideload: [t("st_waiting_sideload"), "warn"],
      play_protect_wait: [t("st_play_protect"), "warn"],
      done: [t("st_done"), "ok"],
      stopped: [t("st_stopped"), "warn"],
      error: [t("st_error"), "err"],
    };
    const [stTxt, stCls] = statusMap[s.status] || [s.status || "Idle", ""];
    const stEl = document.getElementById("statusLabel");
    if (stEl) {
      stEl.className = "status-pill" + (stCls ? (" " + stCls) : "");
      stEl.textContent = stTxt + (s.portal_ip ? (" · " + s.portal_ip) : "");
    }

    const showProxyCard = !!(s.use_proxy && s.status === "waiting_portal" && s.proxy_addr && !s.portal_ip && !showLiveStageCard);
    const showApCard = !!(!s.use_proxy && s.status === "waiting_portal" && !s.portal_ip && !showLiveStageCard && ["temp_root", "unlock", "safe_update_600"].includes(s.mode));
    const hideBannerForCard = (s.status === "confirm_unlock" || showApCard || showProxyCard || showLiveStageCard);
    const b = document.getElementById("bannerBox");
    b.className = "banner " + (s.banner.tone || "info") + (hideBannerForCard ? " hidden" : "");
    document.getElementById("bannerTitle").textContent = s.banner.title;
    const rawMsg = String(s.banner.message || "");
    const seeMatch = rawMsg.match(/^(.*?)(?:\s*)What you should see:\s*(.+)$/i);
    const seeBox = document.getElementById("bannerSeeBox");
    const seeTxt = document.getElementById("bannerSeeText");
    if (seeMatch && seeBox && seeTxt) {
      document.getElementById("bannerMsg").textContent = seeMatch[1].trim();
      seeTxt.textContent = seeMatch[2].trim();
      seeBox.classList.remove("hidden");
    } else {
      document.getElementById("bannerMsg").textContent = rawMsg;
      if (seeBox) seeBox.classList.add("hidden");
    }
    const errHelp = document.getElementById("bannerErrorHelp");
    const errTip = document.getElementById("bannerErrorTip");
    const rawErr = `${s.banner.title || ""} ${s.banner.message || ""}`.toLowerCase();
    const isSoftBootMiss = (s.status === "error" && (s.banner.tone === "warn" || rawErr.includes("s2=1") || rawErr.includes("stage-2") || rawErr.includes("missed this boot")));
    if (errHelp && errTip) {
      if (s.status === "error") {
        const pmodeErr = (preflight && preflight.platform_mode) || "linux";
        const isWinPlat = (pmodeErr === "windows" || pmodeErr === "wsl2");
        let tip = "Tip: Nothing permanent is broken if you didn't confirm Step 7. Click Save to Downloads to keep this log for troubleshooting.";
        if (rawErr.includes("--no-sudo")) {
          tip = "You started PortALL in preview mode (--no-sudo). Close PortALL and restart without --no-sudo (python3 portall.py) to host the Wi-Fi hotspot, or choose LAN HTTP Proxy on the Configure page.";
        } else if (isSoftBootMiss) {
          tip = "Normal ~1-in-3 boot miss (not your fault, nothing was changed!). Hold Power (~3s) -> Restart on your Portal, then click Try Again.";
        } else if (rawErr.includes("forwarding") || rawErr.includes("air-gap")) {
          tip = "Safety stop worked: Windows tried to re-enable internet sharing on the hotspot, so PortALL stopped it immediately to protect your Portal. Try again or use LAN HTTP Proxy.";
        } else if (rawErr.includes("8080") || rawErr.includes("firewall") || rawErr.includes("mitm") || rawErr.includes("proxy")) {
          tip = isWinPlat
            ? "Check that Windows Firewall allows TCP port 8080 (click 'Allow Proxy & Firewall' on the Configure page) and that the Portal's Proxy IP matches the card."
            : "Check that your Portal's Proxy IP and port match the card above, and that your local firewall allows TCP port 8080.";
        } else if (rawErr.includes("usb") || rawErr.includes("adb") || rawErr.includes("unauthorized") || rawErr.includes("fastboot")) {
          tip = "Check your USB-C cable (must support data, not charge-only). On Android 15, swipe down Quick Settings and switch USB Hub to USB-C, then tap Allow on the Portal.";
        } else if (rawErr.includes("shell_ok") || rawErr.includes("stage") || rawErr.includes("browser")) {
          tip = "If the Portal browser stalled, hold Power (~3s) on your Portal, tap Restart, and click Try Again.";
        }
        errTip.textContent = tip;
        const retryBtn = document.getElementById("btnRetrySession");
        if (retryBtn) {
          const canRetry = !!(lastLaunchPayload && (
            ["temp_root", "safe_update_600", "usb_apps", "play_protect"].includes(lastLaunchPayload.mode) ||
            (lastLaunchPayload.mode === "unlock" && (isSoftBootMiss || rawErr.includes("shell_ok") || rawErr.includes("qhen_serve") || rawErr.includes("8080")))
          ));
          retryBtn.classList.toggle("hidden", !canRetry);
        }
        errHelp.classList.remove("hidden");
      } else {
        errHelp.classList.add("hidden");
      }
    }
    if (s.status === "error" && !isSoftBootMiss && currentUiMode !== "advanced" && !logExpandedSimple) {
      logExpandedSimple = true;
      applyUiMode(false);
    }

    const repCard = document.getElementById("successReportCard");
    if (repCard) {
      const isSuccessStatus = (s.status === "done" || s.status === "temp_root_ready");
      repCard.classList.toggle("hidden", !isSuccessStatus);
      if (isSuccessStatus) {
        const meta = (preflight && preflight.mode_meta && preflight.mode_meta[s.mode]) || {};
        const isTested = !!meta.tested;
        const pmode = (preflight && preflight.platform_mode) || "unknown";
        const modeLabel = s.mode_title || s.mode || "PortALL Tool";
        const titleEl = document.getElementById("successReportTitle");
        const msgEl = document.getElementById("successReportMsg");
        const linkEl = document.getElementById("btnReportSuccessGithub");
        if (titleEl) {
          titleEl.textContent = isTested
            ? "It Worked! Want to Share Quick Feedback?"
            : "It Worked! Help Verify This Tool on Real Hardware";
        }
        if (msgEl) {
          msgEl.textContent = isTested
            ? "Glad everything ran cleanly! You can open a quick GitHub report to share how it went on your setup."
            : "This tool is still marked Untested because the author keeps their Portal on stock 7.3.0. Click the button to open a pre-filled GitHub report so we can mark it Tested for everyone!";
        }
        if (linkEl) {
          const issTitle = `[Hardware Report] ${modeLabel} worked on ${pmode}`;
          const modelStr = s.model && s.model !== "unknown" ? s.model : "<CFI-Y1000 / 1001 / 1016>";
          const issBody = [
            "### Hardware Test Report",
            `- **Tool / Mode:** ${modeLabel} (\`${s.mode || ""}\`)`,
            `- **Host OS / Mode:** \`${pmode}\``,
            `- **Portal Model:** ${modelStr}`,
            "- **Portal Firmware:** <e.g. 6.0.0 / 7.3.0 / Q-HEN Android 15>",
            "- **Result:** Worked cleanly end-to-end!",
            "",
            "**Notes / Feedback (optional):**",
            "",
          ].join("\n");
          linkEl.href = "https://github.com/StormPrompt/PortALL/issues/new?title="
            + encodeURIComponent(issTitle) + "&body=" + encodeURIComponent(issBody);
        }
      }
    }

    const pCard = document.getElementById("proxyCheatCard");
    if (pCard) {
      pCard.classList.toggle("hidden", !showProxyCard);
      if (showProxyCard) {
        const [pHost, pPort] = String(s.proxy_addr).split(":");
        const wi = s.wifi_info || {};
        const badgeEl = document.getElementById("pcBadge");
        if (badgeEl) badgeEl.textContent = wi.is_win_hotspot ? t("px_badge_win_hs") : t("px_saved");
        document.getElementById("pcSsid").textContent = wi.connected_wifi && wi.ssid
          ? wi.ssid
          : "Your router's Wi-Fi name";
        const secEl = document.getElementById("pcSec");
        if (secEl) {
          secEl.textContent = wi.is_win_hotspot
            ? "WPA-Personal/WPA2-Personal"
            : (wi.connected_wifi && wi.security ? wi.security : "WPA-Personal/WPA2-Personal");
        }
        const pwdEl = document.getElementById("pcPwdInfo");
        if (pwdEl) {
          pwdEl.textContent = wi.passphrase
            ? wi.passphrase
            : (wi.is_win_hotspot ? "Windows Mobile Hotspot password" : "Your Wi-Fi password");
        }
        document.getElementById("pcHostIp").textContent = pHost || s.proxy_addr;
        document.getElementById("pcPort").textContent = pPort || "8080";
      }
    }

    const apCard = document.getElementById("apCheatCard");
    if (apCard) {
      apCard.classList.toggle("hidden", !showApCard);
      if (showApCard) {
        const badgeEl = document.getElementById("apCardBadge");
        const singleStepEl = document.getElementById("apSingleStep");
        const singleSubEl = document.getElementById("apSingleSub");
        const stepsEl = document.getElementById("apStepsList");
        if (s.mode === "safe_update_600") {
          if (badgeEl) badgeEl.textContent = t("ap_badge_safe");
          if (singleStepEl) singleStepEl.classList.add("hidden");
          if (singleSubEl) singleSubEl.classList.add("hidden");
          if (stepsEl) {
            stepsEl.classList.remove("hidden");
            stepsEl.innerHTML = `<li>${t("ap_safe_1")}</li><li>${t("ap_safe_2")}</li><li>${t("ap_safe_3")}</li>`;
          }
        } else {
          if (badgeEl) badgeEl.textContent = t("ap_badge_off");
          if (stepsEl) stepsEl.classList.add("hidden");
          if (singleStepEl) {
            singleStepEl.classList.remove("hidden");
            singleStepEl.innerHTML = t("jit_ap_step1");
          }
          if (singleSubEl) {
            singleSubEl.classList.remove("hidden");
            singleSubEl.textContent = t("jit_ap_sub1");
          }
        }
      }
    }

    const stageCard = document.getElementById("liveStageCard");
    if (stageCard) {
      stageCard.classList.toggle("hidden", !showLiveStageCard);
      if (liveStage !== lastExploitStage) {
        lastExploitStage = liveStage;
        psnHelperAutoOpened = false;
        const h = document.getElementById("psnSignoutHelper");
        if (h) h.open = false;
      }
      if (showLiveStageCard) {
        const sTitle = document.getElementById("liveStageTitle");
        const sBadge = document.getElementById("liveStageBadge");
        const sBody = document.getElementById("liveStageBody");
        const sSub = document.getElementById("liveStageSub");
        const psnHelper = document.getElementById("psnSignoutHelper");
        stageCard.classList.toggle("running", liveStage === "running_exploit");
        if (liveStage === "open_page") {
          if (sTitle) sTitle.textContent = t("jit_s2_title");
          if (sBadge) { sBadge.className = "badge safe"; sBadge.textContent = t("jit_s2_badge"); }
          if (sBody) sBody.innerHTML = t("jit_s2_steps");
          if (sSub) sSub.classList.add("hidden");
          if (psnHelper) {
            psnHelper.classList.remove("hidden");
            if ((s.stage_elapsed_sec || 0) >= 25 && !psnHelperAutoOpened) {
              psnHelperAutoOpened = true;
              psnHelper.open = true;
            }
          }
        } else if (liveStage === "tap_jailbreak") {
          if (sTitle) sTitle.textContent = t("jit_s3_title");
          if (sBadge) { sBadge.className = "badge safe"; sBadge.textContent = t("jit_s3_badge"); }
          if (sBody) sBody.innerHTML = t("jit_s3_body");
          if (sSub) { sSub.textContent = t("jit_s3_sub"); sSub.classList.remove("hidden"); }
          if (psnHelper) psnHelper.classList.add("hidden");
        } else if (liveStage === "running_exploit") {
          if (sTitle) sTitle.textContent = t("jit_s4_title");
          if (sBadge) { sBadge.className = "badge safe"; sBadge.textContent = t("jit_s4_badge"); }
          if (sBody) sBody.innerHTML = t("jit_s4_body");
          if (sSub) {
            const subTxt = s.live_progress || "";
            sSub.textContent = subTxt;
            sSub.classList.toggle("hidden", !subTxt);
          }
          if (psnHelper) psnHelper.classList.add("hidden");
        }
      }
    }

    const msList = s.milestones || [];
    const sProgWrap = document.getElementById("sessionProgWrap");
    if (sProgWrap) {
      const showSessProg = msList.length > 0;
      sProgWrap.classList.toggle("hidden", !showSessProg);
      if (showSessProg) {
        const doneCnt = msList.filter(m => m.state === "done").length;
        const activeIdx = msList.findIndex(m => m.state === "active");
        const errIdx = msList.findIndex(m => m.state === "error");
        const fillEl = document.getElementById("sessionProgFill");
        let labelTxt = "";
        let pct = 15;
        let fillCls = "sess-prog-fill";
        if (s.status === "done" || s.status === "temp_root_ready" || doneCnt === msList.length) {
          labelTxt = `All ${msList.length} steps complete`;
          pct = 100;
          fillCls = "sess-prog-fill done";
        } else if (s.status === "confirm_unlock") {
          const stepNum = Math.min(msList.length, (activeIdx >= 0 ? activeIdx + 1 : doneCnt + 1));
          labelTxt = `Paused at Step ${stepNum} of ${msList.length} · Safety Gate (Waiting for You)`;
          pct = Math.max(15, Math.min(95, Math.round(((doneCnt + 0.5) / msList.length) * 100)));
          fillCls = "sess-prog-fill warn";
        } else if (s.status === "error" || s.status === "stopped") {
          const idx = errIdx >= 0 ? errIdx : (activeIdx >= 0 ? activeIdx : Math.min(doneCnt, msList.length - 1));
          const stepName = (msList[idx] && msList[idx].label) || "Session";
          labelTxt = isSoftBootMiss
            ? `Retry Needed at Step ${idx + 1} of ${msList.length} · ${stepName}`
            : `${s.status === "error" ? "Stopped at" : "Cancelled at"} Step ${idx + 1} of ${msList.length} · ${stepName}`;
          pct = Math.max(10, Math.min(95, Math.round(((doneCnt + 0.4) / msList.length) * 100)));
          fillCls = (s.status === "error" && !isSoftBootMiss) ? "sess-prog-fill error" : "sess-prog-fill warn";
        } else {
          const idx = activeIdx >= 0 ? activeIdx : Math.min(doneCnt, msList.length - 1);
          const stepName = (msList[idx] && msList[idx].label) || "Working...";
          const bonus = (liveStage === "running_exploit") ? 0.78 : ((liveStage === "tap_jailbreak") ? 0.62 : (activeIdx >= 0 ? 0.45 : 0));
          labelTxt = `Step ${idx + 1} of ${msList.length} · ${stepName}`;
          pct = Math.max(12, Math.min(96, Math.round(((doneCnt + bonus) / msList.length) * 100)));
        }
        document.getElementById("sessionProgLabel").textContent = labelTxt;
        document.getElementById("sessionProgPct").textContent = `${pct}%`;
        fillEl.className = fillCls;
        fillEl.style.width = `${pct}%`;
      }
    }

    document.getElementById("milestoneRow").innerHTML = msList.map((m, idx) => {
      const prefix = m.state === "done" ? "✓ " : (m.state === "active" ? "● " : (m.state === "error" ? "✗ " : `${idx + 1}. `));
      return `<div class="step ${esc(m.state)}"><span>${prefix}${esc(m.label)}</span><span class="seta">${esc(m.eta || "")}</span></div>`;
    }).join("");

    const trBox = document.getElementById("tempRootBox");
    if (s.status === "temp_root_ready") {
      trBox.classList.remove("hidden");
      document.getElementById("trIp").textContent = s.portal_ip || "connected";
      const trHint = document.getElementById("trFinishHint");
      if (s.portal_wifi_connected === false) {
        if (trHint) { trHint.style.color = "#86efac"; trHint.textContent = t("portal_off_safe"); }
      } else {
        if (trHint) { trHint.style.color = ""; trHint.innerHTML = t("tr_done_finish_sub"); }
      }
      const pkgSel = document.getElementById("installedPkgSelect");
      const curPkg = pkgSel.value;
      pkgSel.innerHTML = (s.installed_pkgs || []).length
        ? s.installed_pkgs.map(p => `<option value="${esc(p)}">${esc(p)}</option>`).join("")
        : `<option value="">No 3rd-party apps installed yet</option>`;
      if ([...pkgSel.options].some(o => o.value === curPkg)) pkgSel.value = curPkg;
      const qrlInstalled = !!(preflight && preflight.qremotelan && preflight.qremotelan.installed);
      document.querySelectorAll(".qrl-btn").forEach(b => {
        b.disabled = !qrlInstalled || !!s.qremotelan_busy;
      });
    } else {
      trBox.classList.add("hidden");
    }

    const ppBox = document.getElementById("playProtectBox");
    if (s.status === "play_protect_wait") {
      ppBox.classList.remove("hidden");
      document.getElementById("gsfIdText").textContent = s.gsf_id || "-";
    } else {
      ppBox.classList.add("hidden");
    }

    const gate = document.getElementById("unlockGate");
    if (s.status === "confirm_unlock") {
      gate.classList.remove("hidden");
      gate.dataset.blocked = s.unlock_blocked ? "1" : "0";
      const rawModelTxt = s.vendor_device && s.vendor_device !== "unknown"
        ? `${s.model || "unknown"} (vendor: ${s.vendor_device})`
        : (s.model || "unknown");
      const modelBlocked = /CFI-Y2100|CFI-Y2105|CFIJ-18100/i.test(rawModelTxt);
      const friendlyModelTxt = (!modelBlocked && s.dry_run_ok && /bengal/i.test(rawModelTxt))
        ? `16 GB Portal (${s.vendor_device || "bengal_515"})`
        : rawModelTxt;
      document.getElementById("gateModel").textContent = friendlyModelTxt;
      document.getElementById("gateBat").textContent = s.battery || "unknown";
      const dryEl = document.getElementById("gateDryRun");
      dryEl.textContent = s.dry_run_ok ? "✓ Passed (16 GB verified)" : "✗ Failed / Blocked";
      dryEl.style.color = s.dry_run_ok ? "#86efac" : "#fca5a5";
      const tModel = document.getElementById("gateTileModel");
      const tBat = document.getElementById("gateTileBat");
      const tDry = document.getElementById("gateTileDry");
      const batNum = parseInt(s.battery, 10);
      if (tModel) tModel.className = "gate-tile " + (modelBlocked ? "bad" : (s.model && s.model !== "unknown" ? "ok" : ""));
      if (tBat) tBat.className = "gate-tile " + (!isNaN(batNum) ? (batNum >= 60 ? "ok" : "bad") : "");
      if (tDry) tDry.className = "gate-tile " + (s.dry_run_ok ? "ok" : "bad");
      const blk = document.getElementById("gateBlockBox");
      if (s.unlock_blocked) {
        blk.classList.remove("hidden");
        blk.innerHTML = "<strong>AUTOMATICALLY BLOCKED FOR SAFETY:</strong><br>" + s.unlock_block_reasons.map(esc).join("<br>");
        document.getElementById("gateCheckLabel").classList.add("hidden");
      } else {
        blk.classList.add("hidden");
        document.getElementById("gateCheckLabel").classList.remove("hidden");
      }
      syncGateBtn();
    } else {
      gate.classList.add("hidden");
    }

    if (s.logs && s.logs.length) {
      const box = document.getElementById("logBox");
      const wasAtBottom = (box.scrollHeight - box.scrollTop - box.clientHeight) <= 36;
      for (const item of s.logs) {
        const div = document.createElement("div");
        div.className = "log-line log-" + (item.level || "live");
        div.textContent = `[${item.ts}] ${item.text}`;
        box.appendChild(div);
      }
      if (wasAtBottom) {
        box.scrollTop = box.scrollHeight;
        document.getElementById("btnJumpLatest").classList.add("hidden");
      } else {
        document.getElementById("btnJumpLatest").classList.remove("hidden");
      }
      logCursor = s.log_next;
    }
  } catch (e) {
    // Ignore transient poll errors
  } finally {
    pollBusy = false;
  }
}

(function initInitialView() {
  let ok = false;
  try { ok = (localStorage.getItem("portall_disclaimer_ok") === "1"); } catch {}
  showView(ok ? "home" : "welcome");
  renderGuidedWizard();
})();
refreshPreflight();
pollState();
setInterval(pollState, 1000);
</script>
</body>
</html>
"""


class WizardHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def _send_json(self, code, payload):
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _require_token(self):
        if self.headers.get("X-Qhen-Token") != SESSION_TOKEN:
            self._send_json(403, {"error": "Invalid session token."})
            return False
        return True

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _check_token_or_query(self, parsed):
        if self.headers.get("X-Qhen-Token") == SESSION_TOKEN:
            return True
        qs = urllib.parse.parse_qs(parsed.query)
        if qs.get("token", [""])[0] == SESSION_TOKEN:
            return True
        self._send_json(403, {"error": "Invalid session token."})
        return False

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            page = HTML_PAGE.replace("__TOKEN__", SESSION_TOKEN).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)
        elif parsed.path == "/api/preflight":
            self._send_json(200, check_preflight())
        elif parsed.path == "/api/state":
            qs = urllib.parse.parse_qs(parsed.query)
            since = int(qs.get("since", ["0"])[0])
            self._send_json(200, ENGINE.snapshot(since=since))
        elif parsed.path == "/api/download_log":
            if not self._check_token_or_query(parsed):
                return
            raw = ENGINE.format_session_log().encode("utf-8")
            mode = re.sub(r"[^A-Za-z0-9_-]+", "_", ENGINE.mode or "session")
            fname = f"portall-{mode}-{time.strftime('%Y%m%d-%H%M%S')}.log"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif parsed.path == "/api/download_decrypted_zip":
            if not self._check_token_or_query(parsed):
                return
            if not (DECRYPTED_ZIP.is_file() and zipfile.is_zipfile(DECRYPTED_ZIP)):
                self._send_json(404, {"error": "Decrypted PS_Portal_remote_player_8.0.0.zip not found."})
                return
            size = DECRYPTED_ZIP.stat().st_size
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", 'attachment; filename="PS_Portal_remote_player_8.0.0.zip"')
            self.send_header("Content-Length", str(size))
            self.end_headers()
            with DECRYPTED_ZIP.open("rb") as f:
                while True:
                    chunk = f.read(256 * 1024)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
            save_ui_meta_key("backup_800_at", time.strftime("%Y-%m-%d %H:%M"))
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        if not self._require_token():
            return
        parsed = urllib.parse.urlparse(self.path)
        try:
            if parsed.path == "/api/upload_apk":
                qs = urllib.parse.parse_qs(parsed.query)
                raw_name = (qs.get("name", [""])[0] or "").strip()
                safe_name = pathlib.Path(raw_name).name
                if (
                    not safe_name
                    or safe_name in (".", "..")
                    or not safe_name.lower().endswith(".apk")
                    or not re.fullmatch(r"[A-Za-z0-9._ +()-]+", safe_name)
                ):
                    raise RuntimeError("Invalid APK filename. Choose a valid .apk file.")
                length = int(self.headers.get("Content-Length", "0") or "0")
                if length < 100 or length > 1_600_000_000:
                    raise RuntimeError("APK file size is out of supported range.")
                APK_DIR.mkdir(parents=True, exist_ok=True)
                dest = APK_DIR / safe_name
                tmp = dest.with_suffix(dest.suffix + ".part")
                remaining = length
                first_chunk = b""
                try:
                    with tmp.open("wb") as out:
                        while remaining > 0:
                            chunk = self.rfile.read(min(1024 * 128, remaining))
                            if not chunk:
                                break
                            if not first_chunk:
                                first_chunk = chunk[:4]
                            out.write(chunk)
                            remaining -= len(chunk)
                    if remaining != 0 or not first_chunk.startswith(b"PK\x03\x04") or not zipfile.is_zipfile(tmp):
                        raise RuntimeError("Selected file does not look like a valid .apk archive.")
                    tmp.replace(dest)
                except Exception:
                    tmp.unlink(missing_ok=True)
                    raise
                self._send_json(200, {
                    "ok": True,
                    "filename": safe_name,
                    "size_mb": round(dest.stat().st_size / (1024 * 1024), 1),
                })
                return

            if parsed.path == "/api/upload_widevine":
                qs = urllib.parse.parse_qs(parsed.query)
                raw_name = (qs.get("name", [""])[0] or "").strip()
                safe_name = pathlib.Path(raw_name).name
                if (
                    not safe_name
                    or safe_name in (".", "..")
                    or not re.fullmatch(r"[A-Za-z0-9._+-]+", safe_name)
                ):
                    raise RuntimeError("Invalid Widevine binary filename.")
                length = int(self.headers.get("Content-Length", "0") or "0")
                if length < 1024 or length > 64 * 1024 * 1024:
                    raise RuntimeError("Widevine binary size must be between 1 KB and 64 MB.")
                WIDEVINE_DIR.mkdir(parents=True, exist_ok=True)
                dest = WIDEVINE_DIR / safe_name
                tmp = dest.with_name(safe_name + ".part")
                remaining = length
                first_chunk = b""
                try:
                    with tmp.open("wb") as out:
                        while remaining > 0:
                            chunk = self.rfile.read(min(1024 * 128, remaining))
                            if not chunk:
                                break
                            if not first_chunk:
                                first_chunk = chunk[:4]
                            out.write(chunk)
                            remaining -= len(chunk)
                    if remaining != 0 or first_chunk != b"\x7fELF":
                        raise RuntimeError("Selected file is not an ELF binary (expected an arm64 Widevine AIDL DRM service binary).")
                    tmp.replace(dest)
                except Exception:
                    tmp.unlink(missing_ok=True)
                    raise
                self._send_json(200, {
                    "ok": True,
                    "filename": safe_name,
                    "size_mb": round(dest.stat().st_size / (1024 * 1024), 2),
                })
                return

            body = self._read_json()
            if parsed.path == "/api/first_setup":
                ENGINE.start_first_time_setup_async()
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/ui_mode":
                mode_val = (body.get("ui_mode") or "simple").strip().lower()
                if mode_val not in ("simple", "advanced"):
                    raise RuntimeError("ui_mode must be 'simple' or 'advanced'.")
                save_ui_meta_key("ui_mode", mode_val)
                self._send_json(200, {"ok": True, "ui_mode": mode_val})
            elif parsed.path == "/api/accept_disclaimer":
                ts_now = time.strftime("%Y-%m-%d %H:%M")
                save_ui_meta_key("disclaimer_accepted_at", ts_now)
                self._send_json(200, {"ok": True, "disclaimer_accepted_at": ts_now})
            elif parsed.path == "/api/reset_ui_state":
                meta = load_ui_meta()
                meta.pop("disclaimer_accepted_at", None)
                meta.pop("ui_mode", None)
                save_ui_meta(meta)
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/win_configure_network":
                win_net = trigger_windows_network_fix()
                self._send_json(200, {"ok": True, "win_net": win_net})
            elif parsed.path == "/api/create_desktop_shortcut":
                sc_path = create_windows_desktop_shortcut()
                self._send_json(200, {"ok": True, "path": str(sc_path)})
            elif parsed.path == "/api/save_log_downloads":
                saved = ENGINE.save_log_to_downloads()
                self._send_json(200, {"ok": True, "path": str(saved)})
            elif parsed.path == "/api/update_upstream":
                ENGINE.start_update_upstream_async()
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/cache_qremotelan":
                ENGINE.start_cache_qremotelan_async()
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/prepare_cache":
                ENGINE.start_prepare_cache_async()
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/cancel_prep":
                ENGINE.cancel_prep()
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/refresh_sizes":
                ENGINE.start_refresh_sizes_async(silent=bool(body.get("silent", False)))
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/cache_apps":
                ENGINE.start_cache_apps_async(body.get("app_ids", []), force=bool(body.get("force", False)))
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/start":
                ENGINE.start_mode(
                    body.get("mode", ""),
                    apk_ids=body.get("apk_ids", []),
                    local_apk=body.get("local_apk", ""),
                    options=body.get("options") or {},
                )
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/play_protect_apply":
                if ENGINE.status != "play_protect_wait":
                    raise RuntimeError("Not currently waiting for Play Protect registration.")
                ENGINE.play_protect_event.set()
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/stop":
                if ENGINE.win_hotspot and ENGINE.win_hotspot.active:
                    threading.Thread(target=ENGINE.stop_all, daemon=True).start()
                else:
                    ENGINE.stop_all()
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/unlock_decision":
                if ENGINE.status != "confirm_unlock":
                    raise RuntimeError("Not currently at the Step 7 unlock gate.")
                ENGINE.unlock_approved = bool(body.get("proceed")) and not ENGINE.unlock_blocked
                ENGINE.unlock_event.set()
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/temp_root_action":
                if ENGINE.status != "temp_root_ready":
                    raise RuntimeError("Temporary Root session is not active.")
                action = body.get("action")
                target = body.get("target", "")
                if action == "install_apk":
                    if not target:
                        raise RuntimeError("Select an APK file first.")
                    threading.Thread(target=ENGINE.install_and_launch_apk, args=(APK_DIR / target,), daemon=True).start()
                elif action == "launch_pkg":
                    if not target:
                        raise RuntimeError("Select an installed app first.")
                    threading.Thread(target=ENGINE.launch_pkg, args=(target,), daemon=True).start()
                elif action == "uninstall_pkg":
                    if not target:
                        raise RuntimeError("Select an installed app first.")
                    threading.Thread(target=ENGINE.uninstall_pkg, args=(target,), daemon=True).start()
                elif action == "uninstall_all_pkgs":
                    threading.Thread(target=ENGINE.uninstall_all_third_party_pkgs, daemon=True).start()
                elif action == "refresh_pkgs":
                    ENGINE.list_third_party_pkgs()
                elif action == "qremotelan":
                    subcmd = (body.get("subcmd") or "").strip()
                    ps5_ip = (body.get("ps5_ip") or "").strip()
                    skip_inject = bool(body.get("skip_inject", False))
                    if not resolve_qremotelan_script():
                        raise RuntimeError("qRemoteLan is not cached yet. Return to Temporary Root Configure and click 'Cache qRemoteLan' while online.")
                    if ENGINE.qremotelan_busy:
                        raise RuntimeError("Another qRemoteLan command is already running.")
                    # For AP-mode connect (e.g. PC has Ethernet to PS5), don't force the AP IP unless proxy mode or prepare/clean.
                    use_portal_ip = ENGINE.portal_ip if (subcmd in ("prepare-portal", "clean", "unblock-net") or ENGINE.use_proxy) else ""
                    threading.Thread(
                        target=ENGINE.run_qremotelan_cmd,
                        args=(subcmd,),
                        kwargs={"portal_ip": use_portal_ip, "ps5_ip": ps5_ip, "skip_inject": skip_inject},
                        daemon=True,
                    ).start()
                self._send_json(200, {"ok": True})
            else:
                self._send_json(404, {"error": "Not found"})
        except Exception as exc:
            self._send_json(400, {"error": str(exc)})


def start_sudo_keepalive():
    def _loop():
        while True:
            time.sleep(240)
            subprocess.run(["sudo", "-n", "true"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    threading.Thread(target=_loop, daemon=True).start()


def main():
    parser = argparse.ArgumentParser(description="PortALL: PlayStation Portal Local Web Wizard")
    parser.add_argument("--port", type=int, default=8765, help="Localhost port (default: 8765)")
    parser.add_argument(
        "--work-dir",
        default=str(DEFAULT_WORK),
        help="Workspace folder (use an empty path to test the brand-new user flow)",
    )
    parser.add_argument("--no-sudo", action="store_true", help="Preview UI without authenticating sudo")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open the web browser")
    parser.add_argument("--iface", default=None, help="Optional Wi-Fi interface name passed to qhen_serve -i <iface>")
    args = parser.parse_args()

    set_work_dir(args.work_dir)
    pmode = detect_platform_mode()
    effective_no_sudo = args.no_sudo or (pmode in ("windows", "macos"))

    if not effective_no_sudo:
        if subprocess.run(["sudo", "-n", "true"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
            print("Authenticating sudo once so PortALL can install tools or start/stop the Q-HEN Wi-Fi AP cleanly...")
            if subprocess.run(["sudo", "-v"]).returncode != 0:
                print("sudo authentication failed. Use --no-sudo to preview the UI only.")
                sys.exit(1)
        start_sudo_keepalive()

    global ENGINE
    ENGINE = WizardEngine(no_sudo=effective_no_sudo, iface=args.iface)
    atexit.register(ENGINE.stop_qserve)

    server = ThreadingHTTPServer(("127.0.0.1", args.port), WizardHandler)

    def _handle_sig(_sig, _frame):
        ENGINE.cancel_prep()
        ENGINE.stop_qserve()
        sys.exit(0)

    signal.signal(signal.SIGINT, _handle_sig)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_sig)

    url = f"http://127.0.0.1:{args.port}"
    print(f"\nPortALL running at {url} (platform: {pmode})")
    print(f"Workspace: {WORK_DIR}")
    print("Press Ctrl+C in this terminal to shut down.\n")
    if not args.no_browser:
        def _open_browser():
            if pmode in ("windows", "wsl2") or sys.platform in ("cygwin", "msys"):
                edge_cands = [
                    shutil.which("msedge.exe"),
                    "/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
                    "/mnt/c/Program Files/Microsoft/Edge/Application/msedge.exe",
                    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
                    "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
                ]
                edge = next((c for c in edge_cands if c and os.path.exists(c)), None)
                if edge:
                    try:
                        subprocess.Popen([edge, f"--app={url}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        return
                    except Exception:
                        pass
                if pmode == "wsl2" or sys.platform in ("cygwin", "msys"):
                    exp = (
                        shutil.which("explorer.exe")
                        or ("/mnt/c/Windows/explorer.exe" if os.path.exists("/mnt/c/Windows/explorer.exe") else None)
                        or ("/c/Windows/explorer.exe" if os.path.exists("/c/Windows/explorer.exe") else None)
                    )
                    if exp:
                        subprocess.Popen([exp, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        return
            webbrowser.open(url)
        threading.Timer(0.6, _open_browser).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
