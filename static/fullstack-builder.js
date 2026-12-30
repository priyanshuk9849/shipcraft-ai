'use strict';
(()=>{
const el=x=>document.getElementById(x),mk=(tag,t,cls)=>{const e=document.createElement(tag);if(t!==undefined)e.textContent=t;if(cls)e.className=cls;return e};
let project=null,working=null,selected=0,dirty=false,busy=false;
const presets=[
 ['classic','Classic','Clean business','#9856c8','light','split','#f5f1f7','#ffffff','#263346'],
 ['aurora','Aurora','Pastel glass','#8055bd','light','centered','#f5e2f2','#fff8fb','#47304e'],
 ['ocean','Ocean','Modern SaaS','#176fbd','light','split','#d9edff','#ffffff','#133b65'],
 ['noir','Noir','Dark premium','#dba35a','dark','split','#141517','#25262b','#f4e9d7'],
 ['linen','Linen','Editorial boutique','#785741','light','centered','#f5eee3','#fffbf2','#49382e'],
 ['forest','Forest','Natural & organic','#15775c','light','split','#e4f1e6','#fafdf5','#244a38'],
 ['studio','Studio','Bold & minimal','#4965d9','light','split','#f2f3ff','#ffffff','#22294b'],
 ['sunset','Sunset','Vibrant gradients','#b94b37','light','centered','#fce3d5','#fff5ed','#592f2e']
];
function designPreview(){
 if(!working)return;
 const frame=el('web-frame');
 try{const doc=frame.contentDocument;if(!doc?.getElementById('landing'))return;
 doc.body.dataset.preset=working.preset||'classic';doc.body.dataset.theme=working.theme;
 doc.documentElement.style.setProperty('--accent',working.color);
 doc.getElementById('landing').classList.toggle('centered',working.layout==='centered');
 }catch{}
}
el('web-frame').addEventListener('load',()=>{try{el('web-frame').contentDocument.addEventListener('shipcraft:config-ready',designPreview);designPreview()}catch{}});
function renderThemes(){
 const host=el('web-presets');host.replaceChildren();
 for(const [key,title,sub,accent,mode,layout,bg,card,ink] of presets){
  const b=mk('button',undefined,'theme-tile');b.type='button';b.dataset.preset=key;b.setAttribute('aria-pressed',String(working?.preset===key));b.disabled=!project||busy;
  const art=mk('span',undefined,'theme-thumb '+key);art.style.setProperty('--tile-bg',bg);art.style.setProperty('--tile-card',card);art.style.setProperty('--tile-ink',ink);art.style.setProperty('--tile-accent',accent);
  art.append(mk('i'),mk('i'),mk('i'),mk('i'));b.append(art,mk('strong',title),mk('small',sub));
  b.onclick=()=>{if(!working||busy)return;Object.assign(working,{preset:key,color:accent,theme:mode,layout});for(const [k,v] of [['web-color',accent],['web-theme',mode],['web-layout',layout]])el(k).value=v;change();renderThemes();designPreview();msg(title+' selected. Save to apply it to the exported website.')};
  host.append(b);
 }
}
const msg=t=>el('web-notice').textContent=t;
async function api(p,method='GET',body){const r=await fetch('/api'+p,{method,headers:{'Content-Type':'application/json'},...(body===undefined?{}:{body:JSON.stringify(body)})});const v=await r.json();if(!r.ok)throw Error(typeof v.detail==='string'?v.detail:'Request failed');return v}
function show(){el('workspace').hidden=true;el('fullstack-workspace').hidden=false;for(let s of ['.hero','#features','#how','footer'])document.querySelector(s).classList.add('hidden');window.scrollTo(0,0);load().catch(e=>msg(e.message));api('/status').then(s=>el('webEngine').textContent='Full stack • '+s.model).catch(e=>msg(e.message))}
function hide(){if(dirty&&!confirm('Discard unsaved changes?'))return;dirty=false;el('fullstack-workspace').hidden=true;for(let s of ['.hero','#features','#how','footer'])document.querySelector(s).classList.remove('hidden');window.scrollTo(0,0)}
el('fullstack-open').onclick=show;el('switch-fullstack').onclick=show;el('web-back').onclick=hide;
el('switch-offline').onclick=()=>{if(dirty&&!confirm('Discard unsaved changes?'))return;dirty=false;el('fullstack-workspace').hidden=true;el('start').click()};
el('nav-open').addEventListener('click',()=>{el('fullstack-workspace').hidden=true});el('start').addEventListener('click',()=>{el('fullstack-workspace').hidden=true});
function canChange(){return !dirty||confirm('Discard unsaved website changes?')}
function select(p){project=p;working=structuredClone(p.definition);selected=0;dirty=false;working.preset=working.preset||'classic';el('web-name').value=working.name;el('web-description').value=working.description;el('web-color').value=working.color;el('web-layout').value=working.layout;el('web-theme').value=working.theme;renderPages();render();renderThemes();preview();history().catch(e=>msg(e.message));msg('Blueprint ready. Create a test account in the preview.')}
function states(){for(let k of ['web-name','web-description','web-color','web-save','web-add-entity','web-add-field','web-layout','web-theme','web-add-page'])el(k).disabled=!project||busy;el('web-export').disabled=!project||busy||dirty;for(const b of el('web-presets').querySelectorAll('button'))b.disabled=!project||busy;el('web-see-design').disabled=!project;el('web-save-design').disabled=!project||busy||!dirty;el('web-version').textContent=project?'v'+project.version+(dirty?' · Unsaved':''):'No project'}
function change(){dirty=true;states()}
function generateKey(pre){return pre+'_'+crypto.randomUUID().replaceAll('-','').slice(0,10)}
async function load(){let ps=await api('/web-projects');let host=el('web-projects');host.replaceChildren();if(!project&&ps.length)select(ps[0]);if(!ps.length)host.append(mk('p','Choose a starter kit or enter a prompt.','hint'));for(let p of ps){let b=mk('button',p.definition.name);b.classList.toggle('active',p.id===project?.id);b.onclick=()=>{if(canChange()){select(p);load().catch(e=>msg(e.message))}};host.append(b)}}
el('web-refresh').onclick=()=>load().catch(e=>msg(e.message));
for(let b of document.querySelectorAll('[data-web-template]'))b.onclick=async()=>{if(!canChange())return;try{select(await api('/web-projects','POST',{template:b.dataset.webTemplate}));await load()}catch(e){msg(e.message)}};
el('web-generate').onclick=async()=>{if(!canChange())return;el('web-generate').disabled=true;el('web-gen-state').textContent='Planning schema on the local engine…';try{let r=await api('/web-generate','POST',{prompt:el('web-prompt').value});select(r.project);el('web-gen-state').textContent=r.message;await load()}catch(e){el('web-gen-state').textContent=e.message}finally{el('web-generate').disabled=false}};
for(let [k,f] of [['web-name','name'],['web-description','description'],['web-color','color'],['web-layout','layout'],['web-theme','theme']])el(k).oninput=()=>{if(working){working[f]=el(k).value;change();if(['color','layout','theme'].includes(f))designPreview()}};
function renderPages(){let host=el('web-pages');host.replaceChildren();if(!working)return;for(let [i,p] of working.pages.entries()){let box=mk('details');let title=mk('summary',p.label);box.append(title);let a=mk('input');a.value=p.label;a.maxLength=30;a.setAttribute('aria-label','Page '+(i+1)+' label');a.oninput=()=>{p.label=a.value;title.textContent=p.label;change()};let b=mk('input');b.value=p.heading;b.maxLength=80;b.setAttribute('aria-label','Page '+(i+1)+' heading');b.oninput=()=>{p.heading=b.value;change()};let txt=mk('textarea');txt.value=p.body;txt.maxLength=1000;txt.setAttribute('aria-label','Page '+(i+1)+' content');txt.oninput=()=>{p.body=txt.value;change()};let del=mk('button','Remove page','mini');del.onclick=()=>{working.pages.splice(i,1);change();renderPages()};box.append(a,b,txt,del);host.append(box)}}
el('web-add-page').onclick=()=>{if(!working||working.pages.length>=5){msg('Up to five public pages');return}working.pages.push({slug:generateKey('page'),label:'New page',heading:'New page',body:'Describe your business or service.'});change();renderPages();el('web-pages').lastElementChild.open=true};
function render(){el('web-entities').replaceChildren();el('web-fields').replaceChildren();states();if(!working)return;
 working.entities.forEach((c,i)=>{let b=mk('button',c.label);b.classList.toggle('active',i===selected);b.onclick=()=>{selected=i;render()};el('web-entities').append(b)});
 let c=working.entities[selected],h=el('web-fields');if(!c)return;
 let ctl=mk('div',undefined,'web-entity-controls'),name=mk('input');name.value=c.label;name.maxLength=40;name.setAttribute('aria-label','Collection label');name.oninput=()=>{c.label=name.value;el('web-entities').children[selected].textContent=c.label;change()};let del=mk('button','Remove');del.className='mini';del.disabled=working.entities.length===1;del.onclick=()=>{if(working.entities.some(e=>e.fields.some(f=>f.type==='reference'&&f.entity===c.key))){msg('Remove or retarget incoming references first.');return}working.entities.splice(selected,1);selected=Math.max(0,selected-1);change();render()};ctl.append(name,del);h.append(ctl);
 c.fields.forEach((f,i)=>{let row=mk('div',undefined,'web-field'),a=mk('input');a.value=f.label;a.maxLength=40;a.setAttribute('aria-label','Field '+(i+1)+' label');a.oninput=()=>{f.label=a.value;change()};let sel=mk('select');sel.setAttribute('aria-label','Field '+(i+1)+' type');for(let type of ['text','email','number','date','status','reference']){let o=mk('option',type);o.value=type;if(type==='reference'&&working.entities.length===1)o.disabled=true;sel.append(o)}sel.value=f.type;sel.disabled=i===0;sel.onchange=()=>{f.type=sel.value;delete f.options;delete f.entity;if(f.type==='status')f.options=['New','In progress','Done'];if(f.type==='reference')f.entity=working.entities.find(x=>x.key!==c.key).key;change();render()};let rm=mk('button','×');rm.disabled=i===0;rm.onclick=()=>{c.fields.splice(i,1);change();render()};row.append(a,sel,rm);
 let extra=mk('div',undefined,'option-row'),required=mk('input');required.type='checkbox';required.checked=f.required;required.disabled=i===0;required.setAttribute('aria-label','Field '+(i+1)+' required');required.onchange=()=>{f.required=required.checked;change()};extra.append(required,mk('span','Required'));
 if(f.type==='reference'){let r=mk('select');r.setAttribute('aria-label','Target collection');for(let e of working.entities.filter(e=>e.key!==c.key)){let o=mk('option',e.label);o.value=e.key;r.append(o)}r.value=f.entity;r.onchange=()=>{f.entity=r.value;change()};extra.append(r)}
 if(f.type==='status'){let opt=mk('input');opt.value=(f.options||[]).join(', ');opt.setAttribute('aria-label','Status options separated by comma');opt.oninput=()=>{f.options=opt.value.split(',').map(t=>t.trim());change()};extra.append(opt)}
 row.append(extra);h.append(row)});
}
el('web-add-entity').onclick=()=>{if(!working||working.entities.length>=6){msg('Up to six collections');return}working.entities.push({key:generateKey('col'),label:'New collection',fields:[{key:'name',label:'Name',type:'text',required:true}]});selected=working.entities.length-1;change();render()};
el('web-add-field').onclick=()=>{if(!working)return;let c=working.entities[selected];if(c.fields.length>=10){msg('Up to ten fields per collection');return}c.fields.push({key:generateKey('field'),label:'New field',type:'text',required:false});change();render()};
function preview(){if(!project)return;let u='/fullstack-preview/'+project.id+'/'+project.version+'/';el('web-frame').src=u;el('web-open-preview').href=u}
async function history(){if(!project)return;let pid=project.id,items=await api('/web-projects/'+pid+'/history'),h=el('web-history');if(project?.id!==pid)return;h.replaceChildren();for(let x of items){let b=mk('button','Restore v'+x.version,'mini');b.disabled=x.version===project.version;b.onclick=async()=>{if(!canChange()||!confirm('Restore as a new revision?'))return;try{select(await api('/web-projects/'+pid+'/restore','POST',{revision:x.version}));await load()}catch(e){msg(e.message)}};h.append(b)}}
el('web-save').onclick=async()=>{if(!project)return;busy=true;states();try{let p=await api('/web-projects/'+project.id,'PUT',{version:project.version,definition:working});select(p);await load();msg('Saved revision '+p.version+'. Live website and source export ready.')}catch(e){msg(e.message)}finally{busy=false;states()}};
el('web-export').onclick=()=>{if(!project||dirty)return;let a=mk('a');a.href='/api/web-projects/'+project.id+'/export';a.download='';a.click();msg('Full-stack source ZIP generated. Run it independently.')};
el('web-see-design').onclick=()=>el('web-frame').scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
el('web-save-design').onclick=()=>el('web-save').click();
renderThemes();states();
})();
