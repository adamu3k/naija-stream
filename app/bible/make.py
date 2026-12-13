#!/usr/bin/env python3
"""Rebuild the Bible files here from eBible.org. Only versions that may be shared are listed:
public domain, or Creative Commons Attribution (CC BY) and Attribution-ShareAlike (CC BY-SA), which allow sharing with credit.
Usage: python3 app/bible/make.py [folder with downloaded <id>_vpl.zip files]"""
import csv, gzip, io, json, os, re, sys, urllib.request, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
CODES = """GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL
MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV""".split()
ALIAS = dict(SOL="SNG", EZE="EZK", JOE="JOL", NAH="NAM", MAR="MRK", JOH="JHN", PHI="PHP", JAM="JAS", **{"1JO": "1JN", "2JO": "2JN", "3JO": "3JN"})      # other spellings of the book codes
# our id, eBible id, short label on screen, name in the list
LIST = [
 ("kjv", "eng-kjv2006", "KJV", "King James Version"), ("web", "eng-web", "WEB", "World English Bible"),
 ("asv", "eng-asv", "ASV", "American Standard Version 1901"), ("bsb", "engbsb", "BSB", "Berean Standard Bible"),
 ("msb", "engmsb", "MSB", "Majority Standard Bible"), ("lsv", "englsv", "LSV", "Literal Standard Version"),
 ("ylt", "engylt", "YLT", "Young's Literal Translation"), ("darby", "engDBY", "DARBY", "Darby Translation"),
 ("webster", "engwebster", "WBT", "Webster Bible"), ("bbe", "engBBE", "BBE", "Bible in Basic English"),
 ("geneva", "enggnv", "GNV", "Geneva Bible 1599"), ("drb", "engDRA", "DRB", "Douay-Rheims 1899"),
 ("t4t", "eng-t4t", "T4T", "Translation for Translators"), ("fbv", "engfbv", "FBV", "Free Bible Version"),
 ("twi", "twi", "TWI", "Twi Bible (Akuapem)"), ("twi-asante", "twiasante", "ASANTE", "Twi Bible (Asante)"),
 ("ewe", "ewe", "EWE", "Ewe Bible"), ("yoruba", "yor", "YOR", "Yoruba Bible (Bibeli Mimọ)"),
 ("igbo", "ibo", "IGBO", "Igbo Bible"), ("hausa", "hausa", "HAU", "Hausa Bible (Littafi Mai Tsarki)"),
 ("swahili", "swhonen", "SWA", "Swahili Bible (Kiswahili)"), ("lingala", "lin", "LIN", "Lingala Bible"),
 ("shona", "sna", "SNA", "Shona Bible"), ("french", "fraLSG", "LSG", "French Louis Segond 1910"),
 ("spanish", "spaRV1909", "RV1909", "Spanish Reina-Valera 1909"), ("portuguese", "porbrbsl", "BLM", "Portuguese World Bible"),
 ("german", "deu1912", "LUT1912", "German Luther Bible 1912"), ("arabic", "arb-vd", "SVD", "Arabic Van Dyck Bible"),
 ("chinese", "cmn-cu89s", "CUVS", "Chinese Union Version (simplified)"), ("korean", "kor", "KOR1910", "Korean Bible 1910"),
 ("russian", "russyn", "SYNOD", "Russian Synodal Bible"),
]
KEEP = dict(kjv="https://ebible.org/details.php?id=eng-kjv2006", web="https://ebible.org/details.php?id=eng-web")
OK = ("Public Domain", "Creative Commons Attribution", "Creative Commons Attribution Share Alike")

def convert(raw):
    b = [[] for _ in range(66)]
    for line in raw.splitlines():
        m = re.match(r"^(\w{3}) (\d+):(\d+) (.*)$", line)
        k = ALIAS.get(m[1], m[1]) if m else ""
        if k not in CODES: continue      # extra books (Apocrypha) are left out
        i, c, v, t = CODES.index(k), int(m[2]), int(m[3]), re.sub(r"\s+", " ", m[4]).strip()
        t = re.sub(r"[¶]", "", t).strip()
        while len(b[i]) < c: b[i].append([])
        while len(b[i][c - 1]) < v: b[i][c - 1].append("")
        b[i][c - 1][v - 1] = t
    return b

def get(url): return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "NaijaStream"}), timeout=120).read()

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else None
    rows = {r["translationId"]: r for r in csv.DictReader(io.StringIO(get("https://ebible.org/Scriptures/translations.csv").decode("utf-8-sig")))}
    index = []
    for vid, eid, abbr, name in LIST:
        r = rows[eid]
        if vid in KEEP:      # already here and complete; the eBible file of the moment may be laid out differently
            b = json.load(gzip.open(os.path.join(HERE, vid + ".json.gz"), "rt", encoding="utf-8")); n = sum(1 for bk in b for ch in bk for x in ch if x)
            index.append(dict(id=vid, name=name, abbr=abbr, lang=r["languageNameInEnglish"], licence=r["license"], copyright="Public domain", source=KEEP[vid], verses=n)); print(f"{vid:12} {n:6} verses  kept"); continue
        if r["license"] not in OK or r["Redistributable"] != "True": raise SystemExit(f"{eid}: licence is {r['license']}, which this list does not allow")
        z = os.path.join(src, eid + ".zip") if src else None
        data = open(z, "rb").read() if z and os.path.exists(z) else get(f"https://ebible.org/Scriptures/{eid}_vpl.zip")
        with zipfile.ZipFile(io.BytesIO(data)) as a: raw = a.read(next(n for n in a.namelist() if n.endswith("_vpl.txt"))).decode("utf-8-sig")
        b = convert(raw); n = sum(1 for bk in b for ch in bk for x in ch if x)
        if sum(1 for bk in b if bk) < 66 or n < 29000: raise SystemExit(f"{eid}: only {n} verses")
        with gzip.GzipFile(os.path.join(HERE, vid + ".json.gz"), "wb", mtime=0) as f: f.write(json.dumps(b, ensure_ascii=False, separators=(",", ":")).encode())
        index.append(dict(id=vid, name=name, abbr=abbr, lang=r["languageNameInEnglish"], licence=r["license"], copyright=r["Copyright"].strip() or "Public domain",
                          source=f"https://ebible.org/details.php?id={eid}", verses=n))
        print(f"{vid:12} {n:6} verses  {r['license']}")
    json.dump(index, open(os.path.join(HERE, "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__": main()
