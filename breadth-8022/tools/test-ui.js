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
const ids=Object.fromEntries(['view','hits','kind','module','q','count','reset'].map(s=>[s,new Element(s)]));
new Element('aside').append(ids.hits);
let c=vm.createContext({document:{getElementById:id=>ids[id],createElement:t=>new Element(t)},window:{scrollTo(){}}});
for(let f of ['local/catalog.js','local/help.js','local/toc.js','local/manual.js','ui.js'])vm.runInContext(fs.readFileSync(path.join(base,f),'utf8'),c);
function go(k,s){ids.q.value=s;ids.kind.value=k;c.refresh();return ids.view.text}
assert.match(ids.view.text,/CREATE TABLE/);
ids.module.value='DQL';ids.module.onchange();
assert.equal(ids.hits.childElementCount,25);
ids.reset.click();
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

// Check both the result list and rendered detail, including collapsed options.
const samples=JSON.parse('['+fs.readFileSync(path.join(base,'../reviews/breadth-8022/gaps-20261225/queries.jsonl'),'utf8').trim().split('\n').join(',')+']');
function expand(e){
 if(e.tag==='details'){e.open=true;e.ontoggle()}
 for(const child of e.children)expand(child)
}
assert.equal(samples.length,20);
for(const sample of samples){
 ids.reset.click();
 if(sample.test==='module'){
  ids.module.value=sample.query;ids.module.onchange();
  assert.equal(ids.hits.childElementCount,sample.reading_module_count);
  assert.equal(ids.kind.value,'statement')
 }else if(sample.test==='content'){
  go('statement',sample.id);expand(ids.view);
  assert.ok(ids.view.text.includes(sample.reading_text),sample.id);
  assert.ok(!ids.view.text.includes(sample.w00_text),sample.id)
 }else{
  go('',sample.query);
  const matched=ids.hits.children.slice(0,sample.expected_ids.length).map(btn=>{
   btn.click();return ids.view.children[2].text.split('   ')[0]
  });
  assert.deepEqual(matched.sort(),sample.expected_ids.slice().sort(),sample.query)
 }
}
ids.reset.click();assert.equal(ids.hits.childElementCount,1043);
console.log('PASS 20 Q01 web comparisons including detail and module filters');

// Each supplemental case must be discoverable by title and show its actual design.
const additions=fs.readFileSync(path.join(base,'../docs/sql-8022/simple-cases/index.jsonl'),'utf8')
 .trim().split('\n').map(line=>JSON.parse(line));
assert.ok(additions.length>=50);
for(const item of additions){
 ids.reset.click();
 go('',item.title);expand(ids.view);
 assert.ok(ids.view.text.includes(item.case_id+' · '+(item.executed?'两轮实测通过':'未实测')),item.title);
 assert.ok(ids.view.text.includes(item.focus),item.case_id);
 for(const step of item.steps){
  assert.ok(ids.view.text.includes(step.sql),item.case_id);
  if(step.expect_rows)assert.ok(ids.view.text.includes(JSON.stringify(step.expect_rows)));
  if(step.expect_errno)assert.ok(ids.view.text.includes('预期错误 '+step.expect_errno));
 }
 for(const sql of item.cleanup)assert.ok(ids.view.text.includes(sql));
}
ids.reset.click();go('statement','REPLACE');
assert.ok(!ids.view.text.includes('replace-str'));
for(const [title,expected] of [['Hash Join','15.2-JOIN'],['NOT LIKE','15.2-SELECT-WHERE'],['创建多表视图','15.2-JOIN']]){
 ids.reset.click();ids.module.value='DQL';ids.module.onchange();go('statement',title);
 assert.ok(ids.view.text.includes(expected)&&ids.view.text.includes(title),title);
}
ids.reset.click();go('statement','15.1-ALTER-TABLE');expand(ids.view);
assert.ok(ids.view.text.includes('历史回读审查')&&ids.view.text.includes('INSTANT_COLS从0变3'));
console.log('PASS',additions.length,'supplemental case lookups, expanded SQL, expectations, cleanup and DQL filters');
