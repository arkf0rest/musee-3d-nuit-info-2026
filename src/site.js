// Mesure d'audience et partage, sans traceur tiers.
// 1. Compteur de visites : envoie au serveur du site (/compteur, fonction Cloudflare) le seul nom de la page vue.
//    Aucun cookie, aucun identifiant. Rien n'est envoyé si la personne s'est opposée à la mesure
//    (choix gardé dans le stockage local du navigateur) ou si son navigateur envoie Global Privacy Control.
// 2. Boutons de partage : simples liens vers les réseaux. Aucun script ni image de ces réseaux n'est
//    chargé ; le réseau n'est contacté que si la personne clique.
(() => {
  const CLE = 'musee-opposition-mesure';
  const lire = () => { try { return localStorage.getItem(CLE); } catch { return null; } };
  const ecrire = (oppose) => {
    try { oppose ? localStorage.setItem(CLE, 'oui') : localStorage.removeItem(CLE); } catch { /* stockage indisponible */ }
  };
  const gpc = navigator.globalPrivacyControl === true;
  const oppose = () => gpc || lire() === 'oui';

  const page = location.pathname.split('/').pop().replace(/\.html$/, '') || 'index';
  if (!oppose() && location.protocol.startsWith('http')) {
    const corps = new Blob([page], { type: 'text/plain' });
    if (!(navigator.sendBeacon && navigator.sendBeacon('./compteur', corps))) {
      fetch('./compteur', { method: 'POST', body: page, keepalive: true }).catch(() => {});
    }
  }

  const adresse = location.origin + location.pathname;
  const texte = document.title;
  const e = encodeURIComponent;
  const liens = {
    facebook: `https://www.facebook.com/sharer/sharer.php?u=${e(adresse)}`,
    linkedin: `https://www.linkedin.com/sharing/share-offsite/?url=${e(adresse)}`,
    x: `https://x.com/intent/tweet?text=${e(texte)}&url=${e(adresse)}`,
    bluesky: `https://bsky.app/intent/compose?text=${e(texte + ' ' + adresse)}`,
  };
  document.querySelectorAll('[data-partage]').forEach((lien) => {
    lien.href = liens[lien.dataset.partage];
  });
  document.querySelectorAll('.share').forEach((bloc) => { bloc.hidden = false; });
  const copier = document.getElementById('partage-copier');
  if (copier && navigator.clipboard) {
    copier.hidden = false;
    copier.addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(adresse); copier.textContent = 'Lien copié'; } catch { /* refusé */ }
    });
  }

  // Page de confidentialité : bouton pour s'opposer à la mesure d'audience ou l'accepter de nouveau.
  const bascule = document.getElementById('mesure-bascule');
  const etat = document.getElementById('mesure-etat');
  if (bascule && etat) {
    const afficher = () => {
      if (gpc) {
        etat.textContent = 'Votre navigateur envoie le signal Global Privacy Control : vos visites ne sont pas comptées.';
        bascule.hidden = true;
        return;
      }
      const non = lire() === 'oui';
      etat.textContent = non
        ? 'Vous vous êtes opposé·e à la mesure d’audience : vos visites ne sont pas comptées.'
        : 'Vos visites sont comptées de façon anonyme (page vue et heure, rien d’autre).';
      bascule.textContent = non ? 'Accepter de nouveau la mesure' : 'Ne plus compter mes visites';
      bascule.hidden = false;
    };
    bascule.addEventListener('click', () => { ecrire(lire() !== 'oui'); afficher(); });
    afficher();
  }
})();
