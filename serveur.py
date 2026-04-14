# serveur
# Projet SAE BDD - TD2 TP B
# BAIK AMINE – SASSI YASMINE – ZERARGA HAITHEM – HOURGA KENZA

from flask import Flask, jsonify, send_from_directory
import sqlite3

app = Flask(__name__)
DB_PATH = 'base.db'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:filename>')
def static_files(filename):
    return send_from_directory('.', filename)

@app.route('/api/laboratoire/<int:id_labo>')
def get_labo_info(id_labo):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM LABORATOIRE WHERE ID_Laboratoire = ?", (id_labo,)
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/chercheurs/<int:id_labo>')
def get_chercheurs_labo(id_labo):
    conn = get_db()
    rows = conn.execute("""
        SELECT C.* FROM CHERCHEUR C
        JOIN EMPLOIE E ON C.ID_Chercheur = E.ID_Chercheur
        WHERE E.ID_Laboratoire = ?
    """, (id_labo,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/projets/<int:id_labo>')
def get_projets_labo(id_labo):
    conn = get_db()
    if id_labo == 1:
        rows = conn.execute(
            "SELECT * FROM PROJET WHERE ID_Projet <= 36"
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM PROJET WHERE ID_Projet >= 37"
        ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/publications/<int:id_labo>')
def get_publications_labo(id_labo):
    conn = get_db()
    rows = conn.execute("""
        SELECT DISTINCT PB.* FROM PUBLICATION PB
        JOIN AUTEUR A ON PB.ID_Publication = A.ID_Publication
        JOIN EMPLOIE E ON A.ID_Chercheur = E.ID_Chercheur
        WHERE E.ID_Laboratoire = ?
    """, (id_labo,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/conferences/<int:id_labo>')
def get_conferences_labo(id_labo):
    conn = get_db()
    rows = conn.execute("""
        SELECT DISTINCT C.* FROM CONFERENCE C
        JOIN EDITION ED ON C.ID_Conference = ED.ID_Conference
        JOIN PRESENTE_A PA ON ED.ID_Edition = PA.ID_Edition
        JOIN AUTEUR A ON PA.ID_Publication = A.ID_Publication
        JOIN EMPLOIE E ON A.ID_Chercheur = E.ID_Chercheur
        WHERE E.ID_Laboratoire = ?
    """, (id_labo,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/revues/<int:id_labo>')
def get_revues_labo(id_labo):
    conn = get_db()
    rows = conn.execute("""
        SELECT DISTINCT R.* FROM REVUE R
        JOIN PUBLICATION PB ON R.ID_Revue = PB.ID_Revue
        JOIN AUTEUR A ON PB.ID_Publication = A.ID_Publication
        JOIN EMPLOIE E ON A.ID_Chercheur = E.ID_Chercheur
        WHERE E.ID_Laboratoire = ?
    """, (id_labo,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/mots_cles/<int:id_labo>')
def get_mots_cles_labo(id_labo):
    conn = get_db()
    rows = conn.execute("""
        SELECT DISTINCT MK.* FROM MOTS_CLES MK
        JOIN DECRIT D ON MK.ID_MotCle = D.ID_MotCle
        JOIN AUTEUR A ON D.ID_Publication = A.ID_Publication
        JOIN EMPLOIE E ON A.ID_Chercheur = E.ID_Chercheur
        WHERE E.ID_Laboratoire = ?
    """, (id_labo,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/financeurs/<int:id_labo>')
def get_financeurs_labo(id_labo):
    conn = get_db()
    if id_labo == 1:
        rows = conn.execute("""
            SELECT DISTINCT F.* FROM FINANCEUR F
            JOIN FINANCER FI ON F.ID_Financeur = FI.ID_Financeur
        """).fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])
    else:
        conn.close()
        return jsonify([
            {"ID_Financeur": 5, "Nom": "ANR", "Type": "Public"},
            {"ID_Financeur": 6, "Nom": "Union Européenne", "Type": "Public"},
            {"ID_Financeur": 7, "Nom": "Région Auvergne-Rhône-Alpes", "Type": "Public"},
            {"ID_Financeur": 8, "Nom": "CNRS", "Type": "Public"},
        ])

@app.route('/api/partenaires/<int:id_labo>')
def get_partenaires_labo(id_labo):
    conn = get_db()
    if id_labo == 1:
        rows = conn.execute("""
            SELECT DISTINCT P.* FROM PARTENAIRE P
            JOIN COLLABORATION C ON P.ID_Partenaire = C.ID_Partenaire
            WHERE C.ID_Laboratoire = ?
        """, (id_labo,)).fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])
    else:
        conn.close()
        return jsonify([
            {"ID_Partenaire": 43, "Nom": "INRIA", "Type": "Laboratoire public"},
            {"ID_Partenaire": 44, "Nom": "Hospices Civils de Lyon", "Type": "Hôpital"},
            {"ID_Partenaire": 45, "Nom": "Thales", "Type": "Entreprise"},
            {"ID_Partenaire": 46, "Nom": "Siemens", "Type": "Entreprise"},
            {"ID_Partenaire": 47, "Nom": "Université de Montréal", "Type": "Université"},
        ])

@app.route('/api/themes/<int:id_labo>')
def get_themes_labo(id_labo):
    conn = get_db()
    if id_labo == 1:
        rows = conn.execute("SELECT * FROM THEME").fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])
    else:
        conn.close()
        return jsonify([
            {"ID_Theme": 11, "Intitule": "Vision par ordinateur"},
            {"ID_Theme": 12, "Intitule": "Géométrie et modélisation 3D"},
            {"ID_Theme": 13, "Intitule": "Fouille de données"},
            {"ID_Theme": 14, "Intitule": "Bases de données"},
            {"ID_Theme": 15, "Intitule": "Systèmes distribués"},
            {"ID_Theme": 16, "Intitule": "Interaction Homme-Machine"},
            {"ID_Theme": 17, "Intitule": "Intelligence artificielle"},
            {"ID_Theme": 18, "Intitule": "Réseaux et services"},
        ])

@app.route('/api/recherche/<int:id_labo>/<query>')
def recherche(id_labo, query):
    conn = get_db()
    q = f'%{query}%'

    chercheurs = conn.execute("""
        SELECT C.Nom, C.Prenom, C.Titre FROM CHERCHEUR C
        JOIN EMPLOIE E ON C.ID_Chercheur = E.ID_Chercheur
        WHERE E.ID_Laboratoire = ? AND (C.Nom LIKE ? OR C.Prenom LIKE ?)
    """, (id_labo, q, q)).fetchall()

    publications = conn.execute("""
        SELECT DISTINCT PB.Titre, PB.Date_publication FROM PUBLICATION PB
        JOIN AUTEUR A ON PB.ID_Publication = A.ID_Publication
        JOIN EMPLOIE E ON A.ID_Chercheur = E.ID_Chercheur
        WHERE E.ID_Laboratoire = ? AND PB.Titre LIKE ?
    """, (id_labo, q)).fetchall()

    if id_labo == 1:
        projets = conn.execute("""
            SELECT DISTINCT P.Titre FROM PROJET P
            WHERE P.ID_Projet <= 36 AND P.Titre LIKE ?
        """, (q,)).fetchall()
    else:
        projets = conn.execute("""
            SELECT DISTINCT P.Titre FROM PROJET P
            WHERE P.ID_Projet >= 37 AND P.Titre LIKE ?
        """, (q,)).fetchall()

    conn.close()
    return jsonify({
        'chercheurs':   [dict(r) for r in chercheurs],
        'publications': [dict(r) for r in publications],
        'projets':      [dict(r) for r in projets],
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)