"""Check the published HTML graph and the requested visible labels."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import json

ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/'dist'
BASE='/Torchbearer/'

class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.images=[]; self.ids=set(); self.text=[]
        self.hidden_depth=0; self.badge_count=0; self.work_ids=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ['script','style']: self.hidden_depth+=1
        if 'id' in a: self.ids.add(a['id'])
        if tag=='a' and 'href' in a: self.links.append(a['href'])
        if tag=='img' and 'src' in a: self.images.append(a['src'])
        if 'status' in a.get('class','').split():
            assert 'reviewed' in a.get('class','').split(), 'An unreviewed badge was rendered'
            self.badge_count+=1
        if tag=='article' and a.get('data-work-id'): self.work_ids.append(a['data-work-id'])
    def handle_endtag(self,tag):
        if tag in ['script','style']: self.hidden_depth-=1
    def handle_data(self,data):
        if not self.hidden_depth: self.text.append(data)

pages={}
for file in DIST.rglob('*.html'):
    parser=Page();parser.feed(file.read_text());pages[file.relative_to(DIST).as_posix()]=parser

def target_for(link,current):
    u=urlsplit(link)
    if u.scheme or u.netloc: return None,None
    if not u.path: dest=current
    elif u.path.startswith(BASE): dest=u.path[len(BASE):]
    elif u.path.startswith('/'): raise AssertionError(f'Outside site base: {link}')
    else: dest=(Path(current).parent/unquote(u.path)).as_posix()
    if not dest or dest.endswith('/'): dest+='index.html'
    return dest,u.fragment

local_links=0
for name,page in pages.items():
    visible=' '.join(page.text)
    for forbidden in ['Unverified','未核验','待同行核验','Authorship reflects','署名依据','没有优先署名权']:
        assert forbidden not in visible,(name,forbidden)
    for link in page.links+page.images:
        dest,fragment=target_for(link,name)
        if dest is None: continue
        assert (DIST/dest).is_file(),(name,'missing target',link,dest)
        if fragment and dest in pages: assert fragment in pages[dest].ids,(name,'missing anchor',link)
        local_links+=1

for lang,catalogue in [('en','catalogue/index.html'),('zh','zh/catalogue/index.html')]:
    page=pages[catalogue]
    assert len(page.work_ids)==108 and len(set(page.work_ids))==108,(lang,'catalogue count')
    assert page.badge_count==1,(lang,'human-reviewed badge count')
    assert '69.2' in ''.join(page.text),(lang,'featured score')
    assert 'n = 108' in ''.join(page.text),(lang,'distribution count')
    assert sum('TB-W214.png' in src for src in page.images)==2,(lang,'hero and catalogue figure')
    assert not any('TB-W004' in x or 'TB-W005' in x for x in page.work_ids)

assert '已人工审阅' in ''.join(pages['zh/work/TB-W101/index.html'].text)
assert 'Human-reviewed' in ''.join(pages['work/TB-W101/index.html'].text)
assert pages['zh/work/TB-W214/index.html'].badge_count==0
assert '往期目录收录内部评分不低于 50 分的研究。' in ''.join(pages['zh/catalogue/index.html'].text)
print(json.dumps({'htmlPages':len(pages),'localLinksAndImages':local_links,'publicWorks':108,'visibleLabels':'passed','internalLinks':'passed'},ensure_ascii=False,indent=2))
