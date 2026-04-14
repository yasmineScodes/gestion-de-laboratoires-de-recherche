# 🔬 Research Lab Explorer — CRIL & LIRIS

Application web pour explorer les données de deux laboratoires de recherche français : le **CRIL** (Lens) et le **LIRIS** (Lyon).

**Équipe :** Yasmine Sassi · Amine Baik — SAE Bases de Données, faculté des sciences jean perrin

---

## 🚀 Lancer le projet

```bash
pip install flask requests beautifulsoup4
python serveur.py
```

Ouvrir le lien affiché dans le terminal (ex: `http://127.0.0.1:5000`).

> ⚠️ Le fichier `base.db` doit être dans le même dossier que `serveur.py`.

---

## ✨ Fonctionnalités

- 🔍 **Recherche globale** en temps réel sur les chercheurs, publications et projets
- 🏛️ **Deux laboratoires** : CRIL (Université d'Artois) et LIRIS (Université Claude Bernard Lyon 1)
- 📊 **Statistiques dynamiques** par labo : nombre de chercheurs, projets, publications, conférences, revues
- 👤 **Fiche chercheur** : profil complet avec ses publications, projets et collaborations
- 🗂️ **Navigation par onglets** : Chercheurs / Projets / Publications / Conférences / Revues / Mots-clés / Partenaires / Financeurs
- 🌐 **API REST** avec 11 endpoints servis par Flask
- 🕷️ **Scraping automatisé** des sites officiels CRIL et LIRIS + API HAL (archives ouvertes)
- 🎨 **Thème visuel distinct** par laboratoire (couleur d'accent dynamique)

---

## 🛠️ Stack

`Python` · `Flask` · `SQLite` · `BeautifulSoup4` · `HTML/CSS/JS`