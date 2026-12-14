import json, os, re, time, hashlib, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "news.json")
NOW = datetime.now(timezone.utc)
UA = "SocialDeskIntelligence/1.1 (+public RSS monitoring)"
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
SOCIAL_TERMS = {
 "Education Ministry": '"education ministry" OR UGC OR CBSE OR NCERT OR NTA OR "शिक्षा मंत्रालय"',
 "Pralhad Joshi": '"Pralhad Joshi" OR "प्रल्हाद जोशी"',
 "ISRO": 'ISRO OR "Indian Space Research"',
 "Bullet Train": '"bullet train" OR NHSRCL OR "high speed rail"'
}
SOCIAL_SITES = {"YouTube": "site:youtube.com/watch OR site:youtu.be", "Facebook": "site:facebook.com"}
RULES = {
 "Education Ministry": ["ministry of education","education ministry","शिक्षा मंत्रालय","ugc","aicte","nta","cbse","nc ert","ncert","kvs","nvs","nios","ncte","iit","iim","iiser","nit","iiit","central university","higher education","school education","national testing agency","education minister"],
 "Pralhad Joshi": ["pralhad joshi","pralhad","प्रल्हाद जोशी","प्रह्लाद जोशी"],
 "ISRO": ["isro","indian space research organisation","indian space research organization","इसरो"],
 "Bullet Train": ["bullet train","high speed rail","high-speed rail","nhsrcl","mumbai-ahmedabad","mumbai ahmedabad","बुलेट ट्रेन"]
}
SOCIAL_HOSTS = {
 "youtube.com": "YouTube", "www.youtube.com": "YouTube", "youtu.be": "YouTube",
 "facebook.com": "Facebook", "www.facebook.com": "Facebook", "m.facebook.com": "Facebook"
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
def classify_platform(url):
 try:
  host=(urllib.parse.urlparse(url).hostname or "").lower()
  return SOCIAL_HOSTS.get(host) or SOCIAL_HOSTS.get(host.replace("www.",""))
 except Exception: return None
def resolve_social_url(url):
 try:
  req=urllib.request.Request(url,headers={"User-Agent":UA})
  with urllib.request.urlopen(req,timeout=5) as r:
   final=r.geturl()
  return final if classify_platform(final) else None
 except Exception:
  return url if classify_platform(url) else None
def main():
 old={"items":[]}
 if os.path.exists(OUT):
  try:
   with open(OUT,encoding="utf-8") as f: old=json.load(f)
  except Exception: pass
 seen=set(); items=[]; errors=[]; successes=0
 feeds=[]
 for category,queries in TRACKS:
  for query in queries: feeds.append((category,query,False,None))
  for social_platform,site_query in SOCIAL_SITES.items():
   feeds.append((category,SOCIAL_TERMS[category]+" ("+site_query+")",True,social_platform)))
 for category,query,is_social,expected_platform in feeds:
  params=urllib.parse.urlencode({"q":query,"hl":"en-IN","gl":"IN","ceid":"IN:en"})
  url="https://news.google.com/rss/search?"+params
  try:
   root=ET.fromstring(fetch(url)); successes+=1
   for node in root.findall(".//item"):
    title=clean(node.findtext("title")); link=(node.findtext("link") or "").strip()
    source_node=node.find("source"); source=clean(source_node.text if source_node is not None else "")
    pub=parse_date(node.findtext("pubDate"))
    if not title or not link: continue
    if pub and pub < NOW-timedelta(days=30): continue
    hay=(title+" "+source).lower()
    if not any(k in hay for k in RULES[category]): continue
    if is_social:
     direct=resolve_social_url(link)
     if not direct: continue
     platform=classify_platform(direct)
     if platform != expected_platform: continue
     link=direct
    else:
     platform=classify_platform(link) or "News"
    key=hashlib.sha256((link.split("?")[0].rstrip("/")+"|"+re.sub(r"\W+"," ",title.lower())).encode()).hexdigest()
    if key in seen: continue
    seen.add(key)
    items.append({"id":key[:16],"category":category,"title":title,"url":link,"source":source or ("Social media" if platform!="News" else "Google News RSS publisher"),"platform":platform,"published":pub.isoformat() if pub else None,"summary":"Automatically collected public-source candidate. Verify the original post/article, date, facts and relevance before sharing.","status":"review_required","collected_at":NOW.isoformat()})
  except Exception as e:
   errors.append(category+(": social search: " if is_social else ": ")+str(e)[:180])
# Preserve earlier records without overwriting their status; label legacy records as News.
 for x in old.get("items",[]):
  legacy_platform=x.get("platform") or classify_platform(x.get("url","")) or "News"
  if legacy_platform not in ("News","Facebook","YouTube"): continue
  if x.get("id") and x["id"] not in seen:
   x["platform"]=legacy_platform
   items.append(x); seen.add(x["id"])
 items.sort(key=lambda x:x.get("published") or x.get("collected_at") or "",reverse=True)
 items=items[:500]
 os.makedirs(os.path.dirname(OUT),exist_ok=True)
 payload={"last_updated":NOW.isoformat(),"items":items,"collector":"rss-keyword-rules-v3-youtube-facebook","feeds_succeeded":successes,"feeds_configured":len(feeds),"errors":errors[:30],"status":"ok" if successes else "failed","note":"News plus publicly indexed YouTube and Facebook candidates only. Coverage depends on public indexing and visibility; login-only/private content is not collected. Human verification is required; coverage is not exhaustive."}
 with open(OUT,"w",encoding="utf-8") as f: json.dump(payload,f,ensure_ascii=False,indent=2)
 print("RSS feeds succeeded:",successes,"of",payload["feeds_configured"])
 print("Candidate items:",len(items))
 print("Social items:",sum(1 for x in items if x.get("platform") not in (None,"News")))
 print("Feed errors:",len(errors))
 if not successes: raise SystemExit("All RSS feeds failed; previous items retained.")
if __name__=="__main__": main()
