import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import katex from 'katex';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const contentOnly=process.argv.includes('--content-only');
const read=file=>JSON.parse(fs.readFileSync(path.join(root,file),'utf8'));
const oldCollections=['records','showcase','archive-works','manuscript-works','acoustic-works'];
const retained=oldCollections.flatMap(name=>read(`src/data/${name}.json`));
const recent=read('src/data/recent-works.json');
const figures=read('src/data/mechanism-figures.json');
const scores=read('src/data/internal-evaluations.json').evaluations;
const taxonomy=read('src/data/taxonomy.json');
const release=read('release-audit/2026-12-15-release.json');
const retired=read('release-audit/2026-12-15-retired.json');
const works=[...retained,...recent];
const ids=new Set(works.map(work=>work.id));

assert.equal(retained.length,34,'Retained original works');
assert.equal(recent.length,74,'All qualifying recent works');
assert.equal(works.length,108,'Public works');
assert.equal(ids.size,108,'Unique IDs');
assert.equal(release.completed,true,'Complete release manifest');
assert.equal(release.publicCount,108);
assert.deepEqual(new Set(recent.map(w=>w.id)),new Set(release.newWorks.map(w=>w.id)));

const mapped=new Set();
for(const field of taxonomy) {
 assert(field.en && field.zh,`Bilingual field ${field.id}`);
 for(const area of field.directions) {
  assert(area.en && area.zh,`Bilingual area ${area.id}`);
  assert.equal(new Set(area.works).size,area.works.length,`Unique members: ${area.id}`);
  for(const id of area.works) {
   assert(ids.has(id),`Taxonomy references an absent work: ${id}`);
   mapped.add(id);
  }
 }
}
assert.deepEqual(mapped,ids,'Every public work has a taxonomy path');

let figureCount=0;
for(const work of works) {
 const score=scores[work.id];
 assert(Number.isFinite(score?.total) && score.total>=50,`Public threshold: ${work.id}`);
 if(work.equation) katex.renderToString(work.equation,{throwOnError:true,strict:false,displayMode:true});
 const figure={...work,...figures[work.id]};
 for(const key of ['highlightFigure','thumbnailFigure','additionalFigureSrc']) {
  if(figure[key]) {
   assert(!figure[key].startsWith('/'),`Asset path must be relative: ${work.id}`);
   assert(fs.existsSync(path.join(root,'public',figure[key])),`Missing ${key}: ${work.id}`);
  }
 }
 if(figure.highlightFigure || figure.figurePanel) figureCount++;
 if(figure.figurePanel) assert(fs.existsSync(path.join(root,'public',`figures/panel-${figure.figurePanel}.svg`)));
 for(const lang of [work,work.zh]) {
  assert(lang?.title && lang.summary,`Bilingual title and summary: ${work.id}`);
  for(const field of ['context','interpretation','methodsText','result']) {
   const paragraphs=Array.isArray(lang[field]) ? lang[field] : [lang[field]].filter(Boolean);
   for(const p of paragraphs) for(const match of p.matchAll(/\[(\d+(?:\s*,\s*\d+)*)\]/g)) {
    for(const n of match[1].split(',').map(Number)) assert(n>=1 && n<=(work.references?.length||0),`Bad citation [${n}]: ${work.id}`);
   }
  }
 }
 for(const ref of work.references||[]) assert(/^https:\/\//.test(ref.url),`Reference URL: ${work.id}`);
}

for(const work of recent) {
 const score=scores[work.id];
 assert(score.total>=55,`Recent threshold: ${work.id}`);
 assert.equal(work.verification,'unverified',`Verification status: ${work.id}`);
 const exact=score.originality+score.physicalValue+score.transferability+score.externalTestabilityRaw*score.physicalValue/40;
 assert(Math.abs(exact-score.total)<1e-9,`V2.1 arithmetic: ${work.id}`);
 const entry=release.newWorks.find(item=>item.id===work.id);
 assert.equal(score.total,entry.score,`Manifest score: ${work.id}`);
 assert.equal(score.manuscript,entry.scoredVersion,`Scored version: ${work.id}`);
 assert(entry.sourcePaths.length>0,`Scientific source: ${work.id}`);
 for(const language of [work,work.zh]) {
  for(const key of ['context','methodsText','conditions','result','interpretation','symbols']) {
   assert(language[key]?.length,`Complete bilingual ${key}: ${work.id}`);
  }
 }
 assert(work.equation && work.references?.length,`Equation and references: ${work.id}`);
 if(!contentOnly) assert(work.highlightFigure && work.figureCaption && work.zh.figureCaption,`Illustrated bilingual record: ${work.id}`);
 assert(!/share:|\/workspace\/|PLACEHOLDER|\bTODO\b/.test(JSON.stringify(work)),`Public prose: ${work.id}`);
}

const bins=Array.from({length:8},(_,i)=>{
 const lo=40+5*i,hi=lo+5;
 return works.filter(w=>scores[w.id].total>=lo && (i===7?scores[w.id].total<=hi:scores[w.id].total<hi)).length;
});
assert.deepEqual(bins,[0,0,21,46,30,10,1,0],'Exact five-point histogram');
assert.deepEqual(bins,release.scoreDistribution.counts);
assert.equal(bins.reduce((a,b)=>a+b,0),108);

const retiredEntries=retired.retired || retired.removed || retired.works;
assert.equal(retiredEntries.length,10);
for(const work of retiredEntries) {
 assert(!ids.has(work.id),`Retired work remains public: ${work.id}`);
 assert(scores[work.id],`Retired score history retained: ${work.id}`);
}
const cataloguePage=fs.readFileSync(path.join(root,'src/views/Catalogue.astro'),'utf8');
assert(cataloguePage.includes("TB-W214"),'Featured high-scoring work');
assert(!/署名依据|没有优先署名权|Authorship reflects|no priority in authorship/.test(cataloguePage),'Removed authorship paragraph');
const scale=fs.readFileSync(path.join(root,'src/components/InternalEvaluation.astro'),'utf8');
assert(scale.includes('本网站仅收录内部评价 ≥ 50 分者。'));
assert(!/slightly stronger|略强于/.test(scale));
assert(scale.includes('40+5*i') && scale.includes('const binCount=8'));

console.log(JSON.stringify({retained:retained.length,recent:recent.length,total:works.length,illustrated:figureCount,retired:retiredEntries.length,histogram:bins,featured:'TB-W214',featuredScore:scores['TB-W214'].total,validation:'passed'},null,2));
