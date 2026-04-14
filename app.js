//Logique principale du site
// Projet SAE BDD - TD2 TP B
// BAIK AMINE – SASSI YASMINE – ZERARGA HAITHEM – HOURGA KENZA

const API = 'http://127.0.0.1:5000/api';

const LABO_IDS = { cril: 1, liris: 2 };

let laboActuel = null;

function showAccueil() {
    document.getElementById('page-accueil').style.display = 'flex';
    document.getElementById('page-labo').style.display = 'none';
    document.getElementById('global-search').value = '';
    document.getElementById('search-results').style.display = 'none';
    document.documentElement.style.setProperty('--accent', '#6c63ff');
}

async function showLabo(id) {
    laboActuel = id;
    const laboId = LABO_IDS[id];

    document.getElementById('page-accueil').style.display = 'none';
    document.getElementById('page-labo').style.display = 'block';

    document.documentElement.style.setProperty(
        '--accent', id === 'cril' ? '#6c63ff' : '#ff6584'
    );

    document.getElementById('stats-row').innerHTML = '<p style="color:var(--text2)">Chargement...</p>';

    const labos = await fetchData(`laboratoire/${laboId}`);
    const labo = labos[0];

    document.getElementById('labo-nom').textContent = labo.Nom;
    document.getElementById('labo-univ').textContent =
        id === 'cril' ? '🏛️ Université d\'Artois, Lens' : '🏛️ Université Claude Bernard Lyon 1';
    document.getElementById('labo-site').href = labo.Site_web || '#';

    const [chercheurs, projets, publications, conferences, revues, mots_cles, partenaires, financeurs] =
        await Promise.all([
            fetchData(`chercheurs/${laboId}`),
            fetchData(`projets/${laboId}`),
            fetchData(`publications/${laboId}`),
            fetchData(`conferences/${laboId}`),
            fetchData(`revues/${laboId}`),
            fetchData(`mots_cles/${laboId}`),
            fetchData(`partenaires/${laboId}`),
            fetchData(`financeurs/${laboId}`),
        ]);

    document.getElementById('stats-row').innerHTML = `
        <div class="stat-box"><div class="big-num">${chercheurs.filter(c => c.Nom !== 'fac' && c.Nom !== 'iut' && c.Prenom !== '').length}</div><div class="stat-label">Chercheurs</div></div>
        <div class="stat-box"><div class="big-num">${projets.length}</div><div class="stat-label">Projets</div></div>
        <div class="stat-box"><div class="big-num">${publications.length}</div><div class="stat-label">Publications</div></div>
        <div class="stat-box"><div class="big-num">${conferences.length}</div><div class="stat-label">Conférences</div></div>
        <div class="stat-box"><div class="big-num">${revues.length}</div><div class="stat-label">Revues</div></div>
    `;

    window.laboData = { chercheurs, projets, publications, conferences, revues, mots_cles, partenaires, financeurs };

    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    document.querySelector('.tab-btn').classList.add('active');
    document.getElementById('tab-chercheurs').classList.add('active');
    renderTab('chercheurs');

    window.scrollTo({ top: 0, behavior: 'smooth' });
}

async function fetchData(endpoint) {
    try {
        const response = await fetch(`${API}/${endpoint}`);
        const data = await response.json();
        return data;
    } catch (error) {
        console.error(`Erreur : ${endpoint}`, error);
        return [];
    }
}

function switchTab(tabName, btn) {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('tab-' + tabName).classList.add('active');
    renderTab(tabName);
}

