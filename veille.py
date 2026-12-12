import difflib, json, re, time, unicodedata, urllib.error, urllib.parse, urllib.request, datetime

def norm(s):
    s = (s or "").lower().replace("’", "'").replace("‘", "'").replace("œ", "oe").replace("æ", "ae")
    s = s.split(" - ")[0]
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode()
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

def isbn_ok(isbns):
    return any(i.replace("-", "").startswith(PFX) for i in isbns)

trouves = {}

for q in ['"Happy Meal" McDonald\'s livre offert', 'inpublisher:"Marketing Store"']:
    d = get("https://www.googleapis.com/books/v1/volumes?maxResults=40&langRestrict=fr&q=" + urllib.parse.quote(q))
    items = d.get("items", [])
    print("[Google Books]", q, "->", len(items), "résultats")
    for it in items:
        v = it.get("volumeInfo", {})
        isb = [i.get("identifier", "") for i in v.get("industryIdentifiers", [])]
        ok = "marketing store" in norm(v.get("publisher", "")) or isbn_ok(isb)
        if v.get("title") and ok:
            trouves[norm(v["title"])] = (v["title"], isb[0] if isb else "", v.get("publishedDate", "")[:4], "Google Books", None)
    time.sleep(5)

CH = "key,title,publisher,isbn,first_publish_year,cover_i"
for q in ['publisher:"Marketing Store"', 'isbn:978238051*', 'isbn:9791094132*']:
    for page in range(1, 7):
        d = get("https://openlibrary.org/search.json?limit=100&page=%d&fields=%s&q=%s" % (page, CH, urllib.parse.quote(q)))
        docs = d.get("docs", [])
        print("[Open Library]", q, "page", page, "->", len(docs), "résultats")
        for x in docs:
            isb = x.get("isbn", [])
            pub = norm(" ".join(x.get("publisher", [])))
            if x.get("title") and ("marketing store" in pub or isbn_ok(isb)):
                best = next((i for i in isb if i.replace("-", "").startswith(PFX)), isb[0] if isb else "")
                trouves[norm(x["title"])] = (x["title"], best, str(x.get("first_publish_year", "")), "Open Library", x.get("cover_i"))
        time.sleep(2)
        if len(docs) < 100:
            break

def titre(t):
    return norm(t.split("^")[0].rstrip("*"))

def migrer(cat):
    ids = {c[0]: c for c in cat["c"]}
    if "c19" in ids:
        t = ids["c19"][8].split("|")
        if len(t) > 2 and t[2] == "?":
            t[2] = "Quelle audace, les maracas !"
            ids["c19"][8] = "|".join(t)
    if "c21" in ids:
        ids["c21"][8] = ids["c21"][8].replace("N'y va pas par quatre chemins", "N'y va pas par 4 chemins")
    if "c26" in ids:
        deja = {titre(t) for t in ids["c26"][8].split("|")}
        for t in ["Les Agneaux de la chaussée des géants", "Le Nid de l'Alhambra", "Les Cactus salés de Bolivie"]:
            if norm(t) not in deja:
                ids["c26"][8] += "|" + t + "*"
    if "c17" in ids:
        ids["c17"][1] = "C'est comme ça (expressions)"
    if "c25e" in ids:
        ids["c25e"][1] = "Le Super Club des Mini-Aventuriers (été 2025)"
    if "c26e" not in ids:
        cat["c"].append(["c26e", "Le Super Club des Mini-Aventuriers (été 2026)", 2026, "sp", "Hachette Jeunesse", "", 4, "v",
                         "L'Éventail de Kyoto|Le Chant du baobab|Le Carnet secret de Léonard|Enquête du carnaval de Rio"])
    if "c25e" in ids and len(ids["c25e"][8].split("|")) < 6:
        ids["c25e"][8] = "|".join([
            "Le Collier de Cléopâtre^ISBN 978-2-38051-131-4", "Le Trident de Poséidon^ISBN 978-2-38051-132-1",
            "Le Château endormi du roi Arthur^ISBN 978-2-38051-133-8", "Le Tigre du Taj Mahal^ISBN 978-2-38051-134-5",
            "Le Journal de Barbe d'Or^ISBN 978-2-38051-135-2", "La Cité interdite^ISBN 978-2-38051-136-9"])
        ids["c25e"][6] = 6
    if "c26" in ids:
        off = {norm(t): t for t in ["Les Flocons roses sur le mont Fuji", "Les Agneaux de la chaussée des Géants",
                                     "Le Nid de l'Alhambra", "Les Cactus salés de Bolivie"]}
        off[norm("Les Flocons roses du mont Fuji")] = "Les Flocons roses sur le mont Fuji"
        off[norm("Les Agneaux de la chaussée des géants")] = "Les Agneaux de la chaussée des Géants"
        off[norm("Le Carnet du Sphynx")] = "Le Carnet du Sphinx"
        liste = [off.get(titre(t), t.rstrip("*")) for t in ids["c26"][8].split("|")]
        deja = {norm(t) for t in liste}
        for t in ["Le Carnet du Sphinx", "Les Arcs-en-ciel du Taj Mahal"]:
            if norm(t) not in deja:
                liste.append(t)
        ids["c26"][8] = "|".join(liste)
        ids["c26"][6] = 18
    for cid, nom, an, tit in [
        ("n12", "Les questions", 2012, "Qui ?|Comment ?|Combien ?|Pourquoi ?"),
        ("n13", "Les animaux les plus…", 2013, "Les animaux les plus malins du monde|Les animaux les plus bizarres du monde|Les animaux les plus forts du monde|Les animaux les plus drôles du monde"),
        ("n14", "Les petits voyageurs à l'aventure", 2014, "La piste du désert|Le secret sous la mer|Le trésor de la jungle|La course sur la banquise")]:
        if cid not in ids:
            cat["c"].append([cid, nom, an, "pre", "Éditions Nathan", "", 4, "v", tit])
    if "lic" not in ids:
        cat["c"].append(["lic", "Albums sous licence", 2025, "sp", "", "", 2, "v",
                         "Idéfix et les irréductibles*^ISBN 9782380511574 · 2025|Le Schtroumpf Paresseux cherche le sommeil*^ISBN 9782380511659 · 2026"])

