'use strict';

const search = document.getElementById('directory-search');
const count = document.getElementById('directory-count');
const categoryNav = document.getElementById('category-nav');
const normalize = text => text.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
const groups = Array.from(document.querySelectorAll('.directory-group'), section => {
  const heading = section.querySelector('h2');
  const navItem = categoryNav.querySelector(`a[href="#${heading.id}"]`).parentElement;
  const rows = Array.from(section.querySelectorAll('.directory-row'), row => {
    const slug = row.querySelector('.starter-title').pathname.split('/').slice(-3, -1).join(' ');
    const text = Array.from(row.cells, cell => cell.textContent).join(' ');
    return {row, terms: normalize(`${heading.textContent} ${text} ${slug}`)};
  });
  return {section, navItem, rows};
});

function filterDirectory() {
  const words = normalize(search.value).split(' ').filter(Boolean);
  let matches = 0;
  for (const {section, navItem, rows} of groups) {
    let visible = 0;
    for (const {row, terms} of rows) {
      row.hidden = !words.every(word => terms.includes(word));
      if (!row.hidden) visible++;
    }
    section.hidden = navItem.hidden = visible === 0;
    matches += visible;
  }
  categoryNav.hidden = matches === 0;
  count.textContent = words.length === 0 ? '' : matches === 0
    ? 'No matching entries. Try a different term or clear your search.'
    : `${matches} matching ${matches === 1 ? 'entry' : 'entries'}`;
}

search.addEventListener('input', filterDirectory);
document.getElementById('directory-clear').addEventListener('click', () => {
  search.value = '';
  filterDirectory();
  search.focus();
});
document.getElementById('directory-controls').hidden = false;
filterDirectory();
