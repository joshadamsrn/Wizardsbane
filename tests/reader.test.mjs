import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {normalizePrefs,routeFromHash,validPlace,chapterMatches} from '../reader-model.js';
const book=JSON.parse(readFileSync(new URL('../book.json',import.meta.url)));
test('edition has the new 46-chapter structure and complete narrative boundaries',()=>{
 assert.equal(book.id,'wizards-bane-fd8df4c112c6');
 assert.equal(book.chapters.length,48);assert.equal(book.chapters[0].id,'prologue');assert.equal(book.chapters.at(-1).id,'epilogue');
 assert.deepEqual(book.cover,{file:'images/cover.jpg',width:1024,height:1536});
 assert.ok(readFileSync(new URL('../images/cover.jpg',import.meta.url)).length>0);
 assert.equal(book.chapters.flatMap(c=>c.blocks).filter(b=>b.kind==='image').length,0);
 assert.equal(book.chapters[1].subtitle,'Power');assert.equal(book.chapters[2].subtitle,'Choices');assert.equal(book.chapters[46].subtitle,'Chance');
 assert.ok(book.chapters[0].blocks[0].text.startsWith('The sword was still lodged inside him.'));
 assert.ok(book.chapters.at(-1).blocks.at(-1).text.includes('the mysteries of the vault will die with me'));
 const climax=book.chapters.find(c=>c.id==='chapter-45');
 assert.ok(climax.words>4300);
 assert.equal(climax.blocks[0].text,'Pain found Samuel before the rest of the world did.');
 assert.equal(climax.blocks.at(-1).text,'Then it settled among the embers and waited.');
 assert.equal(new Set(book.chapters.flatMap(c=>c.blocks.map(b=>b.id))).size,book.chapters.flatMap(c=>c.blocks).length);
});
test('reader bypasses stale editions and uses professional novel typography',()=>{
 const html=readFileSync(new URL('../index.html',import.meta.url),'utf8');
 const js=readFileSync(new URL('../reader.js',import.meta.url),'utf8');
 const css=readFileSync(new URL('../reader.css',import.meta.url),'utf8');
 assert.match(html,/reader\.css\?v=fd8df4c112c6/);
 assert.match(html,/reader\.js\?v=fd8df4c112c6/);
 assert.match(js,/book\.json\?v=\$\{EDITION_VERSION\}/);
 assert.match(js,/cache:'no-store'/);
 assert.match(css,/\.story p\{margin:0;text-indent:1\.3em/);
 assert.match(css,/\.story>p:first-child/);
});
test('saved places survive reload only for the matching edition and a valid chapter',()=>{
 const chapter=book.chapters[1],paragraph=chapter.blocks[8].id,place={edition:book.id,chapter:chapter.id,paragraph};
 assert.deepEqual(validPlace(place,book),place);assert.equal(validPlace({...place,edition:'old-edition'},book),null);assert.equal(validPlace({...place,chapter:'chapter-99'},book),null);
 assert.deepEqual(routeFromHash('#'+chapter.id+'/'+paragraph,book),{chapter:chapter.id,paragraph});
 assert.deepEqual(routeFromHash('#chapter-01/missing',book),{chapter:'chapter-01',paragraph:''});
 assert.equal(routeFromHash('#invalid',book).chapter,'cover');
});
test('chapter search supports names and numeric chapter numbers',()=>{assert.ok(chapterMatches(book.chapters[46],'46'));assert.ok(chapterMatches(book.chapters[1],'power'));assert.equal(chapterMatches(book.chapters[11],'1'),false);});
test('all numbered chapters expose their titles in contents and title search',()=>{
 const restored=JSON.parse(readFileSync(new URL('../chapter-titles.json',import.meta.url))).titles;
 for(const chapter of book.chapters.filter(c=>c.id.startsWith('chapter-'))){
  assert.ok(chapter.subtitle,chapter.id+' has a heading title');
  assert.equal(chapter.title,chapter.label+' — '+chapter.subtitle);
  assert.ok(chapterMatches(chapter,chapter.subtitle));
  if(restored[chapter.id])assert.equal(chapter.subtitle,restored[chapter.id]);
 }
 assert.equal(book.chapters[3].title,'Chapter III — Insanity');
 assert.equal(book.chapters[33].title,'Chapter XXXIII — Banished');
});
test('settings tolerate malformed stored preferences',()=>{assert.deepEqual(normalizePrefs({size:999,theme:'bad',font:'bad',leading:'bad'}),{size:30,theme:'paper',font:'serif',leading:'1.65'});assert.equal(normalizePrefs({size:-2}).size,16);});