function renderTab(tabName) {
    const data = window.laboData;
    const el = document.getElementById('tab-' + tabName);

    if (tabName === 'chercheurs') {
        const chercheurs_valides = data.chercheurs.filter(c =>
            c.Nom !== 'fac' && c.Nom !== 'iut' && c.Prenom !== ''
        );
        el.innerHTML = `<div class="items-grid">${
            chercheurs_valides.map(c => `
                <div class="item-card" onclick="afficherChercheur(${c.ID_Chercheur})" style="cursor:pointer;">
                    <div class="item-title">👤 ${c.Prenom} ${c.Nom}</div>
                    <div class="item-sub">${c.Titre || 'Statut non précisé'}</div>
                    <div class="item-tags">
                        ${c.Specialite ? `<span class="tag">${c.Specialite}</span>` : ''}
                        ${getTitreTag(c.Titre)}
                    </div>
                </div>
            `).join('')
        }</div>`;

    } else if (tabName === 'projets') {
        el.innerHTML = `<div class="items-grid">${
            data.projets.length > 0 ? data.projets.map(p => `
                <div class="item-card">
                    <div class="item-title">📁 ${p.Titre}</div>
                    <div class="item-sub">
                        📅 ${p.Date_debut ? p.Date_debut.slice(0,4) : '?'} → ${p.Date_fin ? p.Date_fin.slice(0,4) : '?'}
                    </div>
                    <div class="item-tags">${getStatutTag(p.ID_Statut)}</div>
                </div>
            `).join('') : '<p style="color:var(--text2)">Aucun projet trouvé</p>'
        }</div>`;

    } else if (tabName === 'publications') {
        el.innerHTML = `<div class="items-grid">${
            data.publications.map(p => `
                <div class="item-card">
                    <div class="item-title">📄 ${p.Titre}</div>
                    <div class="item-sub">📅 ${p.Date_publication ? p.Date_publication.slice(0,4) : '?'}</div>
                    <div class="item-tags">
                        <span class="tag ${p.Type === 'ART' ? 'green' : 'orange'}">
                            ${p.Type === 'ART' ? 'Article' : 'Conférence'}
                        </span>
                    </div>
                    ${p.Lien_url ? `<a class="item-link" href="${p.Lien_url}" target="_blank">🔗 Voir sur HAL</a>` : ''}
                </div>
            `).join('')
        }</div>`;

    } else if (tabName === 'conferences') {
        el.innerHTML = `<div class="items-grid">${
            data.conferences.length > 0 ? data.conferences.map(c => `
                <div class="item-card">
                    <div class="item-title">🎤 ${c.Nom}</div>
                    ${c.Site_web ? `<a class="item-link" href="${c.Site_web}" target="_blank">🔗 Site web</a>` : ''}
                </div>
            `).join('') : '<p style="color:var(--text2)">Aucune conférence trouvée</p>'
        }</div>`;

    } else if (tabName === 'revues') {
        el.innerHTML = `<div class="items-grid">${
            data.revues.length > 0 ? data.revues.map(r => `
                <div class="item-card">
                    <div class="item-title">📰 ${r.Nom}</div>
                    <div class="item-sub">${r.Editeur || 'Éditeur non précisé'}</div>
                </div>
            `).join('') : '<p style="color:var(--text2)">Aucune revue trouvée</p>'
        }</div>`;
    } else if (tabName === 'partenaires') {
        el.innerHTML = `<div class="items-grid">${
            data.partenaires && data.partenaires.length > 0 ? data.partenaires.map(p => `
                <div class="item-card">
                    <div class="item-title">🤝 ${p.Nom}</div>
                    <div class="item-tags"><span class="tag">${p.Type || 'Partenaire'}</span></div>
                </div>
            `).join('') : '<p style="color:var(--text2)">Aucun partenaire trouvé</p>'
        }</div>`;

    } else if (tabName === 'financeurs') {
        el.innerHTML = `<div class="items-grid">${
            data.financeurs && data.financeurs.length > 0 ? data.financeurs.map(f => `
                <div class="item-card">
                    <div class="item-title">💰 ${f.Nom}</div>
                    <div class="item-tags">
                        <span class="tag ${f.Type === 'Privé' ? 'pink' : 'green'}">${f.Type || 'Financeur'}</span>
                    </div>
                </div>
            `).join('') : '<p style="color:var(--text2)">Aucun financeur trouvé</p>'
        }</div>`;
    }
}

function getStatutTag(statutId) {
    const statuts = {
        1: { label: 'En cours', cls: 'green' },
        2: { label: 'Récent',   cls: 'orange' },
        3: { label: 'Terminé',  cls: 'pink' },
    };
    const s = statuts[statutId] || { label: 'Inconnu', cls: '' };
    return `<span class="tag ${s.cls}">${s.label}</span>`;
}

function getTitreTag(titre) {
    if (!titre) return '';
    if (titre.includes('Professeur') || titre.includes('Directeur')) {
        return `<span class="tag green">Senior</span>`;
    }
    if (titre.includes('Doctorant') || titre.includes('Postdoc')) {
        return `<span class="tag orange">Junior</span>`;
    }
    return '';
}

