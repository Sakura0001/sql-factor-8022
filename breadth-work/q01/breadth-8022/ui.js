'use strict';
const el=id=>document.getElementById(id), q=el('q'),kind=el('kind'),modSel=el('module')||{value:'',add(){},onchange:null},view=el('view'),hits=el('hits');
const labels={'':'全部主题',statement:'语句与子用法',function:'内置函数',type:'数据类型',operator:'运算符',charset:'字符集',collation:'排序规则',syntax_alias:'额外语法别名',loadable:'已加载函数',unresolved:'当前实例未识别',excluded:'版本排除',manual:'手册章节',text:'手册全文',help:'8.0.22 帮助'};
const norm=s=>s.trim().toUpperCase().replace(/\s+/g,' ');
const Q01=(typeof window!=='undefined'&&window.Q01_CORRECTIONS)||{};
function q01Replace(o,old,nw){if(typeof o==='string')return o.split(old).join(nw);if(Array.isArray(o))return o.map(x=>q01Replace(x,old,nw));if(o&&typeof o==='object'){let r={};for(let k of Object.keys(o))r[k]=q01Replace(o[k],old,nw);return r}return o}
function q01Apply(x){let y=x;for(const f of (Q01.content_fixes||[])){if(f.id!==x.id)continue;for(const r of (f.replacements||[]))y=q01Replace(y,r.old,r.new)}for(const m of (Q01.alias_mappings||[])){if(m.id===x.id)y.aliases=[...new Set([...(y.aliases||[]),m.term])]}const mm=(Q01.modules||{})[x.id];if(mm)y.module=mm;return y}
for(let i=0;i<catalog.length;i++)catalog[i]=q01Apply(catalog[i]);
const ids=new Map(catalog.map(x=>[x.id,x]));
function add(parent,tag,txt='',cls=''){let e=document.createElement(tag);e.className=cls;e.textContent=txt;parent.append(e);return e}
function btn(p,s,f){let b=add(p,'button',s);b.onclick=f;return b}
function fold(p,s,content){let b=add(p,'details');add(b,'summary',s);b.ontoggle=()=>{if(b.open&&b.childElementCount===1)add(b,'pre',typeof content==='string'?content:JSON.stringify(content,null,2))};return b}
if(modSel&&modSel.children){add(modSel,'option','全部模块').value='';for(let m of (Q01.module_order||[]))add(modSel,'option',(Q01.module_labels||{})[m]||m).value=m;if('onchange' in modSel)modSel.onchange=refresh;}
function h(s){add(view,'h2',s)}
function sub(s){add(view,'p',s,'muted')}
function chapter(k){let t=toc[k];if(t)fold(view,(t.excluded?'目标版排除 · ':'')+t.heading,manual[k])}
function entry(x){
 view.replaceChildren();add(view,'div',labels[x.kind]+'   /   '+(x.module?x.module+' · ':'')+x.category,'tag');add(view,'h1',x.name);sub(x.id+'   '+x.aliases.join(' · '));
 let msg={prepare_only:'该写法仅通过预编译，未执行。',branch_specific:'仅 behavior 分支可在给定前提和证明范围内引用。',version_excluded:'此项排除于 8.0.22。',unresolved_on_test_build:'此实例未解析该名称，可能涉及版本或组件。',inventory_only:'仅按实际库存及已记录的条件使用。',manual_only:'本条为手册索引。'}[x.verification];
 add(view,'div',msg+' 8.0 系列手册含较新版本内容，不能直接作为目标版本实测结论。').id='note';
 if(x.syntax){h('语法与形式');add(view,'pre',x.syntax);if(x.form!==x.syntax)add(view,'p',x.form)}
 if(x.limits){h('注意事项');add(view,'p',x.limits)}
 for(let [k,s] of [['version_limits','版本限制'],['exclusive','互斥与限制'],['combinable','可组合项'],['variants','可变写法'],['omissions','已知缺口']]){
  if(x[k]?.length){h(s);let ul=add(view,'ul');for(let v of [].concat(x[k]))add(ul,'li',typeof v==='string'?v:JSON.stringify(v))}
 }
 if(x.help_id!=null){let a=helpMap[x.help_id];h('8.0.22 随附帮助 · '+a.name);add(view,'pre',a.description+(a.example?'\n'+a.example:''))}
 if(x.prepare||x.detail){h('记录与适用范围');add(view,'pre',JSON.stringify(x.prepare||x.detail,null,2))}
 if(x.related.length){h('相关条目');for(let i of x.related)btn(view,ids.get(i).name,()=>{q.value=i;kind.value='';modSel.value='';refresh();window.scrollTo(0,0)})}
 if(x.options?.length)fold(view,'参数与选项 · '+x.options.length,x.options);
 if(x.factors?.length)fold(view,'测试因子与变化',x.factors);
 if(x.branches){h('分支 · '+x.branches.length);for(let b of x.branches)fold(view,b.citation+' · '+b.form,b)}
 h('8.0 系列手册原文 · 点击展开');for(let k of [...x.manual_nodes,...x.excluded_nodes])chapter(k);
}
function refresh(){
 let s=norm(q.value),k=kind.value,mm=modSel.value,rows=[];
 if(k==='manual'||k==='text'){
  for(let t of Object.values(toc))if(!s||norm(t.heading+' '+t.node).includes(s)||(k==='text'&&norm(manual[t.node]).includes(s)))
   rows.push([t.heading,t.node,()=>{view.replaceChildren();sub('8.0 系列手册，含后续版本内容。'+(t.excluded?'目标版本已排除。':''));add(view,'pre',manual[t.node]);for(let c of t.children)chapter(c)},s===t.section?0:1]);
 }else if(k==='help'){
  for(let a of Object.values(helpMap))if(!s||norm(a.name).includes(s))rows.push([a.name,a.category,()=>{view.replaceChildren();sub('8.0.22 帮助文档，未经执行确认');add(view,'pre',a.description+'\n'+a.example)},s===norm(a.name)?0:1]);
 }else{
  for(let x of catalog){
   if(k&&k!==x.kind)continue;
   if(mm&&x.module!==mm)continue;
   let a=[x.name,x.id,...x.aliases].map(norm);
   if(s&&!a.some(n=>n.includes(s))&&!norm(x.category).includes(s))continue;
   rows.push([x.name,labels[x.kind]+' · '+x.category,()=>entry(x),s&&a.includes(s)?0:s&&a[0].startsWith(s)?1:2]);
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
let timer;q.oninput=()=>{clearTimeout(timer);timer=setTimeout(refresh,150)};kind.onchange=refresh;
el('reset').onclick=()=>{q.value='';kind.value='';modSel.value='';refresh();q.focus()};q.value='CREATE TABLE';refresh();
