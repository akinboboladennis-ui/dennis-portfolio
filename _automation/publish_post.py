#!/usr/bin/env python3
"""Publish one blog post to dennisakinbobola.com (static site, GitHub Pages).

Usage:  python3 _automation/publish_post.py path/to/post.json [--dry-run]
Run from the repo root. It:
  1. builds blog/<slug>/index.html from the newest existing post (same header, footer, CSS, JS, Dennis AI widget)
  2. makes a branded cover image img/p-<slug>.webp + .jpg (1600x900)
  3. adds the post card at the top of /blog/, adds it to sitemap.xml and llms.txt, logs it in _automation/posted.json
  4. runs checks and exits non-zero if anything looks wrong
It does NOT commit or push: the caller does that after reviewing the checks.

post.json fields (all required unless marked optional):
  slug        kebab-case, e.g. "ghl-voice-ai-call-transfer"
  title       <title> / social title, <= 70 chars ideally
  desc        meta description, 140-160 chars
  h1          on-page headline
  lead        1-2 sentence intro under the H1
  chip        category label, e.g. "GHL Update", "Med Spas", "Automation"
  mins        read time in minutes (int)
  card        1-2 sentence teaser for the blog list
  cover_kicker  optional short line on the cover image, default "GoHighLevel update"
  body_html   article HTML: <p>, <h3>, <ul><li>, <b>, <a>. No <h1>/<h2>, no <script>, no images.
  faq         list of [question, answer] pairs (3-5), plain text
  sources     list of [title, url] pairs: the official HighLevel pages the post relies on
  related     optional list of [label, url] internal links, e.g. ["GoHighLevel for med spas", "/gohighlevel-for-med-spas/"]
  takeaways   list of 3 short plain-text bullet points shown in an "In short" box under the cover (required)
  link_from   list of 1-2 existing post slugs on a related topic, e.g. ["speed-to-lead"]. A "Related reading" link to the
              new post is added to each of them (builds topic clusters / internal authority). Required.
"""
import json, re, os, sys, glob, html, datetime, subprocess

ROOT = os.getcwd()
SITE = 'https://dennisakinbobola.com'
esc = lambda s: html.escape(s, quote=True)
TODAY = datetime.date.today()
TODAY_S = TODAY.isoformat()
MONTH = TODAY.strftime('%b %Y')
ROUTES = {"home": "/", "ai": "/ai-assistant/", "work": "/work/", "services": "/services/", "gallery": "/gallery/",
          "about": "/about/", "blog": "/blog/", "contact": "/contact/"}
ARROW = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M7 17 17 7M8 7h9v9"/></svg>'


def die(msg):
    print('ERROR:', msg)
    sys.exit(1)


def newest_post():
    b = open('blog/index.html').read()
    m = re.search(r'<div class="bgrid"><a href="(/blog/[^"]+/)"', b)
    if not m:
        die('could not find newest post card in blog/index.html')
    return m.group(1)


def cover(slug, kicker, title):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1600, 900
    im = Image.new('RGB', (W, H), (3, 7, 18))
    px = im.load()
    # blue glow bottom-right
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            d = ((x - W * 0.85) ** 2 + (y - H * 1.05) ** 2) ** 0.5
            t = max(0.0, 1 - d / 1100)
            c = (int(3 + 26 * t * t), int(7 + 70 * t * t), int(18 + 200 * t * t))
            px[x, y] = c
            if x + 1 < W: px[x + 1, y] = c
            if y + 1 < H: px[x, y + 1] = c
            if x + 1 < W and y + 1 < H: px[x + 1, y + 1] = c
    dr = ImageDraw.Draw(im)

    def font(names, size):
        for n in names:
            for p in glob.glob('/usr/share/fonts/**/' + n, recursive=True):
                try:
                    return ImageFont.truetype(p, size)
                except Exception:
                    pass
        return ImageFont.load_default()
    fb = lambda s: font(['InterDisplay-Bold.otf', 'Inter-Bold.otf', 'DejaVuSans-Bold.ttf'], s)
    fr = lambda s: font(['Inter-Medium.otf', 'Inter-Regular.otf', 'DejaVuSans.ttf'], s)
    # kicker pill
    k = kicker.upper()
    kf = fr(30)
    kw = dr.textlength(k, font=kf)
    dr.rounded_rectangle((110, 120, 110 + kw + 48, 180), 30, outline=(96, 165, 250), width=2)
    dr.text((134, 132), k, font=kf, fill=(147, 197, 253))
    # title, wrapped, shrink to fit 5 lines
    for size in (92, 84, 76, 68, 60):
        tf = fb(size)
        words, lines, cur = title.split(), [], ''
        for w in words:
            t = (cur + ' ' + w).strip()
            if dr.textlength(t, font=tf) > W - 260:
                lines.append(cur); cur = w
            else:
                cur = t
        lines.append(cur)
        if len(lines) <= 5:
            break
    y = 230
    for ln in lines:
        dr.text((110, y), ln, font=tf, fill=(248, 250, 252))
        y += int(size * 1.12)
    dr.text((110, H - 110), 'Dennis Akinbobola  ·  dennisakinbobola.com', font=fr(32), fill=(148, 163, 184))
    try:
        logo = Image.open('favicon.png').convert('RGBA').resize((64, 64))
        im.paste(logo, (W - 174, H - 126), logo)
    except Exception:
        pass
    im.save(f'img/p-{slug}.webp', 'WEBP', quality=86)
    im.save(f'img/p-{slug}.jpg', 'JPEG', quality=86)


