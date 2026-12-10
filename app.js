'use strict';
const ids=['query','category','type','coverage','clear','result-count','result-list','paging','prev','page-number','next'];
const elements=Object.fromEntries(ids.map(id=>[id,document.getElementById(id)]));
const shownSize=12; let page=0;
const starters=new Set([
'https://learn.microsoft.com/en-us/azure/architecture/networking/architecture/hub-spoke',
'https://learn.microsoft.com/en-us/azure/architecture/web-apps/app-service/architectures/basic-web-app'
]);
const learnArticle = /^https:\/\/learn\.microsoft\.com\/en-us\/azure\/architecture\/(?:[a-z0-9-]+\/)*[a-z0-9-]+$/;
const mapped = new Map((Array.isArray(window.STARTER_COVERAGE) ? window.STARTER_COVERAGE : [])
  .filter(row => row?.status === 'mapped' && learnArticle.test(row.source) &&
    Array.isArray(row.formats) && row.formats.length > 0 &&
    row.formats.every(format => format === 'Terraform' || format === 'Bicep'))
  .map(row => [row.source, row]));
const starterReadme = /^https:\/\/github\.com\/cterpening\/AzureArchitecture\/blob\/main\/(?:[a-z0-9_-]+\/)+README\.md$/;
const labels = {
  mapped: 'Mapped to project code',
  related_only: 'Related code available',
  no_matching_starter_found: 'Starter needed',
  guidance: 'Guidance only'
};

function validLinks(entries) {
  return Array.isArray(entries) ? entries.filter(entry =>
    typeof entry?.name === 'string' && entry.name.trim() && starterReadme.test(entry.url)
  ) : [];
}

const worklist = new Map();
for (const row of Array.isArray(window.ROADMAP_WORKLIST) ? window.ROADMAP_WORKLIST : []) {
  if (!learnArticle.test(row?.source) || mapped.has(row.source)) continue;
  if (row.status === 'guidance') {
    worklist.set(row.source, {status: 'guidance', related: []});
  } else if (typeof row.nextStep === 'string' && row.nextStep.trim()) {
    const related = validLinks(row.related);
    if (row.status === 'no_matching_starter_found' || (row.status === 'related_only' && related.length)) {
      worklist.set(row.source, {status: row.status, nextStep: row.nextStep,
        related: row.status === 'related_only' ? related : []});
    }
  }
}

// The Browse snapshot supplies categories. Some reviewed articles appear only in the Learn table of contents.
const articles = new Map(window.ARCHITECTURES.map(row => [row.url.replace(/\/$/, ''), row]));
for (const match of mapped.values()) {
  const browseRow = articles.get(match.source);
  if (browseRow && match.kind === 'guidance') {
    articles.set(match.source, { ...browseRow, type: 'Guidance' });
  } else if (!browseRow && match.title && ['architecture', 'guidance'].includes(match.kind)) {
    articles.set(match.source, {
      url: match.source,
      title: match.title.replace(/ - Azure Architecture Center$/, ''),
      type: match.kind === 'guidance' ? 'Guidance' : 'Architecture',
      categories: []
    });
  }
}
const DATA = [...articles.values()].map(row => {
  const source = row.url.replace(/\/$/, '');
  const review = worklist.get(source);
  const mapping = mapped.get(source);
  return {...row, review, mapping, status: mapping ? 'mapped' : review?.status,
    type: review?.status === 'guidance' ? 'Guidance' : row.type};
}).sort((a, b) => a.title.localeCompare(b.title, 'en'));

function starterLinks(mapping) {
  const entries = validLinks(mapping?.starters);
  return entries.map(({ name, url }) => {
    const link = document.createElement('a');
    link.className = 'starter-link';
    link.href = url;
    link.textContent = entries.length === 1 ? 'View starter on GitHub' : `View ${name} on GitHub`;
    return link;
  });
}

function matchesCoverage(status, filter) {
  if (!filter) return true;
  if (filter === 'unmapped') return status !== 'mapped';
  if (filter === 'open') return status === 'related_only' || status === 'no_matching_starter_found';
  return status === filter;
}

