import requests
from bs4 import BeautifulSoup
import time

sans_proxy = {"http": None, "https": None}
entetes = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:147.0) Gecko/20100101 Firefox/147.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "fr,fr-FR;q=0.9,en-US;q=0.8,en;q=0.7",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}

site_cril = "https://www.cril.univ-artois.fr"
api_hal = "https://api.archives-ouvertes.fr/search/"

emails_interdits = {"gestion@cril.univ-artois.fr", "contact@cril.univ-artois.fr"}
badges_a_ignorer = {"fac", "iut", "composante"}
themes_a_ignorer = {"deutsch", "english", "laboratoire"}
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
    return href if href.startswith("http") else site_cril + href


def email_valide(e):
    if not e or "@" not in e:
        return False
    if e in emails_interdits:
        return False
    domaine = e.split("@")[-1].lower()
    return any(domaine.endswith(d) for d in domaines_valides)


def extraire_email(page):
    for a in page.select('a[href^="mailto:"]'):
        e = a["href"].replace("mailto:", "").strip()
        if email_valide(e):
            return e
    for li in page.select("li"):
        for mot in li.get_text(" ", strip=True).split():
            mot = mot.strip(".,;:()<>\"'[]")
            if email_valide(mot):
                return mot
    return None


def extraire_site(page):
    domaines_exclus = ["cril.univ-artois", "univ-artois", "orcid.org",
                       "hal.science", "archives-ouvertes", "inria.fr"]
    for a in page.select("li a[href]"):
        h = a.get("href", "")
        if h.startswith("http") and not any(d in h for d in domaines_exclus):
            return h
    return None


def extraire_specialite(page):
    axes = [a.text.strip() for a in page.select('a[href*="/axes/"]') if a.text.strip()]
    deja_vus, resultat = set(), []
    for ax in axes:
        if ax.lower() not in themes_a_ignorer and ax not in deja_vus:
            deja_vus.add(ax)
            resultat.append(ax)
    return ", ".join(resultat) if resultat else None


def scraper_chercheurs():
    page = telecharger_page(site_cril + "/members/")
    lignes = page.select("table > tbody > tr") or page.select("table tr")
    liste = []
    compteur = 1
    for ligne in lignes:
        cellules = ligne.select("td")
        if len(cellules) < 2:
            continue
        lien = cellules[0].select_one("a")
        if not lien:
            continue
        nom_complet = lien.text.strip()
        url_fiche = url_complete(lien.get("href", ""))
        statut = cellules[1].text.strip()
        badge = cellules[2].text.strip().lower() if len(cellules) > 2 else ""
        if any(b in badge or b in nom_complet.lower() or b in statut.lower() for b in badges_a_ignorer):
            continue
        if not nom_complet:
            continue
        parties = nom_complet.split(" ", 1)
        nom = parties[0]
        prenom = parties[1] if len(parties) > 1 else ""
        email = site = spec = None
        if url_fiche:
            try:
                fiche = telecharger_page(url_fiche)
                email = extraire_email(fiche)
                site = extraire_site(fiche)
                spec = extraire_specialite(fiche)
            except Exception:
                pass
        liste.append({"id": compteur, "nom": nom, "prenom": prenom,
                      "email": email, "titre": statut, "spec": spec, "site": site})
        compteur += 1
    return liste


def scraper_projets():
    pages = [(site_cril + "/projects/ongoing/", 1), (site_cril + "/projects/recents/", 2)]
    liste, compteur, deja_vus = [], 1, set()
    for url, statut in pages:
        page = telecharger_page(url)
        for h6 in page.select("h6"):
            lien = h6.select_one("a")
            if not lien:
                continue
            titre = lien.text.strip()
            if titre in deja_vus:
                continue
            deja_vus.add(titre)
            url_projet = url_complete(lien.get("href", ""))
            date_debut = date_fin = None
            for mot in h6.get_text().split():
                if "-" in mot and len(mot) == 9 and mot[:4].isdigit():
                    parties = mot.split("-")
                    date_debut = parties[0] + "-01-01"
                    date_fin = parties[1] + "-12-31" if len(parties) > 1 else None
                    break
            suivant = h6.find_next_sibling()
            desc = suivant.text.strip()[:500] if suivant and suivant.name == "p" else None
            liste.append({"id": compteur, "titre": titre[:200], "desc": desc,
                          "date_debut": date_debut or "2020-01-01", "date_fin": date_fin,
                          "statut": statut, "lien": url_projet})
            compteur += 1
    return liste


def scraper_themes():
    page = telecharger_page(site_cril + "/axes/")
    liste, compteur, deja_vus = [], 1, set()
    for lien in page.select('a[href*="/axes/"]'):
        titre = lien.text.strip()
        url = lien.get("href", "")
        if not titre or titre in deja_vus or titre.lower() in themes_a_ignorer or len(titre) < 3:
            continue
        deja_vus.add(titre)
        desc = None
        if url.startswith("http"):
            try:
                for p in telecharger_page(url).select("p"):
                    if len(p.text.strip()) > 100:
                        desc = p.text.strip()[:500]
                        break
            except Exception:
                pass
        liste.append({"id": compteur, "intitule": titre[:100], "desc": desc})
        compteur += 1
    return liste


