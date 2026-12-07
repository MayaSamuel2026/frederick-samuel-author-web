"""Build independent public editorial pages from the approved homepage sections.
Run after existing SEO and mobile patches; keep old homepage anchors functional.
"""
from pathlib import Path
import html, json, re, sys, xml.etree.ElementTree as ET

root=Path(sys.argv[1])
base="https://fredericksamuel.com/"
spec={
 "published":("published.html","Published novels","Discover The Weaver’s Debt and By Blood, Ink & Salt, Frederick Samuel’s published fiction, with book details, reviews and retailer links.","CollectionPage"),
 "novels":("novels.html","Standalone novels","Explore six standalone novels by Frederick Samuel, spanning historical literary fiction, speculative fantasy and science fiction.","CollectionPage"),
 "hadal":("hadal-cycle.html","The Hadal Cycle","Explore Frederick Samuel’s ten-volume speculative fiction series, from the deep ocean to Mars, Europa and a transformed Earth, in reading order.","CollectionPage"),
 "about":("about.html","About Frederick Samuel","Discover the background and literary interests of Frederick Samuel, a novelist writing across history, memory, science and speculative fiction.","AboutPage"),
 "contact":("contact.html","Contact Frederick Samuel","Contact novelist Frederick Samuel for literary representation, publishing, rights, interviews, events and reader correspondence.","ContactPage"),
}
home_path=root/"index.html"
home=home_path.read_text(encoding="utf-8")
navmap={k:v[0] for k,v in spec.items()}
navmap["representation"]="for-agents.html"
def route_links(s,prefix=""):
    for anchor,target in navmap.items():
        s=s.replace('href="'+prefix+'index.html#'+anchor+'"','href="'+prefix+target+'"')
    return s
home=route_links(home)
for k in ("published","novels"):
    home=home.replace('href="#'+k+'"','href="'+navmap[k]+'"')
home_path.write_text(home,encoding="utf-8")

