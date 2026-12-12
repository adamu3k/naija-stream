"""Run: python3 tests/test_heard.py"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
import heard
REF = [("please open your bible to the book of john chapter three verse sixteen", "John 3:16"), ("the Book of John Jeffers three verse sixteen", "John 3:16"),
 ("let us go to first Corinthians chapter thirteen, verses four to seven", "1 Corinthians 13:4-7"), ("Turn with me to Romans eight twenty eight", "Romans 8:28"), ("to Roman's eight twenty-eight", "Romans 8:28"),
 ("Second Timothy Chapter one verse seven", "2 Timothy 1:7"), ("Let us read Philippias four thirteen", "Philippians 4:13"), ("Let us read for Lipians for thirteen", "Philippians 4:13"),
 ("Psalm one nineteen verse one hundred and five", "Psalm 119:105"), ("psalm 119 105", "Psalm 119:105"), ("Psalm twenty three verse one", "Psalm 23:1"), ("Isaiah 40:31", "Isaiah 40:31"), ("Jude verse three", None),
 ("first john four eight", "1 John 4:8"), ("the gospel of mark chapter 11 verse 24", "Mark 11:24"), ("Revelations three twenty", "Revelation 3:20"), ("song of solomon two four", "Song of Solomon 2:4"), ("Hebrews eleven one", "Hebrews 11:1")]
NOT = ["i was driving to work on tuesday and the traffic was very bad so i called my wife", "i have two things to mark today and one job", "john came to my house at three", "he acts like a king to four people", "we have twenty three people in the first service",
 "good morning church you are welcome to the house of god today", "please switch off your phones and greet the person next to you", "james and peter went to the market to buy two bags of rice"]
SAID = [("and we know that all things work together for good to them that love god", "Romans 8:28"), ("the lord is my shepherd they shall not want", "Psalm 23:1"), ("god so loved the world that he gave is only the god and son that whosoever believeth", "John 3:16"),
 ("i can do all things through grace which strengtheneth me", "Philippians 4:13"), ("we know that all things work together for bitterland that love god", "Romans 8:28"), ("no weapon that is formed against thee shall prosper", "Isaiah 54:17"), ("faith is the substance of things hoped for the evidence of things not seen", "Hebrews 11:1")]
bad = 0
def check(ok, *a):
    global bad
    if not ok: bad += 1
    print("ok  " if ok else "FAIL", *a)
for t, want in REF:
    r = heard.Ear().references(t)
    if want: check(r and r[0]["ref"] == want, t, "->", [(x["ref"], x["score"]) for x in r])
for t in NOT:
    r = [x for x in heard.Ear().references(t) if x["score"] >= 60]; q = [x for x in heard.quotes(t) if x["score"] >= 60]
    check(not r and not q, "nothing in:", t, [(x["ref"], x["score"], x["why"]) for x in r + q], "best words", [(x["ref"], x["score"]) for x in heard.quotes(t)[:1]])
for t, want in SAID:
    s = time.time(); r = heard.quotes(t); ms = (time.time() - s) * 1000
    check(r and r[0]["ref"] == want, t, "->", [(x["ref"], x["score"]) for x in r[:3]], f"{ms:.0f} ms")
e = heard.Ear(); e.references("john chapter three verse sixteen"); check(e.references("next verse")[0]["ref"] == "John 3:17", "next verse"); check(e.references("verse twenty")[0]["ref"] == "John 3:20", "verse twenty"); check(e.references("now chapter four verse two")[0]["ref"] == "John 4:2", "chapter four verse two")
L = [dict(title="Amazing Grace", text="Amazing grace! how sweet the sound\nThat saved a wretch like me!\n\nI once was lost, but now am found,\nWas blind, but now I see."), dict(title="Holy, Holy, Holy", text="Holy, holy, holy! Lord God Almighty!\nEarly in the morning our song shall rise to Thee;\n\nHoly, holy, holy! merciful and mighty!\nGod in three persons, blessed Trinity!")]
s = heard.Songs()
for t, want in (("amazing grace how sweet the sound that saved the rich like me", ("Amazing Grace", 0)), ("i once was lost but now i'm found", ("Amazing Grace", 1)), ("early in the morning our song shall rise", ("Holy, Holy, Holy", 0))):
    r = s.find(t, L); check(r and (r[0]["ref"], r[0]["slide"]) == want, t, [(x["ref"], x["slide"], x["score"]) for x in r])
check(not [x for x in s.find(NOT[0], L) if x["score"] > 50], "no song in talk")
print("failed:", bad); sys.exit(bool(bad))
