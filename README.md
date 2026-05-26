# Clap Dota Spotify Launcher

Small Windows script: clap once, and it opens Dota 2 through Steam plus the Spotify track `Вайбмен` by `СЕРЕГА ПИРАТ`.

## Setup

Install Python 3 from <https://www.python.org/downloads/>. During install, enable `Add python.exe to PATH`.

```powershell
py -3 -m pip install -r requirements.txt
```

## Run

```powershell
py -3 clap_dota_spotify.py
```

Or run the helper:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_clap_launcher.ps1
```

Keep quiet for the first two seconds while it calibrates. After `Ready. Clap once.`, clap once near the microphone.

The script opens the exact Spotify track URI with `:play` five seconds after starting Dota 2, then waits for the Dota 2 window and brings it to the foreground.

If Spotify opens the track but does not play it, you can enable the extra Windows Media Play fallback:

```powershell
py -3 clap_dota_spotify.py --spotify-nudge-delay 3
```

## Tune sensitivity

If it triggers too easily:

```powershell
py -3 clap_dota_spotify.py --threshold 0.45
```

If it does not hear the clap:

```powershell
py -3 clap_dota_spotify.py --threshold 0.18
```

To see raw microphone levels without launching anything:

```powershell
py -3 clap_dota_spotify.py --test
```

To choose another microphone:

```powershell
py -3 clap_dota_spotify.py --list-devices
py -3 clap_dota_spotify.py --device 1
```

## Use another exact Spotify track link

To open a different specific track, copy its Spotify URI or link and pass it like this:

```powershell
py -3 clap_dota_spotify.py --spotify-uri "spotify:track:PASTE_TRACK_ID_HERE"
```

or:

```powershell
py -3 clap_dota_spotify.py --spotify-uri "https://open.spotify.com/track/PASTE_TRACK_ID_HERE"
```

To skip forcing Dota 2 to the foreground:

```powershell
py -3 clap_dota_spotify.py --no-focus-dota
```
