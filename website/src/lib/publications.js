import sections from '../data/publications.json';

// Keep all detail pages and sitemap entries; only the landing pages differ.
export const systemPapers = sections.find(section => section.id === 'system').papers;
export const researchSections = sections.filter(section => section.id !== 'system');
export const pdfUrl = (item, name = 'Preprint.pdf') =>
  `https://zenodo.org/records/${item.record}/files/${encodeURIComponent(name)}`;
