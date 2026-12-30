"""Validated declarative full-stack project definition. No model-generated executable code."""
from copy import deepcopy
import re,json
KINDS={"text","email","number","date","status","reference"}
PRESETS={"classic","aurora","ocean","noir","linen","forest","studio","sunset"}
RESERVED={"id","owner_id","created_at","updated_at","version","__proto__","prototype","constructor"}
def key(v):
 if not isinstance(v,str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,30}",v) or v in RESERVED:raise ValueError("Use a safe unique lowercase identifier")
 return v
def label(v,maxlen):
 if not isinstance(v,str) or not 1<=len(v.strip())<=maxlen:raise ValueError("Missing or invalid label")
 return v.strip()
def validate_full(d):
 if not isinstance(d,dict):raise ValueError("Definition must be an object")
 name=label(d.get("name"),70);desc=label(d.get("description"),250)
 color=d.get("color")
 if not isinstance(color,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",color):raise ValueError("Invalid accent color")
 entities=d.get("entities")
 if not isinstance(entities,list) or not 1<=len(entities)<=6:raise ValueError("Use 1–6 data collections")
 output=[];seen=set()
 for e in entities:
  if not isinstance(e,dict):raise ValueError("Invalid collection")
  k=key(e.get("key"))
  if k in seen:raise ValueError("Duplicate collection key")
  seen.add(k);fields=e.get("fields")
  if not isinstance(fields,list) or not 1<=len(fields)<=10:raise ValueError("Use 1–10 fields per collection")
  out=[];fseen=set()
  for f in fields:
   if not isinstance(f,dict):raise ValueError("Invalid field")
   fk=key(f.get("key"));kind=f.get("type")
   if fk in fseen or kind not in KINDS:raise ValueError("Duplicate or unsupported field")
   fseen.add(fk);required=f.get("required",True)
   if type(required) is not bool:raise ValueError("Invalid required flag")
   item={"key":fk,"label":label(f.get("label"),40),"type":kind,"required":required}
   if kind=="reference":item["entity"]=key(f.get("entity"))
   if kind=="status":
    opts=f.get("options",["New","In progress","Done"])
    if not isinstance(opts,list) or not 1<=len(opts)<=8:raise ValueError("Invalid status choices")
    item["options"]=[label(v,30) for v in opts]
    if len(set(item["options"]))!=len(item["options"]):raise ValueError("Duplicate status choices")
   out.append(item)
  if out[0]["type"]!="text" or not out[0]["required"]:raise ValueError("First field must be required text for record display")
  output.append({"key":k,"label":label(e.get("label"),40),"fields":out})
 for e in output:
  for f in e["fields"]:
   if f["type"]=="reference" and (f["entity"] not in seen or f["entity"]==e["key"]):raise ValueError("Reference must point to a different existing collection")
 raw_pages=d.get("pages",[]);pages=[];page_keys=set()
 if not isinstance(raw_pages,list) or len(raw_pages)>5:raise ValueError("Use up to five public content pages")
 for p in raw_pages:
  if not isinstance(p,dict):raise ValueError("Invalid public page")
  slug=key(p.get("slug"))
  if slug in page_keys or slug=="home":raise ValueError("Duplicate/reserved page slug")
  page_keys.add(slug);pages.append({"slug":slug,"label":label(p.get("label"),30),"heading":label(p.get("heading"),80),"body":label(p.get("body"),1000)})
 layout=d.get("layout","split")
 if layout not in ("split","centered"):raise ValueError("Invalid landing layout")
 theme=d.get("theme","light")
 if theme not in ("light","dark"):raise ValueError("Invalid theme")
 preset=d.get("preset","classic")
 if not isinstance(preset,str) or preset not in PRESETS:raise ValueError("Invalid website design preset")
 return {"preset":preset,"name":name,"description":desc,"color":color.lower(),"entities":output,"pages":pages,"layout":layout,"theme":theme}
def field(key,label,kind="text",required=True,**kw):return {"key":key,"label":label,"type":kind,"required":required,**kw}
def col(key,label,*fields):return {"key":key,"label":label,"fields":list(fields)}
TEMPLATES={
 "crm":{"name":"ClientFlow CRM","description":"Manage customer relationships, deals, and follow-ups from one secure workspace.","color":"#9856c8","entities":[col("clients","Clients",field("name","Company"),field("email","Contact email","email",False),field("phone","Phone",required=False)),col("deals","Deals",field("title","Deal"),field("client","Client","reference",entity="clients"),field("value","Deal value","number"),field("stage","Stage","status",options=["New","Negotiation","Won","Lost"])),col("tasks","Follow-ups",field("title","Task"),field("client","Client","reference",entity="clients"),field("due","Due date","date"),field("status","Status","status"))]},
 "store":{"name":"StoreOps","description":"Track product inventory, customer orders and fulfillment. No payment processing included.","color":"#146e65","entities":[col("products","Products",field("name","Product"),field("sku","SKU"),field("price","Price","number"),field("quantity","Stock","number")),col("customers","Customers",field("name","Customer"),field("email","Email","email")),col("orders","Orders",field("number","Order reference"),field("customer","Customer","reference",entity="customers"),field("product","Product","reference",entity="products"),field("quantity","Quantity","number"),field("status","Status","status",options=["New","Packed","Delivered","Cancelled"]))]},
 "booking":{"name":"BookWise","description":"Manage service bookings, customers and appointment status.","color":"#2878be","entities":[col("services","Services",field("name","Service"),field("price","Price","number")),col("customers","Customers",field("name","Name"),field("email","Email","email",False)),col("bookings","Bookings",field("title","Booking"),field("service","Service","reference",entity="services"),field("customer","Customer","reference",entity="customers"),field("date","Date","date"),field("status","Status","status",options=["Requested","Confirmed","Completed","Cancelled"]))]},
 "school":{"name":"CampusDesk","description":"Organize classes, students and attendance records in a private workspace.","color":"#4169c8","entities":[col("classes","Classes",field("name","Class"),field("room","Room")),col("students","Students",field("name","Student"),field("class_ref","Class","reference",entity="classes"),field("roll","Roll number")),col("attendance","Attendance",field("title","Attendance note"),field("student","Student","reference",entity="students"),field("date","Date","date"),field("status","Status","status",options=["Present","Absent","Late"]))]},
 "custom":{"name":"My Workspace","description":"Design your own collections, records and relationships.","color":"#b64e88","entities":[col("records","Records",field("name","Name"),field("notes","Notes",required=False))]}
}
def template(name):
 if name not in TEMPLATES:raise ValueError("Unknown template")
 d=deepcopy(TEMPLATES[name]);d["pages"]=[{"slug":"features","label":"Features","heading":"Connected workspace","body":"Manage "+", ".join(e["label"].lower() for e in d["entities"])+". Create your personal account and keep records organized in one database."}];return validate_full(d)
def rules(prompt):
 q=prompt.lower()
 checks=[("school",("school","student","attendance","classroom")),("store",("store","ecommerce","e-commerce","stock","inventory","order","product")),("booking",("bookings","booking","salon","appointment","reservation")),("crm",("crm","client","contact","lead","sales","customer"))]
 for t,words in checks:
  if any(w in q for w in words):return template(t),t
 return template("custom"),"custom"

def normalize_model_output(raw,prompt):
 """Only lossless standard color shorthand and unambiguous declared options.
 Explicit user theme/layout preference is applied as a compiler setting.
 Identity/relationship validation remains strict; invalid output never executes.
 """
 if not isinstance(raw,dict):return raw
 d=deepcopy(raw)
 color=d.get("color")
 if isinstance(color,str) and re.fullmatch(r"#[0-9a-fA-F]{3}",color):d["color"]="#"+''.join(c*2 for c in color[1:])
 for c in d.get("entities",[]) if isinstance(d.get("entities"),list) else []:
  if not isinstance(c,dict) or not isinstance(c.get("fields"),list):continue
  for f in c["fields"]:
   if isinstance(f,dict) and f.get("type")=="text" and isinstance(f.get("options"),list) and f["options"]:f["type"]="status"
 q=prompt.casefold()
 if re.search(r"\bdark theme\b",q) and not re.search(r"\b(?:no|not) dark theme\b",q):
  d.setdefault("theme","dark")
  if d.get("theme")=="dark" and d.get("color") and re.fullmatch(r"#[0-9a-fA-F]{6}",d["color"]):
   rgb=[int(d["color"][i:i+2],16) for i in (1,3,5)]
   if max(rgb)<90:d["color"]="#7898d9"
 elif re.search(r"\blight theme\b",q):d.setdefault("theme","light")
 return d
