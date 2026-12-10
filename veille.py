import json, re, time, unicodedata, urllib.error, urllib.parse, urllib.request, datetime

def norm(s):
    s = unicodedata.normalize("NFD", (s or "").lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def get(u, essais=3):
    for i in range(essais):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "livres-mcdo-veille"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            print("ERREUR", e.code, u[:90])
            if e.code in (429, 503) and i < essais - 1:
                time.sleep(20 * (i + 1))
                continue
            return {}
        except Exception as e:
            print("ERREUR", u[:90], e)
            return {}
    return {}

PFX = ("978238051", "9791094132")

def retenu(pub, isbns, texte):
    p, t = norm(pub), norm(texte)
    return ("marketing store" in p or any(i.startswith(PFX) for i in isbns)
            or ("happy meal" in t and "mcdonald" in t))

trouves = {}

def bilan(source, q, titres):
    print(f"[{source}] {q} -> {len(titres)} résultats bruts", titres[:4])

for q in ['"Happy Meal" McDonald\'s livre offert', 'inpublisher:"Marketing Store"']:
    d = get("https://www.googleapis.com/books/v1/volumes?maxResults=40&langRestrict=fr&q=" + urllib.parse.quote(q))
    items = d.get("items", [])
    bilan("Google Books", q, [i.get("volumeInfo", {}).get("title", "") for i in items])
    for it in items:
        v = it.get("volumeInfo", {})
        isb = [i.get("identifier", "") for i in v.get("industryIdentifiers", [])]
        if v.get("title") and retenu(v.get("publisher", ""), isb, v["title"] + " " + (v.get("description") or "")):
            trouves[norm(v["title"])] = (v["title"], isb[0] if isb else "", v.get("publishedDate", "")[:4], "Google Books")
    time.sleep(5)

for q in ['publisher:"Marketing Store"', 'publisher:"The Marketing Store Worldwide"',
          'isbn:978238051*', 'isbn:9791094132*', 'title:"Happy Meal"']:
    d = get("https://openlibrary.org/search.json?limit=50&q=" + urllib.parse.quote(q))
    docs = d.get("docs", [])
    bilan("Open Library", q, [x.get("title", "") for x in docs])
    for x in docs:
        isb = x.get("isbn", [])
        if x.get("title") and retenu(" ".join(x.get("publisher", [])), isb, x["title"]):
            trouves[norm(x["title"])] = (x["title"], isb[0] if isb else "", str(x.get("first_publish_year", "")), "Open Library")
    time.sleep(3)

cat = json.load(open("catalog.json", encoding="utf8"))
connus = set()
for c in cat["c"]:
    for t in c[8].split("|"):
        t = t.split("^")[0].rstrip("*")
        connus.add(norm("Une aventure avec " + t[1:] if t.startswith("~") else t))

col = next((c for c in cat["c"] if c[0] == "veille"), None)
if not col:
    col = ["veille", "Nouveautés détectées", datetime.date.today().year, "nc", "", "", 0, "v", ""]
    cat["c"].append(col)
nouveaux = 0
for n, (titre, isbn, an, src) in trouves.items():
    if any(n == k or n in k or k in n for k in connus if len(k) > 6):
        continue
    info = " · ".join(x for x in [("ISBN " + isbn) if isbn else "", an, src] if x)
    col[8] = (col[8] + "|" if col[8] else "") + titre.replace("|", " ").replace("^", " ") + "*^" + info
    connus.add(n)
    nouveaux += 1
col[6] = len(col[8].split("|")) if col[8] else 0
print(len(trouves), "candidats,", nouveaux, "nouveaux")
if nouveaux:
    json.dump(cat, open("catalog.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
