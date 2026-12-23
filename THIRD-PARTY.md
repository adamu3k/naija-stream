# Other people's work used here

In this repository:
- Fonts in `overlays/fonts`: SIL Open Font License (Archivo Black, Urbanist, Newsreader and others; each licence file sits next to its font)
- `overlays/qrcode.js`: qrcode-generator 2.0.4 by Kazuhiko Arase, MIT
- `overlays/pdf/`: PDF.js 6.5.438 (legacy build) by Mozilla, Apache License 2.0 (`overlays/pdf/LICENSE-pdfjs.txt`). Turns PDF pages into slides in your browser.
- `app/bible`: 31 Bibles from eBible.org (https://ebible.org). The texts are unchanged, only stored in another file format. Public domain, or Creative Commons Attribution-ShareAlike 4.0 (https://creativecommons.org/licenses/by-sa/4.0/) as listed:
  - King James Version (KJV): public domain
  - World English Bible (WEB): public domain
  - American Standard Version 1901 (ASV): public domain
  - Berean Standard Bible (BSB): public domain
  - Majority Standard Bible (MSB): public domain
  - Literal Standard Version (LSV): © 2020 Covenant Press, CC BY-SA 4.0
  - Young's Literal Translation (YLT): public domain
  - Darby Translation (DARBY): public domain
  - Webster Bible (WBT): public domain
  - Bible in Basic English (BBE): public domain
  - Geneva Bible 1599 (GNV): public domain
  - Douay-Rheims 1899 (DRB): public domain
  - Translation for Translators (T4T): © 2008-2017 Ellis W. Deibler, Jr., CC BY-SA 4.0
  - Free Bible Version (FBV): © 2018 Dr. Jonathan Gallagher, CC BY-SA 4.0
  - Twi Bible (Akuapem) (TWI): © 1996, 2020 Biblica, Inc., CC BY-SA 4.0
  - Twi Bible (Asante) (ASANTE): © 1996, 2020 Biblica, Inc., CC BY-SA 4.0
  - Ewe Bible (EWE): © 1988, 2006, 2020 Biblica, Inc., CC BY-SA 4.0
  - Yoruba Bible (Bibeli Mimọ) (YOR): © 2009, 2017 Biblica, Inc., CC BY-SA 4.0
  - Igbo Bible (IGBO): © 2020 Biblica, Inc., CC BY-SA 4.0
  - Hausa Bible (Littafi Mai Tsarki) (HAU): © 2009, 2020 Biblica, Inc., CC BY-SA 4.0
  - Swahili Bible (Kiswahili) (SWA): © 1984, 1989, 2009, 2015 Biblica, Inc., CC BY-SA 4.0
  - Lingala Bible (LIN): © 2020 Biblica, Inc., CC BY-SA 4.0
  - Shona Bible (SNA): © 2005, 2018 Biblica, Inc., CC BY-SA 4.0
  - French Louis Segond 1910 (LSG): public domain
  - Spanish Reina-Valera 1909 (RV1909): public domain
  - Portuguese World Bible (BLM): public domain
  - German Luther Bible 1912 (LUT1912): public domain
  - Arabic Van Dyck Bible (SVD): public domain
  - Chinese Union Version (simplified) (CUVS): public domain
  - Korean Bible 1910 (KOR1910): public domain
  - Russian Synodal Bible (SYNOD): public domain

Downloaded when the Windows package is built (`app/windows/parts.json` lists every link and checksum):
- OBS plugins, GPL-2.0: Aitum Multistream, Aitum Vertical, Move Transition, Source Record, Replay Source, Shaderfilter, Composite Blur, Advanced Masks
- Python (PSF licence), sherpa-onnx (Apache 2.0), numpy (BSD), python-sounddevice with PortAudio (MIT), cffi (MIT), pycparser (BSD), ONNX Runtime 1.32.0 (MIT)

Built from source by `install.sh` on Linux, from each project's own repository (GPL-2.0): the plugins above plus Browser Transition and PipeWire Audio Capture. SIMDe headers (MIT) are fetched if the system has none.

Downloaded when first used:
- Kroko community speech model for English, CC BY-SA.
- The background remover: the "silueta" model from rembg by Daniel Gatis (MIT), a smaller U-2-Net (Apache 2.0, Xuebin Qin and others).

Online lyrics come from lrclib.net. Lyrics belong to their writers; a church or channel needs its own licence to show them.

The idea of a listening Bible and song dock was inspired by Bible Song Pro by Johnbatey. None of its code is used.
