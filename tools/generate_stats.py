#!/usr/bin/env python3
"""Generate aggregate Wrapped stats from a WhatsApp chat export.

Raw messages are never written to the output. Phone-like sender names are masked.
Usage: python3 tools/generate_stats.py export.zip public/stats.json --group "2k25"
"""
import argparse, collections, datetime as dt, json, re, unicodedata, zipfile
from pathlib import Path

ANDROID = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{2,4}),\s(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([AaPp][Mm])?\s-\s(.*)$")
IOS = re.compile(r"^\[(\d{1,2})/(\d{1,2})/(\d{2,4}),\s(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([AaPp][Mm])?\]\s(.*)$")
STOP = set("the and for you your yours are was were with this that from have has had not but all can will would there their them they then than into out about what when where who why how just like get got one two day days im i'm dont don't cant can't let lets it's its our ours her his she him he we us me my mine i a an to of in on at is it be as or if so no yes ok okay oo ooo na dey don abi sha pls please thanks thank media omitted message deleted sticker audio voice document image video gif".split())
SYSTEM_HINTS = ("messages and calls are end-to-end encrypted", "created group", "added ", "removed ", "left", "joined using", "changed the subject", "changed this group's icon", "security code changed", "pinned a message", "turned on disappearing", "turned off disappearing")

def read_export(path):
    p = Path(path)
    if p.suffix.lower() == ".zip":
        with zipfile.ZipFile(p) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".txt")]
            if not names: raise SystemExit("No .txt chat export found in zip")
            return z.read(names[0]).decode("utf-8", errors="replace")
    return p.read_text(encoding="utf-8", errors="replace")

def parse_date(a,b,y,h,mi,sec,ampm,mdy=False):
    y=int(y); y += 2000 if y < 100 else 0
    h=int(h)
    if ampm:
        if ampm.lower()=="pm" and h<12: h+=12
        if ampm.lower()=="am" and h==12: h=0
    # Date order is detected per export in parse(): DD/MM or MM/DD.
    if mdy: m,d=int(a),int(b)
    else: d,m=int(a),int(b)
    if m>12 and d<=12: d,m=m,d
    try: return dt.datetime(y,m,d,h,int(mi),int(sec or 0))
    except ValueError: return None

def parse(text):
    text=text.replace("\u202f"," ").replace("\xa0"," ")
    # Detect MM/DD vs DD/MM: a second field over 12 means month-first.
    mdy=False
    for raw in text.splitlines():
        m=ANDROID.match(raw.strip("\ufeff")) or IOS.match(raw.strip("\ufeff"))
        if m:
            if int(m.group(2))>12: mdy=True; break
            if int(m.group(1))>12: break
    msgs=[]; cur=None
    for raw in text.splitlines():
        line=raw.strip("\ufeff")
        m=ANDROID.match(line) or IOS.match(line)
        if m:
            when=parse_date(*m.groups()[:7],mdy=mdy); rest=m.group(8)
            if when and ": " in rest:
                sender, body = rest.split(": ",1)
                cur={"when":when,"sender":sender.strip(),"body":body.strip()}
                msgs.append(cur); continue
            cur=None; continue
        if cur: cur["body"] += "\n" + line
    return msgs

def mask(name):
    digits=re.sub(r"\D","",name)
    if len(digits)>=10 and re.fullmatch(r"[+\d\s().-]+",name):
        return f"+{digits[:3]} ••• {digits[-4:]}"
    return name

def slug(name):
    s=unicodedata.normalize("NFKD",name).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+","-",s).strip("-") or "member"

def kind(body):
    b=body.lower().strip()
    if "this message was deleted" in b or "you deleted this message" in b: return "deleted"
    if "<media omitted>" in b or "image omitted" in b or "video omitted" in b or "gif omitted" in b: return "media"
    if "sticker omitted" in b: return "sticker"
    if "audio omitted" in b or "voice message" in b or "ptt-" in b: return "voice"
    if "document omitted" in b: return "media"
    return "text"

