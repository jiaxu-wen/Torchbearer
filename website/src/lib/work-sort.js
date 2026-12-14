export const normalizeWorkSort = value => value === 'id-asc' ? 'id-asc' : '';

function internalScore(card) {
  const score = Number.parseFloat(card.dataset.internalScore);
  return Number.isFinite(score) ? score : -1;
}

export function sortWorkCards(cards, mode, relevance = new Map()) {
  if (mode === 'id-asc') {
    return [...cards].sort((left, right) => left.dataset.workId.localeCompare(right.dataset.workId));
  }
  return [...cards].sort((left, right) => {
    const relDiff = (relevance.get(right.dataset.workId) || 0) - (relevance.get(left.dataset.workId) || 0);
    if (relDiff !== 0) return relDiff;
    const scoreDiff = internalScore(right) - internalScore(left);
    if (scoreDiff !== 0) return scoreDiff;
    return left.dataset.workId.localeCompare(right.dataset.workId);
  });
}

export function mountArchiveSort() {
  const select = document.getElementById('work-sort');
  const list = document.getElementById('work-list');
  if (!select || !list) return;
  const cards = [...list.querySelectorAll('[data-work-id]')];

  function loadSelection() {
    select.value = normalizeWorkSort(new URLSearchParams(location.search).get('sort'));
  }

  function apply(updateUrl) {
    const order = sortWorkCards(cards, select.value);
    if (order.some((card, index) => card !== list.children[index])) list.append(...order);

    const next = new URL(location.href);
    const previous = next.searchParams.get('sort') || '';
    if (select.value) next.searchParams.set('sort', select.value);
    else next.searchParams.delete('sort');
    if ((updateUrl || previous !== select.value) && location.protocol !== 'file:') {
      try { history.replaceState(null, '', next); } catch {}
    }

    const link = document.querySelector('[data-language]');
    const alternate = new URL(link.href);
    alternate.search = next.search;
    alternate.hash = next.hash;
    if (location.protocol === 'file:') alternate.searchParams.set('tb-lang', link.dataset.language);
    link.href = alternate.href;
  }

  select.addEventListener('change', () => apply(true));
  window.addEventListener('popstate', () => { loadSelection(); apply(false); });
  loadSelection();
  apply(false);
}
