# Naija Stream guide

Naija Stream puts Bible verses, song lyrics, names, giving details and more on your live stream, and on a second screen in the church. It works with OBS Studio or vMix, on Windows, Linux and Mac.

Open it in the browser at `http://127.0.0.1:7788`, or from the docks inside OBS.

## The pages

| Page | What it is for |
| --- | --- |
| Stream control (`/panel`) | Go live, record, scenes, cameras, sound, phone control, the second screen outputs, updates |
| Graphics (`/studio`) | Prepare and show every graphic, with a preview before it goes on air |
| Dock (`/dock`) | The quick control during the service: Bible, songs, names, music, sound, cameras, second screen, help |
| vMix (`/vmix`) | Connect vMix and add the pages to it |
| Room screen (`/screen?for=room`) | The second screen for the projector or TV: only the Bible and songs |
| Stage screen (`/screen?for=stage`) | The screen for the preacher: the words, the time, a timer, the next slide and messages |
| Help (`/help`) | This guide |

## The dock, tab by tab

### Bible
- **Listen**: the app hears the preacher and lists the verses that are read or quoted. Press one to show it. "Put on screen by itself" shows a verse alone when it is sure enough.
- **Find a verse**: type `jo 3:16`, `John 3:16-18`, `Rom 8:28; John 3:16`, `john three sixteen`, or any words. Up and down choose, Tab fills in the book, Enter shows it.
- **Previous verse / Next verse** step through the chapter.
- **Type it yourself**: a paraphrase, a summary or your own words, shown like a verse.
  - The small label (Paraphrase, My words, Summary...) shows next to the reference. Press a label button to fill it in.
  - An **empty line splits the words into parts**. Each part is shown on its own; press a part, or Previous part and Next part.
  - The preview box shows how it will read. **Ctrl+Enter** shows it.
  - **Start from the verse** fills the words of the reference, ready to change.
  - **Save** keeps it. Saved words are found while listening too, and you can search them once you have five or more.
- **Add a Bible file**: XML (Zefania, OpenSong, OSIS, USFX), USFM, JSON, CSV, plain text, or a ZIP of these.

### Songs
- **Type, paste or add lyrics**: an empty line starts a new slide. The slides appear as you type; press one to put it up **without saving** (good for a song that was not planned). "Show without saving" does the same with the first slide.
- **Split long slides** cuts every slide into 2, 3, 4 or 6 lines.
- **Tidy up** takes out chords, "Verse 1" labels and copyright lines.
- **Ctrl+Enter** saves and shows.
- **Heard songs**: songs you saved are found while they are sung.
- **Find a song**, **Your songs**, **Get lyrics online**, and dropping lyrics files (TXT, LRC, Word, ChordPro, SongSelect, OpenLyrics, OpenSong).

### Show on: Stream, or Second screen only
With **Second screen only** chosen, the red **Clear** button at the top clears the second screen instead of the stream.
At the top of the Bible and Songs tabs.
- **Stream**: what you press goes on the stream. The room screen shows it too when it follows the stream.
- **Second screen only**: the stream does not change. Only the room and stage screens show it. A yellow line around the top of the dock reminds you.

### A− and A+ for what is on screen
Next to "Show on", the dock shows what is on air now (a verse, lyrics, a name...). A− and A+ make **that graphic** smaller or bigger at once. With "Second screen only" they change the room screen.

### Names
One person's name, or two people side by side. Change a name and it changes on screen at once.

### Music, Sound, Cameras
Background music from your files or YouTube, quieter while you talk. Sound: hear what goes to the stream in headphones. Cameras: choose cameras, change scenes, mute the microphone, record, go live (two presses).

### Slides
Slides, pictures and videos, in one tab.
- **Slides**: add a PDF or pictures (open **Add a PDF or pictures**). Each PDF page or picture becomes one slide. PowerPoint, Keynote or Google Slides: save or download as PDF first. The PDF is turned into pictures on this computer; nothing is sent anywhere.
- **Previous** and **Next**, the left and right arrow keys, or press a slide. The big picture shows the slide that is up now.
- **Full screen** or **Small, in a corner**. Slides can stay up with a name or a verse. **Hide slides** takes them off.
- With **Show on: Second screen only**, the slides go to the room and stage screens and the stream keeps what it shows. The stage screen also shows the next slide.
- **Picture or video**: a picture from My pictures, or a video, as **picture-in-picture** in a corner, a **small lower third** with a caption, or **full screen**. **Show it** and **Hide it**. Add videos in Graphics, **Pictures and video** (MP4 or WebM). There you can also choose the size, repeat, play the video's sound on the stream, and hide it by itself when it ends.

### Screen
The control for the second screens during the service:
- **Clear the second screen**: takes everything off the room and stage screens, the way Clear works for the stream. The next thing you put up comes back on them.
- **Follow the stream**: on, the room screen shows the verses and songs that are on the stream. Off, it only shows what you send to it.
- **Black room screen**: blanks the projector, for example during prayer.
- **Back to what is on the stream**: ends what you sent to the screen only.
- **Message to the stage**: a message only the preacher sees, such as "Five minutes left". Ready-made messages are one press away.
- **Timer for the preacher**: Start, Pause, Reset, and one or five minutes more or less. It turns yellow at five minutes and red, counting over, when time is up.
- **Time on the screens**: a clock on the room screen and on the stage screen, and a button for the clock on the stream.
- **Size of the words** on each screen.

### Help
Short notes on every tab, and a link to this guide.