def scraper_partenaires(pays_dict):
    page = telecharger_page(site_cril + "/partners/")
    partenaires, collaborations, financeurs = [], [], []
    compteur_p = compteur_f = 1
    id_france = pays_dict.get("France", 10)
    for ligne in page.select("table tr"):
        cellules = ligne.select("td")
        if len(cellules) < 2:
            continue
        lien = cellules[0].select_one("a")
        if not lien:
            continue
        nom = lien.text.strip()[:100]
        url_p = lien.get("href", "")
        type_p = cellules[1].text.strip()
        if not nom:
            continue
        site_web = None
        id_pays = id_france
        if url_p.startswith("http"):
            try:
                pg = telecharger_page(url_p)
                for lk in pg.select("a[href^='http']"):
                    h = lk.get("href", "")
                    if "cril" not in h and "univ-artois" not in h:
                        site_web = h
                        break
                nl = nom.lower()
                if "berlin" in nl:
                    id_pays = pays_dict.get("Germany", id_france)
                elif "london" in nl:
                    id_pays = pays_dict.get("United Kingdom", id_france)
                elif "liege" in nl:
                    id_pays = pays_dict.get("Belgium", id_france)
                elif "senegal" in nl:
                    id_pays = pays_dict.get("Senegal", id_france)
            except Exception:
                pass
        partenaires.append({"id": compteur_p, "nom": nom, "type": type_p})
        collaborations.append({"id_labo": 1, "id_par": compteur_p})
        if type_p == "Institution":
            financeurs.append({"id": compteur_f, "nom": nom, "type": type_p})
            compteur_f += 1
        compteur_p += 1
    return partenaires, collaborations, financeurs


