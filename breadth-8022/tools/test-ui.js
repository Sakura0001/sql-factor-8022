// Test the local rendering functions using a small DOM fixture. No browser or external dependency.
const fs=require('fs'),vm=require('vm'),path=require('path'),assert=require('node:assert/strict');
const base=path.join(__dirname,'..');
class Element {
 constructor(tag){this.tag=tag;this.children=[];this.classList={add(){},remove(){}};this.value='';this.textContent=''}
 append(e){this.children.push(e);e.parentElement=this}
 get firstElementChild(){return this.children[0]}
 get childElementCount(){return this.children.length}
 replaceChildren(){this.children=[]}
 focus(){}
 click(){this.onclick()}
 get text(){return this.textContent+this.children.map(e=>e.text).join(' ')}
}
const ids=Object.fromEntries(['view','hits','kind','q','count','reset'].map(s=>[s,new Element(s)]));
new Element('aside').append(ids.hits);
let c=vm.createContext({document:{getElementById:id=>ids[id],createElement:t=>new Element(t)},window:{scrollTo(){}}});
for(let f of ['local/catalog.js','local/help.js','local/toc.js','local/manual.js','ui.js'])vm.runInContext(fs.readFileSync(path.join(base,f),'utf8'),c);
function go(k,s){ids.q.value=s;ids.kind.value=k;c.refresh();return ids.view.text}
assert.match(ids.view.text,/CREATE TABLE/);
assert.match(go('type','VARBINARY'),/VARBINARY\(M\)/);
assert.match(go('function','INSERT'),/INSERT FUNCTION/);
assert.match(go('statement','INSERT'),/15.2-INSERT/);
assert.match(go('manual','15.1.20.8'),/Generated Columns/);
assert.match(go('text','SUBSTRING_INDEX'),/SUBSTRING_INDEX/i);
assert.match(go('help','JSON_VALUE'),/JSON_VALUE/);
assert.match(go('excluded','EXCEPT'),/8.0.31/);
assert.match(go('','ZZ_P2_UNKNOWN'),/未找到/);
assert.equal(vm.runInContext('catalog.map(e=>entry(e)).length',c),1043);
console.log('PASS rendering all 1043 entries and 9 lookup examples (DOM fixture)');