## The second screen

There are two second screens. Neither shows cameras, names or the other stream graphics.

- **Room screen**: only the Bible and songs, big and clear, for a projector or a TV in the church. You choose which kinds it shows (verses, lyrics, sermon notes, quotes, announcements, title cards), its background (your church colours, black, your background picture, green for keying, or clear), where the reference goes, lyrics in capitals, and an optional clock.
- **Stage screen**: for the preacher and the people on the stage. Black, with the clock (big at the top, in a corner, or big and faint), the timer, the words on screen now, the next song slide, and your messages.

Settings: Graphics, Second screen. It shows both screens live.

### Sending them out (Stream control, Second screen)

| How | What to do |
| --- | --- |
| Second monitor, TV or projector on HDMI, USB-C or a dock station | Plug it in. Choose it under "Full screen on" and press **Show it there**. OBS opens it full screen there. To close it, right-click it, Close. |
| A window | **In a window**, then drag it where you want. |
| NDI | Install DistroAV (the NDI plugin for OBS) and the NDI runtime, restart OBS, press **Send by NDI**. It appears on the network as "Naija Room Screen" or "Naija Stage Screen". |
| Another computer, smart TV, or OBS on another PC | Turn on **Phone and tablet**. Each screen gets a link and a QR code. Open it in any browser on the same network, or in OBS as a Browser source (1920 x 1080). It can only show; it cannot press anything. **New screen links** stops old links. |
| This PC's browser | **Open on this PC**, then **Full screen**. In Chrome and Edge, **Full screen on another screen** picks the monitor. |
| vMix | On the vMix page or in Stream control: **Fullscreen 2** (another monitor), or **Output 2, 3 or 4** (send that output by NDI or SRT in vMix: Settings, Outputs / NDI / SRT). |

OBS gets two scenes for this: `[Screen] Room` and `[Screen] Stage`. They are made the first time you need them. Never put them on the stream; they are for the projector.

### Bringing in another computer's screen
Stream control, Second screen, **Other screen**: a web page or screen link (for example the room screen of another Naija Stream PC), or an NDI source (press **Find NDI sources**). It goes into the scene "Other Screen", which you put on air like any scene. An HDMI capture card from another computer works too: add it as a camera.

## Clock
- **On the stream**: Graphics, Clock. Top left, top right, top middle, bottom left, bottom right, or big and faint (watermark). Three looks, 24-hour, seconds, and the day and date. It stays up when you clear the screen.
- **On the room and stage screens**: dock, Screen tab, or Graphics, Second screen.
- Every clock uses the time of the streaming PC, so all screens agree even if a TV's own clock is wrong.

## Text size and fonts
Graphics, Text and fonts (also in the dock, Listening settings, and in Stream control).
- **All writing** changes everything.
- Each graphic has its own size: Bible verses, lyrics, lower thirds, giving, sermon notes, quotes, announcements, title cards, the news ticker, the clock, the room screen and the stage screen.
- Fonts: built in, installed on the PC, or font files you add.
- A− and A+ in the title of the control pages make those pages bigger for your own eyes; they do not change the stream.

## Phone and tablet
Stream control, Phone and tablet, **Turn on**. Scan the QR code, or type the address and the 6-digit code. Only devices you connect can control the app, and only on your own network. Windows asks once for permission in its firewall. On Linux with ufw: `sudo ufw allow from 192.168.0.0/16 to any port 7789 proto tcp`.

## vMix
Choose vMix at the top of Stream control, then open the vMix page: choose your inputs, add the pages, and the graphics come out on an overlay channel. The second screens: see above. For your own vMix titles, add a Data Source with `http://127.0.0.1:7788/data/live.csv` (or `.xml`, `.json`). It has the verse, lyrics, names, sermon, giving, the preacher's timer (`timer`) and the stage message (`stage_message`).

## Installing and updating

| System | Install | Update |
| --- | --- | --- |
| Windows | Naija-Stream-Setup.exe from the newest release | Stream control, Updates, **Update now** |
| Linux | `git clone https://github.com/adamu3k/naija-stream && cd naija-stream && ./install.sh` | `cd naija-stream && git pull && ./install.sh --no-plugins --yes`, or Update now |
| Mac | Download the code (or Naija-Stream-Mac.zip from the release), then in Terminal: `cd naija-stream && ./install-mac.sh` | Stream control, Updates, **Update now**, or download again and run `./install-mac.sh --yes` |

Mac notes: OBS 30 or newer from obsproject.com, macOS 13 or newer. The plugins for the vertical stream, extra platforms and NDI have their own Mac installers (links at the end of the installer). Allow the camera and microphone when macOS asks.

Your settings, pictures, music, songs and recordings stay when you update.

## Keyboard
- Graphics: Enter sends the preview on air when you are not typing, Esc clears the screen, left and right arrows change the lyrics slide (on the Slides page: the slide).
- Dock, Slides tab: left and right arrows change the slide.
- Dock: Ctrl+Enter shows typed words or saves and shows a typed song.

## When something does not work
- **The second screen is empty**: is "Follow the stream" on, and is that kind ticked in Graphics, Second screen? Or send it with "Second screen only".
- **A TV does not open the screen link**: Phone and tablet must be on, and the TV on the same network. Try another address of the PC.
- **No NDI button**: DistroAV and the NDI runtime are not installed in OBS yet.
- **vMix did not add the page**: add it by hand: Add Input, Web Browser, paste the link from the vMix page, Width 1920, Height 1080, and give it the name shown.