def scraper_publications():
    params = {
        "q": "structId_i:1628", "rows": 100, "wt": "json",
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


def mapper_participations(projets, chercheurs):
    dico = {}
    for c in chercheurs:
        dico[(c["prenom"] + " " + c["nom"]).lower()] = c["id"]
        dico[(c["nom"] + " " + c["prenom"]).lower()] = c["id"]
    resultat, deja_vus = [], set()
    for projet in projets:
        if not projet.get("lien"):
            continue
        try:
            page = telecharger_page(projet["lien"])
            for lien in page.select('a[href*="/members/"]'):
                nom = lien.text.strip().lower()
                id_c = dico.get(nom)
                if id_c:
                    cle = (id_c, projet["id"])
                    if cle not in deja_vus:
                        deja_vus.add(cle)
                        resultat.append({"id_c": id_c, "id_p": projet["id"],
                                         "date_debut": projet["date_debut"],
                                         "date_fin": projet["date_fin"]})
        except Exception:
            pass
    return resultat


def generer_sql(chercheurs, projets, themes, partenaires, collaborations,
                financeurs, pubs, auteurs, participations, pays_liste):
    v = valeur_sql
    lignes = []
    pays_nom_id = {p["nom"].lower(): p["id"] for p in pays_liste}
    id_france = pays_nom_id.get("france", 10)
    conf_id = {c["nom"]: c["id"] for c in pubs["conferences"]}

    lignes.append("-- UNIVERSITE")
    lignes.append("INSERT INTO UNIVERSITE VALUES (1, 'Universite d''Artois', 'Chemin du Marquage', 'Arras', 'https://www.univ-artois.fr');")
    lignes.append("\n-- PAYS")
    for p in pays_liste:
        lignes.append(f"INSERT INTO PAYS VALUES ({p['id']}, {v(p['nom'])});")
    lignes.append("\n-- STATUT")
    for s in [(1, "En cours"), (2, "Recent"), (3, "Termine")]:
        lignes.append(f"INSERT INTO STATUT VALUES ({s[0]}, '{s[1]}');")
    lignes.append("\n-- LABORATOIRE")
    lignes.append("INSERT INTO LABORATOIRE VALUES (1, 'Centre de Recherche en Informatique de Lens', "
                  "'Faculte des Sciences Jean Perrin, Rue Jean Souvraz SP 18', 'Lens', '62307', "
                  "'https://www.cril.univ-artois.fr', '+33 3 21 79 17 00', '1993-01-01', 1);")
    lignes.append("\n-- CHERCHEUR")
    for c in chercheurs:
        lignes.append(f"INSERT INTO CHERCHEUR VALUES ({c['id']}, {v(c['nom'])}, {v(c['prenom'])}, "
                      f"{v(c['email'])}, {v(c['titre'])}, {v(c['spec'])}, {v(c['site'])});")
    lignes.append("\n-- EMPLOIE")
    for c in chercheurs:
        lignes.append(f"INSERT INTO EMPLOIE VALUES ({c['id']}, 1, '2020-01-01');")
    lignes.append("\n-- PROJET")
    for p in projets:
        lignes.append(f"INSERT INTO PROJET VALUES ({p['id']}, {v(p['titre'])}, "
                      f"{v(p['date_fin'])}, {p['statut']});")
    lignes.append("\n-- THEME")
    for t in themes:
        lignes.append(f"INSERT INTO THEME VALUES ({t['id']}, {v(t['intitule'])});")
    lignes.append("\n-- REVUE")
    for r in pubs["revues"]:
        lignes.append(f"INSERT INTO REVUE VALUES ({r['id']}, {v(r['nom'][:100])}, {v(r['editeur'])});")
    lignes.append("\n-- MOTS_CLES")
    for m in pubs["mots_cles"]:
        lignes.append(f"INSERT INTO MOTS_CLES VALUES ({m['id']}, {v(m['libelle'][:100])});")
    lignes.append("\n-- CONFERENCE")
    for c in pubs["conferences"]:
        lignes.append(f"INSERT INTO CONFERENCE VALUES ({c['id']}, {v(c['nom'][:100])});")
    lignes.append("\n-- PUBLICATION")
    for p in pubs["publications"]:
        lignes.append(f"INSERT INTO PUBLICATION VALUES ({p['id']}, {v(p['titre'][:200])}, "
                      f"{v(p['date'])}, {v(p['type'])}, {v(p['lien'])}, {v(p['resume'])}, {v(p['id_revue'])});")
    lignes.append("\n-- DECRIT")
    deja_vus = set()
    for d in pubs["decrit"]:
        cle = (d["id_pub"], d["id_mc"])
        if cle not in deja_vus:
            deja_vus.add(cle)
            lignes.append(f"INSERT INTO DECRIT VALUES ({d['id_pub']}, {d['id_mc']});")
    lignes.append("\n-- PARTENAIRE")
    for p in partenaires:
        lignes.append(f"INSERT INTO PARTENAIRE VALUES ({p['id']}, {v(p['nom'])}, {v(p['type'])});")
    lignes.append("\n-- COLLABORATION")
    for c in collaborations:
        lignes.append(f"INSERT INTO COLLABORATION VALUES ({c['id_labo']}, {c['id_par']});")
    lignes.append("\n-- FINANCEUR")
    for f in financeurs:
        lignes.append(f"INSERT INTO FINANCEUR VALUES ({f['id']}, {v(f['nom'])}, {v(f['type'])});")
    lignes.append("\n-- AUTEUR")
    for a in auteurs:
        lignes.append(f"INSERT INTO AUTEUR VALUES ({a['id_c']}, {a['id_pub']}, {a['ordre']});")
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
        lignes.append(f"INSERT INTO EDITION VALUES ({e['id']}, {v(e['date'])}, {v(e['lieu'])}, {id_conf}, {id_pays});")
    lignes.append("\n-- PRESENTE_A")
    deja_vus = set()
    for p in pubs["presente_a"]:
        cle = (p["id_pub"], p["id_ed"])
        if cle not in deja_vus:
            deja_vus.add(cle)
            lignes.append(f"INSERT INTO PRESENTE_A VALUES ({p['id_pub']}, {p['id_ed']});")
    lignes.append("\n-- PARTICIPE")
    for p in participations:
        lignes.append(f"INSERT INTO PARTICIPE VALUES ({p['id_c']}, {p['id_p']}, 'Chercheur', "
                      f"{v(p['date_debut'])}, {v(p['date_fin'])});")
    return "\n".join(lignes)


if __name__ == "__main__":
    liste_pays = [{"id": i + 1, "nom": n} for i, n in enumerate([
        "Algeria", "Australia", "Austria", "Belgium", "Brazil", "Canada", "China",
        "Denmark", "Finland", "France", "Germany", "Italy", "Japan", "Morocco",
        "Netherlands", "Norway", "Poland", "Portugal", "Senegal", "Spain",
        "Sweden", "Switzerland", "Tunisia", "United Kingdom", "United States"
    ])]
    pays_dict = {p["nom"]: p["id"] for p in liste_pays}

    print("Debut scraping CRIL Lens...")

    chercheurs = scraper_chercheurs()
    print(f"  {len(chercheurs)} chercheurs")

    projets = scraper_projets()
    print(f"  {len(projets)} projets")

    themes = scraper_themes()
    print(f"  {len(themes)} themes")

    partenaires, collaborations, financeurs = scraper_partenaires(pays_dict)
    print(f"  {len(partenaires)} partenaires")
    print(f"  {len(financeurs)} financeurs")

    pubs = scraper_publications()
    print(f"  {len(pubs['publications'])} publications")
    print(f"  {len(pubs['revues'])} revues")
    print(f"  {len(pubs['conferences'])} conferences")

    auteurs = mapper_auteurs(chercheurs, pubs["auteurs_hal"])
    print(f"  {len(auteurs)} auteurs mappes")

    participations = mapper_participations(projets, chercheurs)
    print(f"  {len(participations)} participations")

    with open("scrap_lens.sql", "w", encoding="utf-8") as f:
        f.write(generer_sql(chercheurs, projets, themes, partenaires, collaborations,
                            financeurs, pubs, auteurs, participations, liste_pays))

    print("Scraping termine !")
