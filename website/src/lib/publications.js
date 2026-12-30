import sections from '../data/publications.json';

// Keep all detail pages and sitemap entries; only the landing pages differ.
export const systemPapers = sections.find(section => section.id === 'system').papers;
export const researchSections = sections.filter(section => section.id !== 'system');
export const pdfUrl = (item, name = 'Preprint.pdf') =>
  `https://zenodo.org/records/${item.record}/files/${encodeURIComponent(name)}`;

// A research summary and a later paper may cover different scopes.
const archiveParents = {
  'TB-W176': '25376491',
  'TB-W191': '25566512',
  'TB-W218': '25566514',
  'TB-W230': '25566509',
};
const byParent = new Map(researchSections.flatMap(section => section.papers.map(paper => [paper.parent, paper])));
export const archivePreprint = id => byParent.get(archiveParents[id]);