def deja_connu(n, connus):
    return any(n == k or n in k or k in n or difflib.SequenceMatcher(None, n, k).ratio() >= 0.9
               for k in connus if len(k) > 6)

cat = json.load(open("catalog.json", encoding="utf8"))
migrer(cat)
col = next((c for c in cat["c"] if c[0] == "veille"), None)
if not col:
    col = ["veille", "Nouveautés détectées", datetime.date.today().year, "nc", "", "", 0, "v", ""]
    cat["c"].append(col)
noms = {norm(c[1]) for c in cat["c"]}
autres = set()
for c in cat["c"]:
    if c is not col:
        for t in c[8].split("|"):
            t = t.split("^")[0].rstrip("*")
            autres.add(norm("Une aventure avec " + t[1:] if t.startswith("~") else t))
gardes = [t for t in col[8].split("|") if t and not deja_connu(titre(t), autres) and titre(t) not in noms and isbn_ok([re.sub(r"\D", "", t.split("^")[-1].split("ISBN")[-1].split("·")[0])])]
print(len(col[8].split("|")) - len(gardes) if col[8] else 0, "anciennes entrées écartées")
col[8] = "|".join(gardes)

connus = set()
for c in cat["c"]:
    if c is col:
        continue
    for t in c[8].split("|"):
        t = t.split("^")[0].rstrip("*")
        connus.add(norm("Une aventure avec " + t[1:] if t.startswith("~") else t))
for t in gardes:
    connus.add(norm(t.split("^")[0].rstrip("*")))

nouveaux = 0
for n, (titre, isbn, an, src, cv) in trouves.items():
    if n in noms or deja_connu(n, connus):
        continue
    info = " · ".join(x for x in [("ISBN " + isbn) if isbn else "", an, src] if x)
    col[8] = (col[8] + "|" if col[8] else "") + titre.replace("|", " ").replace("^", " ") + "*^" + info
    connus.add(n)
    nouveaux += 1
col[6] = len(col[8].split("|")) if col[8] else 0
print(len(trouves), "candidats,", nouveaux, "nouveaux")
json.dump(cat, open("catalog.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))

import os
cov = json.load(open("covers.json", encoding="utf8")) if os.path.exists("covers.json") else {}
if trouves:
    for c in cat["c"]:
        for i, t in enumerate(c[8].split("|")):
            if not t:
                continue
            t0 = t.split("^")[0].rstrip("*")
            n = norm("Une aventure avec " + t0[1:] if t0.startswith("~") else t0)
            hit = trouves.get(n) or next((v for k, v in trouves.items()
                                          if len(n) > 6 and difflib.SequenceMatcher(None, n, k).ratio() >= 0.9), None)
            if hit and (hit[4] or hit[1]):
                cov[c[0] + "-" + str(i + 1)] = [hit[1], hit[4]]
    json.dump(cov, open("covers.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
print(len(cov), "livres avec une couverture possible")