async function handleSearch(query) {
    const resultsEl = document.getElementById('search-results');

    if (!query || query.length < 2) {
        resultsEl.style.display = 'none';
        return;
    }

    const results = [];

    for (const [laboNom, laboId] of Object.entries(LABO_IDS)) {
        const data = await fetchData(`recherche/${laboId}/${query}`);

        data.chercheurs.forEach(c => {
            results.push({
                type: 'Chercheur',
                name: `${c.Prenom} ${c.Nom}`,
                sub: `${c.Titre || ''} — ${laboNom.toUpperCase()}`,
                labo: laboNom
            });
        });

        data.publications.forEach(p => {
            results.push({
                type: 'Publication',
                name: p.Titre,
                sub: `${p.Date_publication ? p.Date_publication.slice(0,4) : ''} — ${laboNom.toUpperCase()}`,
                labo: laboNom
            });
        });

        data.projets.forEach(p => {
            results.push({
                type: 'Projet',
                name: p.Titre,
                sub: laboNom.toUpperCase(),
                labo: laboNom
            });
        });
    }

    if (results.length === 0) {
        resultsEl.innerHTML = `
            <div class="search-result-item">
                <span class="result-name" style="color:var(--text2)">Aucun résultat trouvé</span>
            </div>`;
    } else {
        resultsEl.innerHTML = results.slice(0, 6).map(r => `
            <div class="search-result-item" onclick="allerVers('${r.labo}', '${r.type}', '${r.name.replace(/'/g, "\\'")}')">
                <span class="result-type">${r.type}</span>
                <div>
                    <div class="result-name">${r.name}</div>
                    <div class="result-sub">${r.sub}</div>
                </div>
            </div>
        `).join('');
    }

    resultsEl.style.display = 'block';
}

async function allerVers(labo, type, nom) {
    document.getElementById('search-results').style.display = 'none';
    document.getElementById('global-search').value = '';

    await showLabo(labo);

    let onglet = 'chercheurs';
    if (type === 'Publication') onglet = 'publications';
    if (type === 'Projet') onglet = 'projets';

    const tabs = document.querySelectorAll('.tab-btn');
    const onglets = ['chercheurs', 'projets', 'publications', 'conferences', 'revues', 'mots_cles'];
    const index = onglets.indexOf(onglet);
    if (index !== -1) {
        switchTab(onglet, tabs[index]);
    }
    setTimeout(() => {
        const cards = document.querySelectorAll('.item-card');
        for (const card of cards) {
            if (card.textContent.includes(nom.substring(0, 20))) {
                card.style.border = '2px solid var(--accent)';
                card.scrollIntoView({ behavior: 'smooth', block: 'center' });
                setTimeout(() => {
                    card.style.border = '';
                }, 3000);
                break;
            }
        }
    }, 500);
}

document.addEventListener('mousedown', e => {
    if (!e.target.closest('.search-container')) {
        document.getElementById('search-results').style.display = 'none';
    }
});

function afficherChercheur(id) {
    const data = window.laboData;
    const c = data.chercheurs.find(x => x.ID_Chercheur === id);
    if (!c) return;

    document.getElementById('popup-contenu').innerHTML = `
        <div style="margin-bottom:24px;">
            <div style="font-family:'Syne',sans-serif;font-size:1.4rem;
                font-weight:800;margin-bottom:12px;">
                👤 ${c.Prenom} ${c.Nom}
            </div>
            <span class="tag">${c.Titre || 'Statut non précisé'}</span>
        </div>
        <div style="display:flex;flex-direction:column;gap:16px;margin-top:20px;">
            ${c.Specialite ? `
                <div>
                    <div style="font-size:0.8rem;color:var(--text2);margin-bottom:4px;">
                        🔬 Spécialité
                    </div>
                    <div>${c.Specialite}</div>
                </div>` : ''}
            ${c.Email ? `
                <div>
                    <div style="font-size:0.8rem;color:var(--text2);margin-bottom:4px;">
                        📧 Email
                    </div>
                    <a href="mailto:${c.Email}" style="color:var(--accent);">
                        ${c.Email}
                    </a>
                </div>` : `
                <div style="color:var(--text2);font-size:0.85rem;">
                    📧 Email non disponible
                </div>`}
            ${c.Page_web && c.Page_web !== 'http://edinfomaths.universite-lyon.fr/' ? `
                <div>
                    <div style="font-size:0.8rem;color:var(--text2);margin-bottom:4px;">
                        🌐 Page web
                    </div>
                    <a href="${c.Page_web}" target="_blank" style="color:var(--accent);">
                        Voir la page →
                    </a>
                </div>` : ''}
        </div>
    `;

    document.getElementById('popup-chercheur').style.display = 'flex';
}

function fermerPopup() {
    document.getElementById('popup-chercheur').style.display = 'none';
}

document.addEventListener('click', function(e) {
    const popup = document.getElementById('popup-chercheur');
    if (e.target === popup) fermerPopup();
});