import requests
from bs4 import BeautifulSoup
import time
import re

sans_proxy = {"http": None, "https": None}
entetes = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:147.0) Gecko/20100101 Firefox/147.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "fr,fr-FR;q=0.9,en-US;q=0.8,en;q=0.7",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}

site_liris = "https://liris.cnrs.fr"
api_hal = "https://api.archives-ouvertes.fr/search/"

# Decalage IDs pour eviter les conflits avec scrap_lens.sql
decalage_chercheur = 200
decalage_publication = 200
decalage_revue = 50
decalage_mot_cle = 200
decalage_conference = 100
decalage_edition = 100

domaines_valides = [".fr", ".com", ".org", ".net", ".edu", ".be", ".de", ".uk", ".it", ".es"]


def telecharger_page(url):
    reponse = requests.get(url, headers=entetes, timeout=12, proxies=sans_proxy)
    time.sleep(0.6)
    return BeautifulSoup(reponse.text, "html.parser")


def valeur_sql(val):
    if val is None:
        return "NULL"
    return "'" + str(val).replace("'", "''") + "'"


def corriger_date(d):
    d = str(d or "").strip()
    if len(d) == 4 and d.isdigit():
        return d + "-01-01"
    if len(d) == 7:
        return d + "-01"
    return d[:10] if d else "2000-01-01"


def url_complete(href):
    if not href:
        return None
    return href if href.startswith("http") else site_liris + href


def email_valide(e):
    if not e or "@" not in e:
        return False
    domaine = e.split("@")[-1].lower()
    return any(domaine.endswith(d) for d in domaines_valides)


def extraire_email(page):
    for a in page.select('a[href^="mailto:"]'):
        e = a["href"].replace("mailto:", "").strip()
        if email_valide(e):
            return e
    texte = page.get_text(" ", strip=True)
    match = re.search(r'[\w.\-]+\s+at\s+[\w.\-]+\.\w+', texte)
    if match:
        e = re.sub(r'\s+at\s+', '@', match.group()).strip()
        if email_valide(e):
            return e
    for li in page.select("li"):
        for mot in li.get_text(" ", strip=True).split():
            mot = mot.strip(".,;:()<>\"'[]")
            if email_valide(mot):
                return mot
    return None


def extraire_site(page):
    domaines_exclus = ["liris.cnrs", "cnrs.fr", "orcid.org",
                       "hal.science", "archives-ouvertes", "inria.fr",
                       "univ-lyon", "ec-lyon"]
    for a in page.select("li a[href], .field a[href]"):
        h = a.get("href", "")
        if h.startswith("http") and not any(d in h for d in domaines_exclus):
            return h
    return None


def scraper_chercheurs():
    liste = []
    compteur = 1
    deja_vus = set()
    toutes_les_lignes = []

    numero_page = 0
    while True:
        url = site_liris + f"/presentation/personnels?combine=&field_membre_actif_value=1&items_per_page=100&page={numero_page}"
        page = telecharger_page(url)
        lignes = page.select("table tbody tr")
        if not lignes:
            break
        toutes_les_lignes.extend(lignes)
        if len(lignes) < 100:
            break
        numero_page += 1

    for ligne in toutes_les_lignes:
        cellules = ligne.select("td")
        if len(cellules) < 3:
            continue
        prenom = cellules[0].get_text(strip=True)
        nom = cellules[1].get_text(strip=True)
        statut = cellules[2].get_text(strip=True)
        if not prenom or not nom:
            continue
        if prenom.lower() in ("prénom", "prenom", "nom"):
            continue
        cle = (prenom, nom)
        if cle in deja_vus:
            continue
        deja_vus.add(cle)
        lien_tag = cellules[0].select_one("a") or cellules[1].select_one("a")
        url_fiche = url_complete(lien_tag.get("href", "")) if lien_tag else None
        email = site = equipe = None
        if url_fiche and "page-membre" in url_fiche:
            try:
                fiche = telecharger_page(url_fiche)
                email = extraire_email(fiche)
                site = extraire_site(fiche)
                equipes = [lk.text.strip() for lk in
                           fiche.select('a[href*="/equipe/"], a[href*="/team/"]')
                           if lk.text.strip()]
                if equipes:
                    equipe = ", ".join(set(equipes))
            except Exception:
                pass
        liste.append({"id": compteur, "nom": nom, "prenom": prenom,
                      "email": email, "titre": statut, "spec": equipe, "site": site})
        compteur += 1
    return liste


