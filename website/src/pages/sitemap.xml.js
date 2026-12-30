import { languages, pageEntries, url } from '../lib/catalogue.js';
import sections from '../data/publications.json';

export function GET({ site }) {
  const paths = pageEntries().filter(entry => entry.view !== 'redirect').map(entry => entry.path);
  paths.push('publications/');
  const pages = languages.flatMap(lang => paths.map(path => url(lang, path)));
  // Both interfaces show the same English paper. List the canonical URL once.
  for (const section of sections) {
    for (const paper of section.papers) pages.push(url('en', `publications/${paper.parent}/`));
  }
  const entries = pages.map(page => `<url><loc>${new URL(page, site).href.replaceAll('&', '&amp;')}</loc></url>`);
  return new Response(`<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${entries.join('\n')}\n</urlset>`,
                      { headers: { 'Content-Type': 'application/xml' } });
}
