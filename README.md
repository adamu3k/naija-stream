# Naija Stream
A streaming setup for OBS: scenes and graphics for games and church, one control panel, a Bible and song dock that listens, and streaming to several platforms. Works on Windows and Linux. Everything runs on your own computer.

## Go live
Open **Naija Stream**. It starts OBS, the control panel and your platform pages.
1. Pick your game, or Church Service, in the panel.
2. Check camera and sound.
3. Press Go live.

| Linux keys | Windows keys | What |
|---|---|---|
| Super+F8 | Ctrl+Alt+F8 | Microphone on or off |
| Super+F9 | Ctrl+Alt+F9 | Instant replay (last 30 seconds) |
| Super+F10 | Ctrl+Alt+F10 | Slow-motion replay |

## Windows
Download `Naija-Stream-Setup.exe` from Releases and open it, or extract `Naija-Stream-Windows.zip` and double-click Install. Needs Windows 10 or 11 and OBS 33 or newer; if OBS is missing, setup can get it.
Setup checks the processor and graphics card and chooses the video quality and encoder for them. Your own OBS scenes, profiles and keys stay. Windows may show "Windows protected your PC" because the file is not signed: choose More info, then Run anyway.

## Bible, songs and music
Open it from the top of the control panel. On Windows it is also inside OBS: Docks, Bible, Songs and Music.
- **Listen** finds verses that are spoken, with how sure it is in percent. Press one to show it. Move the slider to hide weaker matches.
- **Listening settings**: which sound to listen to, and whether very sure matches go on screen by themselves.
- **Songs**: search lyrics online by title and artist, then press a slide to show it. Songs you have saved are recognised when they are sung. Songs you have not saved must be searched by name.
- **Music**: add your own files as background music. It gets quieter while you talk.

Listening works offline; no sound leaves the computer. It understands English. Online lyrics come from lrclib.net, and only the title and artist you type are sent. Your church or channel needs its own licence to show song lyrics.

## Sound
Choose the device for the microphone, the mixer or sound card, and the PC sound in the control panel. Type of sound: voice (cleans up noise), mixer (only protects from loud peaks) or raw.
Recordings have five sound tracks: 1 everything, 2 microphone, 3 game, 4 everything without music, 5 music only.

### Twitch videos without music
With "Keep background music out of Twitch" on, Twitch gets track 4. If Twitch is an extra platform (through Aitum Multistream), the live Twitch stream also has no background music. If Twitch is your main service in OBS Settings, Stream, viewers hear the music live and only the saved video leaves it out.

## Cameras
- **USB, built in or capture card**: pick it in the panel.
- **Phone over Wi-Fi (SRT)**: choose it, install Larix Broadcaster on the phone and type the address shown. On Linux with the ufw firewall, allow it once: `sudo ufw allow from 192.168.0.0/16 to any port 9710:9711 proto udp`. On Windows, choose Allow when the firewall asks.
- **Network camera**: paste its rtsp://, srt:// or http:// link.
- **NDI**: install DistroAV from https://distroav.org and the NDI Runtime it asks for, then restart OBS. NDI has its own licence, so it is not included.

## Graphics Studio
Lower thirds, news ticker, Bible (King James and World English), lyrics, sermon notes, quotes, giving with a QR code, announcements and a run sheet. Enter shows the preview, Esc clears the screen, left and right arrows change the lyrics slide. Check giving numbers twice before showing them.

## Good to know
- Change names, colours or camera positions for good: edit `app/design.py`, close OBS, run `python3 app/build_obs.py fc26`. This replaces that game's scenes; old ones go to `backups`.
- On Linux with Wayland, OBS cannot show web docks, so the Bible page opens in its own window.
- Linux: turn off the background service with `systemctl --user disable --now naija-stream`.
- Stream keys are stored by OBS, never in this folder's code. `backups` can contain them: do not share that folder.

## For developers
`python3 tests/test_heard.py` checks verse finding. `python3 app/windows/make.py` builds the Windows zip. GitHub Actions builds the installer and tests it on Windows.
Other people's work is listed in [THIRD-PARTY.md](THIRD-PARTY.md).