def scraper_publications():
    params = {
        "q": "structId_i:391965", "rows": 100, "wt": "json",
        "sort": "producedDate_s desc",
        "fl": "title_s,authFullName_s,producedDate_s,docType_s,journalTitle_s,"
              "journalPublisher_s,keyword_s,abstract_s,uri_s,conferenceTitle_s,"
              "conferenceStartDate_s,city_s,country_s"
    }
    docs = requests.get(api_hal, params=params, headers=entetes,
                        timeout=30, proxies=sans_proxy).json()["response"]["docs"]
    publications, revues, mots_cles, auteurs_hal, conferences = [], {}, {}, [], {}
    decrit, editions, presente_a = [], [], []
    id_pub = id_rev = id_mc = id_conf = id_ed = 1
    editions_vues = {}
    for doc in docs:
        titre = (doc.get("title_s") or ["Sans titre"])[0]
        date = corriger_date(doc.get("producedDate_s"))
        lien = doc.get("uri_s", "")
        resume = (doc.get("abstract_s") or [None])[0]
        if resume:
            resume = resume[:1000]
        id_revue = None
        nom_revue = doc.get("journalTitle_s")
        if nom_revue:
            if nom_revue not in revues:
                revues[nom_revue] = {"id": id_rev, "nom": nom_revue, "editeur": doc.get("journalPublisher_s")}
                id_rev += 1
            id_revue = revues[nom_revue]["id"]
        nom_conf = doc.get("conferenceTitle_s")
        if nom_conf and nom_conf not in conferences:
            conferences[nom_conf] = {"id": id_conf, "nom": nom_conf}
            id_conf += 1
        publications.append({"id": id_pub, "titre": titre, "date": date,
                             "type": doc.get("docType_s", "UNKNOWN"),
                             "lien": lien, "resume": resume, "id_revue": id_revue})
        for mc in (doc.get("keyword_s") or []):
            mc = mc.strip()
            if not mc:
                continue
            if mc not in mots_cles:
                mots_cles[mc] = {"id": id_mc, "libelle": mc}
                id_mc += 1
            decrit.append({"id_pub": id_pub, "id_mc": mots_cles[mc]["id"]})
        for i, nom_auteur in enumerate(doc.get("authFullName_s") or [], 1):
            auteurs_hal.append({"nom": nom_auteur.strip(), "id_pub": id_pub, "ordre": i})
        if nom_conf:
            date_conf = corriger_date(doc.get("conferenceStartDate_s"))
            cle = (nom_conf, date_conf[:7])
            if cle not in editions_vues:
                editions_vues[cle] = id_ed
                editions.append({"id": id_ed, "date": date_conf,
                                 "lieu": (doc.get("city_s") or "")[:100] or None,
                                 "nom_conf": nom_conf, "pays": doc.get("country_s", "")})
                id_ed += 1
            presente_a.append({"id_pub": id_pub, "id_ed": editions_vues[cle]})
        id_pub += 1
    return {"publications": publications, "revues": list(revues.values()),
            "mots_cles": list(mots_cles.values()), "auteurs_hal": auteurs_hal,
            "conferences": list(conferences.values()), "decrit": decrit,
            "editions": editions, "presente_a": presente_a}


def mapper_auteurs(chercheurs, auteurs_hal):
    dico = {}
    for c in chercheurs:
        dico[(c["prenom"] + " " + c["nom"]).lower()] = c["id"]
        dico[(c["nom"] + " " + c["prenom"]).lower()] = c["id"]
    resultat, deja_vus = [], set()
    for a in auteurs_hal:
        nom = a["nom"].lower()
        id_c = dico.get(nom)
        if not id_c:
            for cle, val in dico.items():
                if nom.split()[-1] in cle:
                    id_c = val
                    break
        if id_c:
            cle = (id_c, a["id_pub"])
            if cle not in deja_vus:
                deja_vus.add(cle)
                resultat.append({"id_c": id_c, "id_pub": a["id_pub"], "ordre": a["ordre"]})
    return resultat


