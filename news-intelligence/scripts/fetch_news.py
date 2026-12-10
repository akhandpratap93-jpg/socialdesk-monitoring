import json, os, re, time, hashlib, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "news.json")
NOW = datetime.now(timezone.utc)
UA = "SocialDeskIntelligence/1.0 (+public RSS monitoring)"
TRACKS = [
 ("Education Ministry", [
  '"Ministry of Education" India OR "education ministry" India',
  'site:pib.gov.in education ministry India',
  'UGC OR AICTE OR NTA OR CBSE OR NCERT OR KVS OR NVS India education',
  '"शिक्षा मंत्रालय" OR "शिक्षा मंत्री" भारत'
 ]),
 ("Pralhad Joshi", [
  '"Pralhad Joshi" India',
  '"प्रल्हाद जोशी" OR "प्रह्लाद जोशी"'
 ]),
 ("ISRO", [
  'ISRO India space research',
  'इसरो भारत अंतरिक्ष'
 ]),
 ("Bullet Train", [
  '"Mumbai Ahmedabad High Speed Rail" OR NHSRCL OR "bullet train" India',
  '"बुलेट ट्रेन" भारत NHSRCL'
 ])
]
# Explicit scope rules reduce accidental matches; human review remains mandatory.
RULES = {
 "Education Ministry": ["ministry of education","education ministry","शिक्षा मंत्रालय","ugc","aicte","nta","cbse","nc ert","ncert","kvs","nvs","nios","ncte","iit","iim","iiser","nit","iiit","central university","higher education","school education","national testing agency","education minister"],
 "Pralhad Joshi": ["pralhad joshi","pralhad","प्रल्हाद जोशी","प्रह्लाद जोशी"],
 "ISRO": ["isro","indian space research organisation","indian space research organization","इसरो"],
 "Bullet Train": ["bullet train","high speed rail","high-speed rail","nhsrcl","mumbai-ahmedabad","mumbai ahmedabad","बुलेट ट्रेन"]
}
def clean(s):
 return re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",s or "")).strip()
def parse_date(s):
 if not s: return None
 try:
  d=parsedate_to_datetime(s)
  if d.tzinfo is None: d=d.replace(tzinfo=timezone.utc)
  return d.astimezone(timezone.utc)
 except Exception:
  try: return datetime.fromisoformat(s.replace("Z","+00:00")).astimezone(timezone.utc)
  except Exception: return None
def fetch(url):
 req=urllib.request.Request(url,headers={"User-Agent":UA})
 with urllib.request.urlopen(req,timeout=22) as r: return r.read()
def main():
 old={"items":[]}
 if os.path.exists(OUT):
  try:
   with open(OUT,encoding="utf-8") as f: old=json.load(f)
  except Exception: pass
 seen=set(); items=[]; errors=[]; successes=0
 for category,queries in TRACKS:
  for query in queries:
   params=urllib.parse.urlencode({"q":query,"hl":"en-IN","gl":"IN","ceid":"IN:en"})
   url="https://news.google.com/rss/search?"+params
   try:
    root=ET.fromstring(fetch(url)); successes+=1
    for node in root.findall(".//item"):
     title=clean(node.findtext("title")); link=(node.findtext("link") or "").strip()
     source_node=node.find("source"); source=clean(source_node.text if source_node is not None else "")
     pub=parse_date(node.findtext("pubDate"))
     if not title or not link: continue
     if pub and pub < NOW-timedelta(days=5): continue
     hay=(title+" "+source).lower()
     if not any(k in hay for k in RULES[category]): continue
     key=hashlib.sha256((link.split("?")[0].rstrip("/")+"|"+re.sub(r"\W+"," ",title.lower())).encode()).hexdigest()
     if key in seen: continue
     seen.add(key)
     items.append({"id":key[:16],"category":category,"title":title,"url":link,"source":source or "Google News RSS publisher","published":pub.isoformat() if pub else None,"summary":"Automatically collected candidate. Verify the original article, date, facts and relevance before sharing.","status":"review_required","collected_at":NOW.isoformat()})
   except Exception as e:
    errors.append(category+": "+str(e)[:180])
 # Preserve previous unique items for continuity, then newest first; do not upgrade status automatically.
 for x in old.get("items",[]):
  if x.get("id") and x["id"] not in seen:
   items.append(x); seen.add(x["id"])
 items.sort(key=lambda x:x.get("published") or x.get("collected_at") or "",reverse=True)
 items=items[:500]
 os.makedirs(os.path.dirname(OUT),exist_ok=True)
 payload={"last_updated":NOW.isoformat(),"items":items,"collector":"rss-keyword-rules-v1","feeds_succeeded":successes,"feeds_configured":sum(len(q) for _,q in TRACKS),"errors":errors[:30],"status":"ok" if successes else "failed","note":"RSS search candidates only. Human verification is required; feed coverage is not exhaustive."}
 with open(OUT,"w",encoding="utf-8") as f: json.dump(payload,f,ensure_ascii=False,indent=2)
 print("RSS feeds succeeded:",successes,"of",payload["feeds_configured"])
 print("Candidate items:",len(items))
 print("Feed errors:",len(errors))
 if not successes: raise SystemExit("All RSS feeds failed; previous items retained.")
if __name__=="__main__": main()