def faq_html(faqs):
    out = '<h3>Frequently asked questions</h3><div class="faqbox rv">'
    for i, (q, a) in enumerate(faqs, 1):
        out += f'<div class="qa"><button><span class="i">{i:02d}</span><span>{esc(q)}</span><span class="pm">+</span></button><div class="a"><p>{esc(a)}</p></div></div>'
    return out + '</div>'


def strip_routes(s):
    """core.js rewrites href of any <a data-route> to the route's page. Keep data-route only where
    it maps correctly (href == route url, or a data-to/data-anchor the router knows)."""
    def fix(m):
        t = m.group(0)
        h = re.search(r'href="([^"]*)"', t); r = re.search(r' data-route="([^"]*)"', t)
        if not h or not r:
            return t
        if ' data-to=' in t or ' data-anchor=' in t:
            return t
        if h.group(1).split('#')[0] != ROUTES.get(r.group(1), '?'):
            t = re.sub(r' data-route="[^"]*"', '', t)
        return t
    return re.sub(r'<a [^>]*>', fix, s)


READ_CSS = ('<style id="rd-css">'
 '#dpx .vlines{display:none}'
 '#dpx .article .abody{max-width:680px}'
 '#dpx .article .abody p{margin-bottom:20px}'
 '#dpx .article .abody h3{line-height:1.25;margin:46px 0 14px;scroll-margin-top:110px}'
 '#dpx .article .abody li{line-height:1.65}'
 '#dpx .article .lead{font-size:19px;line-height:1.6;color:#b9c3e3;max-width:680px}'
 '#dpx .article .toc,#dpx .article .tkw{max-width:680px;margin:0 0 22px;box-sizing:border-box;padding:20px 24px;border:1px solid rgba(124,196,255,.22);border-radius:16px;background:rgba(13,24,58,.45)}'
 '#dpx .article .toc b,#dpx .article .tkw b{display:block;font-size:13px;letter-spacing:.12em;text-transform:uppercase;color:#7cc4ff;margin-bottom:10px}'
 '#dpx .article .toc ol{margin:0;padding-left:22px;list-style:decimal;display:flex;flex-direction:column;gap:6px;color:#8e9ac0}'
 '#dpx .article .toc a{color:#d3dbf5;text-decoration:none;font-size:16px;line-height:1.5}#dpx .article .toc a:hover{color:#7cc4ff}'
 '#dpx .article .tkw ul{margin:0;padding-left:20px;list-style:disc;display:flex;flex-direction:column;gap:8px}#dpx .article .tkw li{color:#eef2ff;font-size:17px;line-height:1.55}'
 '@media(max-width:760px){#dpx .article .abody p{font-size:17px;line-height:1.7}#dpx .article .abody h3{font-size:23px}'
 'body.rd-down .ai-launch,body.rd-down #dpx .totop,body.rd-down #dpx .wa-fab{opacity:0!important;pointer-events:none!important;transform:translateY(24px)!important}}'
 '</style>')
READ_JS = ('<script id="rd-js">(function(){var y=scrollY;addEventListener("scroll",function(){var n=scrollY;'
 'if(Math.abs(n-y)>8){document.body.classList.toggle("rd-down",n>y&&n>400);y=n}},{passive:true});'
 'document.addEventListener("click",function(e){var a=e.target.closest(".toc a");if(!a)return;e.preventDefault();e.stopPropagation();'
 'var t=document.getElementById(a.getAttribute("href").slice(1));if(t)t.scrollIntoView({behavior:"smooth",block:"start"})},true)})();</script>')