def generer_sql(chercheurs, pubs, auteurs, pays_liste):
    v = valeur_sql
    lignes = []
    pays_nom_id = {p["nom"].lower(): p["id"] for p in pays_liste}
    id_france = pays_nom_id.get("france", 10)
    conf_id = {c["nom"]: c["id"] + decalage_conference for c in pubs["conferences"]}

    lignes.append("-- UNIVERSITE LIRIS")
    lignes.append("INSERT INTO UNIVERSITE VALUES (2, 'Universite Claude Bernard Lyon 1', "
                  "'43 Boulevard du 11 Novembre 1918', 'Villeurbanne', 'https://www.univ-lyon1.fr');")
    lignes.append("\n-- LABORATOIRE LIRIS")
    lignes.append("INSERT INTO LABORATOIRE VALUES (2, "
                  "'LIRIS - Laboratoire d''InfoRmatique en Image et Systemes d''information', "
                  "'Bat. Nautibus, 43 Bd du 11 Nov. 1918', 'Villeurbanne', '69622', "
                  "'https://liris.cnrs.fr', '+33 4 72 43 14 81', '2003-01-01', 2);")
    lignes.append("\n-- CHERCHEUR")
    for c in chercheurs:
        rid = c["id"] + decalage_chercheur
        lignes.append(f"INSERT INTO CHERCHEUR VALUES ({rid}, {v(c['nom'])}, {v(c['prenom'])}, "
                      f"{v(c['email'])}, {v(c['titre'])}, {v(c['spec'])}, {v(c['site'])});")
    lignes.append("\n-- EMPLOIE")
    for c in chercheurs:
        lignes.append(f"INSERT INTO EMPLOIE VALUES ({c['id'] + decalage_chercheur}, 2, '2020-01-01');")
    lignes.append("\n-- REVUE")
    for r in pubs["revues"]:
        lignes.append(f"INSERT INTO REVUE VALUES ({r['id'] + decalage_revue}, {v(r['nom'][:100])}, {v(r['editeur'])});")
    lignes.append("\n-- MOTS_CLES")
    for m in pubs["mots_cles"]:
        lignes.append(f"INSERT INTO MOTS_CLES VALUES ({m['id'] + decalage_mot_cle}, {v(m['libelle'][:100])});")
    lignes.append("\n-- CONFERENCE")
    for c in pubs["conferences"]:
        lignes.append(f"INSERT INTO CONFERENCE VALUES ({c['id'] + decalage_conference}, {v(c['nom'][:100])});")
    lignes.append("\n-- PUBLICATION")
    for p in pubs["publications"]:
        id_rev = (p["id_revue"] + decalage_revue) if p["id_revue"] else None
        lignes.append(f"INSERT INTO PUBLICATION VALUES ({p['id'] + decalage_publication}, {v(p['titre'][:200])}, "
                      f"{v(p['date'])}, {v(p['type'])}, {v(p['lien'])}, {v(p['resume'])}, {v(id_rev)});")
    lignes.append("\n-- DECRIT")
    deja_vus = set()
    for d in pubs["decrit"]:
        cle = (d["id_pub"] + decalage_publication, d["id_mc"] + decalage_mot_cle)
        if cle not in deja_vus:
            deja_vus.add(cle)
            lignes.append(f"INSERT INTO DECRIT VALUES ({d['id_pub'] + decalage_publication}, {d['id_mc'] + decalage_mot_cle});")
    lignes.append("\n-- AUTEUR")
    for a in auteurs:
        lignes.append(f"INSERT INTO AUTEUR VALUES ({a['id_c'] + decalage_chercheur}, "
                      f"{a['id_pub'] + decalage_publication}, {a['ordre']});")
    lignes.append("\n-- EDITION")
    for e in pubs["editions"]:
        id_conf = conf_id.get(e["nom_conf"])
        if not id_conf:
            continue
        id_pays = id_france
        pays_lower = e["pays"].lower()
        for nom_p, id_p in pays_nom_id.items():
            if nom_p in pays_lower or pays_lower in nom_p:
                id_pays = id_p
                break
        lignes.append(f"INSERT INTO EDITION VALUES ({e['id'] + decalage_edition}, {v(e['date'])}, "
                      f"{v(e['lieu'])}, {id_conf}, {id_pays});")
    lignes.append("\n-- PRESENTE_A")
    deja_vus = set()
    for p in pubs["presente_a"]:
        cle = (p["id_pub"] + decalage_publication, p["id_ed"] + decalage_edition)
        if cle not in deja_vus:
            deja_vus.add(cle)
            lignes.append(f"INSERT INTO PRESENTE_A VALUES ({p['id_pub'] + decalage_publication}, {p['id_ed'] + decalage_edition});")
    return "\n".join(lignes)


if __name__ == "__main__":
    liste_pays = [{"id": i + 1, "nom": n} for i, n in enumerate([
        "Algeria", "Australia", "Austria", "Belgium", "Brazil", "Canada", "China",
        "Denmark", "Finland", "France", "Germany", "Italy", "Japan", "Morocco",
        "Netherlands", "Norway", "Poland", "Portugal", "Senegal", "Spain",
        "Sweden", "Switzerland", "Tunisia", "United Kingdom", "United States"
    ])]

    print("Debut scraping LIRIS Lyon...")

    chercheurs = scraper_chercheurs()
    print(f"  {len(chercheurs)} chercheurs")

    pubs = scraper_publications()
    print(f"  {len(pubs['publications'])} publications")
    print(f"  {len(pubs['revues'])} revues")
    print(f"  {len(pubs['conferences'])} conferences")

    auteurs = mapper_auteurs(chercheurs, pubs["auteurs_hal"])
    print(f"  {len(auteurs)} auteurs mappes")

    with open("scrap_lyon.sql", "w", encoding="utf-8") as f:
        f.write(generer_sql(chercheurs, pubs, auteurs, liste_pays))

    print("Scraping termine !")
