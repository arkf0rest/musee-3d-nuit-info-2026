import { rooms } from './gallery.js';

const entries = document.querySelector('#entries');
for (const room of rooms) {
  const section = document.createElement('section');
  section.className = 'catalog-room';
  section.id = 'salle-' + room.id;
  const heading = document.createElement('h3');
  heading.textContent = room.title;
  const introduction = document.createElement('p');
  introduction.textContent = room.description;
  section.append(heading, introduction);

  for (const exhibit of room.exhibits) {
    const article = document.createElement('article');
    article.className = 'entry';
    article.id = 'oeuvre-' + exhibit.id;
    const date = document.createElement('p');
    date.className = 'entry-date';
    date.textContent = exhibit.year;
    const identity = document.createElement('div');
    if (exhibit.importance === 4) {
      const theme = document.createElement('p');
      theme.className = 'period';
      theme.textContent = 'Pièce maîtresse';
      identity.append(theme);
    }
    const name = document.createElement('h4');
    name.textContent = exhibit.title;
    identity.append(name);
    const details = document.createElement('div');
    const text = document.createElement('p');
    text.textContent = exhibit.text;
    const credit = document.createElement('p');
    credit.className = 'catalog-credit';
    credit.textContent = exhibit.credit;
    details.append(text, credit);
    if (exhibit.image) {
      const figure = document.createElement('figure');
      figure.className = 'catalog-image';
      const image = document.createElement('img');
      image.src = exhibit.image;
      image.alt = exhibit.alt;
      image.loading = 'lazy';
      const label = document.createElement('figcaption');
      label.textContent = exhibit.assetCredit + ' · ';
      if (exhibit.licenseUrl) {
        const license = document.createElement('a');
        license.href = exhibit.licenseUrl;
        license.rel = 'noreferrer';
        license.textContent = exhibit.license;
        label.append(license);
      } else {
        label.append(exhibit.license);
      }
      figure.append(image, label);
      details.append(figure);
    }
    if (exhibit.source) {
      const source = document.createElement('a');
      source.href = exhibit.source;
      source.rel = 'noreferrer';
      source.textContent = 'Source historique';
      details.append(source);
    }
    article.append(date, identity, details);
    section.append(article);
  }
  entries.append(section);
}
if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
