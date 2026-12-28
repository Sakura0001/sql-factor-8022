'use strict';
const el=id=>document.getElementById(id), q=el('q'),kind=el('kind'),mod=el('module'),view=el('view'),hits=el('hits');
const labels={'':'全部主题',statement:'语句与子用法',function:'内置函数',type:'数据类型',operator:'运算符',charset:'字符集',collation:'排序规则',syntax_alias:'额外语法别名',loadable:'已加载函数',unresolved:'当前实例未识别',excluded:'版本排除',manual:'手册章节',text:'手册全文',help:'8.0.22 帮助'};
const norm=s=>s.trim().toUpperCase().replace(/\s+/g,' ');
const ids=new Map(catalog.map(x=>[x.id,x]));
function add(parent,tag,txt='',cls=''){let e=document.createElement(tag);e.className=cls;e.textContent=txt;parent.append(e);return e}
function btn(p,s,f){let b=add(p,'button',s);b.onclick=f;return b}
function fold(p,s,content){let b=add(p,'details');add(b,'summary',s);b.ontoggle=()=>{if(b.open&&b.childElementCount===1)add(b,'pre',typeof content==='string'?content:JSON.stringify(content,null,2))};return b}
function h(s){add(view,'h2',s)}
function sub(s){add(view,'p',s,'muted')}
function chapter(k){let t=toc[k];if(t)fold(view,(t.excluded?'目标版排除 · ':'')+t.heading,manual[k])}
function entry(x){
 view.replaceChildren();add(view,'div',labels[x.kind]+'   /   '+(x.module||x.category),'tag');add(view,'h1',x.name);sub(x.id+'   '+x.aliases.join(' · '));
 let msg={prepare_only:'原目录仅记录预编译。补充用例单独标注验证范围。',branch_specific:'仅 behavior 分支可在给定前提和证明范围内引用。',version_excluded:'此项排除于 8.0.22。',unresolved_on_test_build:'此实例未解析该名称，可能涉及版本或组件。',inventory_only:'仅按实际库存及已记录的条件使用。',manual_only:'本条为手册索引。'}[x.verification];
 add(view,'div',msg+' 8.0 系列手册含较新版本内容，不能直接作为目标版本实测结论。').id='note';
 if(x.combination_review){
  const r=x.combination_review;
  h('组合检查与证据范围');
  sub(r.conditions);
  fold(view,'测试设计与分支缺口 · '+r.notes.length,[r.combination,...r.notes.map((s,i)=>'B'+(i+1)+' · '+s)].join('\n\n'));
 }
 if(x.simple_cases?.length){
  h('补充用例');
  sub('每例独立，按顺序核对。负例报错后继续检查残留，结束时清理本例对象并关闭会话。');
  const exact=x.simple_cases.filter(c=>[c.case_id,c.title].some(t=>norm(t)===norm(q.value)));
  for(const c of exact.length?exact:x.simple_cases){
   const body=[c.conditions,c.focus,...c.steps.map((s,i)=>{
    const result=s.expect_rows===null ? '无结果集' : s.expect_rows ? JSON.stringify(s.expect_rows) : s.observe || (s.expect_errno ? '预期错误 '+s.expect_errno : '预期成功');
    const fields=[result];
    if(s.expect_affected!=null)fields.push('影响 '+s.expect_affected+' 行');
    if(s.expect_types)fields.push('返回列类型码 '+JSON.stringify(s.expect_types));
    if(s.expect_warning_codes)fields.push('警告码 '+JSON.stringify(s.expect_warning_codes));
    return (i+1)+'. '+(s.conn?'会话 '+s.conn+' · ':'')+s.sql+';\n→ '+fields.join(' · ');
   })];
   if(c.cleanup.length)body.push('清理\n'+c.cleanup.join(';\n')+';');
   if(c.verification)body.push('证据文件\n'+c.verification.evidence.join('\n'));
   fold(view,c.title+' · '+c.case_id+' · '+(c.executed?'两轮实测通过':'未实测'),body.join('\n\n'))
  }
 }
 if(x.readback_review?.length){
  h('历史回读审查');
  sub('A 可复用，L 有限，X 无法判别。按序号查回读审查表，原分支判据不变。');
  for(const r of x.readback_review)fold(view,r.branch_id+' · '+r.rating+' · '+r.scope,r);
 }
 if(x.syntax){h('语法与形式');add(view,'pre',x.syntax);if(x.form!==x.syntax)add(view,'p',x.form)}
 if(x.limits){h('注意事项');add(view,'p',x.limits)}
 for(let [k,s] of [['version_limits','版本限制'],['exclusive','互斥与限制'],['combinable','可组合项'],['variants','可变写法'],['omissions','已知缺口']]){
  if(x[k]?.length){h(s);let ul=add(view,'ul');for(let v of [].concat(x[k]))add(ul,'li',typeof v==='string'?v:JSON.stringify(v))}
 }
 if(x.help_id!=null){let a=helpMap[x.help_id];h('8.0.22 随附帮助 · '+a.name);add(view,'pre',a.description+(a.example?'\n'+a.example:''))}
 if(x.prepare||x.detail){h('记录与适用范围');add(view,'pre',JSON.stringify(x.prepare||x.detail,null,2))}
 if(x.related.length){h('相关条目');for(let i of x.related)btn(view,ids.get(i).name,()=>{q.value=i;kind.value='';mod.value='';refresh();window.scrollTo(0,0)})}
 if(x.options?.length)fold(view,'参数与选项 · '+x.options.length,x.options);
 if(x.factors?.length)fold(view,'测试因子与变化',x.factors);
 if(x.branches){h('分支 · '+x.branches.length);for(let b of x.branches)fold(view,b.citation+' · '+b.form,b)}
 h('8.0 系列手册原文 · 点击展开');for(let k of [...x.manual_nodes,...x.excluded_nodes])chapter(k);
}
function refresh(){
 let s=norm(q.value),k=kind.value,rows=[];
 if(k==='manual'||k==='text'){
  for(let t of Object.values(toc))if(!s||norm(t.heading+' '+t.node).includes(s)||(k==='text'&&norm(manual[t.node]).includes(s)))
   rows.push([t.heading,t.node,()=>{view.replaceChildren();sub('8.0 系列手册，含后续版本内容。'+(t.excluded?'目标版本已排除。':''));add(view,'pre',manual[t.node]);for(let c of t.children)chapter(c)},s===t.section?0:1]);
 }else if(k==='help'){
  for(let a of Object.values(helpMap))if(!s||norm(a.name).includes(s))rows.push([a.name,a.category,()=>{view.replaceChildren();sub('8.0.22 帮助文档，未经执行确认');add(view,'pre',a.description+'\n'+a.example)},s===norm(a.name)?0:1]);
 }else{
  for(let x of catalog){
   if((k&&k!==x.kind)||(mod.value&&mod.value!==x.module))continue;
   let a=[x.name,x.id,...x.aliases,...(x.case_terms||[])].map(norm);
   const linked=(k||mod.value)?(x.linked_case_terms||[]).map(norm):[];
   if(s&&![...a,...linked].some(n=>n.includes(s))&&!norm(x.category).includes(s))continue;
   rows.push([x.name,labels[x.kind]+' · '+x.category,()=>entry(x),s&&a.includes(s)?0:s&&linked.includes(s)?0.5:s&&a[0].startsWith(s)?1:2]);
  }
 }
 rows.sort((a,b)=>a[3]-b[3]);hits.replaceChildren();view.replaceChildren();el('count').textContent=rows.length+' 项';hits.parentElement.scrollTop=0;
 let active;
 for(let [title,desc,show] of rows){
  let b=btn(hits,title,()=>{active?.classList.remove('active');b.classList.add('active');active=b;show()});add(b,'small',desc)
 }
 if(rows.length)hits.firstElementChild.click();else sub('未找到对应条目。可尝试手册全文或其他名称，未命中不能推断为不支持。')
}
for(let [k,title] of Object.entries(labels))add(kind,'option',title).value=k;
add(mod,'option','全部模块').value='';
for(const id of new Set(catalog.map(x=>x.module).filter(Boolean))){
 add(mod,'option',({DML:'DML 写',DQL:'DQL 读'})[id]||id).value=id;
}
let initialExample=true;
mod.onchange=()=>{if(mod.value){kind.value='statement';if(initialExample&&q.value==='CREATE TABLE')q.value=''}initialExample=false;refresh()};
let timer;q.oninput=()=>{initialExample=false;clearTimeout(timer);timer=setTimeout(refresh,150)};kind.onchange=()=>{if(kind.value!=='statement')mod.value='';refresh()};
el('reset').onclick=()=>{q.value='';kind.value='';mod.value='';refresh();q.focus()};q.value='CREATE TABLE';refresh();