head=home[:home.index("</head>")+7]
body_open=home[home.index("<body"):home.index("<main>")]
footer=re.search(r'<footer\b.*?</footer>',home,re.S).group()
# No private login promotion on additional public pages.
footer=re.sub(r'<p class="career-private-link">.*?</p>',"",footer,flags=re.S)
mobile=re.search(r'<script id="mobileNavController">.*?</script>',home,re.S).group()
ga=re.search(r'<script id="fsGoogleAnalyticsConsent">.*?</script>',head,re.S)
head=re.sub(r'<!-- SEO-V6\.3 START -->.*?<!-- SEO-V6\.3 END -->','',head,flags=re.S)
head=re.sub(r'<meta\b[^>]*(?:name="description"|name="google-site-verification"|name="robots"|name="googlebot"|name="twitter:[^"]+"|property="og:[^"]+")[^>]*>','',head,flags=re.I)
head=re.sub(r'<link\b[^>]*rel="canonical"[^>]*>','',head,flags=re.I)
head=re.sub(r'<script[^>]*type="application/ld\+json"[^>]*>.*?</script>','',head,flags=re.S|re.I)
def esc(s): return html.escape(s,quote=True)
for anchor,(filename,label,desc,kind) in spec.items():
    match=re.search(r'<section\b[^>]*\bid="'+anchor+r'"[^>]*>.*?</section>',home,re.S)
    if not match: raise SystemExit("Missing approved section: "+anchor)
    section=match.group()
    if anchor=="contact":
        section=re.sub(r'<h2([^>]*)>(.*?)</h2>',r'<h1\1>\2</h1>',section,count=1,flags=re.S)
    else:
        section=re.sub(r'<h2([^>]*)>(.*?)</h2>',r'<h1\1>\2</h1>',section,count=1,flags=re.S)
    # Reveal is progressive enhancement only; standalone content stays visible without JS.
    section=re.sub(r'(?<=class=")reveal(?=")','',section)
    section=re.sub(r' reveal(?=[" ])','',section)
    section=section.replace('class="reveal ','class="')
    section=section.replace('class=""','')
    title=label+" — Frederick Samuel" if "Frederick Samuel" not in label else label
    url=base+filename
    image=base+"assets/covers/"+({"published":"the-weavers-debt","novels":"a-thread-of-stars","hadal":"emergent-tides"}.get(anchor,"by-blood-ink-and-salt"))+".webp"
    obj={"@context":"https://schema.org","@type":kind,"@id":url+"#page","url":url,"name":label,"description":desc,"inLanguage":"en","isPartOf":{"@id":base+"#website"},"about":{"@id":base+"#frederick-samuel"}}
    if anchor=="hadal":
        obj["mainEntity"]={"@type":"CreativeWorkSeries","name":"The Hadal Cycle","url":url,"author":{"@id":base+"#frederick-samuel"}}
    if anchor=="about": obj["mainEntity"]={"@id":base+"#frederick-samuel"}
    crumbs={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":base},{"@type":"ListItem","position":2,"name":label,"item":url}]}
    meta=[f'<meta name="description" content="{esc(desc)}"/>',f'<link rel="canonical" href="{url}"/>','<meta name="robots" content="index,follow,max-image-preview:large"/>','<meta property="og:type" content="website"/>','<meta property="og:site_name" content="Frederick Samuel"/>','<meta name="twitter:card" content="summary_large_image"/>']
    for key,val in (("title",title),("description",desc),("image",image),("url",url)):
        meta.append(f'<meta property="og:{key}" content="{esc(val)}"/>')
        if key!="url": meta.append(f'<meta name="twitter:{key}" content="{esc(val)}"/>')
    for data in (obj,crumbs):
        meta.append('<script type="application/ld+json">'+json.dumps(data,ensure_ascii=False)+'</script>')
    if ga: meta.append(ga.group())
    meta.append('<style>.editorial-page .section-head h1{font:inherit;font-family:var(--serif,Georgia,serif);font-size:clamp(43px,6vw,88px);line-height:.96;font-weight:400;letter-spacing:-.035em;margin:0}.editorial-page .section-head h1 em{font-weight:400}.editorial-page .contact-intro h1{font-family:var(--serif,Georgia,serif);font-size:clamp(52px,7vw,100px);font-weight:400;line-height:.95;margin:24px 0}.editorial-page .section,.editorial-page .contact-section{min-height:60vh}.editorial-page .reveal{opacity:1!important;transform:none!important}.editorial-page .nav a[aria-current="page"],.editorial-page .mobile a[aria-current="page"]{text-decoration:underline;text-underline-offset:5px}</style>')
    page_head=re.sub(r'<title>.*?</title>',lambda _: '<title>'+esc(title)+'</title>',head,count=1,flags=re.S)
    page_head=page_head.replace('</head>',"\n".join(meta)+"\n</head>")
    page_body=body_open.replace('<body class="home">','<body class="home editorial-page">').replace('href="'+filename+'"','href="'+filename+'" aria-current="page"')
    page=page_head+"\n"+page_body+"<main>"+section+"</main>\n"+footer+"\n"+mobile+"\n</body></html>"
    (root/filename).write_text(page,encoding="utf-8")

# Link the series and other collections from each existing book, preserving all book URLs.
for p in (root/"books").glob("*.html"):
    s=p.read_text(encoding="utf-8")
    s=route_links(s,"../")
    s=s.replace(base+"#hadal",base+"hadal-cycle.html")
    p.write_text(s,encoding="utf-8")
agents=root/"for-agents.html"
agents.write_text(route_links(agents.read_text(encoding="utf-8")),encoding="utf-8")

# Keep existing sitemap records (including cover data), append editorial URLs once.
sitemap=root/"sitemap.xml"
s=sitemap.read_text(encoding="utf-8")
for filename,*_ in spec.values():
    loc=base+filename
    if "<loc>"+loc+"</loc>" not in s:
        s=s.replace("</urlset>","  <url><loc>"+loc+"</loc></url>\n</urlset>")
sitemap.write_text(s,encoding="utf-8")

# Narrow release qualification for the newly added editorial surfaces.
ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
urls=[el.text for el in ET.fromstring(s).findall("s:url/s:loc",ns)]
assert len(urls)==len(set(urls))==25, urls
assert not any("/career" in u or "/studio" in u for u in urls)
for anchor,(filename,label,desc,kind) in spec.items():
    p=root/filename
    text=p.read_text(encoding="utf-8")
    assert text.count('rel="canonical"')==1 and 'href="'+base+filename+'"' in text
    assert len(re.findall(r'<h1\b',text))==1 and 'name="robots" content="index,follow' in text
    assert 'href="'+filename+'"' in home and base+filename in urls
    for ref in re.findall(r'(?:src|href|action|srcset)="([^"]+)"',text):
        if ref.startswith(("https://","http://","#","mailto:","javascript:")): continue
        target=ref.split("#",1)[0].split("?",1)[0]
        if target and not (root/target).exists(): raise SystemExit("Broken editorial reference: "+filename+" "+ref)
    assert 'career-private-link' not in text.split('<body',1)[1]
print("EDITORIAL_PASS: five independently indexable pages, 25 unique public sitemap URLs")
