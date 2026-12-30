const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const root=path.resolve(__dirname,'..'),bundle=JSON.parse(fs.readFileSync(path.join(root,'docs/compiler-files.json'),'utf8'));
const state=new Map(),ctx=vm.createContext({document:{getElementById(id){if(!state.has(id))state.set(id,{addEventListener(){},value:'',disabled:false});return state.get(id)}},fetch:()=>new Promise(()=>{}),TextEncoder,Uint8Array,DataView,Blob,JSON,Array,Object,setTimeout,URL,console,location:{pathname:"/shipcraft-ai/"}});
vm.runInContext(fs.readFileSync(path.join(root,'docs/chat-planner.js'),'utf8'),ctx);
const {Planner,validate}=ctx.ShipCraftPlanner;
let checks=0;function pass(name,cond){assert.ok(cond,name);checks++;console.log('PASS '+name)}
function rejects(name,fn){assert.throws(fn);checks++;console.log('PASS '+name)}
let p=new Planner(bundle.templates);
pass('chat opens with question',p.hello().text.includes('Describe'));
pass('clinic prompt proposes patients and appointments',p.reply('Build a clinic booking website where patients can request appointments and pay by UPI').text.includes('Patients'));
pass('unsupported payment flagged',p.warnings.includes('payment processing'));
p.reply('CareConnect');p.reply('Patients, Appointments, Doctors');
p.reply('Patients: Name, Phone?, Email=email; Appointments: Title, Patient=ref:Patients, Date=date, Status=status:Requested|Confirmed|Closed; Doctors: Name, Specialty');
p.reply('About, Services');p.reply('About: Family clinic scheduling; Services: General consultation and follow-up appointments');p.reply('Noir');
let review=p.reply('Build website'),d=review.definition;
pass('reviewed generated relational schema',d.entities.length===3&&d.entities[1].fields[1].entity==='patients');
pass('custom page content persisted',d.pages[0].body==='Family clinic scheduling');
pass('Noir design chosen',d.preset==='noir'&&d.theme==='dark');
pass('status values stored',d.entities[1].fields[3].options.length===3);
pass('optional phone accepted',d.entities[0].fields[1].required===false);
rejects('unknown preset blocked',()=>validate({...d,preset:'<script>'}));
rejects('invalid accent blocked',()=>validate({...d,color:'url(evil)'}));
rejects('duplicate collection blocked',()=>validate({...d,entities:[d.entities[0],d.entities[0]]}));
rejects('missing relation blocked',()=>validate({...d,entities:[d.entities[1]]}));
p=new Planner(bundle.templates);p.reply('Create repair workshop');p.reply('RepairPro');p.reply('Keep suggested');p.reply('Keep suggested');p.reply('None');p.reply('Sunset');
const second=p.reply('Build website').definition;
pass('no public pages path and different business',second.pages.length===0&&second.preset==='sunset'&&second.entities.some(e=>e.key==='repairs'));
p=new Planner(bundle.templates);p.reply('School ERP');p.reply('Campus');rejects('too many collections rejected',()=>p.reply('a,b,c,d,e,f,g'));p.reply('Keep suggested');rejects('invalid reference rejected',()=>p.reply('Students: Name, Missing=ref:Bogus'));p.reply('Keep suggested');p.reply('None');p.reply('Ocean');rejects('confirmation required',()=>p.reply('no'));pass('valid confirmation',p.reply('build').definition.name==='Campus');
vm.runInContext(fs.readFileSync(path.join(root,'docs/demo.js'),'utf8')+'\nthis.makeZip=zip;',ctx);
(async()=>{const zip=ctx.makeZip({...bundle.files,'schema.json':JSON.stringify(d,null,2)});const out=process.argv[2]||'/tmp/ShipCraft_Chat_QA.zip';fs.writeFileSync(out,Buffer.from(await zip.arrayBuffer()));console.log('TOTAL',checks,'planner checks passed; generated ZIP',out)})().catch(e=>{console.error(e);process.exit(1)})
