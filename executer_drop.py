import sqlite3

conn = sqlite3.connect('base.db')
cursor = conn.cursor()
cursor.execute("PRAGMA foreign_keys = OFF")

alterations = [
    "ALTER TABLE PROJET DROP COLUMN Description",
    "ALTER TABLE REVUE DROP COLUMN Impact_factor",
    "ALTER TABLE REVUE DROP COLUMN Site_web",
    "ALTER TABLE CONFERENCE DROP COLUMN Site_web",
    "ALTER TABLE THEME DROP COLUMN Description",
    "ALTER TABLE PARTENAIRE DROP COLUMN Site_web",
    "ALTER TABLE EMPLOIE DROP COLUMN Date_fin",
    "ALTER TABLE PROJET DROP COLUMN Date_debut",
]

for sql in alterations:
    try:
        cursor.execute(sql)
        print(f'✅ {sql}')
    except Exception as e:
        print(f'⚠️ Ignoré : {sql} → {e}')

cursor.executescript("""
    CREATE TABLE PARTENAIRE_NEW (
        ID_Partenaire BIGINT PRIMARY KEY,
        Nom VARCHAR(100) NOT NULL,
        Type VARCHAR(50)
    );
    INSERT INTO PARTENAIRE_NEW SELECT ID_Partenaire, Nom, Type FROM PARTENAIRE;
    DROP TABLE PARTENAIRE;
    ALTER TABLE PARTENAIRE_NEW RENAME TO PARTENAIRE;
""")
print('✅ PARTENAIRE ID_Pays supprimé !')

cursor.execute("PRAGMA foreign_keys = ON")

conn.commit()
conn.close()
print('Tout est fait !')