def build(msgs, group):
    msgs=[m for m in msgs if m["sender"].lower() not in {"you","whatsapp"} and "changed the group" not in m["sender"].lower() and "changed the subject" not in m["sender"].lower() and not any(h in m["body"].lower() for h in SYSTEM_HINTS)]
    msgs.sort(key=lambda m:m["when"])
    members={}
    words=collections.Counter(); emojis=collections.Counter(); months=collections.Counter(); days=collections.Counter(); hours=[0]*24; weekdays=collections.Counter()
    totals=collections.Counter()
    for m in msgs:
        name=mask(m["sender"].strip().lstrip("~").strip()); when=m["when"]; body=m["body"]; k=kind(body); totals[k]+=1
        if "http://" in body or "https://" in body or "www." in body: totals["links"]+=1
        months[when.strftime("%Y-%m")]+=1; days[when.date().isoformat()]+=1; hours[when.hour]+=1; weekdays[when.strftime("%A")]+=1
        p=members.setdefault(name,{"name":name,"count":0,"media":0,"stickers":0,"voice":0,"deleted":0,"links":0,"night":0,"words":0,"activeDaysSet":set(),"hours":[0]*24,"first":when.date().isoformat(),"last":when.date().isoformat(),"emoji":collections.Counter(),"wordCounts":collections.Counter()})
        p["count"]+=1; p["activeDaysSet"].add(when.date().isoformat()); p["hours"][when.hour]+=1; p["last"]=when.date().isoformat()
        if when.hour<5: p["night"]+=1
        if k in {"media","sticker","voice","deleted"}: p[k if k!="sticker" else "stickers"]+=1
        if "http" in body or "www." in body: p["links"]+=1
        clean=re.sub(r"https?://\S+|www\.\S+"," ",body.lower())
        toks=re.findall(r"[a-z][a-z']{2,}",clean)
        p["words"]+=len(toks)
        for t in toks:
            if t not in STOP: words[t]+=1; p["wordCounts"][t]+=1
        for ch in body:
            if ord(ch)>=0x1F300 or ch in "😂😭🥲🌚🔥🙂😅😹🤧🫠🙏🤣❤💔✨🎉":
                emojis[ch]+=1; p["emoji"][ch]+=1
    people=[]
    used={}
    for p in sorted(members.values(),key=lambda x:-x["count"]):
        base=slug(p["name"]); n=used.get(base,0)+1; used[base]=n
        people.append({"name":p["name"],"slug":base if n==1 else f"{base}-{n}","count":p["count"],"media":p["media"],"stickers":p["stickers"],"voice":p["voice"],"deleted":p["deleted"],"links":p["links"],"night":p["night"],"words":p["words"],"activeDays":len(p["activeDaysSet"]),"peakHour":max(range(24),key=lambda i:p["hours"][i]),"first":p["first"],"last":p["last"],"topEmoji":p["emoji"].most_common(1)[0][0] if p["emoji"] else "✨","topWord":p["wordCounts"].most_common(1)[0][0] if p["wordCounts"] else "vibes"})
    for i,p in enumerate(people,1): p["rank"]=i
    def top(key,n=10): return sorted(people,key=lambda x:-x[key])[:n]
    peak_day=max(days.items(),key=lambda x:x[1]) if days else ["",0]
    peak_month=max(months.items(),key=lambda x:x[1]) if months else ["",0]
    return {"group":group,"year":2026,"generatedAt":dt.datetime.now(dt.timezone.utc).isoformat(),"total":len(msgs),"members":len(people),"activeDays":len(days),"start":msgs[0]["when"].date().isoformat() if msgs else "","end":msgs[-1]["when"].date().isoformat() if msgs else "","peakHour":[max(range(24),key=lambda i:hours[i]),max(hours) if hours else 0],"peakDay":list(peak_day),"peakMonth":list(peak_month),"hours":hours,"months":sorted(months.items()),"weekdays":weekdays.most_common(),"top":people[:30],"membersList":people,"topWords":words.most_common(20),"topEmojis":emojis.most_common(12),"media":totals["media"],"stickers":totals["stickers"],"voice":totals["voice"],"links":totals["links"],"deleted":totals["deleted"],"nightOwls":top("night"),"mediaKings":top("media"),"longest":top("words")}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("export"); ap.add_argument("out"); ap.add_argument("--group",default="2k25")
    a=ap.parse_args(); stats=build(parse(read_export(a.export)),a.group)
    Path(a.out).parent.mkdir(parents=True,exist_ok=True); Path(a.out).write_text(json.dumps(stats,ensure_ascii=False,indent=2))
    print(json.dumps({k:stats[k] for k in ["group","total","members","activeDays","start","end","peakDay","peakMonth"]},indent=2))
if __name__=="__main__": main()