for (const source of document.querySelectorAll('.card [data-architecture-source]')) {
  const match = mapped.get(source.href);
  if (match) {
    source.after(...starterLinks(match));
    source.closest('.card').querySelector('.tag').textContent = `Mapped · ${[...match.formats].sort((a,b)=>b.localeCompare(a)).join(' + ')}`;
  }
}
const categories=[...new Set(DATA.flatMap(row=>row.categories))].sort((a,b)=>a.localeCompare(b));
for (const cat of categories){ const option=document.createElement('option'); option.value=cat; option.textContent=cat; elements.category.append(option); }
const normalized=s=>s.toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
function render(){
  const keywords=normalized(elements.query.value).split(' ').filter(Boolean);
  const filtered = DATA.filter(row => {
    const starterNames = [...validLinks(row.mapping?.starters), ...(row.review?.related || [])].map(entry => entry.name);
    const text = normalized([row.title, row.url, ...row.categories, row.review?.nextStep, ...starterNames].join(' '));
    return (!elements.category.value || row.categories.includes(elements.category.value)) &&
      (!elements.type.value || row.type === elements.type.value) &&
      matchesCoverage(row.status, elements.coverage.value) &&
      keywords.every(word => text.includes(word));
  });
  const pageCount=Math.max(1,Math.ceil(filtered.length/shownSize));page=Math.min(page,pageCount-1);
  const seen=filtered.slice(page*shownSize,(page+1)*shownSize);elements['result-list'].replaceChildren();
  for(const row of seen){
    const item=document.createElement('article');item.className='result';
    const wrap=document.createElement('div'),heading=document.createElement('h3'),link=document.createElement('a');link.href=row.url;link.textContent=row.title;heading.append(link);
    const meta=document.createElement('p');meta.textContent=[row.type,...row.categories].join(' · ');wrap.append(heading,meta);
    const tag = document.createElement('span');
    const linked = starters.has(row.url);
    tag.className = row.mapping || linked ? 'tag covered' : 'tag';
    tag.textContent = labels[row.status] || (linked ? 'Microsoft example linked' : 'No project mapping shown');
    if (typeof row.mapping?.scope === 'string' && row.mapping.scope) {
      const scope = document.createElement('p');
      scope.textContent = row.mapping.scope;
      wrap.append(scope);
    }
    wrap.append(...starterLinks(row.mapping));
    if (row.review?.nextStep) {
      const next = document.createElement('p');
      next.className = 'next-step';
      next.textContent = row.review.nextStep;
      wrap.append(next);
      for (const candidate of row.review.related) {
        const related = document.createElement('a');
        related.className = 'related-link';
        related.href = candidate.url;
        related.textContent = `Related starter · ${candidate.name}`;
        wrap.append(related);
      }
    }
    item.append(wrap,tag);elements['result-list'].append(item);
  }
  elements['result-count'].textContent=filtered.length ? `Showing ${page*shownSize+1}–${page*shownSize+seen.length} of ${filtered.length} entries` : 'No matching entries. Try a different search or clear the filters.';
  elements['page-number'].textContent=`Page ${page+1} of ${pageCount}`;
  elements.paging.hidden=pageCount<=1;elements.prev.disabled=page<=0;elements.next.disabled=page+1>=pageCount;
}
const filter=()=>{page=0;render()};
const requestedCoverage = new URL(location.href).searchParams.get('coverage');
if ([...elements.coverage.options].some(option => option.value === requestedCoverage)) {
  elements.coverage.value = requestedCoverage;
}
function changeCoverage() {
  if (location.protocol === 'https:' || location.protocol === 'http:') {
    const url = new URL(location.href);
    if (elements.coverage.value) url.searchParams.set('coverage', elements.coverage.value);
    else url.searchParams.delete('coverage');
    history.replaceState(history.state, '', url);
  }
  filter();
}
elements.query.addEventListener('input',filter);elements.category.addEventListener('change',filter);elements.type.addEventListener('change',filter);elements.coverage.addEventListener('change',changeCoverage);
elements.clear.addEventListener('click',()=>{elements.query.value='';elements.category.value='';elements.type.value='';elements.coverage.value='';changeCoverage();elements.query.focus();});
elements.prev.addEventListener('click',()=>{if(page>0){page--;render();}});
elements.next.addEventListener('click',()=>{if(!elements.next.disabled){page++;render();}});
render();
