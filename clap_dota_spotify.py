import argparse
import ctypes
from ctypes import wintypes
import os
import time
import urllib.parse

import numpy as np
import sounddevice as sd


DOTA_URI = "steam://rungameid/570"
SPOTIFY_QUERY = "Вайбмен Серега Пират"
SPOTIFY_TRACK_URI = "spotify:track:0KouZyHmy5TAcyf4pnMF6g:play"


WM_APPCOMMAND = 0x0319
APPCOMMAND_MEDIA_PLAY = 46
HWND_BROADCAST = 0xFFFF
SW_RESTORE = 9


def open_uri(uri: str) -> None:
    if not hasattr(os, "startfile"):
        raise RuntimeError("This launcher is intended for Windows.")
    os.startfile(uri)  # noqa: S606 - Opens trusted local app protocol URIs.


def send_media_play() -> None:
    if os.name != "nt":
        return
    ctypes.windll.user32.SendMessageW(
        HWND_BROADCAST,
        WM_APPCOMMAND,
        0,
        APPCOMMAND_MEDIA_PLAY << 16,
    )


def visible_window_titles() -> list[tuple[int, str]]:
    if os.name != "nt":
        return []

    user32 = ctypes.windll.user32
    windows: list[tuple[int, str]] = []

    def callback(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True

        length = user32.GetWindowTextLengthW(hwnd)
        if length == 0:
            return True

        buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buffer, length + 1)
        title = buffer.value.strip()
        if title:
            windows.append((hwnd, title))
        return True

    enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(callback)
    user32.EnumWindows(enum_proc, 0)
    return windows


def bring_window_to_front(hwnd: int) -> None:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    foreground = user32.GetForegroundWindow()
    current_thread = kernel32.GetCurrentThreadId()
    target_thread = user32.GetWindowThreadProcessId(hwnd, None)
    foreground_thread = user32.GetWindowThreadProcessId(foreground, None)

    user32.ShowWindow(hwnd, SW_RESTORE)
    user32.AttachThreadInput(current_thread, target_thread, True)
    user32.AttachThreadInput(current_thread, foreground_thread, True)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    user32.SetActiveWindow(hwnd)
    user32.AttachThreadInput(current_thread, target_thread, False)
    user32.AttachThreadInput(current_thread, foreground_thread, False)


