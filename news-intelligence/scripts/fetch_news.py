import json, os, re, hashlib, base64, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "news.json")
NOW = datetime.now(timezone.utc)
UA = "Mozilla/5.0 (compatible; SocialDeskIntelligence/2.0; public-source-monitoring)"
SHEET_WEB_APP_URL = "https://script.google.com/macros/s/AKfycbwCJntk_0lG6qa8T12ofDePB8DzcZrkzBOi0z3AuwooW_ixUcmgjpIalMbN8uhUjnegmA/exec"
TRACKS = [
 ("Education Ministry", [
  '"Pralhad Joshi" OR "Prahlad Joshi" OR "प्रहलाद जोशी" OR "प्रल्हाद जोशी" OR "प्रह्लाद जोशी" OR JoshiPralhad OR PralhadJoshiOfc OR शिक्षा OR स्कूल OR School OR Education OR NCERT OR NTA OR IIT OR छात्र OR Student OR "शिक्षा मंत्रालय" OR "Education Ministry" OR "Higher Education" OR "उच्च शिक्षा" OR "नई शिक्षा नीति" OR "New Education Policy" OR "NEET UG" OR "Prahlad Joshi"',
  'UGC OR AICTE OR CBSE OR IISER OR NIT OR IIIT OR IISc OR "Central University" OR "Department of Higher Education" OR "Department of School Education and Literacy"',
  'केंद्रीय विश्वविद्यालय OR "उच्च शिक्षा विभाग" OR "स्कूल शिक्षा और साक्षरता विभाग" OR "राष्ट्रीय परीक्षा एजेंसी" OR "केंद्रीय विद्यालय" OR "नवोदय विद्यालय"',
  '"NEP 2020" OR "NEET UG" OR "JEE Main" OR CUET OR "UGC NET" OR "NTA Exam" OR "Exam Paper Leak"',
  'site:instagram.com/p "Ministry of Education" OR UGC OR AICTE OR CBSE OR NCERT OR "Pralhad Joshi"',
  'site:instagram.com/reel "Ministry of Education" OR UGC OR AICTE OR CBSE OR NCERT OR "Pralhad Joshi"',
  'site:instagram.com/eduminofindia OR site:instagram.com/ugc_india OR site:instagram.com/aicte_india OR site:instagram.com/ncertindia'
 ])
]
SOCIAL_TERMS = {
 "Education Ministry": '"Pralhad Joshi" OR "Prahlad Joshi" OR "प्रहलाद जोशी" OR "प्रल्हाद जोशी" OR "प्रह्लाद जोशी" OR JoshiPralhad OR PralhadJoshiOfc OR शिक्षा OR स्कूल OR School OR Education OR NCERT OR NTA OR IIT OR छात्र OR Student OR "शिक्षा मंत्रालय" OR "Education Ministry" OR "Higher Education" OR "उच्च शिक्षा" OR "नई शिक्षा नीति" OR "New Education Policy" OR "NEET UG" OR "Prahlad Joshi" OR UGC OR AICTE OR CBSE OR IISER OR NIT OR IIIT OR IISc OR "Central University" OR "Department of Higher Education" OR "Department of School Education and Literacy" OR "केंद्रीय विश्वविद्यालय" OR "उच्च शिक्षा विभाग" OR "स्कूल शिक्षा और साक्षरता विभाग" OR "राष्ट्रीय परीक्षा एजेंसी" OR "केंद्रीय विद्यालय" OR "नवोदय विद्यालय" OR "NEP 2020" OR "JEE Main" OR CUET OR "UGC NET" OR "NTA Exam" OR "Exam Paper Leak"',
}
SOCIAL_SITES = {
 "YouTube": '(site:youtube.com/watch OR site:youtube.com/shorts OR site:youtu.be)',
 "Facebook": '(site:facebook.com/posts OR site:facebook.com/videos OR site:facebook.com/permalink.php OR site:facebook.com/reel OR site:facebook.com/photo)',
 "Instagram": '(site:instagram.com/p OR site:instagram.com/reel)',
 "X": '(site:x.com OR site:twitter.com)'
}
RULES = {
 "Education Ministry": [
  "pralhad joshi","prahlad joshi","प्रहलाद जोशी","प्रल्हाद जोशी","प्रह्लाद जोशी","joshipralhad","pralhadjoshiofc","शिक्षा","स्कूल","school","education",
  "ncert","nta","iit","छात्र","student","शिक्षा मंत्रालय","education ministry",
  "higher education","उच्च शिक्षा","नई शिक्षा नीति","new education policy","neet ug",
  "ugc","aicte","cbse","iiser","nit","iiit","iisc","central university",
  "department of higher education","department of school education and literacy",
  "केंद्रीय विश्वविद्यालय","उच्च शिक्षा विभाग","स्कूल शिक्षा और साक्षरता विभाग",
  "राष्ट्रीय परीक्षा एजेंसी","केंद्रीय विद्यालय","नवोदय विद्यालय","nep 2020",
  "jee main","cuet","ugc net","nta exam","exam paper leak"
 ]
}
HOSTS = {
 "youtube.com":"YouTube","m.youtube.com":"YouTube","youtu.be":"YouTube",
 "facebook.com":"Facebook","m.facebook.com":"Facebook",
 "instagram.com":"Instagram","www.instagram.com":"Instagram"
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
 with urllib.request.urlopen(req,timeout=25) as r: return r.read()
def platform_of(url):
 try:
  host=(urllib.parse.urlparse(url).hostname or "").lower()
  host=host[4:] if host.startswith("www.") else host
  if host=="youtube.com" or host.endswith(".youtube.com") or host=="youtu.be": return "YouTube"
  if host=="facebook.com" or host.endswith(".facebook.com"): return "Facebook"
  if host=="instagram.com" or host.endswith(".instagram.com"): return "Instagram"
  if host=="x.com" or host.endswith(".x.com") or host=="twitter.com" or host.endswith(".twitter.com"): return "X"
  return HOSTS.get(host)
 except Exception: return None
def resolve_url(url):
 try:
  req=urllib.request.Request(url,headers={"User-Agent":UA})
  with urllib.request.urlopen(req,timeout=8) as r: return r.geturl()
 except Exception: return url
def keyword_match(hay, keyword):
 if keyword.isascii() and re.fullmatch(r"[a-z0-9 ]+",keyword) and len(keyword)<=5:
  return re.search(r"(?<![a-z0-9])"+re.escape(keyword)+r"(?![a-z0-9])",hay) is not None
 return keyword in hay

def add_item(items,seen,category,title,link,source,pub,platform,extra_text=''):
 if not title or not link: return
 if pub and pub < NOW-timedelta(days=30): return
 if platform not in ("News","Instagram","X"): return
 hay=(title+" "+source+" "+(extra_text or "")).lower()
 joshi_match = re.search(r"pralhad joshi|prahlad joshi|प्रहलाद जोशी|प्रल्हाद जोशी|प्रह्लाद जोशी|joshipralhad|pralhadjoshiofc",hay,re.I)
 if joshi_match:
  category = "Pralhad Joshi"
 elif not any(keyword_match(hay,k) for k in RULES["Education Ministry"]) and not (platform in ("Instagram","X") and "Public Search" in (source or "")):
  return
 if platform=="YouTube" and re.search(r"youtube\.com/(channel|@|user|c)/",link,re.I): return
 if platform=="Facebook" and not re.search(r"facebook\.com/(.+/)?(posts|videos|permalink\.php|reel|photo)",link,re.I): return
 if platform=="Instagram" and not re.search(r"instagram\.com/(p|reel|tv)/",link,re.I): return
 key=hashlib.sha256(link.split("?")[0].rstrip("/").encode()).hexdigest()
 if key in seen: return
 seen.add(key)
 items.append({"id":key[:16],"category":category,"title":title,"url":link,"source":source or ("Social media" if platform!="News" else "Google News RSS publisher"),"platform":platform,"published":pub.isoformat() if pub else None,"summary":"Automatically collected public-source candidate. Verify the original post/article, date, facts and relevance before sharing.","status":"review_required","collected_at":NOW.isoformat()})

def parse_feed(raw):
 root=ET.fromstring(raw)
 out=[]
 for n in root.findall(".//item"):
  out.append((clean(n.findtext("title")), (n.findtext("link") or "").strip(), clean(n.findtext("source") or n.findtext("author") or ""), parse_date(n.findtext("pubDate"))))
 for n in root.findall(".//{*}entry"):
  link=n.find("{*}link")
  out.append((clean(n.findtext("{*}title")), (link.get("href") if link is not None else ""), clean(n.findtext("{*}source") or ""), parse_date(n.findtext("{*}published") or n.findtext("{*}updated"))))
 return out
class GoogleResultParser(HTMLParser):
 def __init__(self):
  super().__init__(); self.results=[]; self.href=None; self.parts=[]
 def handle_starttag(self,tag,attrs):
  if tag=="a":
   href=dict(attrs).get("href","")
   parsed=urllib.parse.urlparse(href)
   if parsed.path=="/url" or parsed.hostname in ("google.com","www.google.com","google.co.in","www.google.co.in"):
    qs=urllib.parse.parse_qs(parsed.query)
    href=(qs.get("q") or qs.get("url") or qs.get("adurl") or [""])[0]
   if href.startswith("http"):
    self.href=href; self.parts=[]
 def handle_data(self,data):
  if self.href is not None: self.parts.append(data)
 def handle_endtag(self,tag):
  if tag=="a" and self.href is not None:
   title=clean(" ".join(self.parts))
   if title and len(title)>12: self.results.append((title,self.href))
   self.href=None; self.parts=[]
def google_search(query):
 # Public Google Search HTML fallback for direct Instagram post/reel URLs.
 params=urllib.parse.urlencode({"q":query,"num":20,"hl":"en","gl":"in"})
 raw=fetch("https://www.google.com/search?"+params)
 parser=GoogleResultParser()
 parser.feed(raw.decode("utf-8","replace"))
 out=[]; seen=set()
 for title,link in parser.results:
  parsed=urllib.parse.urlparse(link)
  if parsed.hostname and parsed.hostname.lower().endswith("google.com"):
   qs=urllib.parse.parse_qs(parsed.query)
   link=(qs.get("q") or qs.get("url") or qs.get("adurl") or [""])[0]
  link=urllib.parse.unquote(link)
  if not link.startswith("http"): continue
  if platform_of(link)!="Instagram": continue
  if not re.search(r"instagram\.com/(p|reel|tv)/",link,re.I): continue
  link=link.split("?")[0].rstrip("/")
  if link not in seen:
   seen.add(link); out.append((title,link,"Instagram",None,"Google public search result"))
 return out

def unwrap_search_url(url):
 # Unwrap Bing click-tracking URLs so platform detection sees the original permalink.
 try:
  p=urllib.parse.urlparse(url); q=urllib.parse.parse_qs(p.query)
  if p.hostname and p.hostname.lower().endswith("bing.com"):
   token=(q.get("u") or [""])[0]
   if token.startswith("a1"):
    token=token[2:]
    token += "="*((4-len(token)%4)%4)
    decoded=base64.urlsafe_b64decode(token.encode()).decode("utf-8","ignore")
    if decoded.startswith("http"): return decoded
  if p.hostname and p.hostname.lower().endswith("duckduckgo.com"):
   target=(q.get("uddg") or [""])[0]
   if target.startswith("http"): return urllib.parse.unquote(target)
  if p.hostname and p.hostname.lower() in ("google.com","www.google.com","google.co.in","www.google.co.in"):
   for k in ("q","url","adurl"):
    target=(q.get(k) or [""])[0]
    if target.startswith("http"): return urllib.parse.unquote(target)
 except Exception: pass
 return url

def bing_search(query):
 # Bing's public RSS search endpoint requires no account, cookies or API key.
 params=urllib.parse.urlencode({"q":query,"format":"rss","setlang":"en-IN"})
 raw=fetch("https://www.bing.com/search?"+params)
 root=ET.fromstring(raw)
 results=[]; seen_urls=set()
 for node in root.findall(".//item"):
  title=clean(node.findtext("title"))
  link=unwrap_search_url((node.findtext("link") or "").strip())
  desc=clean(node.findtext("description"))
  pub=parse_date(node.findtext("pubDate"))
  platform=platform_of(link)
  if not platform and link.startswith("http"):
   link=unwrap_search_url(resolve_url(link))
   platform=platform_of(link)
  if not title or not link or not platform or link in seen_urls: continue
  seen_urls.add(link)
  results.append((title,link,platform,pub,desc))
 return results

class DuckDuckGoParser(HTMLParser):
 def __init__(self):
  super().__init__(); self.results=[]; self.mode=None; self.href=""; self.parts=[]; self.current=None
 def handle_starttag(self,tag,attrs):
  attrs=dict(attrs); cls=attrs.get("class","")
  if tag=="a" and "result__a" in cls:
   self.mode="title"; self.href=attrs.get("href",""); self.parts=[]
  elif tag in ("a","div","span") and "result__snippet" in cls:
   self.mode="snippet"; self.parts=[]
 def handle_data(self,data):
  if self.mode: self.parts.append(data)
 def handle_endtag(self,tag):
  if self.mode=="title" and tag=="a":
   title=clean(" ".join(self.parts)); url=self.href
   parsed=urllib.parse.urlparse(url)
   if parsed.hostname and parsed.hostname.endswith("duckduckgo.com"):
    target=urllib.parse.parse_qs(parsed.query).get("uddg",[""])[0]
    if target: url=urllib.parse.unquote(target)
   if title and url.startswith("http"):
    self.current={"title":title,"url":url,"snippet":""}
    self.results.append(self.current)
   self.mode=None; self.parts=[]
  elif self.mode=="snippet" and tag in ("a","div","span"):
   if self.current: self.current["snippet"]=clean(" ".join(self.parts))
   self.mode=None; self.parts=[]
def duckduckgo_search(query):
 # DuckDuckGo Lite fallback. Parse all result anchors and unwrap redirect URLs,
 # rather than depending on a single CSS class that changes frequently.
 params=urllib.parse.urlencode({"q":query,"kl":"in-en"})
 raw=fetch("https://lite.duckduckgo.com/lite/?"+params)
 html=raw.decode("utf-8","replace")
 class AnchorParser(HTMLParser):
  def __init__(self):
   super().__init__(); self.results=[]; self.href=None; self.parts=[]
  def handle_starttag(self,tag,attrs):
   if tag=="a":
    self.href=dict(attrs).get("href",""); self.parts=[]
  def handle_data(self,data):
   if self.href is not None: self.parts.append(data)
  def handle_endtag(self,tag):
   if tag=="a" and self.href is not None:
    url=unwrap_search_url(self.href)
    title=clean(" ".join(self.parts))
    if url.startswith("http"):
     self.results.append((title,url))
    self.href=None; self.parts=[]
 parser=AnchorParser(); parser.feed(html)
 out=[]; seen=set()
 for title,link in parser.results:
  platform=platform_of(link)
  if platform and link not in seen:
   seen.add(link); out.append((title or "Instagram public search result",link,platform,None,"DuckDuckGo public search"))
 return out

def main():
 old={"items":[]}
 if os.path.exists(OUT):
  try:
   with open(OUT,encoding="utf-8") as f: old=json.load(f)
  except Exception: pass
 seen=set(); items=[]; errors=[]; successes=0; configured=0
 instagram_only = os.environ.get("INSTAGRAM_PRIORITY_ONLY") == "1"
 # Official PIB Education Ministry RSS in addition to Google News RSS.
 official_rss=["https://pib.gov.in/RssMain.aspx?Lang=1&ModId=6&Regid=3"] if not instagram_only else []
 for feed_url in official_rss:
  configured+=1
  try:
   entries=parse_feed(fetch(feed_url)); successes+=1
   for title,link,source,pub in entries:
    add_item(items,seen,"Education Ministry",title,link,source or "PIB · Official RSS",pub,"News")
  except Exception as e: errors.append("Education Ministry: PIB RSS: "+str(e)[:160])
 # News article collection via Google News RSS.
 for category,queries in (TRACKS[:2] if not instagram_only else []):
  for query in queries:
   configured+=1
   try:
    params=urllib.parse.urlencode({"q":query,"hl":"en-IN","gl":"IN","ceid":"IN:en"})
    entries=parse_feed(fetch("https://news.google.com/rss/search?"+params)); successes+=1
    for title,link,source,pub in entries:
     if not title or not link: continue
     platform=platform_of(link) or "News"
     if platform!="News": continue
     add_item(items,seen,category,title,link,source,pub,"News")
   except Exception as e: errors.append(category+": news: "+str(e)[:160])
 # Standard Google Search (google.com/search), using public indexed pages only.
 # No login, cookies, API key, or account connection. This is deliberately not Google News RSS.
 for category,_ in TRACKS:
  if instagram_only and category != "Education Ministry": continue
  social_queries=[SOCIAL_TERMS[category]]
  if category=="Education Ministry":
   social_queries += ['"Pralhad Joshi" OR "Prahlad Joshi" OR "प्रहलाद जोशी" OR "प्रल्हाद जोशी" OR "प्रह्लाद जोशी" OR @JoshiPralhad OR @PralhadJoshiOfc OR JoshiPralhad']
  if category=="Education Ministry":
   social_queries += [
    'site:instagram.com/eduminofindia/p OR site:instagram.com/ugc_india/p OR site:instagram.com/aicte_india/p OR site:instagram.com/ncertindia/p',
    'site:instagram.com/p "Pralhad Joshi" OR "प्रहलाद जोशी" शिक्षा OR Education OR UGC OR AICTE OR CBSE OR NCERT',
    'site:instagram.com/reel "Pralhad Joshi" OR "प्रहलाद जोशी" शिक्षा OR Education OR UGC OR AICTE OR CBSE OR NCERT'
   ]
  platforms=[("X",SOCIAL_SITES["X"]),("Instagram",SOCIAL_SITES["Instagram"])]
  for platform,site in platforms:
   for term in social_queries:
    configured+=1
    query=term+" "+site
    try:
     entries=bing_search(query); successes+=1
     if not any(x[2]==platform for x in entries):
      try:
       google_fallback=google_search(query); entries += google_fallback
       if google_fallback: successes+=1
      except Exception as search_error:
       errors.append(category+" "+platform+" Google Search: "+str(search_error)[:120])
     if not any(x[2]==platform for x in entries):
      try:
       fallback=duckduckgo_search(query); entries += fallback
       if fallback: successes+=1
      except Exception as search_error:
       errors.append(category+" "+platform+" DuckDuckGo: "+str(search_error)[:120])
     for title,link,actual,pub,desc in entries:
      if actual!=platform: continue
      add_item(items,seen,category,title,link,platform+" · Public Search",pub,platform,desc)
    except Exception as e: errors.append(category+" "+platform+" Bing Search: "+str(e)[:160])
 # Preserve previous verified/manual statuses and records; do not retain old X/other platforms.
 for x in old.get("items",[]):
  plat=x.get("platform") or platform_of(x.get("url","")) or "News"
  if plat not in ("News","Instagram","X") or x.get("category") not in ("Education Ministry","Pralhad Joshi"): continue
  url=x.get("url","")
  key=hashlib.sha256(url.split("?")[0].rstrip("/").encode()).hexdigest() if url else x.get("id")
  if key and key not in seen:
   x["platform"]=plat; items.append(x); seen.add(key)
 items.sort(key=lambda x:x.get("published") or x.get("collected_at") or "",reverse=True)
 items=items[:600]
 os.makedirs(os.path.dirname(OUT),exist_ok=True)
  # Push newly discovered links to the existing Google Sheet web app.
 # Failed rows remain queued and are retried on the next scheduled run.
 synced_ids=set(old.get("sheet_synced_ids",[]))
 pending_ids=set(old.get("sheet_pending_ids",[]))
 pending_ids.update(x["id"] for x in items if x.get("id") and x["id"] not in synced_ids)
 by_id={x.get("id"):x for x in items if x.get("id")}
 pending_rows=[]
 for item_id in sorted(pending_ids):
  x=by_id.get(item_id)
  if not x: continue
  pending_rows.append({"date":x.get("published") or x.get("collected_at") or NOW.isoformat(),"platform":x.get("platform") or "News","link":x.get("url",""),"caption":x.get("title",""),"briefing":x.get("summary",""),"status":"Review Required"})
 sheet_error=None
 if pending_rows:
  try:
   form_data=urllib.parse.urlencode({"payload":json.dumps({"rows":pending_rows},ensure_ascii=False)}).encode("utf-8")
   req=urllib.request.Request(SHEET_WEB_APP_URL,data=form_data,headers={"User-Agent":UA,"Content-Type":"application/x-www-form-urlencoded"},method="POST")
   with urllib.request.urlopen(req,timeout=35) as response:
    sheet_response=response.read().decode("utf-8","replace")
    if response.status < 200 or response.status >= 300:
     raise RuntimeError("Google Sheet returned HTTP "+str(response.status))
   synced_ids.update(pending_ids)
   pending_ids.clear()
   print("Google Sheet sync: submitted",len(pending_rows),"new rows; HTTP",response.status)
  except Exception as e:
   sheet_error=str(e)[:240]
   print("Google Sheet sync failed; rows queued for retry:",sheet_error)
  payload={"last_updated":NOW.isoformat(),"items":items,"sheet_sync":{"status":"ok" if not sheet_error else "pending","rows_submitted":len(pending_rows) if not sheet_error else 0,"pending_rows":len(pending_ids),"error":sheet_error},"sheet_synced_ids":sorted(synced_ids)[-2000:],"sheet_pending_ids":sorted(pending_ids),"collector":"approved-central-education-and-all-pralhad-joshi-public-search-v17","feeds_succeeded":successes,"feeds_configured":configured,"errors":errors[:40],"status":"ok" if successes else "failed","note":"Instagram priority search every five minutes plus scheduled Google News RSS and official PIB RSS. Uses anonymous Bing, Google Search HTML and DuckDuckGo public search for public Instagram post/reel URLs; no account login, cookies, API key or account connection. Search indexing is incomplete and may omit recent, private, login-only or unindexed posts. Five-minute checks do not guarantee five-minute discovery. Human verification required; coverage is not exhaustive."}
 with open(OUT,"w",encoding="utf-8") as f: json.dump(payload,f,ensure_ascii=False,indent=2)
 print("Search feeds succeeded:",successes,"of",configured)
 print("Candidate items:",len(items))
 print("Social items:",sum(1 for x in items if x.get("platform") not in (None,"News")))
 print("Social breakdown:",{p:sum(1 for x in items if x.get("platform")==p) for p in ("YouTube","Facebook","Instagram")})
 print("Feed errors:",len(errors))
 if not successes: raise SystemExit("All public feeds failed; previous items retained.")
if __name__=="__main__": main()
