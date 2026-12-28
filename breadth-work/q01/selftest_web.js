// Q01 offline web self-test. DOM fixture only; no browser/network/DB.
'use strict';
const fs=require('fs'),vm=require('vm'),path=require('path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../..');
const args=process.argv.slice(2);
function opt(name,def){let i=args.indexOf('--'+name);return i>=0?args[i+1]:def}
const base=path.resolve(opt('base',path.join(root,'breadth-8022')));
const ui=path.resolve(opt('ui',path.join(__dirname,'breadth-8022/ui.js')));
const corrections=path.resolve(opt('corrections',path.join(__dirname,'breadth-8022/local/q01-corrections.js')));
const queriesFile=path.resolve(opt('queries',path.join(root,'reviews/breadth-8022/gaps-20261225/queries.jsonl')));
class Element {
 constructor(tag){this.tag=tag;this.children=[];this.classList={add(){},remove(){}};this.value='';this.textContent='';this.onchange=null;this.oninput=null;this.onclick=null}
 append(e){this.children.push(e);e.parentElement=this}
 get firstElementChild(){return this.children[0]}
 get childElementCount(){return this.children.length}
 replaceChildren(){this.children=[]}
 focus(){}
 click(){this.onclick&&this.onclick()}
 get text(){return this.textContent+this.children.map(e=>e.text).join(' ')}
}
const ids=Object.fromEntries(['view','hits','kind','module','q','count','reset'].map(s=>[s,new Element(s)]));
new Element('aside').append(ids.hits);
let c=vm.createContext({document:{getElementById:id=>ids[id],createElement:t=>new Element(t)},window:{scrollTo(){}},console});
for(const f of [path.join(base,'local/catalog.js'),path.join(base,'local/help.js'),path.join(base,'local/toc.js'),path.join(base,'local/manual.js'),corrections,ui]) vm.runInContext(fs.readFileSync(f,'utf8'),c);
const catalog=vm.runInContext('catalog',c);
assert.equal(catalog.length,1043,'catalog has 1043 entries');
assert.equal(vm.runInContext('catalog.map(e=>entry(e)).length',c),1043,'entry renders all 1043');
assert.equal(vm.runInContext('catalog.map(e=>entry(e)).length',c),1043);
assert.match(ids.module.children.map(o=>o.value).join(','),/DDL,DML,DQL/,'module select populated');
// baseline rendering examples (same spirit as original tools/test-ui.js)
function go(k,s,m=''){ids.kind.value=k;ids.q.value=s;ids.module.value=m;c.refresh();return ids.view.text}
assert.match(go('','CREATE TABLE'),/CREATE TABLE/);
assert.match(go('type','VARBINARY'),/VARBINARY\(M\)/);
assert.match(go('function','INSERT'),/INSERT FUNCTION/);
assert.match(go('statement','INSERT'),/15.2-INSERT/);
assert.match(go('manual','15.1.20.8'),/Generated Columns/);
assert.match(go('text','SUBSTRING_INDEX'),/SUBSTRING_INDEX/i);
assert.match(go('help','JSON_VALUE'),/JSON_VALUE/);
assert.match(go('excluded','EXCEPT'),/8.0.31/);
assert.match(go('','ZZ_P2_UNKNOWN'),/未找到/);
// same-name disambiguation preserved
for(const [name,kinds] of [['INSERT',['function','statement']],['DATE',['function','type']],['SET',['statement','type']]]){
 const got=Array.from(catalog.filter(x=>x.name===name).map(x=>x.kind)).sort();
 assert.deepEqual(got,[...kinds].sort(),'same-name '+name);
}
const samples=fs.readFileSync(queriesFile,'utf8').trim().split(/\n+/).map(l=>JSON.parse(l));
assert.equal(samples.length,20,'20 regression samples');
let passed=0;
for(const s of samples){
 if(s.test==='exact_alias'){
  ids.kind.value='';ids.module.value='';ids.q.value=s.query;c.refresh();
  const names=ids.hits.children.map(b=>b.textContent).sort();
  const exp=Array.from(s.expected_ids.map(id=>catalog.find(x=>x.id===id).name)).sort();
  assert.deepEqual(names,exp,'web exact_alias '+JSON.stringify(s.query));passed++;
 } else if(s.test==='module'){
  ids.kind.value='';ids.q.value='';ids.module.value=s.query;c.refresh();
  assert.equal(ids.hits.children.length,s.reading_module_count,'web module rows '+s.query);
  assert.equal(ids.count.textContent,s.reading_module_count+' 项','web module count '+s.query);
  passed++;
 } else if(s.test==='content'){
  ids.kind.value='';ids.module.value='';ids.q.value=s.id;c.refresh();
  const x=catalog.find(e=>e.id===s.id);
  const objText=JSON.stringify(x);
  const viewText=ids.view.text;
  assert.ok(!objText.includes(s.w00_text),'web old text absent '+s.id);
  assert.ok(objText.includes(s.reading_text),'web new text present '+s.id);
  assert.ok(!viewText.includes(s.w00_text),'web rendered old text absent '+s.id);
  passed++;
 } else {throw new Error('unknown test '+s.test)}
}
console.log(JSON.stringify({web:'PASS',samples:passed,catalog:catalog.length,moduleOptions:ids.module.children.map(o=>o.value),sameName:'ok'}));
