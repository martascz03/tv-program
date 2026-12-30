"""Doplní loga a přidá k novému programu uplynulých 7 dní z minulého běhu."""
import gzip, json, os, urllib.request, datetime as dt
import xml.etree.ElementTree as ET

def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()

def when(s):
    return dt.datetime.strptime(s, "%Y%m%d%H%M%S %z")

new = ET.parse("new.xml").getroot()
if not new.findall("programme"):
    raise SystemExit("Zdroj nevrátil žádné pořady, web ponechán beze změny.")

try:
    old = ET.fromstring(gzip.decompress(get(os.environ["PAGES_URL"].rstrip("/") + "/guide.xml.gz")))
except urllib.error.HTTPError as e:
    if e.code != 404:
        raise  # raději skončit než smazat historii
    old = None

if old is not None:
    first = {}
    for p in new.findall("programme"):
        c, s = p.get("channel"), when(p.get("start"))
        first[c] = min(s, first.get(c, s))
    limit = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=8)
    known = {c.get("id") for c in new.findall("channel")}
    for c in old.findall("channel"):
        if c.get("id") not in known:
            new.append(c)
    for p in old.findall("programme"):
        s, c = when(p.get("start")), p.get("channel")
        if s >= limit and (c not in first or s < first[c]):
            new.append(p)

try:
    logos = {}
    for x in json.loads(get("https://iptv-org.github.io/api/logos.json")):
        logos.setdefault(x["channel"], x["url"])
    for c in new.findall("channel"):
        url = logos.get(c.get("id", "").split("@")[0])
        if url and c.find("icon") is None:
            ET.SubElement(c, "icon", src=url)
except Exception as e:
    print("Loga se nepodařilo načíst:", e)

os.makedirs("public", exist_ok=True)
with gzip.open("public/guide.xml.gz", "wb") as f:
    ET.ElementTree(new).write(f, encoding="utf-8", xml_declaration=True)