def _slug(t):
    return re.sub(r'[^a-z0-9]+', '-', html.unescape(re.sub(r'<[^>]+>', '', t)).lower()).strip('-')[:60]

def enhance(s, takeaways=None):
    """Reading aids for a blog post page: CSS, hide-widgets-on-scroll JS, table of contents, optional key takeaways."""
    if 'id="rd-css"' not in s:
        s = s.replace('</head>', READ_CSS + '</head>', 1)
    if 'id="rd-js"' not in s:
        s = s.replace('</body>', READ_JS + '</body>', 1)
    a0 = s.find('<div class="abody">')
    if a0 < 0:
        return s
    a1 = s.find('<h3>Frequently asked questions</h3>', a0)
    if a1 < 0: a1 = s.find('<h3>Sources</h3>', a0)
    if a1 < 0: a1 = s.find('</div>\n  ', a0)
    body = s[a0:a1]
    heads = []
    def addid(m):
        txt = m.group(2); hid = _slug(txt)
        heads.append((hid, txt))
        return f'<h3 id="{hid}">{txt}</h3>'
    body = re.sub(r'<h3( id="[^"]*")?>(.*?)</h3>', addid, body)
    s = s[:a0] + body + s[a1:]
    s = re.sub(r'<nav class="toc">.*?</nav>', '', s, flags=re.S)
    if takeaways:
        s = re.sub(r'<div class="tkw">.*?</div></div>', '', s, flags=re.S)
    extra = ''
    if takeaways:
        extra += '<div class="tkw"><b>In short</b><div><ul>' + ''.join(f'<li>{esc(t)}</li>' for t in takeaways) + '</ul></div></div>'
    words = len(re.sub(r'<[^>]+>', ' ', body).split())
    if len(heads) >= 4 and words >= 600:
        extra += '<nav class="toc"><b>In this article</b><ol>' + ''.join('<li><a href="#%s">%s</a></li>' % (h, re.sub(r'^\d+[.)]\s*', '', t)) for h, t in heads) + '</ol></nav>'
    if extra:
        a0 = s.find('<div class="abody">')
        s = s[:a0] + extra + s[a0:]
    return s