def focus_dota_window(timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for hwnd, title in visible_window_titles():
            if "dota 2" in title.lower():
                bring_window_to_front(hwnd)
                return True
        time.sleep(1.0)
    return False


def normalize_spotify_uri(uri: str | None, query: str) -> str:
    if uri:
        if uri.startswith("spotify:track:") and not uri.endswith(":play"):
            return f"{uri}:play"
        return uri
    if query == SPOTIFY_QUERY:
        return SPOTIFY_TRACK_URI
    return spotify_search_uri(query)


def spotify_search_uri(query: str) -> str:
    return f"spotify:search:{urllib.parse.quote(query)}"


def audio_levels(block: np.ndarray) -> tuple[float, float]:
    mono = block[:, 0] if block.ndim == 2 else block
    peak = float(np.max(np.abs(mono)))
    rms = float(np.sqrt(np.mean(np.square(mono))))
    return peak, rms


def calibrate(stream: sd.InputStream, block_size: int, seconds: float) -> tuple[float, float]:
    peaks: list[float] = []
    rms_values: list[float] = []
    deadline = time.monotonic() + seconds

    while time.monotonic() < deadline:
        block, overflowed = stream.read(block_size)
        if overflowed:
            continue
        peak, rms = audio_levels(block)
        peaks.append(peak)
        rms_values.append(rms)

    if not peaks:
        return 0.02, 0.01

    return float(np.percentile(peaks, 95)), float(np.percentile(rms_values, 95))


def launch(
    dota_uri: str,
    spotify_uri: str,
    delay: float,
    spotify_nudge_delay: float,
    focus_dota: bool,
    dota_focus_timeout: float,
) -> None:
    print("Clap detected. Launching Dota 2...", flush=True)
    open_uri(dota_uri)
    time.sleep(delay)
    print("Opening Spotify track...", flush=True)
    open_uri(spotify_uri)
    if spotify_nudge_delay >= 0:
        time.sleep(spotify_nudge_delay)
        send_media_play()
    if focus_dota:
        print("Waiting for Dota 2 window...", flush=True)
        focused = focus_dota_window(dota_focus_timeout)
        if focused:
            print("Dota 2 is in front.", flush=True)
        else:
            print("Could not find Dota 2 window before timeout.", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Listen for a hand clap, then launch Dota 2 and Spotify."
    )
    parser.add_argument("--device", help="Input device name or id. Leave empty for default.")
    parser.add_argument("--threshold", type=float, help="Manual clap peak threshold from 0.0 to 1.0.")
    parser.add_argument("--min-threshold", type=float, default=0.25)
    parser.add_argument("--factor", type=float, default=7.0, help="Noise multiplier after calibration.")
    parser.add_argument("--cooldown", type=float, default=4.0, help="Seconds between launches.")
    parser.add_argument("--delay", type=float, default=5.0, help="Seconds between Dota and Spotify.")
    parser.add_argument("--calibrate", type=float, default=2.0, help="Seconds to measure room noise.")
    parser.add_argument("--query", default=SPOTIFY_QUERY, help="Spotify search query.")
    parser.add_argument("--spotify-uri", help="Exact Spotify URI or URL, if you have one.")
    parser.add_argument("--dota-uri", default=DOTA_URI)
    parser.add_argument("--no-focus-dota", action="store_true", help="Do not force Dota 2 to the foreground.")
    parser.add_argument("--dota-focus-timeout", type=float, default=120.0)
    parser.add_argument(
        "--spotify-nudge-delay",
        type=float,
        default=-1.0,
        help="Seconds before sending Media Play. Use a negative value to disable it.",
    )
    parser.add_argument("--keep-running", action="store_true", help="Keep listening after launch.")
    parser.add_argument("--list-devices", action="store_true", help="List audio input devices and exit.")
    parser.add_argument("--check", action="store_true", help="Open the microphone, calibrate, then exit.")
    parser.add_argument("--test", action="store_true", help="Print microphone levels without launching.")
    args = parser.parse_args()

    if args.list_devices:
        print(sd.query_devices())
        return

    device = int(args.device) if args.device and args.device.isdigit() else args.device
    sample_rate = 44_100
    block_size = 2048
    spotify_uri = normalize_spotify_uri(args.spotify_uri, args.query)

    print("Listening to microphone. Press Ctrl+C to stop.", flush=True)
    print("Keep quiet for calibration...", flush=True)

    with sd.InputStream(
        device=device,
        channels=1,
        samplerate=sample_rate,
        blocksize=block_size,
        dtype="float32",
    ) as stream:
        room_peak, room_rms = calibrate(stream, block_size, args.calibrate)
        threshold = args.threshold or max(args.min_threshold, room_peak * args.factor)
        threshold = min(threshold, 0.95)

        print(f"Room peak: {room_peak:.3f}, room rms: {room_rms:.3f}", flush=True)
        print(f"Clap threshold: {threshold:.3f}", flush=True)
        print("Ready. Clap once.", flush=True)
        if args.check:
            print("Check complete.", flush=True)
            return

        last_trigger = 0.0
        while True:
            block, overflowed = stream.read(block_size)
            if overflowed:
                print("Audio overflow; try closing heavy apps if detection is unstable.")
                continue

            peak, rms = audio_levels(block)

            if args.test:
                bar = "#" * min(40, int(peak * 40))
                print(f"peak={peak:.3f} rms={rms:.3f} {bar:<40}", flush=True)
                continue

            now = time.monotonic()
            is_transient = peak >= threshold and rms >= threshold / 6
            is_cooled_down = now - last_trigger >= args.cooldown

            if is_transient and is_cooled_down:
                last_trigger = now
                launch(
                    args.dota_uri,
                    spotify_uri,
                    args.delay,
                    args.spotify_nudge_delay,
                    not args.no_focus_dota,
                    args.dota_focus_timeout,
                )
                if not args.keep_running:
                    print("Done.", flush=True)
                    return


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.", flush=True)
