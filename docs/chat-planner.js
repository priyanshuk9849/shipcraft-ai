/* Deterministic private browser-side discovery. No remote AI or arbitrary code. */
'use strict';
(function(global){
const copy=x=>JSON.parse(JSON.stringify(x));
const RESERVED=new Set(['id','owner_id','created_at','updated_at','version','__proto__','prototype','constructor']);
const key=(label,fallback='item')=>{
 const k=String(label).normalize('NFKD').toLowerCase().replace(/[^a-z0-9]+/g,'_').replace(/^_+|_+$/g,'').slice(0,25);
 return /^[a-z]/.test(k)&&!RESERVED.has(k)?k:fallback;
};
const mkField=(label,type='text',required=true,extra={})=>({key:key(label,'field'),label,type,required,...extra});
const mkEntity=(label,...fields)=>({key:key(label,'collection'),label,fields});
const textField=(label)=>mkField(label);
const opt=(label,values)=>mkField(label,'status',true,{options:values});
const ref=(label,entity)=>mkField(label,'reference',true,{entity});
const clean=(v,n)=>String(v).trim().replace(/\s+/g,' ').slice(0,n);
const choices=(s)=>s.split(/[,;\n]+/).map(x=>x.trim()).filter(Boolean);
const same=/^(keep suggested|keep|use|yes|ok|okay|same|default|suggested|recommended|as suggested|haan|ha|thik hai|theek hai|jo sahi ho|करे|हाँ)$/i;
const none=/^(no|none|skip|nahin|nahi|no pages|not needed|नहीं)$/i;
const themes=['classic','aurora','ocean','noir','linen','forest','studio','sunset'];
const design={
 classic:['#9856c8','light','split'],aurora:['#8055bd','light','centered'],ocean:['#176fbd','light','split'],noir:['#dba35a','dark','split'],linen:['#785741','light','centered'],forest:['#15775c','light','split'],studio:['#4965d9','light','split'],sunset:['#b94b37','light','centered']
};
function unique(list,what){const s=new Set();for(const v of list){if(s.has(v.key))throw Error('Duplicate '+what+': '+v.label);s.add(v.key)}return list}
function infer(idea,templates){
 let q=idea.toLowerCase();
 if(/\b(clinic|doctor|medical|hospital|patient|dentist)\b|अस्पताल|मरीज/.test(q))return {name:'CareDesk',color:'#15775c',entities:[mkEntity('Patients',textField('Name'),mkField('Phone','text',false),mkField('Email','email',false)),mkEntity('Appointments',textField('Appointment'),ref('Patient','patients'),mkField('Date','date'),opt('Status',['Requested','Confirmed','Completed','Cancelled']))]};
 if(/\b(library|books?|loans?)\b|पुस्तक/.test(q))return {name:'Library Hub',color:'#176fbd',entities:[mkEntity('Books',textField('Title'),textField('Author')),mkEntity('Loans',textField('Reader'),ref('Book','books'),mkField('Due date','date'),opt('Status',['Borrowed','Returned']))]};
 if(/\b(repair|workshop|mechanic|garage)\b/.test(q))return {name:'RepairDesk',color:'#dba35a',entities:[mkEntity('Customers',textField('Name'),mkField('Email','email',false)),mkEntity('Repairs',textField('Repair'),ref('Customer','customers'),mkField('Cost','number'),opt('Status',['Requested','In progress','Completed']))]};
 if(/\b(restaurant|menu|caf[eé]|food|kitchen)\b/.test(q))return {name:'FoodDesk',color:'#b94b37',entities:[mkEntity('Menu',textField('Dish'),mkField('Price','number')),mkEntity('Reservations',textField('Guest'),mkField('Date','date'),mkField('Guests','number'),opt('Status',['Requested','Confirmed','Cancelled']))]};
 if(/\b(school|student|attendance|class|college|education|erp)\b|स्कूल/.test(q))return copy(templates.school);
 if(/\b(store|shop|inventory|product|e.?commerce|order|fashion|dukaan)\b|दुकान/.test(q))return copy(templates.store);
 if(/\b(booking|appointment|salon|hotel|reservation|ticket|travel)\b/.test(q))return copy(templates.booking);
 if(/\b(crm|sales|leads?|client|customer|business contacts)\b/.test(q))return copy(templates.crm);
 if(/\b(task|team|project|issue|bug|test|kanban)\b/.test(q))return {name:'WorkDesk',color:'#4965d9',entities:[mkEntity('Projects',textField('Name'),mkField('Description','text',false)),mkEntity('Tasks',textField('Title'),ref('Project','projects'),mkField('Due date','date'),opt('Status',['New','In progress','Done']))]};
 return {name:'My Website',color:'#b64e88',entities:[mkEntity('Records',textField('Name'),mkField('Notes','text',false))]};
}
function parseCollections(answer,old){
 if(same.test(answer))return copy(old);
 const names=choices(answer.replace(/^(?:add|include|use|keep)\s+/i,''));
 if(!names.length||names.length>6||names.some(x=>x.length>40||x.includes(':')))throw Error('Tell me 1–6 collection names separated by commas, e.g. Clients, Projects, Invoices.');
 const list=names.map((name,i)=>{
 const existing=old.find(e=>e.label.toLowerCase()===name.toLowerCase()||e.key===key(name));
 return existing?copy(existing):mkEntity(clean(name,40),textField('Name'),mkField('Notes','text',false))
 });
 unique(list,'collection');const keys=new Set(list.map(x=>x.key));
 for(const e of list)e.fields=e.fields.filter(f=>f.type!=='reference'||keys.has(f.entity));
 return list;
}
function guessField(label){let l=label.toLowerCase().trim();if(/email|e-mail/.test(l))return 'email';if(/date|deadline|birthday|dob/.test(l))return 'date';if(/price|cost|amount|quantity|stock|score|number of|total|salary|balance|age|fee/.test(l))return 'number';if(/^(status|stage|state)$/.test(l))return 'status';return 'text'}
function parseFields(answer,entities){
 if(same.test(answer))return copy(entities);
 const out=copy(entities);
 const rows=answer.split(/[;\n]+/).map(x=>x.trim()).filter(Boolean);
 if(rows.length>6||!rows.length)throw Error('Use Collection: field, field; another collection: field, field.');
 for(const row of rows){
  const sep=row.indexOf(':');if(sep===-1)throw Error('Use a collection name followed by a colon, for example Patients: Name, Email.');
  const rawName=row.slice(0,sep).trim(),e=out.find(x=>x.key===key(rawName)||x.label.toLowerCase()===rawName.toLowerCase());
  if(!e)throw Error('Unknown collection '+rawName+'. Choose from '+out.map(x=>x.label).join(', ')+'.');
  const labels=choices(row.slice(sep+1));if(!labels.length||labels.length>10)throw Error('Use 1–10 fields per collection.');
  e.fields=labels.map((raw,i)=>{
    let [label,...typeBits]=raw.split('=');label=clean(label,40);let t=typeBits.join('=').trim().toLowerCase(),required=true;
    if(label.endsWith('?')){label=label.slice(0,-1).trim();required=false}
    if(!label||RESERVED.has(label.toLowerCase()))throw Error('Use a non-reserved field name.');
    if(i===0&&t&&t!=='text')throw Error('First field of '+e.label+' must be text (a visible record name).');
    let type=i===0?'text':t||guessField(label),extra={};
    if(type.startsWith('ref:')){const target=out.find(x=>x.key===key(type.slice(4))||x.label.toLowerCase()===type.slice(4).trim());if(!target||target.key===e.key)throw Error('Reference must name a different selected collection.');type='reference';extra.entity=target.key}
    else if(type.startsWith('status:')){type='status';extra.options=t.slice(7).split('|').map(x=>clean(x,30)).filter(Boolean);if(!extra.options.length||extra.options.length>8||new Set(extra.options).size!==extra.options.length)throw Error('Use 1–8 unique status values.')}
    else if(type==='status')extra.options=['New','In progress','Done'];
    if(!['text','email','number','date','status','reference'].includes(type))throw Error('Unknown field type. Use text, email, number, date, status, or ref:Collection.');
    return mkField(label,type,i===0?true:required,extra)
  });unique(e.fields,'field')
 }
 return out;
}
function limitation(idea){let q=idea.toLowerCase(),out=[];if(/payment|checkout|gateway|upi|credit card|stripe|razorpay/i.test(q))out.push('payment processing');if(/real.?time tracking|gps|location tracking|live tracking|websocket/.test(q))out.push('live tracking');if(/ai chatbot|artificial intelligence|chatgpt|llm|voice call|video call|speech recognition|\bai agent\b/.test(q))out.push('custom AI/voice services');if(/sms|otp|email verification|forgot password|oauth|google sign.in|sso/.test(q))out.push('external messaging/auth integrations');if(/multi.?tenant|admin panel|employee roles|role.based|rbac|admin role/.test(q))out.push('enterprise roles/tenant admin');return out}
function validate(d){
 if(!d||typeof d!=='object'||!d.name||d.name.length>70||!d.description||d.description.length>250||!/^#[a-f0-9]{6}$/i.test(d.color)||!themes.includes(d.preset)||!['light','dark'].includes(d.theme)||!['split','centered'].includes(d.layout))throw Error('Invalid project identity or theme.');
 if(!Array.isArray(d.entities)||d.entities.length<1||d.entities.length>6)throw Error('Use 1–6 collections.');
 unique(d.entities,'collection');const ids=new Set(d.entities.map(e=>e.key));
 const validKey=x=>typeof x==='string'&&/^[a-z][a-z0-9_]{0,30}$/.test(x)&&!RESERVED.has(x);
 for(const e of d.entities){if(!validKey(e.key)||!e.label||e.label.length>40||!Array.isArray(e.fields)||!e.fields.length||e.fields.length>10||e.fields[0].type!=='text'||e.fields[0].required!==true)throw Error('Invalid collection '+e.label);unique(e.fields,'field');for(const f of e.fields){if(!validKey(f.key)||!f.label||f.label.length>40||typeof f.required!=='boolean'||!['text','email','number','date','status','reference'].includes(f.type))throw Error('Invalid field '+f.label);if(f.type==='reference'&&(!ids.has(f.entity)||f.entity===e.key))throw Error('Invalid reference');if(f.type==='status'&&(!Array.isArray(f.options)||!f.options.length||f.options.length>8||new Set(f.options).size!==f.options.length||f.options.some(x=>!x||x.length>30)))throw Error('Invalid choice field');}}
 if(!Array.isArray(d.pages)||d.pages.length>5)throw Error('At most five public pages.');
 let slugs=new Set();for(const p of d.pages){if(!validKey(p.slug)||p.slug==='home'||slugs.has(p.slug)||!p.label||p.label.length>30||!p.heading||p.heading.length>80||!p.body||p.body.length>1000)throw Error('Invalid public page');slugs.add(p.slug)}
 return copy(d)
}
function designQuestion(){return {text:"Pick a design direction. Aurora is pastel, Ocean is blue, Noir is premium dark, Linen is elegant, Forest is organic, Studio is bold, Sunset is warm, Classic is simple. You can change it after the first build.",quick:["Aurora","Ocean","Noir","Linen","Forest","Studio","Sunset","Classic"]}}
class Planner{
 constructor(templates){this.templates=templates;this.reset()}
 reset(){this.step=0;this.idea='';this.draft=null;this.warnings=[];this.answers=[];this.done=false}
 hello(){return {text:'Hi! I’m your ShipCraft design assistant. Describe your business or website idea in detail: who will use it, what should users do, and which problems should it solve? (English or Hinglish is fine.)',quick:[]}}
 reply(answer){
  if(typeof answer!=='string'||!answer.trim()||answer.length>2000)throw Error('Please enter 1–2,000 characters.');
  const a=answer.trim();if(this.done)throw Error('Start a new brief to build another project, or customize the generated design.');
  let d=this.draft,result;
  if(this.step===0){
   this.idea=a;this.warnings=limitation(a);let b=infer(a,this.templates);let display=a.replace(/^(i want to (?:build|make|create)|build|create|make|mujhe)\s+/i,'');
   d={name:clean(b.name,70),description:clean(display,250),color:b.color||'#9856c8',theme:'light',layout:'split',preset:'classic',entities:copy(b.entities),pages:[]};this.draft=d;
   result={text:'I understand the idea. I suggest starting with '+d.entities.map(x=>x.label).join(', ')+'. What should the website or business be called?'+(this.warnings.length?' Note: '+this.warnings.join(', ')+' require separate integrations; I will not pretend they are implemented.':''),quick:[d.name]};
  }else if(this.step===1){
   if(a.length>70)throw Error('Please use a name up to 70 characters.');
   d.name=clean(a,70);result={text:'Great, '+d.name+'. What records should your workspace manage? My proposed collections: '+d.entities.map(x=>x.label).join(', ')+'. Keep these or type your own comma-separated list (up to 6).',quick:['Keep suggested']};
  }else if(this.step===2){
   d.entities=parseCollections(a,d.entities);
   result={text:'Let’s design the data. Proposed fields:\n'+d.entities.map(x=>x.label+': '+x.fields.map(f=>f.label+(f.type==='reference'?' → '+f.entity:'')).join(', ')).join('\n')+'\nKeep the suggestion or customize: Collection: Name, Email=email, Cost=number; another collection: Title, Customer=ref:Customers. Use ? for optional fields.',quick:['Keep suggested']};
  }else if(this.step===3){
   d.entities=parseFields(a,d.entities);
   result={text:'What public pages should visitors see besides the homepage? For example About, Services, Contact, Pricing, FAQ. Enter up to five names, or say none.',quick:['About, Services, Contact','About, FAQ','None']};
  }else if(this.step===4){
   const pages=none.test(a)?[]:choices(a);if(pages.length>5||pages.some(x=>x.length>30))throw Error('Use up to five names, 30 characters each.');
   d.pages=pages.map((p,i)=>({slug:key(p,'page_'+(i+1))==='home'?'page_home':key(p,'page_'+(i+1)),label:p,heading:p,body:p.toLowerCase()==='about'?d.description:'Add your verified '+p.toLowerCase()+' details here before publication.'}));if(new Set(d.pages.map(p=>p.slug)).size!==d.pages.length)throw Error('Page names must be distinct.');
   if(d.pages.length){result={text:'What should these pages say? Enter page copy using Page name: content; another page: content. Or choose Keep suggested to use clearly marked editable placeholder text, never invented contact or pricing details.',quick:['Keep suggested']}}else{this.step++;result=designQuestion()}
  }else if(this.step===5){
   if(!same.test(a)){
    const content=a.split(/[;\n]+/).map(x=>x.trim()).filter(Boolean);
    for(const line of content){const k=line.indexOf(':');if(k<1)throw Error('Use Page name: actual page content.');const label=line.slice(0,k).trim();const pg=d.pages.find(x=>x.label.toLowerCase()===label.toLowerCase());if(!pg)throw Error('No page named '+label);const body=line.slice(k+1).trim();if(!body||body.length>1000)throw Error('Page copy must be 1–1,000 characters.');pg.body=body}
   }
   result=designQuestion();
  }else if(this.step===6){
   let t=a.toLowerCase();if(!themes.includes(t))t=/dark|black/.test(t)?'noir':/blue|professional/.test(t)?'ocean':/pastel|pink/.test(t)?'aurora':/green|natural/.test(t)?'forest':/warm|orange/.test(t)?'sunset':/clean|minimal/.test(t)?'studio':'';
   if(!t)throw Error('Please name one of the eight design directions.');
   const [color,theme,layout]=design[t];Object.assign(d,{color,theme,layout,preset:t});validate(d);
   result={text:'Here is the proposed build:\n'+d.name+'\n'+d.entities.map(e=>e.label+' ('+e.fields.length+' fields)').join(' · ')+'\nPages: '+(d.pages.map(x=>x.label).join(', ')||'Homepage only')+'\nDesign: '+t+'\nSecurity: account-specific data, salted password hashes, signed-in record access, input validation and same-origin checks. No one can promise a site is unhackable.'+(this.warnings.length?'\nNot implemented in this export: '+this.warnings.join(', ')+'.':'')+'\nReady? Confirm Build website to generate the preview and runnable source.',quick:['Build website','Restart brief']};
  }else{
   if(!/^(build( website)?|generate( website)?|yes|go ahead|make it|bano|banao|haan)$/i.test(a))throw Error('Confirm Build website or restart the brief.');
   this.done=true;const finished=validate(d);return {text:'Your website blueprint is built. Customize the theme and inspect the preview, then download the actual full-stack project. To use accounts and database APIs, run the exported Python app. This online interview uses rule-based planning; Qwen is available in the full local edition.',quick:[],definition:finished}
  }
  this.answers.push(a);this.step++;return result
 }
}
global.ShipCraftPlanner={Planner,validate,infer,parseCollections,parseFields};
})(typeof window!=='undefined'?window:globalThis);