def build(p):
    for k in ['slug', 'title', 'desc', 'h1', 'lead', 'chip', 'mins', 'card', 'body_html', 'faq', 'sources', 'link_from', 'takeaways']:
        if not p.get(k):
            die('missing field ' + k)
    slug = p['slug']
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', slug):
        die('bad slug')
    if os.path.exists(f'blog/{slug}/index.html'):
        die('post already exists: ' + slug)
    if re.search(r'<(h1|h2|script|style|img|iframe)\b', p['body_html'], re.I):
        die('body_html contains a forbidden tag')
    if len(p['sources']) < 1:
        die('needs at least one source')
    words = len(re.sub(r'<[^>]+>', ' ', p['body_html']).split())
    if not 850 <= words <= 1300:
        die(f'body is {words} words; keep it between 900 and 1,200')
    if not any(u in p['body_html'] or u in json.dumps(p.get('related', [])) for u in
               ['/gohighlevel-for-med-spas/', '/gohighlevel-migration/', '/services/', '/ai-assistant/', '/work/']):
        die('link to at least one service page (/gohighlevel-for-med-spas/, /gohighlevel-migration/, /services/, /ai-assistant/ or a /work/ case study) in body_html or related')

    prev = newest_post()                       # e.g. /blog/chiropractor-missed-calls/
    prev_file = prev.strip('/') + '/index.html'
    T = open(prev_file).read()
    prev_slug = prev.strip('/').split('/')[-1]
    prev_h1 = html.unescape(re.search(r'<h1>(.*?)</h1>', T, re.S).group(1))
    prev_detail = re.search(r'DPX_CONFIG\.initial="([^"]*)"', T).group(1)
    prev_img = re.search(r'<div class="aimg">.*?data-img="([^"]+)"', T, re.S).group(1)

    url = f'{SITE}/blog/{slug}/'
    img = f'p-{slug}'
    s = T
    # ---- head
    s = re.sub(r'<title>.*?</title>', '<title>' + esc(p['title']) + '</title>', s, count=1, flags=re.S)
    for pat, val in [(r'<meta name="description" content="', p['desc']), (r'<meta property="og:description" content="', p['desc']),
                     (r'<meta name="twitter:description" content="', p['desc']), (r'<meta property="og:title" content="', p['title']),
                     (r'<meta property="og:image:alt" content="', p['title']), (r'<meta name="twitter:title" content="', p['title'])]:
        s = re.sub('(' + pat + ')[^"]*', lambda m: m.group(1) + esc(val), s, count=1)
    s = s.replace(f'{SITE}{prev}', url)
    s = s.replace(f'{SITE}/img/{prev_img}.jpg', f'{SITE}/img/{img}.jpg')
    # ---- JSON-LD
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
    g = json.loads(m.group(1))
    keep = [n for n in g['@graph'] if n.get('@type') in ('Person', 'ProfessionalService', 'WebSite')]
    words = len(re.sub(r'<[^>]+>', ' ', p['body_html']).split())
    keep += [
        {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": p['title'], "description": p['desc'],
         "isPartOf": {"@id": SITE + "/#website"}, "about": {"@id": SITE + "/#person"}, "inLanguage": "en", "dateModified": TODAY_S},
        {"@type": "BlogPosting", "@id": url + "#article", "headline": p['h1'], "description": p['desc'], "url": url,
         "image": f'{SITE}/img/{img}.jpg', "datePublished": TODAY_S, "dateModified": TODAY_S,
         "author": {"@id": SITE + "/#person"}, "publisher": {"@id": SITE + "/#person"},
         "mainEntityOfPage": {"@id": url + "#webpage"}, "articleSection": p['chip'], "wordCount": words, "inLanguage": "en",
         "citation": [u for _, u in p['sources']]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": SITE + "/blog/"},
            {"@type": "ListItem", "position": 3, "name": p['h1'], "item": url}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p['faq']]},
    ]
    g['@graph'] = keep
    s = s[:m.start(1)] + json.dumps(g, ensure_ascii=False) + s[m.end(1):]
    # ---- router + body
    detail = 'post-' + slug
    s = s.replace(f'DPX_CONFIG.initial="{prev_detail}"', f'DPX_CONFIG.initial="{detail}"')
    s = s.replace(f'data-detail="{prev_detail}"', f'data-detail="{detail}"', 1)
    a0 = s.find('<div class="article">') + len('<div class="article">')
    a1 = s.find('</div></div></section></div></div><footer>')
    if a0 < 30 or a1 < 0:
        die('template markers not found')
    T_art = s[a0:a1]
    back = re.search(r'<a href="/blog/" class="back".*?</a>', T_art, re.S).group(0)
    author = re.search(r'<div class="author">.*?</a></div>', T_art, re.S).group(0)
    aff = re.search(r'<div class="aff">.*?</small></div>', T_art, re.S)
    aff = aff.group(0) if aff else ''
    srcs = '<h3>Sources</h3><ul>' + ''.join(
        f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in p['sources']) + '</ul>'
    rel = ''.join(f'<a href="{esc(u)}" class="relcase"><span class="mute">Related</span><b>{esc(l)} →</b></a>' for l, u in p.get('related', []))
    cta = ('<div class="aff"><div><b>Want this set up in your account?</b><p>I build and test GoHighLevel automations, AI agents and integrations for service businesses. '
           'Book a free 30-minute audit and we\'ll look at where this fits in your setup.</p></div>'
           '<a class="btn btn-blue" href="/contact/#book" data-route="contact" data-anchor="book">Book a free audit call</a>'
           '<small>Prefer to message? <a href="#" data-wa>WhatsApp me</a>.</small></div>')
    inner = ('\n  ' + back +
             f'<div class="ameta"><span class="chip">{esc(p["chip"])}</span><span>{MONTH}</span><span class="mute">{int(p["mins"])} min read</span></div>'
             f'\n  <h1>{esc(p["h1"])}</h1><p class="lead">{esc(p["lead"])}</p>\n  '
             f'<div class="aimg"><div class="bw"><div class="bar"><i></i><i></i><i></i><span>dennisakinbobola.com</span></div><div class="scr">'
             f'<img src="/img/{img}.webp" loading="lazy" decoding="async" data-img="{img}" alt="{esc(p["h1"])}"></div></div></div>'
             '<div class="abody">' + p['body_html'] + rel + faq_html(p['faq']) + srcs + '</div>\n  ' + cta + '\n  ' + aff + '\n  ' + author + '\n  ' +
             f'<a href="{prev}" class="nextp"><span class="mute">Next article</span><b style="font-size:clamp(20px,2.2vw,28px);max-width:70%;text-align:right">{esc(prev_h1)} →</b></a>\n')
    s = s[:a0] + inner + s[a1:]
    s = strip_routes(s)
    s = enhance(s, p.get('takeaways'))
    return s, prev, detail, img


