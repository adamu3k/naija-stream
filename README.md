# Naija Stream
A streaming setup for OBS and vMix: scenes and graphics for games and church, one control panel, a Bible and song dock that listens, and streaming to several platforms. Works on Windows, Linux and Mac. Everything runs on your own computer. A second screen shows only the Bible and songs on a projector or TV, and a stage screen gives the preacher the time.

The full guide is in [overlays/guide.md](overlays/guide.md), and in the app under **Help**.

## Install
**Windows**: download `Naija-Stream-Setup.exe` from [Releases](https://github.com/adamu3k/naija-stream/releases) and open it. More below.

**Linux** (Arch, Omarchy, Ubuntu, Debian, Fedora):
```
git clone https://github.com/adamu3k/naija-stream
cd naija-stream
./install.sh
```
**Update on Linux**: press **Update** in Stream control, or run `cd naija-stream && git pull && ./install.sh --no-plugins --yes`. Your settings, pictures and music stay.

It installs OBS and what it needs, builds the OBS plugins (Aitum Multistream, Aitum Vertical, Move Transition, Replay Source, Source Record, Shaderfilter, Composite Blur, Advanced Masks, Browser Transition, PipeWire Audio Capture), adds the scenes, the background service and a menu entry. Close OBS first. Building the plugins takes 5 to 15 minutes the first time; plugins you already have are kept. `./install.sh --help` lists the options. Run it again to update.

**Mac** (macOS 13 or newer, OBS 30 or newer from obsproject.com): download the code (or `Naija-Stream-Mac.zip` from Releases), then in Terminal:
```
cd naija-stream
./install-mac.sh
```
It adds the scenes, the control panel (it starts when you log in) and a Naija Stream shortcut on the Desktop. The OBS plugins are not built on a Mac; the installer lists their Mac installers. Update with **Update** in Stream control. The Mac version has not been tested on a real Mac yet; please report what you find.

On Windows, Browser Transition and PipeWire Audio Capture are not included: the first has no Windows version, and the second is for Linux only.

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

### OBS status
The panel and the dock say exactly what is going on: **OBS is ready**, **OBS is closed**, **OBS is open and still starting**, or **OBS is open, but its remote control is off**. For the last one press **Fix OBS connection**, then restart OBS. A setting that one profile lacks, like the replay buffer, no longer makes the panel think OBS is closed.

### Updates
In the control panel, **Updates**, press **Check for updates**. It lists what changed since your version. **Update now** downloads the newest version from GitHub, keeps a copy of the old one in `Streaming/backups`, and restarts Naija Stream. Your settings, pictures, songs, music, Bibles you added and recordings stay as they are.

## Windows
Download `Naija-Stream-Setup.exe` from Releases and open it, or extract `Naija-Stream-Windows.zip` and double-click Install. Needs Windows 10 or 11 and OBS 33 or newer; if OBS is missing, setup can get it.
Setup checks the processor and graphics card and chooses the video quality and encoder for them. Your own OBS scenes, profiles and keys stay. Windows may show "Windows protected your PC" because the file is not signed: choose More info, then Run anyway.

## Stream check: no dropped frames, green signal
In the control panel, **Stream check** finds what makes a stream drop frames or show a red or yellow signal, and fixes it.
- **Check this PC** measures your upload speed (it sends 20 MB of random data to Cloudflare), looks at your OBS settings and your last streams, and lists what is wrong.
- It also checks that OBS answers, Cloudflare WARP (if installed), free space for recordings and the replay buffer.
- **Cloudflare WARP**: on some internet lines the route to YouTube and Facebook is slow even when the line is fast. On one Ghana line a test stream dropped 61% of frames without WARP and 0% with it. Install the free 1.1.1.1 / WARP app and connect it before you go live; Fix connects it if it is installed.
- **Fix problems** turns off Killer network control, which limits how fast OBS may upload on many gaming laptops; sets the High performance power plan; lowers any bitrate a platform refuses (Facebook takes at most 6000 kbps); and lets OBS lower the quality for a moment instead of dropping frames. Windows asks for permission once.
- **Quality for every platform**: 1080p 60 frames (6000 kbps), 1080p 30 (4500), 720p 60 (4500) or 720p 30 (3000). Every platform accepts these.
- **Facebook refused the stream key**: Facebook keys stop working after each live. In Facebook Live Producer, copy a new key or turn on "Use a persistent stream key", then paste it in OBS, Settings, Stream.

### TikTok with TikTok LIVE Studio
TikTok LIVE Studio needs no stream key. Press **Send vertical to TikTok LIVE Studio**: the vertical scenes go to the OBS Virtual Camera. In TikTok LIVE Studio choose Add source, Video capture device, OBS Virtual Camera, then go live there. The main stream keeps going to YouTube, Facebook and the others.

## Bible, songs and music
Open it from the top of the control panel. On Windows it is also inside OBS: Docks, Bible, Songs and Music.
- **Listen** finds verses that are spoken, with how sure it is in percent. Press one to show it. Move the slider to hide weaker matches.
- **Listening settings**: which sound to listen to, and whether very sure matches go on screen by themselves.
- **Paraphrase**: verses said in other words are found too. What is heard is compared with several Bibles, and the ones you added, and shown in your chosen Bible. Turn it off in Listening settings. It can still be wrong: with the slider low, look before you press.
- **Type it yourself**: type a paraphrase or any words with a Bible reference and show them like a verse. "Start from the verse" fills in the Bible text to change. Saved ones are also found while listening.
- **How a verse appears**: a box above the lower part of the screen, or a **band across the bottom**. The band uses your background picture (or the colour of your look), with your church logo and name on the right and the second logo in the corner; each can be switched off in Graphics Studio, Bible.
- **Find a song**: type a title or any line. Matching slides are listed as you type; up and down choose, Enter shows that slide. Nothing saved? The last choice searches online.
- **Type, paste or add lyrics**: in Songs. Paste words copied from the internet, or drop files: text, LRC, SRT, Word (.docx), ChordPro, SongSelect, OpenLyrics or OpenSong. Tidy up takes out chords, "Verse 1" labels and copyright lines and makes short slides. Songs can be edited and removed.
- **Songs**: search lyrics online by title and artist, then press a slide to show it. Songs you have saved are recognised when they are sung. Songs you have not saved must be searched by name.
- **Music**: add your own files as background music. It gets quieter while you talk.
- **Sound**: hear yourself. For each sound (microphone, mixer, PC sound, background music) choose "Hear it" (you and the stream) or "Only me" (not sent to the stream), see its level, change the volume and switch noise clean-up. "Hear everything" lets you hear the whole stream in headphones.
- **Music from YouTube**: in Music, choose YouTube, then search by name or paste a link. It plays inside OBS through YouTube's own player (nothing is downloaded) and gets quieter while you talk. Searching by name needs a free YouTube Data API key, added once in YouTube settings; links work without it. Copyrighted songs can get a stream muted or taken down.
- **Cameras**: choose camera 1 and camera 2, mute the mic, record, and switch scenes, without leaving the dock.

The dock fits any width. Made narrow, the tabs turn into icons and the buttons stack, so it can sit beside the OBS preview. The dot in the tab bar is green when OBS is ready, red when live, and yellow while OBS starts.

Listening works offline; no sound leaves the computer. It understands English. Online lyrics come from lrclib.net, and only the title and artist you type are sent. Your church or channel needs its own licence to show song lyrics.

## Sound
Choose the device for the microphone, the mixer or sound card, and the PC sound in the control panel. Type of sound: voice (cleans up noise), mixer (only protects from loud peaks) or raw.
Recordings have five sound tracks: 1 everything, 2 microphone, 3 game, 4 everything without music, 5 music only.

### Twitch videos without music
With "Keep background music out of Twitch" on, Twitch gets track 4. If Twitch is an extra platform (through Aitum Multistream), the live Twitch stream also has no background music. If Twitch is your main service in OBS Settings, Stream, viewers hear the music live and only the saved video leaves it out.

## Cameras
Up to 6 cameras. Press **Add camera 3** (and so on) in Stream control or in the dock, Cameras. Each new camera gets its own scene, **Camera 3**, a copy of your main camera scene with the same graphics. With three cameras or more there is also **All Cameras**, every camera side by side. **Remove** takes away a camera you added and its scene. Each camera can be USB, a phone, a network camera or NDI.
- **USB, built in or capture card**: pick it in the panel.
- **Phone over Wi-Fi (SRT)**: choose it, install Larix Broadcaster on the phone and type the address shown. Each camera has its own address (port 9710 for camera 1, 9711 for camera 2 and so on). On Linux with the ufw firewall, allow it once: `sudo ufw allow from 192.168.0.0/16 to any port 9710:9715 proto udp`. On Windows, choose Allow when the firewall asks.
- **Network camera**: paste its rtsp://, srt:// or http:// link.
- **NDI**: install DistroAV from https://distroav.org and the NDI Runtime it asks for, then restart OBS. NDI has its own licence, so it is not included.

## Phone and tablet
Control everything from a phone, tablet or another computer on the same network. In Stream control, **Phone and tablet**, press **Turn on** (on Windows choose Yes once, so the firewall lets your network in). Then scan the QR code, or type the address and the 6-digit code. The phone opens Bible, songs, names, music, sound and cameras, with Go live and links to Stream control and Graphics.
- Only devices you connect can control the app. Remove a device, make a new code or turn it off in the same place. Keep the code private.
- The connection is not encrypted, so use your own Wi-Fi, not a public or guest one. It does not work over the internet.
- On Linux with the ufw firewall, allow it once: `sudo ufw allow from 192.168.0.0/16 to any port 7789 proto tcp`.
- Some routers keep Wi-Fi devices apart ("AP isolation" or a guest network). If the page does not open, use the main Wi-Fi.

## Second screen: room and stage
Two screens that are not the stream, so the people in the church see only what they need.
- **Room screen**: only the Bible and songs, big, for a projector or TV. It follows the stream, or shows what you send to it only. Background: church colours, black, your picture, green or clear. Optional clock.
- **Stage screen**: for the preacher: the time, a timer (yellow at 5 minutes, red when over), the words on screen, the next song slide and your messages ("Five minutes left").
- **Send them out** in Stream control, **Second screen**: full screen on a second monitor, TV or projector (HDMI, USB-C, dock station), in a window, by NDI (with the DistroAV plugin), or as a link for a smart TV, another PC or another OBS on the network (it only shows; it cannot control). With vMix: Fullscreen 2 or Output 2 to 4.
- **Bring in another computer's screen**: Other screen, from a link or NDI, as the scene "Other Screen".
- **Control** in the dock, **Screen** tab: follow the stream, black screen, messages, timer, clocks and sizes. At the top of the Bible and Songs tabs, **Show on: Second screen only** sends verses and songs to the screens without changing the stream.

## Slides, pictures and video
- **Slides**: a PDF or pictures, one slide each (PowerPoint: save as PDF). Full screen or small in a corner, on the stream or on the second screen only. Next and previous in the dock's **Slides** tab, with the arrow keys or by pressing a slide. The PDF is made into pictures on your computer with PDF.js.
- **Pictures and video**: a picture or a video as picture-in-picture, a small lower third with a caption, or full screen. It can stay up with a name or a verse. Videos: MP4 or WebM, in Graphics, **Pictures and video**.
- **Clear the second screen**: in the dock's Screen tab, or the Clear button with **Second screen only** chosen.

## Clock and text sizes
A clock on the stream (Graphics, **Clock**: corner, top, or big and faint), and on the room and stage screens. All use the time of the streaming PC. Every graphic has its own text size in Graphics, **Text and fonts**, and A− and A+ in the dock change the one that is on screen now.

## Typing your own words
In the dock, **Type it yourself** (Bible) shows a paraphrase like a verse: an empty line makes parts you show one by one, the label buttons fill in Paraphrase, My words or Summary, and a preview shows how it reads. In **Songs**, the slides appear as you type; press one to show it without saving, or **Split long slides** to make short ones. Ctrl+Enter shows.

## Names of the people on screen
Open **Names** in the dock or on your phone. Press a name to show it, press **Edit** to change it (a name that is on screen changes at once), or choose two people and press **Show both names** for one name on each side. The Two People scene uses the same two names.

## vMix
Windows only. Open **vMix** at the top of the control panel.
1. In vMix: Settings, Web Controller, tick Enabled. The page connects by itself.
2. Add your cameras and microphone in vMix, then choose them on the page.
3. Tick the scenes you want and press **Add to vMix**. It adds the live graphics (lower thirds, verses, lyrics, giving), background music and the scenes, with your cameras placed in them.
4. In Stream control choose **I stream with: vMix**. Go live, Record, Mute mic and the scene buttons now work vMix.

The Bible, songs, lower thirds and run sheet are used the same way as with OBS. The page can also switch inputs, fade to black, and set the volume and solo of each sound. Set your platforms and stream keys in vMix itself.
- If vMix does not take a page by itself, the links are listed: in vMix, Add Input, Web Browser, 1920 x 1080.
- Your own vMix titles can be filled through a Data Source: `http://127.0.0.1:7788/data/live.csv` or `live.xml`.
- Each scene is one vMix input, or two with a camera. Small vMix editions allow few inputs.
- Only with OBS: instant replay, vertical scenes, music that gets quieter while you talk, and Stream check.
- vMix support was tested against the vMix manual with a simulated vMix, not yet with vMix itself.

## Graphics Studio
Lower thirds, news ticker, Bible, lyrics, sermon notes, quotes, giving with a QR code, announcements, title cards, logo corner, your own pictures and a run sheet. Enter shows the preview, Esc clears the screen, left and right arrows change the lyrics slide. Check giving numbers twice before showing them.

### More than one church
**Church details** has a card for each church. Press **Open** and its details, lower thirds, giving, pictures, colours and run sheet come back; the church you leave is saved by itself. You can also change church at the top of Graphics Studio. Songs and Bibles are shared by all. Churches are kept on your computer, in `Streaming/churches`.

### Your church's look
In **Church details**:
- Add your logo, a second logo (for example the event or programme), and a background picture.
- Choose the look. **Gold light** gives warm gold light with deep red. It is used for church scenes, verses, the ticker and title cards. **Standard** keeps the plain colours. There are also Royal (purple and gold), Ocean, Emerald, Kente, Wine, Sunrise, Midnight silver, Teal and Harvest. If you add a background picture, church scenes use it, with the camera spots left clear.

**Logo corner**: your logo, a line of words, and what is happening now (Praise and worship, Sermon, Offering and so on). Put it in any corner, or drag it anywhere on the preview, and change its size. It stays up when you clear the screen. The **second logo** has its own place and size: next to the first logo, any corner, or anywhere you drag it (choose "Drag moves: second logo" first).

**Title card**: a full-screen word like WELCOME or OFFERING over gold light, with your logos and a white band underneath.

**Giving**: one wide panel with your heading, every way to give in large writing, and a QR code. The QR code can hold your giving link, the giving details as text (a phone shows them when scanned), or your own QR picture, such as a mobile money merchant QR, with words under it like "Scan to give".

**Text and fonts**: make the writing on screen bigger or smaller, for everything or per graphic (Bible verses, lyrics, lower thirds, giving, the rest). Choose a font for verses and lyrics and one for names and titles: built in, installed on this PC, or a font file you add (TTF, OTF, WOFF). **A−** and **A+** at the top of every control page make the writing on those pages bigger.

**Lower thirds**: the Gold speaker style has a label above the name (SPEAKER, THEME, HOST) and a photo of the person, with its background removed.

### Adding your own graphics
Open **My pictures** and drop pictures on it, or click to choose. Find a picture by name, order the library (newest, name, wide or tall first), show only wide, tall or clear-background pictures, rename them, and tick several for a **slideshow** that changes every few seconds until you stop it or hide the pictures. PNG, JPG or WebP files work, for example lower thirds or slides made in Photoshop or Canva.
- A wide picture shows on the main stream and a tall one on the vertical stream. Use the screen sizes 1920 x 1080 and 1080 x 1920.
- A PNG with clear parts shows the camera through the clear parts. "Fill the screen" stretches a picture to the whole screen.
- **Remove background** cuts a person or logo out of a photo and saves it as a new picture. The first time, it downloads the remover (44 MB). It works offline after that and takes about a second.
- **Use as** turns a picture into the logo, second logo, background, Welcome scene picture or announcement flyer. **In use now**, at the top of My pictures, shows each of them with a **Remove** button. The Welcome scene picture is also shown, with Remove, in Lower thirds.
- A person's photo for the Gold speaker lower third is chosen in Lower thirds.

Pictures stay on your computer, in `Streaming/media/lib`.

## Bible versions
31 Bibles come with it. You can pick one in the Bible dock and in Graphics Studio.
- **English**: KJV, WEB, ASV, BSB, MSB, LSV, YLT, Darby, Webster, BBE, Geneva 1599, Douay-Rheims, T4T and FBV.
- **Africa**: Twi (Akuapem and Asante), Ewe, Yoruba, Igbo, Hausa, Swahili, Lingala and Shona.
- **Other languages**: French, Spanish, Portuguese, German, Arabic, Chinese, Korean and Russian.

They are public domain or free to share (CC BY-SA). NIV, NKJV, ESV and most modern versions are copyrighted, so they are not included.

**Search as you type.** Type a few letters and the book is filled in (`joh` becomes John), Tab accepts it, then type `3:16` and press Enter to show the verse. Words work too: `faith hope` lists matching verses. Up and down arrows choose; Esc closes the list.

It also understands `john three sixteen`, misspelt books, `John 3:16,18` and `Rom 8:28; John 3:16`. If the words are not found, it lists verses with the same meaning. **Search settings** limits it to a part of the Bible, to exact words, or to the meaning.

**Add your own Bible.** In the dock, open "Add a Bible file" and drop one or several files. It accepts XML of any common kind (Zefania, OpenSong, OSIS, USFX and others), USFM, JSON, CSV, plain text, and ZIP files of these. The name is taken from the file. It must have at least 1000 verses. Only add Bibles you are allowed to use.

## Good to know
- Change names, colours or camera positions for good: edit `app/design.py`, close OBS, run `python3 app/build_obs.py fc26`. This replaces that game's scenes; old ones go to `backups`.
- On Linux with Wayland, OBS cannot show web docks, so the Bible page opens in its own window.
- Linux: turn off the background service with `systemctl --user disable --now naija-stream`.
- Mac: turn it off with `launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/com.naijastream.server.plist`.
- Stream keys are stored by OBS, never in this folder's code. `backups` can contain them: do not share that folder.

## For developers
`python3 tests/test_heard.py` checks verse finding. `python3 tests/test_church.py` checks Bible and lyrics files, churches and vMix (simulated). `python3 tests/test_remote.py` checks phone control and names. `python3 tests/test_screen.py` checks the second screens, the clock, typed words and the Mac settings. `python3 app/bible/make.py <folder>` rebuilds the Bibles from eBible.org downloads. `python3 app/windows/make.py` builds the Windows zip. GitHub Actions builds the installer and tests it on Windows.
Other people's work is listed in [THIRD-PARTY.md](THIRD-PARTY.md).
