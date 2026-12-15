import json, os, re, hashlib, base64, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "news.json")
NOW = datetime.now(timezone.utc)
UA = "Mozilla/5.0 (compatible; SocialDeskIntelligence/2.0; public-source-monitoring)"
TRACKS = [
 ("Education Ministry", [
  '"Ministry of Education" India OR "Union Education Minister" OR "Pralhad Joshi" education',
  '"Pralhad Joshi" "Education Minister" OR "शिक्षा मंत्री" प्रल्हाद जोशी',
  '"Department of School Education and Literacy" OR "Department of Higher Education" India',
  'site:pib.gov.in "Ministry of Education" OR "Department of Higher Education" OR "School Education"',
  'site:ugc.gov.in/Notices UGC notice circular public notice university India',
  'site:nta.ac.in/NoticeBoardArchive NTA public notice examination',
  'site:cbse.gov.in/cbsenew/examination_circular CBSE examination circular 2026',
  'site:aicte-india.org/bulletins-category/announcement AICTE announcement notice',
  'site:ncert.nic.in NCERT notification circular textbook curriculum',
  'site:kvsangathan.nic.in OR site:navodaya.gov.in notice recruitment circular',
  'site:education.gov.in "PM SHRI" OR "Samagra Shiksha" OR "NIPUN Bharat" OR "APAAR"',
  'site:education.gov.in Ministry of Education India announcement OR notice OR scheme',
  'UGC OR AICTE OR NTA India higher education university examination',
  'CBSE OR NCERT OR KVS OR NVS OR NIOS OR NCTE India central education',
  '"Indian Institute of Technology" OR IIT OR "Indian Institute of Management" OR IIM OR "National Institute of Technology" OR NIT OR IISER OR IIIT OR "Central University" India education',
  '"National Education Policy 2020" OR NEP 2020 OR "National Curriculum Framework" India',
  '"PM SHRI" OR "Samagra Shiksha" OR "NIPUN Bharat" OR "PM eVIDYA" OR DIKSHA education',
  'APAAR OR "Academic Bank of Credits" OR ABC ID OR SWAYAM OR ULLAS education India',
  'CUET OR "UGC NET" OR "JEE Main" OR NTA examination India',
  '"शिक्षा मंत्रालय" OR "धर्मेंद्र प्रधान" OR "उच्च शिक्षा विभाग" OR "स्कूल शिक्षा और साक्षरता विभाग"',
  'सीबीएसई OR एनसीईआरटी OR यूजीसी OR एनटीए OR एआईसीटीई OR केंद्रीय विश्वविद्यालय शिक्षा'
 ]),
 ("Pralhad Joshi", ['"Pralhad Joshi" India','"प्रल्हाद जोशी" OR "प्रह्लाद जोशी"']),
 ("ISRO", ['ISRO India space research','इसरो भारत अंतरिक्ष']),
 ("Bullet Train", ['"Mumbai Ahmedabad High Speed Rail" OR NHSRCL OR "bullet train" India','"बुलेट ट्रेन" भारत NHSRCL'])
]
SOCIAL_TERMS = {
 "Education Ministry": '"Ministry of Education" OR "EduMinOfIndia" OR "Pralhad Joshi" education OR "Education Minister" OR UGC OR AICTE OR NTA OR CBSE OR NCERT OR KVS OR NVS OR NIOS OR NCTE OR "NEP 2020" OR "PM SHRI" OR "Samagra Shiksha" OR "NIPUN Bharat" OR "शिक्षा मंत्रालय" OR "शिक्षा मंत्री" OR "प्रल्हाद जोशी"',
 "Pralhad Joshi": '"Pralhad Joshi" OR "JoshiPralhad" OR "प्रल्हाद जोशी" OR "प्रह्लाद जोशी"',
 "ISRO": 'ISRO OR "Indian Space Research Organisation" OR "इसरो"',
 "Bullet Train": '"bullet train" OR NHSRCL OR "Mumbai Ahmedabad High Speed Rail" OR "बुलेट ट्रेन"'
}
SOCIAL_SITES = {
 "YouTube": '(site:youtube.com/watch OR site:youtube.com/shorts OR site:youtu.be)',
 "Facebook": '(site:facebook.com/posts OR site:facebook.com/videos OR site:facebook.com/permalink.php OR site:facebook.com/reel OR site:facebook.com/photo)',
 "Instagram": '(site:instagram.com/p OR site:instagram.com/reel)'
}
RULES = {
 "Education Ministry": [
  "ministry of education","education ministry","union education minister","dharmendra pradhan",
  "department of school education and literacy","department of higher education",
  "शिक्षा मंत्रालय","धर्मेंद्र प्रधान","प्रल्हाद जोशी शिक्षा","pralhad joshi education","उच्च शिक्षा विभाग","स्कूल शिक्षा और साक्षरता विभाग",
  "aicte","nta","cbse","ncert","kvs","nvs","nios","ncte","central university",
  "indian institute of technology","indian institute of management","national institute of technology",
  "indian institute of science education and research","indian institute of science","iiser","iiit","iit","iim","nit",
  "national testing agency","national education policy","nep 2020","national curriculum framework",
  "pm shri","samagra shiksha","nipun bharat","pm evidya","diksha","apaar",
  "academic bank of credits","swayam","ullas","cuet","ugc net","jee main",
  "सीबीएसई","एनसीईआरटी","यूजीसी","एनटीए","एआईसीटीई","केंद्रीय विश्वविद्यालय"
 ],
 "Pralhad Joshi": ["pralhad joshi","joshipralhad","प्रल्हाद जोशी","प्रह्लाद जोशी"],
 "ISRO": ["isro","indian space research organisation","indian space research organization","इसरो"],
 "Bullet Train": ["bullet train","high speed rail","high-speed rail","nhsrcl","mumbai-ahmedabad","mumbai ahmedabad","बुलेट ट्रेन"]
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
 if platform not in ("News","Instagram"): return
 hay=(title+" "+source+" "+(extra_text or "")).lower()
 if not any(keyword_match(hay,k) for k in RULES[category]) and not (platform in ("YouTube","Facebook","Instagram") and "Public Search" in (source or "")): return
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
 for category,_ in TRACKS[:2]:
  if instagram_only and category not in ("Education Ministry","Pralhad Joshi"): continue
  social_queries=[SOCIAL_TERMS[category]]
  if category=="Education Ministry":
   social_queries += [
    '"Pralhad Joshi" OR "PralhadJoshi" OR "प्रल्हाद जोशी" OR "प्रह्लाद जोशी"',
    '"Ministry of Education" OR "EduMinOfIndia" OR "शिक्षा मंत्रालय" OR "शिक्षा मंत्री" OR "धर्मेंद्र प्रधान"',
    'site:instagram.com/eduminofindia/p OR site:instagram.com/educationministry/p OR site:instagram.com/dharmendrapradhan/p',
    'site:instagram.com/ugc_india/p OR site:instagram.com/aicte_india/p OR site:instagram.com/ncertindia/p',
    'UGC OR AICTE OR NTA OR CBSE OR NCERT OR KVS OR NVS OR NIOS OR NCTE',
    '"NEP 2020" OR "PM SHRI" OR "Samagra Shiksha" OR "NIPUN Bharat" OR APAAR OR DIKSHA',
    'CUET OR "UGC NET" OR "JEE Main" OR "NEET UG"'
   ]
  if category=="Pralhad Joshi":
   social_queries += ['"Pralhad Joshi" OR "PralhadJoshi" OR "प्रल्हाद जोशी" OR "प्रह्लाद जोशी"']
   social_queries += ['site:instagram.com/pralhadjoshi/p OR site:instagram.com/pralhadjoshi/reel OR "Pralhad Joshi" Instagram']
  platforms=[("Instagram",SOCIAL_SITES["Instagram"])]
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
  if plat not in ("News","Instagram") or x.get("category") not in ("Education Ministry","Pralhad Joshi"): continue
  url=x.get("url","")
  key=hashlib.sha256(url.split("?")[0].rstrip("/").encode()).hexdigest() if url else x.get("id")
  if key and key not in seen:
   x["platform"]=plat; items.append(x); seen.add(key)
 items.sort(key=lambda x:x.get("published") or x.get("collected_at") or "",reverse=True)
 items=items[:600]
 os.makedirs(os.path.dirname(OUT),exist_ok=True)
 payload={"last_updated":NOW.isoformat(),"items":items,"collector":"anonymous-public-rss-bing-google-ddg-pib-v14-instagram-permalink","feeds_succeeded":successes,"feeds_configured":configured,"errors":errors[:40],"status":"ok" if successes else "failed","note":"Instagram priority search every five minutes plus scheduled Google News RSS and official PIB RSS. Uses anonymous Bing, Google Search HTML and DuckDuckGo public search for public Instagram post/reel URLs; no account login, cookies, API key or account connection. Search indexing is incomplete and may omit recent, private, login-only or unindexed posts. Five-minute checks do not guarantee five-minute discovery. Human verification required; coverage is not exhaustive."}
 with open(OUT,"w",encoding="utf-8") as f: json.dump(payload,f,ensure_ascii=False,indent=2)
 print("Search feeds succeeded:",successes,"of",configured)
 print("Candidate items:",len(items))
 print("Social items:",sum(1 for x in items if x.get("platform") not in (None,"News")))
 print("Social breakdown:",{p:sum(1 for x in items if x.get("platform")==p) for p in ("YouTube","Facebook","Instagram")})
 print("Feed errors:",len(errors))
 if not successes: raise SystemExit("All public feeds failed; previous items retained.")
if __name__=="__main__": main()