def register(p, img):
    slug = p['slug']
    # blog index card
    b = open('blog/index.html').read()
    card = (f'<a href="/blog/{slug}/" class="bcard rv feat"><div class="bimg"><img src="/img/{img}.webp" loading="lazy" decoding="async" data-img="{img}" alt=""></div>'
            f'<div class="bb"><div class="meta"><span>{esc(p["chip"])}</span><span class="mute">{int(p["mins"])} min read</span></div>'
            f'<h3>{esc(p["h1"])}</h3><p>{esc(p["card"])}</p><span class="rm">Read article {ARROW}</span></div></a>')
    b = re.sub(r'(<div class="bgrid"><a href="[^"]+" class="bcard rv) feat"', r'\1"', b, count=1)
    b = b.replace('<div class="bgrid">', '<div class="bgrid">' + card, 1)
    open('blog/index.html', 'w').write(b)
    # sitemap
    sm = open('sitemap.xml').read()
    sm = sm.replace('</urlset>', f'<url><loc>{SITE}/blog/{slug}/</loc><lastmod>{TODAY_S}</lastmod></url></urlset>')
    sm = re.sub(r'(<loc>https://dennisakinbobola.com/blog/</loc><lastmod>)[^<]*', r'\g<1>' + TODAY_S, sm)
    open('sitemap.xml', 'w').write(sm)
    # llms.txt
    l = open('llms.txt').read()
    line = f'- [{p["h1"]}]({SITE}/blog/{slug}/): {p["card"]}\n'
    l = l.replace('## Guides\n', '## Guides\n' + line, 1) if '## Guides\n' in l else l + '\n' + line
    open('llms.txt', 'w').write(l)
    # log
    lp = '_automation/posted.json'
    log = json.load(open(lp)) if os.path.exists(lp) else []
    log.append({"date": TODAY_S, "slug": slug, "title": p['h1'], "chip": p['chip'], "sources": [u for _, u in p['sources']],
                "topic_key": p.get('topic_key', '')})
    json.dump(log, open(lp, 'w'), indent=1)


def link_from(p):
    added = []
    for old in p.get('link_from', [])[:2]:
        f = f'blog/{old}/index.html'
        if not os.path.exists(f) or old == p['slug']:
            print('WARN: link_from post not found:', old); continue
        t = open(f).read()
        if f'href="/blog/{p["slug"]}/"' in t:
            continue
        link = f'<a href="/blog/{p["slug"]}/" class="relcase"><span class="mute">Related reading</span><b>{esc(p["h1"])} →</b></a>'
        i = t.find('<h3>Frequently asked questions</h3>')
        if i < 0:
            i = t.find('</div>\n  ', t.find('<div class="abody">'))
        if i < 0:
            print('WARN: no insertion point in', old); continue
        t = t[:i] + link + t[i:]
        open(f, 'w').write(t); added.append(old)
    return added


def checks(slug):
    f = f'blog/{slug}/index.html'
    s = open(f).read()
    errs = []
    if s.count('<h1>') != 1: errs.append('expected exactly one <h1>')
    if f'DPX_CONFIG.initial="post-{slug}"' not in s: errs.append('router initial not set')
    if f'data-detail="post-{slug}"' not in s: errs.append('data-detail not set')
    if f'<link rel="canonical" href="{SITE}/blog/{slug}/"' not in s and f'{SITE}/blog/{slug}/' not in s: errs.append('canonical missing')
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try: json.loads(m.group(1))
        except Exception as e: errs.append('bad JSON-LD: ' + str(e))
    if not os.path.exists(f'img/p-{slug}.webp'): errs.append('cover missing')
    if f'/blog/{slug}/' not in open('blog/index.html').read(): errs.append('card missing from blog index')
    if re.search(r'lorem|ipsum|\[TODO|TBD|XX%', s, re.I): errs.append('placeholder text found')
    return errs


if __name__ == '__main__':
    if len(sys.argv) < 2:
        die(__doc__)
    p = json.load(open(sys.argv[1]))
    page, prev, detail, img = build(p)
    if '--dry-run' in sys.argv:
        print('dry run OK; would write blog/%s/ (next article -> %s)' % (p['slug'], prev))
        sys.exit(0)
    os.makedirs(f'blog/{p["slug"]}', exist_ok=True)
    open(f'blog/{p["slug"]}/index.html', 'w').write(page)
    cover(p['slug'], p.get('cover_kicker', 'GoHighLevel update'), p['h1'])
    register(p, img)
    print('related links added in:', link_from(p))
    e = checks(p['slug'])
    if e:
        print('CHECKS FAILED:'); [print(' -', x) for x in e]; sys.exit(2)
    print('OK: built blog/%s/  (next article -> %s)' % (p['slug'], prev))
