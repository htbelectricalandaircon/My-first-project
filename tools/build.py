import base64, hashlib, html, json, os, re, struct, sys
from datetime import date
from urllib.parse import quote

OUT = sys.argv[1]
PHONE = "0403 116 368"
TEL = "tel:+61403116368"
EMAIL = "info@htbelectrical.com.au"
LICENCE = "376869C"
# Confirmed by the clients: standard hours 7am-7pm, emergency call-outs 24 hours.
# Days of the week are not yet confirmed, so no opening-hours schema is published.
HOURS = "7am–7pm"
SITE = "https://htbelectrical.com.au"
GOOGLE_PROFILE = "https://www.google.com/maps?cid=14435020169673931568"
# Google rating and review count shown on the site. These are typed in by hand: nothing syncs
# them from Google. Refresh them as described in README.md ("Updating the Google reviews"),
# copying the figures Google shows publicly, then set REVIEWS_CHECKED to the date you checked.
REVIEW_RATING = "5.0"
REVIEW_COUNT = 354
REVIEWS_CHECKED = "2026-12-20"
# HTB container created 22 Nov 2026 in the agency Google account. Blank it to remove GTM from every page.
GTM_ID = "GTM-NRD5MJCT"
# Add the verified Facebook page URL here to include it in the business schema.
FACEBOOK_URL = ""
GOOGLE_REVIEW = "https://g.page/htbelectrical/review?rc"
FORM_ACTION = "https://formsubmit.co/" + EMAIL
from landing_content import SERVICE_PAGES, SUBURB_PAGES
# Service pages whose factual claims still need the client's approval. Build with
# HTB_HOLD_PENDING=1 to leave them, and every link to them, out of the site, so the
# other fixes can be deployed first. The same switch holds back the new job photos
# (NEW_JOB_PHOTOS) until permissions are confirmed. A normal build includes both.
# Phase 2: the Electrical Installations and Renovation pages were rewritten to use only
# claims already published elsewhere on the site, so they are no longer held. Add a slug
# back here to hold a page again (suburb copy in landing_content.py also links to them).
PENDING_APPROVAL = set()
HOLD_PENDING = os.environ.get("HTB_HOLD_PENDING") == "1"
if HOLD_PENDING:
    SERVICE_PAGES = [sp for sp in SERVICE_PAGES if sp["slug"] not in PENDING_APPROVAL]
    _fallback = ["switchboard-upgrades", "ev-charger-installation", "lighting-installation",
                 "split-system-air-conditioning-installation", "emergency-electrician-sydney"]
    for _sp in SERVICE_PAGES:
        _rel = [r for r in _sp["related"] if r not in PENDING_APPROVAL]
        for r in _fallback:
            if len(_rel) >= len(_sp["related"]):
                break
            if r != _sp["slug"] and r not in _rel:
                _rel.append(r)
        _sp["related"] = _rel
for _sp in SUBURB_PAGES:
    _sp.setdefault("slug", _sp["name"].lower().replace(" ", "-"))
    _sp["file"] = f"electrician-{_sp['slug']}.html"
SVC_FILE = {sp["slug"]: sp["slug"] + ".html" for sp in SERVICE_PAGES}
SVC_BY_SLUG = {sp["slug"]: sp for sp in SERVICE_PAGES}
SUBURB_FILE = {sp["name"]: sp["file"] for sp in SUBURB_PAGES}
# Items on services.html that link to a section within the service page
ITEM_ANCHOR = {"Exhaust Fans": "#exhaust-fans"}
# Which service page each item on services.html links to
ITEM_PAGE = {
    "Renovation Electrical Work": "renovation-electrician",
    "Power Point Installation": "electrical-installations",
    "Cooktop & Oven Installation": "electrical-installations",
    "Smoke Alarm Installation": "electrical-installations",
    "Exhaust Fans": "ceiling-fan-installation",
    "Heated Towel Rail Installation": "renovation-electrician",
    "Electrical Repairs & Fault Finding": "emergency-electrician-sydney",
    "Switchboard Upgrades": "switchboard-upgrades",
    "Ceiling Fan Installation": "ceiling-fan-installation",
    "Downlight Installation": "lighting-installation",
    "Pendant Light Installation": "lighting-installation",
    "LED Strip Lighting": "lighting-installation",
    "EV Charger Installation": "ev-charger-installation",
    "Split System Installation": "split-system-air-conditioning-installation",
    "Air Conditioner Replacement": "split-system-air-conditioning-installation",
    "Ducted Air Conditioning Installation": "ducted-air-conditioning-installation",
    "Dedicated Power Circuits": "electrical-installations",
    "Servicing & Maintenance": "air-conditioning-service-repairs",
    "Air Conditioning Repairs": "air-conditioning-service-repairs",
}
if HOLD_PENDING:
    ITEM_PAGE = {k: v for k, v in ITEM_PAGE.items() if v not in PENDING_APPROVAL}
CHIP_ALIAS = {"Sydney": "Sydney CBD"}  # the Sydney CBD region lists the suburb as "Sydney"
def suburb_chip(name):
    f = SUBURB_FILE.get(name) or SUBURB_FILE.get(CHIP_ALIAS.get(name, ""))
    return f'<li class="link"><a href="{f}">{name}</a></li>' if f else f"<li>{name}</li>"

TODO = lambda s: f'<span class="todo">{s}</span>'

ICONS = """
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <symbol id="i-phone" viewBox="0 0 24 24"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></symbol>
  <symbol id="i-mail" viewBox="0 0 24 24"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/></symbol>
  <symbol id="i-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></symbol>
  <symbol id="i-check" viewBox="0 0 24 24"><path d="M20 6 9 17l-5-5"/></symbol>
  <symbol id="i-shield" viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></symbol>
  <symbol id="i-bolt" viewBox="0 0 24 24"><path d="M13 2 3 14h9l-1 8 10-12h-9z"/></symbol>
  <symbol id="i-star" viewBox="0 0 24 24"><path d="m12 2 3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21l1.2-6.8-5-4.9 6.9-1z"/></symbol>
  <symbol id="i-pin" viewBox="0 0 24 24"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0z"/><circle cx="12" cy="10" r="3"/></symbol>
  <symbol id="i-menu" viewBox="0 0 24 24"><path d="M3 6h18M3 12h18M3 18h18"/></symbol>
  <symbol id="i-user" viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1"/></symbol>
  <symbol id="i-home" viewBox="0 0 24 24"><path d="m3 10 9-7 9 7v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/></symbol>
  <symbol id="i-wrench" viewBox="0 0 24 24"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></symbol>
  <symbol id="i-board" viewBox="0 0 24 24"><rect x="4" y="2" width="16" height="20" rx="2"/><path d="M8 6v5M12 6v5M16 6v5M8 15h8M8 18h8"/></symbol>
  <symbol id="i-aircon" viewBox="0 0 24 24"><rect x="2" y="4" width="20" height="9" rx="2"/><path d="M6 9.5h12M7 16.5c0 1.5 1 2 1 3.5M12 16v4M17 16.5c0 1.5-1 2-1 3.5"/></symbol>
  <symbol id="i-snow" viewBox="0 0 24 24"><path d="M12 2v20M4.9 7l14.2 10M4.9 17 19.1 7M9 4l3 3 3-3M9 20l3-3 3 3"/></symbol>
  <symbol id="i-ev" viewBox="0 0 24 24"><path d="M4 21V5a2 2 0 0 1 2-2h7a2 2 0 0 1 2 2v16M2 21h15M15 9h2a2 2 0 0 1 2 2v4a1.5 1.5 0 0 0 3 0V8l-3-3"/><path d="m10.5 7-2.5 4.5h3L8.5 16"/></symbol>
  <symbol id="i-outlet" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8.5 8.5 10 11M15.5 8.5 14 11M12 14v3"/></symbol>
  <symbol id="i-bulb" viewBox="0 0 24 24"><path d="M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.7c.6.5 1 1.2 1 2v.3h6v-.3c0-.8.4-1.5 1-2A7 7 0 0 0 12 2z"/></symbol>
  <symbol id="i-fan" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="1.5"/><path d="M12 10.5C12 7.5 13 5 15 5s2 3-1.5 5.5M13.5 12c3 0 5.5 1 5.5 3s-3 2-5.5-1.5M12 13.5c0 3-1 5.5-3 5.5s-2-3 1.5-5.5M10.5 12C7.5 12 5 11 5 9s3-2 5.5 1.5"/></symbol>
  <symbol id="i-ceilingfan" viewBox="0 0 24 24"><path d="M12 2v6M12 8a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM10 10H3l1.5 2H10M14 10h7l-1.5 2H14M12 12v4"/><circle cx="12" cy="18" r="2"/></symbol>
  <symbol id="i-network" viewBox="0 0 24 24"><rect x="9" y="2" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="16" y="16" width="6" height="6" rx="1"/><path d="M12 8v4M5 16v-4h14v4"/></symbol>
  <symbol id="i-tv" viewBox="0 0 24 24"><rect x="2" y="4" width="20" height="13" rx="2"/><path d="M8 21h8M12 17v4"/></symbol>
  <symbol id="i-antenna" viewBox="0 0 24 24"><circle cx="12" cy="9" r="2"/><path d="M12 11v11M8 22h8M8.2 5.2a5.5 5.5 0 0 0 0 7.6M15.8 5.2a5.5 5.5 0 0 1 0 7.6M5.3 2.3a9.5 9.5 0 0 0 0 13.4M18.7 2.3a9.5 9.5 0 0 1 0 13.4"/></symbol>
  <symbol id="i-swap" viewBox="0 0 24 24"><path d="M17 3l4 4-4 4M3 7h18M7 21l-4-4 4-4M21 17H3"/></symbol>
  <symbol id="i-plug" viewBox="0 0 24 24"><path d="M9 2v6M15 2v6M6 8h12v4a6 6 0 0 1-12 0zM12 18v4"/></symbol>
  <symbol id="i-downlight" viewBox="0 0 24 24"><path d="M3 5h18M7 5a5 5 0 0 0 10 0M12 14v2M7.5 13l-1.5 2M16.5 13l1.5 2M12 19v2M5 19l-1.5 1.5M19 19l1.5 1.5"/></symbol>
  <symbol id="i-pendant" viewBox="0 0 24 24"><path d="M12 2v6M8 8h8l3 7H5zM10 18a2 2 0 0 0 4 0"/></symbol>
  <symbol id="i-smoke" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/><path d="M12 3v2M12 19v2"/></symbol>
  <symbol id="i-cooktop" viewBox="0 0 24 24"><rect x="2" y="3" width="20" height="18" rx="2"/><circle cx="8" cy="8" r="2"/><circle cx="16" cy="8" r="2"/><path d="M2 13h20M7 17h10"/></symbol>
  <symbol id="i-doorbell" viewBox="0 0 24 24"><rect x="6" y="2" width="12" height="20" rx="3"/><circle cx="12" cy="8" r="2"/><circle cx="12" cy="16" r="2.5"/></symbol>
  <symbol id="i-camera" viewBox="0 0 24 24"><path d="M3 7h13l5 3-2 4H3z"/><circle cx="16" cy="10.5" r="1.2"/><path d="M7 14v4H3M7 18h4"/></symbol>
  <symbol id="i-duct" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="8" rx="1"/><path d="M6 8h12M7 15l-1 4M12 15v4M17 15l1 4"/></symbol>
  <symbol id="i-towelrail" viewBox="0 0 24 24"><path d="M6 3v18M18 3v18M6 7h12M6 11h12M6 15h12M6 19h12"/></symbol>
  <symbol id="i-family" viewBox="0 0 24 24"><circle cx="8" cy="7" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M2 21v-1a6 6 0 0 1 12 0v1M14 21v-.5a4 4 0 0 1 8 0v.5"/></symbol>
</svg>"""

def ico(name, cls="ico"):
    return f'<svg class="{cls}" aria-hidden="true"><use href="#i-{name}"/></svg>'

NAV = [("index.html", "Home"), ("services.html", "Services"), ("about.html", "About"),
       ("locations.html", "Locations"), ("contact.html", "Contact")]

SERVICE_OPTIONS = [
    ("Electrical", ["Electrical installation", "Renovation electrical work", "Electrical repairs & fault finding", "Switchboard upgrade", "Ceiling fan installation", "Downlight installation", "Pendant light installation", "Smoke alarm installation", "Cooktop & oven installation", "Smart doorbell installation", "Security camera installation",
                    "Power point installation", "LED strip lighting", "Exhaust fan installation", "Heated towel rail installation",
                    "EV charger installation", "Network cabling", "TV wall mounting", "TV antenna"]),
    ("Air conditioning", ["Split system air conditioning installation", "Ducted air conditioning installation", "Air conditioner replacement",
                          "Air conditioning service & maintenance", "Air conditioning repairs"]),
]

NOINDEX = {"thanks.html", "404.html"}

def img_size(name):
    """Real pixel size of a JPEG or PNG in images/, so width/height attributes always match the file."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images", name), "rb") as f:
        d = f.read()
    if d[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", d[16:24])
    i = 2
    while i < len(d) - 9:
        if d[i] != 0xFF or d[i + 1] == 0xFF:
            i += 1
        elif d[i + 1] in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", d[i + 5:i + 9])
            return w, h
        else:
            i += 2 + struct.unpack(">H", d[i + 2:i + 4])[0]
    raise ValueError("Could not read image size: " + name)

def img_dims(name):
    w, h = img_size(name)
    return f'width="{w}" height="{h}"'

BUSINESS_REF = {"@type": ["Electrician", "HVACBusiness"], "@id": SITE + "/#business",
                "name": "HTB Electrical & Air Conditioning Pty Ltd", "url": SITE + "/", "telephone": "+61403116368",
                "address": {"@type": "PostalAddress", "addressLocality": "North Sydney", "addressRegion": "NSW",
                            "postalCode": "2060", "addressCountry": "AU"}}

GTM_HEAD = "" if not GTM_ID else f"""
  <script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);}})(window,document,'script','dataLayer','{GTM_ID}');</script>"""
GTM_BODY = "" if not GTM_ID else f"""
  <noscript><iframe src="https://www.googletagmanager.com/ns.html?id={GTM_ID}" height="0" width="0" style="display:none;visibility:hidden" title="Google Tag Manager"></iframe></noscript>"""

# Browser security rules, sent as <meta> tags because GitHub Pages cannot send custom headers.
# Only this site, Google Tag Manager and Analytics, the Google map and FormSubmit are allowed.
# The two small inline scripts are allowed by fingerprint (sha256), so any other inline script is
# refused. The fingerprints are worked out here at build time.
# Before adding a new tag in Google Tag Manager (Google Ads, Meta pixel, chat and so on), add its
# address here, rebuild and test it. Otherwise browsers will block it.
HTTPS_JS = ("if(location.protocol==='http:'&&location.hostname==='htbelectrical.com.au')"
            "location.replace('https:'+location.href.slice(5));")

def _sha(js):
    return "'sha256-" + base64.b64encode(hashlib.sha256(js.encode("utf-8")).digest()).decode() + "'"

_inline = [HTTPS_JS] + re.findall(r"<script>(.*?)</script>", GTM_HEAD, re.S)
_google = "https://*.googletagmanager.com https://*.google-analytics.com"
CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self' https://*.googletagmanager.com " + " ".join(_sha(js) for js in _inline),
    "style-src 'self' 'unsafe-inline'",
    f"img-src 'self' data: {_google} https://*.g.doubleclick.net https://www.google.com https://www.google.com.au",
    f"connect-src 'self' {_google} https://*.analytics.google.com https://*.g.doubleclick.net https://www.google.com https://www.google.com.au",
    "frame-src https://www.googletagmanager.com https://maps.google.com https://www.google.com",
    "form-action 'self' https://formsubmit.co",
    "base-uri 'self'",
    "object-src 'none'",
    "upgrade-insecure-requests",
])
SECURITY_HEAD = f"""
  <meta http-equiv="Content-Security-Policy" content="{CSP}">
  <meta name="referrer" content="strict-origin-when-cross-origin">
  <script>{HTTPS_JS}</script>"""

def page_url(filename):
    return SITE + "/" if filename == "index.html" else f"{SITE}/{filename}"

def business_schema():
    services = [name for _, _, _, items in [(None, None, None, i) for *_, i in SERVICES] for _, name, _, _ in items]
    data = {
        "@type": ["Electrician", "HVACBusiness"],
        "@id": SITE + "/#business",
        "name": "HTB Electrical & Air Conditioning Pty Ltd",
        "alternateName": "HTB Electrical",
        "url": SITE + "/",
        "logo": SITE + "/images/logo.png",
        "image": [SITE + "/images/hero.jpg", SITE + "/images/welcome-tony.jpg"],
        "telephone": "+61403116368",
        "email": EMAIL,
        "priceRange": "$$",
        "founder": {"@type": "Person", "name": "Tony"},
        "address": {"@type": "PostalAddress", "addressLocality": "North Sydney",
                    "addressRegion": "NSW", "postalCode": "2060", "addressCountry": "AU"},
        "geo": {"@type": "GeoCoordinates", "latitude": -33.8390, "longitude": 151.2072},
        "hasMap": GOOGLE_PROFILE,
        # Standard hours as confirmed by Tracey on 7 Dec 2026 and set on the Google Business Profile on
        # 8 Dec (every day; the profile already listed all seven days). Emergency call-outs (24 hours)
        # are a separate emergency contact point, available 24 hours, not opening hours.
        "contactPoint": {"@type": "ContactPoint", "contactType": "emergency", "telephone": "+61403116368",
                         "hoursAvailable": {"@type": "OpeningHoursSpecification",
                                            "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday",
                                                          "Friday", "Saturday", "Sunday"],
                                            "opens": "00:00", "closes": "23:59"}},
        "openingHoursSpecification": [{"@type": "OpeningHoursSpecification",
                                       "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday",
                                                     "Friday", "Saturday", "Sunday"],
                                       "opens": "07:00", "closes": "19:00"}],
        "sameAs": [u for u in (GOOGLE_PROFILE, FACEBOOK_URL) if u],
        "areaServed": [{"@type": "City", "name": "Sydney"}] +
                      [{"@type": "Place", "name": f"{sub} NSW"} for _, subs in REGIONS for sub in subs],
        "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Electrical and air conditioning services",
                            "itemListElement": [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": n}}
                                                for n in dict.fromkeys(services)]},
        "identifier": [{"@type": "PropertyValue", "name": "ABN", "value": "54 168 092 466"},
                       {"@type": "PropertyValue", "name": "NSW Contractor Licence (Electrician)", "value": LICENCE}],
    }
    website = {"@type": "WebSite", "@id": SITE + "/#website", "url": SITE + "/",
               "name": "HTB Electrical & Air Conditioning", "publisher": {"@id": SITE + "/#business"}}
    graph = {"@context": "https://schema.org", "@graph": [data, website]}
    return json.dumps(graph, ensure_ascii=False, indent=1).replace("</", "<\\/")

def head_seo(filename, title, description):
    url = page_url(filename)
    out = []
    if filename in NOINDEX:
        out.append('  <meta name="robots" content="noindex">')
    else:
        out.append(f'  <link rel="canonical" href="{url}">')
    out += [
        '  <meta property="og:type" content="website">',
        '  <meta property="og:site_name" content="HTB Electrical &amp; Air Conditioning">',
        f'  <meta property="og:title" content="{title}">',
        f'  <meta property="og:description" content="{html.escape(description)}">',
        f'  <meta property="og:url" content="{url}">',
        f'  <meta property="og:image" content="{SITE}/images/hero.jpg">',
        '  <meta property="og:locale" content="en_AU">',
        '  <meta name="twitter:card" content="summary_large_image">',
        '  <meta name="geo.region" content="AU-NSW">',
        '  <meta name="geo.placename" content="North Sydney">',
    ]
    if filename == "index.html":
        out.append('  <script type="application/ld+json">\n' + business_schema() + '\n  </script>')
    return "\n".join(out)

# Pages left untouched until the 13 January 2027 organic review, so they can be compared fairly.
REVIEW_CONTROLS = {"lighting-installation.html", "electrician-manly.html", "electrician-dee-why.html"}

def quiet_snippets(out):
    """Stop Google building a page's search description from the notice, contact bar or
    call-to-action. The text stays visible to visitors."""
    for cls in ("holiday-notice", "topbar", "cta"):
        out = out.replace(f'<div class="{cls}"', f'<div class="{cls}" data-nosnippet')
    return out

def page(filename, title, description, body, active=None, extra_head=""):
    foot_services = "\n".join(f'            <li><a href="{sp["slug"]}.html">{sp["name"]}</a></li>' for sp in SERVICE_PAGES)
    foot_areas = "\n".join(f'            <li><a href="{sp["file"]}">Electrician {sp["name"]}</a></li>' for sp in SUBURB_PAGES)
    links = "\n".join(
        f'        <li><a href="{"/" if href == "index.html" else href}"{" class=\"active\"" if href == active else ""}>{label}</a></li>'
        for href, label in NAV)
    photo = re.search(r"--photo:url\(images/([^)]+)\)", body)
    hero = "hero.jpg" if filename == "index.html" else (photo[1] if photo else None)
    preload = f'\n  <link rel="preload" as="image" href="images/{hero}" fetchpriority="high">' if hero else ""
    return f"""<!DOCTYPE html>
<html lang="en-AU">
<head>
  <meta charset="UTF-8">{SECURITY_HEAD}
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="description" content="{html.escape(description)}">
{head_seo(filename, title, description)}{extra_head}{GTM_HEAD}{preload}
  <link rel="icon" type="image/png" href="images/icon.png">
  <link rel="apple-touch-icon" href="images/icon.png">
  <link rel="stylesheet" href="styles.css">
</head>
<body>{GTM_BODY}
  <a class="skip-link" href="#main">Skip to main content</a>
{ICONS}

  <div class="holiday-notice" data-show-from="2026-12-16" data-show-to="2026-12-30" hidden>
    <div class="container"><strong>Christmas break:</strong> we're closed for on-site work from 23 to 30 December. Calls, messages and online enquiries are still answered, and work resumes on 31 December. <a href="contact.html">Contact us</a></div>
  </div>
  <div class="topbar">
    <div class="ticker">
      <div class="ticker-track">
        <div class="ticker-group">
          <span>{ico("clock")}<strong data-closure-text="Christmas break 23 to 30 Dec · enquiries still answered">Open 7am–7pm · 24/7 emergency call-outs</strong></span>
          <a href="mailto:{EMAIL}">{ico("mail")}{EMAIL}</a>
          <a href="{TEL}">{ico("phone")}<strong>{PHONE}</strong></a>
        </div>
        <div class="ticker-group" aria-hidden="true">
          <span>{ico("clock")}<strong data-closure-text="Christmas break 23 to 30 Dec · enquiries still answered">Open 7am–7pm · 24/7 emergency call-outs</strong></span>
          <a tabindex="-1" href="mailto:{EMAIL}">{ico("mail")}{EMAIL}</a>
          <a tabindex="-1" href="{TEL}">{ico("phone")}<strong>{PHONE}</strong></a>
        </div>
      </div>
    </div>
  </div>

  <header>
    <div class="container nav">
      <a href="/" class="brand"><img src="images/logo.png" alt="HTB Electrical &amp; Air Conditioning Pty Ltd" width="600" height="305"></a>
      <button class="menu-btn" id="menu-btn" aria-label="Open menu" aria-expanded="false" aria-controls="nav-links">{ico("menu")}</button>
      <ul class="nav-links" id="nav-links">
{links}
        <li><a href="quote.html" class="btn btn-red btn-sm">Get a Quote</a></li>
      </ul>
    </div>
  </header>

  <main id="main">
{body}
  </main>

  <footer>
    <div class="container">
      <div class="foot-grid">
        <div>
          <h3>HTB Electrical &amp; Air Conditioning Pty Ltd</h3>
          <p class="tag">North Sydney Electrical &amp; Air Conditioning Technicians</p>
          <ul style="margin-top:14px">
            <li>ABN: 54 168 092 466</li>
            <li>Electrical Contractor Licence No: {LICENCE}</li>
          </ul>
        </div>
        <div>
          <h3>Services</h3>
          <ul>
{foot_services}
            <li><a href="services.html">All services</a></li>
          </ul>
        </div>
        <div>
          <h3>Areas</h3>
          <ul>
{foot_areas}
            <li><a href="locations.html">All areas we service</a></li>
          </ul>
        </div>
        <div>
          <h3>Contact</h3>
          <ul>
            <li><a class="line" href="{TEL}">{ico("phone")}{PHONE}</a></li>
            <li><a class="line" href="mailto:{EMAIL}">{ico("mail")}{EMAIL}</a></li>
            <li class="line">{ico("clock")}<span data-closure-text="Christmas break 23 to 30 Dec · enquiries still answered">Open 7am–7pm · 24/7 emergency call-outs</span></li>
            <li class="line">{ico("pin")}North Sydney NSW</li>
            <li><a href="quote.html">Get a Quote or Booking</a></li>
            <li><a href="{GOOGLE_REVIEW}" target="_blank" rel="noopener">Review us on Google</a></li>
          </ul>
        </div>
      </div>
      <div class="foot-bottom">&copy; <span id="year">2026</span> HTB Electrical &amp; Air Conditioning Pty Ltd. All rights reserved. &middot; <a href="privacy.html">Privacy</a></div>
    </div>
  </footer>

  <a href="{TEL}" class="btn btn-red call-float" id="call-float">{ico("phone")}Call Now – {PHONE}</a>

  <script src="site.js"></script>
</body>
</html>
"""

def service_select(required=True):
    groups = "".join(
        f'<optgroup label="{g}">' + "".join(f"<option>{html.escape(o)}</option>" for o in opts) + "</optgroup>"
        for g, opts in SERVICE_OPTIONS)
    return f"""<select id="{{p}}-service" name="service"{" required" if required else ""}>
                  <option value="">Select a service…</option>
                  {groups}
                  <option>Other</option>
                </select>"""

def hidden_fields(subject):
    return f"""<input type="hidden" name="_subject" value="{subject}">
            <input type="hidden" name="_next" value="{SITE}/thanks.html">
            <input type="hidden" name="_template" value="table">
            <input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-label="Leave this field empty">"""

def short_form(p, heading, hint, subject, card_cls="form-card"):
    return f"""<form class="{card_cls}" action="{FORM_ACTION}" method="POST" enctype="multipart/form-data">
            {hidden_fields(subject)}
            <h2>{heading}</h2>
            <p class="hint">{hint}</p>
            <div class="field">
              <label for="{p}-name">Full name</label>
              <input id="{p}-name" name="name" type="text" autocomplete="name" required>
            </div>
            <div class="form-row">
              <div class="field">
                <label for="{p}-phone">Phone</label>
                <input id="{p}-phone" name="phone" type="tel" autocomplete="tel" required>
              </div>
              <div class="field">
                <label for="{p}-email">Email</label>
                <input id="{p}-email" name="email" type="email" autocomplete="email" required>
              </div>
            </div>
            <div class="field">
              <label for="{p}-address">Suburb or address</label>
              <input id="{p}-address" name="address" type="text" autocomplete="street-address" required>
            </div>
            <div class="field">
              <label for="{p}-service">Service needed</label>
              {service_select().replace("{p}", p)}
            </div>
            <div class="field">
              <label for="{p}-message">How can we help?</label>
              <textarea id="{p}-message" name="message" placeholder="Briefly describe the work you need…" style="min-height:80px"></textarea>
            </div>
            <div class="field">
              <label for="{p}-file">Attachment <span class="opt">(optional)</span></label>
              <input id="{p}-file" name="attachment" type="file" accept="image/*,.pdf">
              <p class="help">Attach a photo or document of the job (max 5 MB).</p>
            </div>
            <button type="submit" class="btn btn-red btn-block">Submit</button>
            <p class="form-privacy">We'll only use your details to reply to your enquiry. See our <a href="privacy.html">privacy notice</a>.</p>
          </form>"""

def breadcrumb(*trail):
    parts = [f'<a href="{"/" if f == "index.html" else f}">{n}</a>' for n, f in trail[:-1]] + [f'<span aria-current="page">{trail[-1][0]}</span>']
    return f'\n        <nav class="crumbs" aria-label="Breadcrumb">{" › ".join(parts)}</nav>'

def page_hero(title, sub, extra="", photo=None):
    style = f' style="--photo:url(images/{photo})"' if photo else ""
    cls = "page-hero has-photo" if photo else "page-hero"
    return f"""    <section class="{cls}"{style}>
      <div class="container">
        <h1>{title}</h1>
        <p>{sub}</p>{extra}
      </div>
    </section>"""

CTA = f"""    <div class="cta">
      <div class="container">
        <h2>Need an electrician or air conditioning technician?</h2>
        <p data-closure-text="Closed for on-site work 23 to 30 December. Enquiries are still answered.">Open 7am–7pm, with emergency call-outs available 24 hours.</p>
        <div class="actions">
          <a href="{TEL}" class="btn btn-white">{ico("phone")}Call {PHONE}</a>
          <a href="quote.html" class="btn btn-outline">Get a Free Quote</a>
        </div>
      </div>
    </div>"""

# ---------- Services data ----------
SERVICES = [
    ("electrical", "bolt", "Electrical Services",
     "Safe, reliable electrical work for homes and businesses – from new installations and renovations to repairs.",
     [("home", "Renovation Electrical Work", "Renovation electrical work",
       "Planning, rough-in and fit-off for kitchen, bathroom and whole-home renovations, including new circuits and lighting."),
      ("outlet", "Power Point Installation", "Power point installation",
       "New and additional power points, USB outlets, outdoor power points and relocations."),
      ("ev", "EV Charger Installation", "EV charger installation",
       "Home and business electric vehicle charger installation, including any wiring or switchboard work needed."),
      ("wrench", "Electrical Repairs & Fault Finding", "Electrical repairs & fault finding",
       "Power outages, tripping safety switches, faulty wiring, flickering lights – we find the fault and fix it safely."),
      ("board", "Switchboard Upgrades", "Switchboard upgrade",
       "Replace old fuse boards with modern switchboards, circuit breakers and safety switches to protect your family."),
      ("ceilingfan", "Ceiling Fan Installation", "Ceiling fan installation",
       "Supply and installation of ceiling fans and ceiling lights, including new wiring and wall controls."),
      ("downlight", "Downlight Installation", "Downlight installation",
       "New LED downlights and replacement of old halogen downlights with energy-efficient LEDs."),
      ("pendant", "Pendant Light Installation", "Pendant light installation",
       "Installation of pendant lights over kitchen benches, dining tables and entryways."),
      ("smoke", "Smoke Alarm Installation", "Smoke alarm installation",
       "Installation and replacement of smoke alarms to keep your home safe and compliant."),
      ("cooktop", "Cooktop & Oven Installation", "Cooktop & oven installation",
       "Electrical connection and installation of cooktops and ovens, including new circuits if required."),
      ("doorbell", "Smart Doorbell Installation", "Smart doorbell installation",
       "Installation of smart video doorbells, so you can see and talk to visitors from your phone."),
      ("camera", "Security Camera Installation", "Security camera installation",
       "Installation of security cameras to help protect your home or business."),
      ("bulb", "LED Strip Lighting", "LED strip lighting",
       "Feature and under-cabinet LED strip lighting for kitchens, living areas, stairs and shops."),
      ("fan", "Exhaust Fans", "Exhaust fan installation",
       "Bathroom, kitchen and laundry exhaust fans – new installations and replacements."),
      ("towelrail", "Heated Towel Rail Installation", "Heated towel rail installation",
       "Supply and installation of heated towel rails, including the wiring and switch, for warm, dry towels every day."),
      ("network", "Network Cabling", "Network cabling",
       "Data points and network cabling for reliable internet in homes and offices."),
      ("tv", "TV Wall Mounting", "TV wall mounting",
       "Secure TV wall mounting with neat, concealed cabling and power points behind the TV."),
      ("antenna", "TV Antennas", "TV antenna",
       "TV antenna installation, repairs and extra TV points.")]),
    ("ac-installation", "aircon", "Air Conditioning Installation",
     "Stay cool in summer and warm in winter with a professionally installed split system or ducted system.",
     [("aircon", "Split System Installation", "Split system air conditioning installation",
       "Supply and installation of split system air conditioners for bedrooms, living areas and offices."),
      ("duct", "Ducted Air Conditioning Installation", "Ducted air conditioning installation",
       "Supply and installation of ducted air conditioning systems for whole-home comfort, with discreet vents in every room."),
      ("swap", "Air Conditioner Replacement", "Air conditioner replacement",
       "Remove your old or broken unit and install a new, energy-efficient system."),
      ("plug", "Dedicated Power Circuits", "Split system air conditioning installation",
       "As licensed electricians, we also install the power circuit for your new air conditioner – no need for a separate electrician.")]),
    ("ac-service", "snow", "Air Conditioning Service, Maintenance & Repairs",
     "Keep your air conditioner running efficiently and fix problems fast.",
     [("snow", "Servicing & Maintenance", "Air conditioning service & maintenance",
       "Cleaning of filters and coils and a full check of your system, so it runs efficiently and lasts longer."),
      ("wrench", "Air Conditioning Repairs", "Air conditioning repairs",
       "Not cooling or heating, leaking water, strange noises or error codes – we diagnose and repair the problem.")]),
]

# ---------- Locations data ----------
REGIONS = [
    ("Sydney CBD", ["Sydney", "The Rocks", "Barangaroo", "Millers Point", "Dawes Point", "Haymarket", "Pyrmont",
                  "Ultimo", "Darlinghurst", "Woolloomooloo", "Chippendale"]),
    ("Lower North Shore", ["Chatswood", "Waverton", "Roseville", "Northbridge", "North Sydney", "Neutral Bay", "Naremburn",
                         "Milsons Point", "Middle Cove", "McMahons Point", "Cammeray", "Crows Nest", "Mosman", "Kirribilli",
                         "Cremorne", "Cremorne Point", "Lavender Bay", "Wollstonecraft", "St Leonards", "Greenwich", "Lane Cove",
                         "Artarmon", "Willoughby", "Castlecrag", "Castle Cove", "Longueville", "Riverview", "Northwood",
                         "Beauty Point", "Balmoral"]),
    ("Northern Beaches", ["North Manly", "North Balgowlah", "Queenscliff", "Freshwater", "Elanora Heights", "Clontarf",
                        "Manly", "Fairlight", "Balgowlah", "Balgowlah Heights", "Seaforth", "Dee Why", "Brookvale", "Curl Curl",
                        "Narraweena", "Collaroy", "Narrabeen", "Mona Vale", "Newport", "Avalon Beach", "Frenchs Forest",
                        "Forestville", "Belrose"]),
    ("Ryde District", ["North Ryde", "Melrose Park", "Marsfield", "Putney", "Tennyson Point", "Gladesville", "Eastwood",
                     "East Ryde", "Ryde", "Meadowbank", "West Ryde", "Denistone", "Denistone East", "Macquarie Park",
                     "Top Ryde", "Boronia Park", "Hunters Hill", "Woolwich"]),
    ("Inner West", ["Marrickville", "Lilyfield", "Haberfield", "Summer Hill", "Sydenham", "Tempe", "Leichhardt",
                  "Balmain", "Rozelle", "Annandale", "Glebe", "Newtown", "Enmore", "Stanmore", "Petersham", "Dulwich Hill",
                  "Ashfield", "Five Dock", "Drummoyne", "Concord"]),
    ("Hills District", ["North Epping", "Box Hill", "Winston Hills", "Norwest", "Kenthurst", "Bella Vista", "Castle Hill",
                      "Baulkham Hills", "Kellyville", "Rouse Hill", "Cherrybrook", "Dural", "Glenhaven", "Carlingford",
                      "Epping"]),
    ("Eastern Suburbs", ["Woollahra", "Watsons Bay", "Vaucluse", "Surry Hills", "South Coogee", "Rushcutters Bay", "Queens Park",
                       "Port Botany", "Potts Point", "Phillip Bay", "Bondi", "Bondi Beach", "Bondi Junction", "Bronte",
                       "Tamarama", "Coogee", "Clovelly", "Randwick", "Paddington", "Double Bay", "Bellevue Hill", "Rose Bay",
                       "Edgecliff", "Darling Point", "Point Piper", "Elizabeth Bay", "Kensington", "Maroubra"]),
]

# ---------- Recent work gallery ----------
# Job photos supplied by the client on 21 Nov 2026. Captions describe only what each photo shows.
# They are held back (with the pending pages) until staff and customer permissions are confirmed.
NEW_JOB_PHOTOS = [
    ("job-pendant-light.jpg", "Pendant light fitting", "HTB electrician fitting a two-arm pendant light above a dining table"),
    ("job-ceiling-cabling.jpg", "Running cabling along a ceiling", "HTB electrician running cabling along exposed ceiling joists"),
    ("job-power-point.jpg", "Fitting a power point", "HTB electrician fitting a power point high on a wall"),
    ("job-deck-downlight.jpg", "LED downlight on a covered deck", "HTB electrician on a ladder fitting a square LED downlight to a covered deck ceiling"),
    ("job-ceiling-fan-living.jpg", "Ceiling fan in a living room", "HTB electrician on a ladder fitting a timber-blade ceiling fan in a living room"),
    ("job-ceiling-fan-bedroom.jpg", "Ceiling fan with light in a bedroom", "HTB electrician fitting a white ceiling fan with a light in a bedroom"),
    ("job-ac-outdoor-unit.jpg", "Split system outdoor unit", "HTB technician working on a split system outdoor unit under a timber deck"),
    ("job-ac-indoor-unit.jpg", "Split system indoor unit", "HTB technician working on a wall-mounted split system indoor unit"),
    ("job-ac-refrigerant-gauges.jpg", "Checking refrigerant pressures", "HTB technician reading refrigerant gauges connected to an outdoor air conditioning unit"),
]
# Job photos sent by Tony on 2 Dec 2026. The client asked (7 Dec) for them on the website and
# Google profile and the owner authorised publication on 8 Dec. Privacy edits (blurred home
# interior, fridge note, neighbouring house) are baked into these files. Not held back.
DEC_JOB_PHOTOS = [
    ("job-tony-split-outdoor-unit.jpg", "Split system outdoor unit installation", "Tony from HTB connecting a Daikin split system outdoor unit on a balcony"),
    ("job-ac-controller-install.jpg", "Air conditioning wall controller", "HTB technician in uniform fitting an air conditioning wall controller"),
    ("job-floor-console-ac.jpg", "Floor console air conditioner", "Tony from HTB beside a newly installed floor console air conditioner"),
    ("job-split-system-service.jpg", "Split system clean and service", "HTB technician cleaning the inside of a split system indoor unit during a service"),
    ("job-split-coil-clean.jpg", "Split system coil clean", "Split system indoor unit opened up with a wash bag fitted for a coil clean"),
    ("job-wall-oven-install.jpg", "Wall oven connection", "HTB electrician connecting a built-in wall oven in a kitchen"),
    ("job-kitchen-power-point.jpg", "Kitchen power point", "HTB electrician fitting a double power point on a kitchen splashback"),
    ("job-ducted-filter-service.jpg", "Ducted air conditioning filter service", "HTB technician servicing the filter and return air grille of a ducted air conditioning system"),
]
PENDING_PHOTOS = {f for f, _, _ in NEW_JOB_PHOTOS}
PHOTO_ALT = {f: a for f, _, a in NEW_JOB_PHOTOS + DEC_JOB_PHOTOS}

def visible(files):
    return [f for f in files if not (HOLD_PENDING and f in PENDING_PHOTOS)]

WORK = [(f, c) for f, c, _ in NEW_JOB_PHOTOS] + [
    ("work-split-system.jpg", "Split system air conditioning installation"),
    ("work-switchboard.jpg", "Switchboard upgrade with RCD safety switches"),
    ("work-ev-charger.jpg", "Tesla EV charger installation"),
    ("work-ceiling-fan.jpg", "Ceiling fan with light installation"),
    ("work-pendants.jpg", "Pendant light installation"),
    ("work-downlights.jpg", "LED downlight installation"),
    ("work-led-stairs.jpg", "LED strip lighting on staircase"),
    ("work-cooktop.jpg", "Cooktop installation"),
    ("work-tv-mount.jpg", "TV wall mounting"),
    ("work-antenna.jpg", "TV antenna installation"),
    ("work-led-mirror.jpg", "Backlit LED mirror installation"),
    ("work-chandelier.jpg", "Feature light installation"),
    ("work-led-robe.jpg", "LED strip lighting in walk-in robe"),
    ("work-towel-rail.jpg", "Heated towel rail installation"),
    ("work-commercial.jpg", "Commercial kitchen electrical work"),
]
if HOLD_PENDING:
    WORK = [(f, c) for f, c in WORK if f not in PENDING_PHOTOS]

def work_img(f, c):
    """<picture> with WebP sizes when they exist, JPEG fallback with real dimensions."""
    img = f'<img src="images/{f}" alt="{PHOTO_ALT.get(f, c)}" loading="lazy" decoding="async" {img_dims(f)}>'
    stem = f.rsplit(".", 1)[0]
    if not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images", stem + "-800.webp")):
        return img
    return (f'<picture><source type="image/webp" srcset="images/{stem}-480.webp 480w, images/{stem}-800.webp 800w" '
            f'sizes="(max-width: 640px) 50vw, (max-width: 960px) 33vw, 25vw">{img}</picture>')

def gallery(items):
    return "".join(f"""
          <figure class="work">
            {work_img(f, c)}
            <figcaption>{c}</figcaption>
          </figure>""" for f, c in items)

# Homepage gallery leads with the priority services: installations, lighting, air conditioning, EV.
HOME_WORK = visible(["job-pendant-light.jpg", "job-ceiling-cabling.jpg", "job-ac-outdoor-unit.jpg", "work-ev-charger.jpg",
                     "job-deck-downlight.jpg", "work-switchboard.jpg", "job-ceiling-fan-living.jpg", "work-split-system.jpg"])
for _f, _ in WORK:
    if len(HOME_WORK) >= 8:
        break
    if _f not in HOME_WORK:
        HOME_WORK.append(_f)
HOME_WORK = [(f, dict(WORK)[f]) for f in HOME_WORK]

# ---------- Home ----------
cat_cards = ""
for sid, icon, title, intro, items in SERVICES:
    ticks = "".join(f"<li>{ico('check')}" + (f'<a href="{SVC_FILE[ITEM_PAGE[t]]}">{t}</a>' if t in ITEM_PAGE else t) + "</li>" for _, t, _, _ in items[:5])
    if len(items) > 5:
        ticks += f"<li>{ico('check')}…and more</li>"
    cat_cards += f"""
          <div class="cat-card">
            <img class="cat-img" src="images/svc-{sid}.jpg" alt="{title}" loading="lazy" {img_dims(f"svc-{sid}.jpg")}>
            <div class="icon-wrap">{ico(icon)}</div>
            <h3>{title}</h3>
            <p>{intro}</p>
            <ul class="tick-list">{ticks}</ul>
            <a class="more" href="services.html#{sid}">View services →</a>
          </div>"""

stars = "".join(ico("star", "ico ico-fill") for _ in range(5))
REVIEWS = [
    ("Kobie W.", "Split system installation", [
        "Excellent service from start to finish.",
        "I can't recommend Tony highly enough. From our very first contact, his communication was open, clear, and honest. He offered a free consultation and quote, and his pricing was very reasonable, with no surprises or pressure.",
        "Tony was incredibly responsive, always quick to reply to calls and messages and answering my questions and providing extra details required for strata approval promptly. On installation day, he was efficient, professional, and clean respectful in my home. You'd hardly know anyone had been working there.",
        "The split system is running great and I couldn't be happier. If you're looking for a reliable, fair-priced installer who genuinely cares about doing the job well, call Tony. I'll definitely be using him again for any future work."]),
    ("Dru C.", "Ducted heating repair", [
        "Recently had Tony out to fix ducted heating that had stopped working. Tony was communicative about his eta and very friendly too. He managed to fix the heating and also explained what had happened and also walked me through how to get the best out of the system. I've been scammed and over charged before with another sparky, but Tony was honest and fairly priced. As a single woman it's nice to have a local tradesman I can trust. I have no hesitation recommending Tony for any electrical work. Trustworthy Tony!"]),
    ("Elizabeth F.", "Electrical work", [
        "Tony is an amazing electrician who has done a lot of jobs for us over the years. He is responsive, prompt, reliable and does a great job. He always leaves the site neat and clean and goes above and beyond. I highly recommend this service."]),
]
review_cards = "".join(f"""
          <div class="review">
            <div class="stars">{stars}</div>
            <blockquote>{"".join(f"<p>{html.escape(para)}</p>" for para in paras)}</blockquote>
            <div class="who">{name}</div>
            <div class="where">{job} · Google review</div>
          </div>""" for name, job, paras in REVIEWS)

home = f"""    <section class="hero">
      <div class="container hero-grid">
        <div>
          <span class="eyebrow"><span class="dot"></span><span data-closure-text="CHRISTMAS BREAK 23 TO 30 DEC">24/7 EMERGENCY CALL-OUTS</span></span>
          <h1>North Sydney Electrical &amp; Air Conditioning Specialists</h1>
          <p class="lead">Family-owned electricians and air conditioning technicians, servicing homes and businesses across Sydney – from new installations to <a href="air-conditioning-service-repairs.html">air conditioning service &amp; repairs</a>.</p>
          <ul class="usp-list">
            <li><span class="usp-ico">{ico("bolt")}</span>Fast, local &amp; reliable</li>
            <li><span class="usp-ico stars">{ico("star", "ico ico-fill")}</span><a href="{GOOGLE_PROFILE}" target="_blank" rel="noopener" class="usp-link">{REVIEW_RATING}-star Google rating – {REVIEW_COUNT} reviews</a></li>
            <li><span class="usp-ico">{ico("shield")}</span>Fully licensed &amp; insured</li>
          </ul>
          <div class="hero-actions">
            <a href="{TEL}" class="btn btn-red">{ico("phone")}Call {PHONE}</a>
            <a href="services.html" class="btn btn-outline">Our Services</a>
          </div>
        </div>
        <div id="quote">
          {short_form("h", "Get a Free Quote or Booking", "Fill in your details and we'll be in contact as soon as we can.", "New quote request – website (home page)")}
        </div>
      </div>
    </section>

    <div class="strip">
      <div class="container strip-inner">
        <span class="strip-label">Proudly servicing Sydney with:</span>
        <a class="strip-item" href="electrical-installations.html">{ico("bolt")}Electrical Installations &amp; Renovations</a>
        <a class="strip-item" href="ev-charger-installation.html">{ico("ev")}EV Chargers</a>
        <a class="strip-item" href="air-conditioning-installation.html">{ico("aircon")}Split &amp; Ducted Air Conditioning Installation</a>
        <a class="strip-item" href="air-conditioning-service-repairs.html">{ico("snow")}Air Conditioning Service &amp; Repairs</a>
      </div>
    </div>

    <section class="welcome">
      <div class="container welcome-grid">
      <div class="welcome-inner">
        <h2 class="section-title">A Family Business You Can Trust</h2>
        <p class="welcome-lead">Welcome to HTB Electrical &amp; Air Conditioning, a family-owned North Sydney business with more than 10 years of experience looking after homes across Sydney.</p>
        <p>We treat every customer like family, and you always come first. Every job, big or small, gets the same care and attention we’d give our own family’s home. Whether you need a quick electrical repair, a new installation, or air conditioning to keep you comfortable all year round, our friendly team will turn up on time, explain things in plain English, and get the job done right the first time.</p>
        <p>Our work is reliable, professional, and always completed to meet safety requirements and Australian Standards. And we have one golden rule: we leave your place clean and tidy, just like we were never there. No mess, no dust, no leftover offcuts, just great work you’ll be happy with.</p>
        <p>As a family business, our name is on every job, and we take that seriously. Many of our customers have been with us for years, and we’d love to look after you too.</p>
        <p class="welcome-close">Give us a call today and see the difference a family business makes, or <a href="about.html">read more about Tony</a>.</p>
        <div class="hero-actions">
          <a href="{TEL}" class="btn btn-red">{ico("phone")}Call {PHONE}</a>
          <a href="quote.html" class="btn btn-navy-outline">Get a Free Quote</a>
        </div>
      </div>
      <img class="welcome-img" src="images/welcome-tony.jpg" alt="Tony with the HTB Electrical &amp; Air Conditioning van near the Sydney Harbour Bridge" loading="lazy" width="1400" height="966">
      </div>
    </section>

    <section class="bg-soft">
      <div class="container">
        <div class="center">
          <h2 class="section-title">Our Services</h2>
          <p class="section-intro">One call covers your electrical work and your air conditioning – installation, servicing and repairs.</p>
        </div>
        <div class="cat-grid">{cat_cards}
        </div>
      </div>
    </section>

    <section>
      <div class="container">
        <div class="center">
          <h2 class="section-title">Our Recent Work</h2>
          <p class="section-intro">Real jobs completed by Tony for homes and businesses across Sydney.</p>
        </div>
        <div class="work-grid">{gallery(HOME_WORK)}
        </div>
        <div class="center" style="margin-top:28px">
          <a href="services.html#work" class="btn btn-navy-outline">See more of our work</a>
        </div>
      </div>
    </section>

    <section class="bg-soft">
      <div class="container">
        <div class="center">
          <h2 class="section-title">What Our Clients Say</h2>
          <div class="rating-badge">
            <span class="rating-num">{REVIEW_RATING}</span>
            <span class="stars">{stars}</span>
            <span>from <strong>{REVIEW_COUNT} Google reviews</strong></span>
          </div>
        </div>
        <div class="review-grid">{review_cards}
        </div>
        <div class="hero-actions" style="justify-content:center;margin-top:28px">
          <a href="{GOOGLE_PROFILE}" class="btn btn-red" target="_blank" rel="noopener">{ico("star", "ico ico-fill")}Read our Google reviews</a>
          <a href="{GOOGLE_REVIEW}" class="btn btn-navy-outline" target="_blank" rel="noopener">{ico("star", "ico ico-fill")}Review us on Google</a>
        </div>
      </div>
    </section>

    <section class="bg-soft">
      <div class="container center">
        <h2 class="section-title">Areas We Service</h2>
        <p class="section-intro">Based in North Sydney, we work Sydney wide, including:</p>
        <ul class="chips" style="justify-content:center;margin-bottom:24px">
          {"".join(f"<li>{r}</li>" for r, _ in REGIONS)}
        </ul>
        <p class="section-intro" style="margin-bottom:12px">Popular areas:</p>
        <ul class="chips" style="justify-content:center;margin-bottom:24px">
          {"".join(suburb_chip(sp["name"]) for sp in SUBURB_PAGES)}
        </ul>
        <a href="locations.html" class="btn btn-navy-outline">See all suburbs</a>
      </div>
    </section>

{CTA}"""

# ---------- Services ----------
SECTION_GUIDE = {"ac-installation": ' Not sure which suits your home? See <a href="air-conditioning-installation.html">split system vs ducted air conditioning</a>.'}
svc_sections = ""
for i, (sid, icon, title, intro, items) in enumerate(SERVICES):
    cards = "".join(f"""
            <div class="svc-item">
              <h3>{ico(ic)}{t}</h3>
              <p>{d}</p>
              <div class="svc-links"><a class="btn btn-red btn-sm" href="quote.html?service={quote(opt)}">Get a quote</a>{f' <a class="more" href="{SVC_FILE[ITEM_PAGE[t]]}{ITEM_ANCHOR.get(t, "")}">Learn more →</a>' if t in ITEM_PAGE else ""}</div>
            </div>""" for ic, t, opt, d in items)
    svc_sections += f"""
    <section id="{sid}"{' class="bg-soft"' if i % 2 == 0 else ""}>
      <div class="container">
        <div class="svc-head">
          <div class="icon-wrap">{ico(icon)}</div>
          <h2 class="section-title">{title}</h2>
        </div>
        <p class="section-intro">{intro}{SECTION_GUIDE.get(sid, "")}</p>
        <img class="svc-banner" src="images/banner-{sid}.jpg" alt="{title}" loading="lazy" {img_dims(f"banner-{sid}.jpg")}>
        <div class="svc-grid">{cards}
        </div>
      </div>
    </section>"""

svc_nav = '\n        <div class="svc-nav">' + "".join(
    f'<a href="#{sid}">{title}</a>' for sid, _, title, _, _ in SERVICES) + "</div>"
services = page_hero("Our Services", "Electrical services, air conditioning installation, and air conditioning servicing, maintenance &amp; repairs.", breadcrumb(("Home", "index.html"), ("Services", "services.html")) + svc_nav, "page-services.jpg") + svc_sections + f"""

    <section id="work">
      <div class="container">
        <div class="center">
          <h2 class="section-title">Our Recent Work</h2>
          <p class="section-intro">Real jobs completed by Tony for homes and businesses across Sydney.</p>
        </div>
        <div class="work-grid">{gallery(WORK)}
        </div>
      </div>
    </section>

""" + CTA

# ---------- About ----------
about = page_hero("About Us", "The best &amp; trusted in North Sydney.", photo="page-about.jpg") + f"""

    <section>
      <div class="container about-grid">
        <div class="about-text">
          <h2 class="section-title" style="margin-bottom:22px">HTB Electrical &amp; Air Conditioning</h2>
          <p class="tagline">The best &amp; trusted in North Sydney.</p>
          <p>HTB Electrical &amp; Air Conditioning is a family-owned electrical and air conditioning business located in North Sydney. We provide installation, servicing, maintenance and repairs for homes and businesses.</p>
          <p>Because we are both qualified electricians and air conditioning technicians, we can look after the whole job – from the power supply to the finished installation – with one call.</p>
          <p>We provide <a href="services.html">electrical services and air conditioning installation</a> <a href="locations.html">Sydney wide</a>, including the Sydney CBD, Lower North Shore, Northern Beaches, Ryde District, Inner West, Hills District and Eastern Suburbs.</p>
          <div class="hero-actions" style="margin-top:24px">
            <a href="quote.html" class="btn btn-red">Get a Free Quote</a>
            <a href="{TEL}" class="btn btn-navy-outline">{ico("phone")}Call {PHONE}</a>
          </div>
        </div>
        <div class="profile">
          <img class="profile-photo" src="images/about-tony.jpg" alt="Tony, owner of HTB Electrical &amp; Air Conditioning, after installing a feature light" width="800" height="1000">
          <h3>Tony</h3>
          <p class="role">Owner · Qualified Electrician &amp; Air Conditioning Technician</p>
          <p class="about-tony">Tony is a qualified electrician and air conditioning technician with more than 10 years of experience. He founded HTB Electrical &amp; Air Conditioning to give Sydney families the honest, reliable service he’d want for his own home. Tony looks after every job personally, from small repairs to full installations, and takes pride in clear communication, fair pricing and leaving every home clean and tidy.</p>
        </div>
      </div>
    </section>

    <section class="bg-soft">
      <div class="container">
        <div class="values">
          <div class="value">
            <div class="icon-wrap">{ico("family")}</div>
            <div><h3>Family Owned</h3><p>A local North Sydney business that cares about every job.</p></div>
          </div>
          <div class="value">
            <div class="icon-wrap">{ico("bolt")}</div>
            <div><h3>Fast, Local &amp; Reliable</h3><p data-closure-text="Closed for on-site work 23 to 30 December. Enquiries are still answered.">Open 7am–7pm, with 24-hour emergency call-outs.</p></div>
          </div>
          <div class="value">
            <div class="icon-wrap">{ico("shield")}</div>
            <div><h3>Licensed &amp; Insured</h3><p>NSW Electrical Contractor Licence No. {LICENCE}.</p></div>
          </div>
        </div>
      </div>
    </section>

{CTA}"""

# ---------- Locations ----------
region_cards = "".join(f"""
          <div class="region">
            <h2>{ico("pin")}{name}</h2>
            <ul class="chips">{"".join(suburb_chip(s) for s in subs)}</ul>
          </div>""" for name, subs in REGIONS)
locations = page_hero("Areas We Service", "Electrical and air conditioning services Sydney wide.", breadcrumb(("Home", "index.html"), ("Locations", "locations.html")), "page-locations.jpg") + f"""

    <section>
      <div class="container">
        <p class="loc-intro">Our office is located in <strong><a href="electrician-north-sydney.html">North Sydney</a></strong>, but HTB Electrical &amp; Air Conditioning provides electrical services and air conditioning installation <strong>Sydney wide</strong>, including the Sydney CBD, Lower North Shore, Northern Beaches, Ryde District, Inner West, Hills District and Eastern Suburbs of Sydney.</p>
      </div>
    </section>

    <section class="bg-soft" style="padding-top:48px">
      <div class="container">
        <div class="region-grid">{region_cards}
        </div>
        <p class="center" style="margin-top:32px;font-size:1.1rem">Don't see your suburb? <a href="{TEL}"><strong>Call us on {PHONE}</strong></a> – we work all over Sydney.</p>
      </div>
    </section>

{CTA}"""

# ---------- Contact ----------
contact = page_hero("Contact Us", "We're always happy to hear from you.", photo="page-contact.jpg") + f"""

    <section>
      <div class="container contact-grid">
        <div>
          <p class="big-text">Give us a call or send us your enquiry. <strong>We'll get back to you within 48 hours. For an electrical emergency, call us any time.</strong></p>
          <div class="contact-lines">
            <a class="contact-line" href="{TEL}">
              <div class="icon-wrap">{ico("phone")}</div>
              <div><div class="label">Phone</div><div class="value">{PHONE}</div></div>
            </a>
            <a class="contact-line" href="mailto:{EMAIL}">
              <div class="icon-wrap">{ico("mail")}</div>
              <div><div class="label">Email</div><div class="value">{EMAIL}</div></div>
            </a>
            <div class="contact-line">
              <div class="icon-wrap">{ico("clock")}</div>
              <div><div class="label">Standard hours</div><div class="value" data-closure-text="Closed for on-site work 23 to 30 December. Enquiries are still answered.">7am–7pm · Emergency call-outs 24 hours</div></div>
            </div>
          </div>
          <a href="quote.html" class="btn btn-red">Request a quote or booking here</a>
          <div class="map">
            <iframe src="https://maps.google.com/maps?q=North%20Sydney%20NSW%202060&amp;z=13&amp;output=embed" title="Map of North Sydney, where HTB Electrical &amp; Air Conditioning is based" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
          </div>
          <a class="btn btn-navy-outline map-btn" href="{GOOGLE_PROFILE}" target="_blank" rel="noopener">{ico("pin")}Open in Google Maps</a>
        </div>
        <div>
          {short_form("c", "Get a Booking or Quote", "Send us your details and we'll be in touch.", "New booking/quote request – website (contact page)", "form-card flat")}
        </div>
      </div>
    </section>"""

# ---------- Quote ----------
quote_page = page_hero("Get a Quote or Booking", "Simply fill out the details below and we will be in contact with you as soon as we can.") + f"""

    <section>
      <div class="container quote-grid">
        <form class="form-card flat" action="{FORM_ACTION}" method="POST" enctype="multipart/form-data">
          {hidden_fields("New quote/booking request – website")}
          <h2>Your Details</h2>
          <p class="hint">Fields marked optional can be left blank.</p>
          <div class="field">
            <label for="q-name">Full name</label>
            <input id="q-name" name="name" type="text" autocomplete="name" required>
          </div>
          <div class="form-row">
            <div class="field">
              <label for="q-phone">Phone</label>
              <input id="q-phone" name="phone" type="tel" autocomplete="tel" required>
            </div>
            <div class="field">
              <label for="q-email">Email</label>
              <input id="q-email" name="email" type="email" autocomplete="email" required>
            </div>
          </div>
          <div class="field">
            <label for="q-address">Suburb or address</label>
            <input id="q-address" name="address" type="text" autocomplete="street-address" required>
          </div>
          <div class="field">
            <label for="q-service">Service needed</label>
            {service_select().replace("{p}", "q")}
          </div>
          <div class="field">
            <label for="q-message">How can we help?</label>
            <textarea id="q-message" name="message" placeholder="Enter a description of the work you would like to do" required></textarea>
          </div>
          <div class="field">
            <label for="q-file">Attachment <span class="opt">(optional)</span></label>
            <input id="q-file" name="attachment" type="file" accept="image/*,.pdf">
            <p class="help">Please attach a photo or document that will help describe your job (max 5 MB).</p>
          </div>
          <button type="submit" class="btn btn-red btn-block">Submit</button>
          <p class="form-privacy">We'll only use your details to reply to your enquiry. See our <a href="privacy.html">privacy notice</a>.</p>
        </form>

        <aside class="side-panel">
          <h2>Get in touch with our team today</h2>
          <p>We're always happy to hear from you.</p>
          <a class="line" href="{TEL}">{ico("phone")}<span><small>Call us on</small>{PHONE}</span></a>
          <a class="line" href="mailto:{EMAIL}">{ico("mail")}<span><small>Email</small>{EMAIL}</span></a>
          <p class="line" style="display:flex;gap:12px;align-items:center;font-weight:700;margin:0">{ico("clock")}<span><small>Standard hours</small><span data-closure-text="Closed for on-site work 23 to 30 December. Enquiries are still answered.">7am–7pm · Emergency call-outs 24 hours</span></span></p>
        </aside>
      </div>
    </section>"""


# ---------- Service & suburb landing pages ----------
WORK_CAPTION = dict(WORK)
# December job photos appear only on the service pages that list them, not in the site-wide galleries.
WORK_CAPTION.update({f: c for f, c, _ in DEC_JOB_PHOTOS})

def ld(data):
    return '\n  <script type="application/ld+json">\n' + json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/") + "\n  </script>"

def plain(t):
    return html.unescape(t)

def faq_ld(faqs):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in faqs]}

def crumbs_ld(*trail):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": plain(n), "item": page_url(f)} for i, (n, f) in enumerate(trail)]}

def faq_html(faqs):
    return "".join(f"""
          <details class="faq"><summary>{q}</summary><p>{a}</p></details>""" for q, a in faqs)

def hero_actions():
    return f"""
        <div class="hero-actions" style="margin-top:22px">
          <a href="{TEL}" class="btn btn-red">{ico("phone")}Call {PHONE}</a>
          <a href="#enquire" class="btn btn-outline">Get a Free Quote</a>
        </div>"""

def reviews_section(cls=""):
    return f"""
    <section{cls}>
      <div class="container">
        <div class="center">
          <h2 class="section-title">What Our Clients Say</h2>
          <div class="rating-badge">
            <span class="rating-num">{REVIEW_RATING}</span>
            <span class="stars">{stars}</span>
            <span>from <strong>{REVIEW_COUNT} Google reviews</strong></span>
          </div>
        </div>
        <div class="review-grid">{review_cards}
        </div>
        <div class="hero-actions" style="justify-content:center;margin-top:28px">
          <a href="{GOOGLE_PROFILE}" class="btn btn-navy-outline" target="_blank" rel="noopener">{ico("star", "ico ico-fill")}Read all our Google reviews</a>
        </div>
      </div>
    </section>"""

def full_rows(items):
    """Up to 8 photos, trimmed to whole rows of four so the desktop grid has no gaps."""
    items = items[:8]
    return items[:len(items) // 4 * 4] if len(items) > 4 else items

def work_section(files, cls=""):
    return f"""
    <section{cls}>
      <div class="container">
        <div class="center">
          <h2 class="section-title">Our Recent Work</h2>
          <p class="section-intro">Real jobs completed by Tony for homes and businesses across Sydney.</p>
        </div>
        <div class="work-grid">{gallery(full_rows([(f, WORK_CAPTION[f]) for f in visible(files)]))}
        </div>
      </div>
    </section>"""

LANDING = []
# Priority suburbs linked from the prose of service pages that set areas=True.
PRIORITY_SUBURBS = ["North Sydney", "Cammeray", "Neutral Bay", "Cremorne", "Crows Nest", "Mosman"]

def areas_para():
    links = [f'<a href="{SUBURB_FILE[n]}">{n}</a>' for n in PRIORITY_SUBURBS[1:]]
    return (f'<p>We\'re based in <a href="{SUBURB_FILE[PRIORITY_SUBURBS[0]]}">North Sydney</a> and work across the Lower North Shore, '
            f'including {", ".join(links[:-1])} and {links[-1]}, as well as Sydney wide.</p>')

for sp in SERVICE_PAGES:
    fn = SVC_FILE[sp["slug"]]
    trail = [("Home", "index.html"), ("Services", "services.html"), (sp["name"], fn)]
    safety = f'\n          <div class="note">{ico("shield")}<p>{sp["safety"]}</p></div>' if sp["safety"] else ""
    extra_sections = "".join(
        f'\n          <h2 id="{x["id"]}">{x["title"]}</h2>' + "".join(f"\n          <p>{para}</p>" for para in x["paras"])
        + (f'\n          <ul class="tick-list">{"".join(f"<li>{ico("check")}<span>{i}</span></li>" for i in x["items"])}</ul>' if x.get("items") else "")
        for x in sp.get("sections", []))
    quote_tips = "" if not sp.get("quote_tips") else f"""
          <div class="quote-tips">
            <h2>For a faster, more accurate quote</h2>
            <p>Attach photos to the form above, or mention these in your message:</p>
            <ul class="tick-list">{"".join(f"<li>{ico('check')}<span>{t}</span></li>" for t in sp["quote_tips"])}</ul>
          </div>"""
    related = "".join(f"""
          <a class="rel-card" href="{SVC_FILE[r]}"><strong>{SVC_BY_SLUG[r]["name"]}</strong><span>Learn more →</span></a>""" for r in sp["related"])
    body = page_hero(sp["h1"], sp["sub"], breadcrumb(*trail) + hero_actions(), sp["banner"]) + f"""

    <section>
      <div class="container landing-grid">
        <div class="prose">
          {"".join(f"<p>{para}</p>" for para in sp["intro"])}{areas_para() if sp.get("areas") else ""}
          <h2>{sp["list_title"]}</h2>
          <ul class="tick-list">{"".join(f"<li>{ico('check')}<span>{i}</span></li>" for i in sp["items"])}</ul>{safety}{extra_sections}
          <h2>Why choose HTB Electrical &amp; Air Conditioning?</h2>
          <ul class="tick-list">
            <li>{ico('check')}<span>Licensed electrician <strong>and</strong> air conditioning technician – Contractor Lic. {LICENCE}</span></li>
            <li>{ico('check')}Family-owned North Sydney business with more than 10 years' experience</li>
            <li>{ico('check')}<span data-closure-text="Closed for on-site work 23 to 30 December. Enquiries are still answered.">Open 7am–7pm, with 24-hour emergency call-outs</span></li>
            <li>{ico('check')}Clear, upfront pricing and honest advice</li>
            <li>{ico('check')}We leave your home clean and tidy</li>
          </ul>
        </div>
        <div id="enquire">
          {short_form("e", "Get a Free Quote", "Send us your details and we'll be in touch.", "New quote request – website (" + plain(sp["name"]) + ")")}{quote_tips}
        </div>
      </div>
    </section>
{work_section(sp["work"], ' class="bg-soft"')}
{reviews_section()}

    <section class="bg-soft">
      <div class="container narrow">
        <h2 class="section-title center">Frequently Asked Questions</h2>{faq_html(sp["faqs"])}
      </div>
    </section>

    <section>
      <div class="container center">
        <h2 class="section-title">{sp["name"]} Across Sydney</h2>
        <p class="section-intro">Based in North Sydney, we provide {sp["name"].lower()} Sydney wide, including:</p>
        <ul class="chips" style="justify-content:center;margin-bottom:28px">{"".join(suburb_chip(x["name"]) for x in SUBURB_PAGES)}</ul>
        <a href="locations.html" class="btn btn-navy-outline">See all areas we service</a>
      </div>
    </section>

    <section class="bg-soft">
      <div class="container">
        <h2 class="section-title center">Related Services</h2>
        <div class="rel-grid">{related}
        </div>
      </div>
    </section>

{CTA}"""
    head = ld({"@context": "https://schema.org", "@type": "Service", "name": plain(sp["name"]),
               "serviceType": plain(sp["name"]), "description": plain(sp["desc"]), "url": page_url(fn),
               "provider": BUSINESS_REF,
               "areaServed": [{"@type": "City", "name": "Sydney"}] + [{"@type": "Place", "name": x["name"] + " NSW"} for x in SUBURB_PAGES]}) \
         + ld(faq_ld(sp["faqs"])) + ld(crumbs_ld(*trail))
    LANDING.append((fn, sp["title"], plain(sp["desc"]), body, None, head))

SUBURB_SERVICES = [
    ("electrical-installations", "outlet", "Power points, lighting, circuits and appliance connections."),
    ("renovation-electrician", "home", "Electrical planning, rough-in and fit-off for renovations."),
    ("air-conditioning-installation", "aircon", "Split system or ducted air con, chosen for your home, power circuit included."),
    ("emergency-electrician-sydney", "wrench", "Electrical repairs, fault finding and 24-hour emergency call-outs."),
    ("switchboard-upgrades", "board", "New switchboards, circuit breakers and RCD safety switches."),
    ("lighting-installation", "downlight", "LED downlights, pendants, strip lighting and feature lights."),
    ("ceiling-fan-installation", "ceilingfan", "Ceiling fans with or without lights, indoors and outdoors."),
    ("ev-charger-installation", "ev", "Home and apartment EV chargers, including Tesla wall connectors."),
    ("split-system-air-conditioning-installation", "aircon", "Split systems supplied and installed, power circuit included."),
    ("ducted-air-conditioning-installation", "duct", "Whole-home ducted air conditioning with zoning."),
    ("air-conditioning-service-repairs", "snow", "Air con servicing, maintenance and repairs."),
]
if HOLD_PENDING:
    SUBURB_SERVICES = [x for x in SUBURB_SERVICES if x[0] not in PENDING_APPROVAL]
REGION_OF = {s: r for r, subs in REGIONS for s in subs}
REGION_OF.update({r: r for r, _ in REGIONS})

for sp in SUBURB_PAGES:
    n, fn = sp["name"], sp["file"]
    region = REGION_OF.get(n, "Sydney")
    trail = [("Home", "index.html"), ("Locations", "locations.html"), (f"Electrician {n}", fn)]
    faqs = [
        (f"Do you service {n}?", "Yes. North Sydney is our home base." if n == "North Sydney" else
         (f"Yes. We're based in North Sydney and service the {n}." if n == region else
          f"Yes. We're based in North Sydney and service {n} and the wider {region}.")),
        (f"Are you available after hours in {n}?", f"Our standard hours are 7am–7pm. Emergency electrical call-outs are available 24 hours – call {PHONE}."),
        ("Are you licensed and insured?", f"Yes. HTB Electrical &amp; Air Conditioning holds NSW Electrical Contractor Licence No. {LICENCE}, Tony is a qualified electrician and air conditioning technician, and the business is fully insured."),
        ("Do you give free quotes?", "Yes. Send us your details and a photo of the job using the form on this page, or give us a call, and we'll give you a free quote."),
    ]
    faqs[1:1] = sp.get("faqs", [])
    # Suburbs with a "focus" list show those services first, in that order.
    focus = sp.get("focus", [])
    services_here = sorted(SUBURB_SERVICES, key=lambda x: focus.index(x[0]) if x[0] in focus else len(focus))
    cards = "".join(f"""
            <div class="svc-item">
              <h3>{ico(ic)}{SVC_BY_SLUG[slug]["name"]}</h3>
              <p>{d}</p>
              <a class="more" href="{SVC_FILE[slug]}">{SVC_BY_SLUG[slug]["name"]} in {n} →</a>
            </div>""" for slug, ic, d in services_here)
    body = page_hero(f"Electrician &amp; Air Conditioning in {n}",
                     f"Licensed local electrician and air conditioning technician servicing {n} NSW {sp['postcode']}<span data-closure-text='.'> – emergency call-outs 24 hours.</span>",
                     breadcrumb(*trail) + hero_actions(), "page-locations.jpg") + f"""

    <section>
      <div class="container landing-grid">
        <div class="prose">
          <h2>Your local electrician in {n}</h2>
          <p>{sp["local"]}</p>
          <p>{sp["homes"]}</p>{f"""
          <p>{sp["plan"]}</p>""" if sp.get("plan") else ""}{f"""
          <p>{sp["urgent"]}</p>""" if sp.get("urgent") else ""}{f"""
          <h2>Air conditioning in {n}</h2>""" + "".join(f"\n          <p>{x}</p>" for x in sp["aircon"]) if sp.get("aircon") else ""}
          <p>Tony is both a licensed electrician and an air conditioning technician (HTB contractor licence {LICENCE}), so one call covers your electrical work and your air conditioning – installation, servicing and repairs. We give clear, upfront prices, turn up when we say we will, and leave your home clean and tidy.</p>
          <h2>Electrical &amp; air conditioning services in {n}</h2>
          <ul class="tick-list">{"".join(f'<li>{ico("check")}<a href="{SVC_FILE[slug]}">{SVC_BY_SLUG[slug]["name"]}</a></li>' for slug, _, _ in services_here)}</ul>
        </div>
        <div id="enquire">
          {short_form("e", f"Get a Free Quote in {n}", "Send us your details and we'll be in touch.", f"New quote request – website ({n})")}
        </div>
      </div>
    </section>

    <section class="bg-soft">
      <div class="container">
        <div class="center">
          <h2 class="section-title">What We Do in {n}</h2>
          <p class="section-intro">{sp.get("what") or f"Homes, apartments and businesses in {n} – small repairs to full installations."}</p>
        </div>
        <div class="svc-grid">{cards}
        </div>
      </div>
    </section>
{work_section(sp.get("work") or ["work-split-system.jpg", "work-switchboard.jpg", "work-ev-charger.jpg", "work-downlights.jpg"])}
{reviews_section(' class="bg-soft"')}

    <section>
      <div class="container narrow">
        <h2 class="section-title center">Frequently Asked Questions</h2>{faq_html(faqs)}
      </div>
    </section>

    <section class="bg-soft">
      <div class="container center">
        <h2 class="section-title">Nearby Areas We Service</h2>
        <p class="section-intro">{f"As well as the {n}, we work Sydney wide, including:" if n == region else f"As well as {n}, we work throughout the {region} and Sydney wide, including:"}</p>
        <ul class="chips" style="justify-content:center;margin-bottom:28px">{"".join(suburb_chip(x) for x in sp["nearby"])}</ul>
        <a href="locations.html" class="btn btn-navy-outline">See all areas we service</a>
      </div>
    </section>

{CTA}"""
    title = sp.get("title") or f"Electrician {n} {sp['postcode']} &amp; Air Con | HTB Electrical"
    desc = sp.get("desc") or f"Licensed {n} electrician & air con installer. Electrical installations, renovations, EV chargers, split & ducted air con. 24/7 emergencies. {PHONE}."
    head = ld({"@context": "https://schema.org", "@type": "Service",
               "name": f"Electrician and air conditioning in {n}", "serviceType": "Electrician", "url": page_url(fn),
               "provider": BUSINESS_REF,
               "areaServed": {"@type": "Place", "name": f"{n} NSW {sp['postcode']}"}}) \
         + ld(faq_ld(faqs)) + ld(crumbs_ld(*trail))
    LANDING.append((fn, title, desc, body, None, head))

# ---------- Thanks ----------
thanks = page_hero("Thank You!", "Your request has been sent.") + f"""

    <section>
      <div class="container center">
        <p class="big-text" style="margin-bottom:24px">We've received your details and will be in contact with you as soon as we can.<br>For anything urgent, please call us now.</p>
        <p class="holiday-thanks" data-show-from="2026-12-16" data-show-to="2026-12-30" hidden>We're closed for on-site work from 23 to 30 December, but we're still replying to enquiries. Any work will be booked from 31 December.</p>
        <div class="hero-actions" style="justify-content:center">
          <a href="{TEL}" class="btn btn-red">{ico("phone")}Call {PHONE}</a>
          <a href="/" class="btn btn-navy-outline">Back to Home</a>
        </div>
      </div>
    </section>"""

# ---------- Privacy ----------
privacy = page_hero("Privacy", "How we handle the details you send us through this website.") + f"""

    <section>
      <div class="container narrow prose">
        <p>HTB Electrical &amp; Air Conditioning Pty Ltd (&ldquo;HTB&rdquo;, &ldquo;we&rdquo;) respects your privacy. This notice explains what we collect through this website and how we use it.</p>
        <h2>What we collect</h2>
        <p>When you request a quote or contact us through the website, we collect the details you enter: your name, phone number, email address, the job address, the service you need, a description of the work and any photos or files you attach.</p>
        <h2>How we use it</h2>
        <p>We use your details to respond to your enquiry, prepare a quote and carry out and follow up on the work you ask us to do. We don't sell your information.</p>
        <h2>How our forms work</h2>
        <p>Our website forms are delivered to our business email by FormSubmit (formsubmit.co), a third-party form service. FormSubmit states that it keeps form submissions for 30 days, and its forms use Google reCAPTCHA to block spam. FormSubmit's own privacy policy explains how it handles data.</p>
        <h2>Website analytics</h2>
        <p>We use Google Analytics, through Google Tag Manager, to understand how visitors use our website, for example which pages are viewed and whether our phone number is tapped. This uses cookies. You can block cookies in your browser settings. Google's privacy policy explains how Google uses this data.</p>
        <h2>Your choices</h2>
        <p>You don't have to use our website forms. You can call us on <a href="{TEL}">{PHONE}</a> instead.</p>
        <h2>Access and corrections</h2>
        <p>To ask what information we hold about you, or to correct or delete it, call <a href="{TEL}">{PHONE}</a> or email <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
        <p class="updated">Last updated: December 2026</p>
      </div>
    </section>"""

D = ("Licensed North Sydney electrician & air con installer: electrical installations, renovations, EV chargers, "
     "split & ducted systems. 24/7 emergencies.")

# ---------- 404 ----------
not_found = page_hero("Page Not Found", "Sorry, we couldn't find that page. It may have moved.") + f"""

    <section>
      <div class="container center">
        <p class="big-text" style="margin-bottom:24px">Need an electrician or air conditioning technician? Call us or choose an option below.</p>
        <div class="hero-actions" style="justify-content:center;margin-bottom:24px">
          <a href="{TEL}" class="btn btn-red">{ico("phone")}Call {PHONE}</a>
          <a href="quote.html" class="btn btn-navy-outline">Get a Free Quote</a>
        </div>
        <ul class="chips" style="justify-content:center">
          <li class="link"><a href="/">Home</a></li>
          <li class="link"><a href="services.html">Services</a></li>
          <li class="link"><a href="locations.html">Areas we service</a></li>
          <li class="link"><a href="contact.html">Contact</a></li>
        </ul>
      </div>
    </section>"""
PAGES = [
    ("index.html", "Electrician &amp; Air Conditioning North Sydney | HTB Electrical", D, home, "index.html"),
    ("services.html", "Electrical &amp; Air Con Services North Sydney | HTB Electrical",
     "Electrical repairs, switchboards, lighting and EV chargers, plus split system and ducted air con installation and repairs in North Sydney and across Sydney.", services, "services.html",
     ld(crumbs_ld(("Home", "index.html"), ("Services", "services.html")))),
    ("about.html", "About Tony | North Sydney Electrician | HTB Electrical",
     "Meet Tony – licensed electrician and air conditioning technician running a family-owned business in North Sydney. Honest, fair pricing and tidy work.", about, "about.html"),
    ("locations.html", "Electrician Service Areas Across Sydney | HTB Electrical",
     "Electrical and air conditioning services across North Sydney, the Lower North Shore, Sydney CBD, Northern Beaches, Inner West, Hills and Eastern Suburbs.", locations, "locations.html",
     ld(crumbs_ld(("Home", "index.html"), ("Locations", "locations.html")))),
    ("contact.html", "Contact HTB Electrical | Electrician North Sydney",
     "Call HTB Electrical & Air Conditioning on " + PHONE + " (7am–7pm, emergency call-outs 24 hours) or send your enquiry. Licensed electrician in North Sydney.", contact, "contact.html"),
    ("quote.html", "Free Electrical &amp; Air Con Quote Sydney | HTB Electrical",
     "Request a free quote or booking for electrical or air conditioning work in Sydney. Attach photos and we'll get back to you fast.", quote_page, None),
    ("privacy.html", "Privacy Notice | HTB Electrical &amp; Air Conditioning",
     "How HTB Electrical & Air Conditioning collects and uses the details you send through the quote and contact forms on this website.", privacy, None),
    ("thanks.html", "Thank You | HTB Electrical &amp; Air Conditioning", "Thank you for your enquiry.", thanks, None),
    ("404.html", "Page Not Found | HTB Electrical &amp; Air Conditioning", "The page you were looking for could not be found.", not_found, None, '\n  <base href="/">'),
] + LANDING

# A page keeps its previous <lastmod> unless its HTML actually changed in this build.
_sitemap_path = os.path.join(OUT, "sitemap.xml")
_old_sitemap = open(_sitemap_path, encoding="utf-8").read() if os.path.exists(_sitemap_path) else ""
_old_lastmod = dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", _old_sitemap))
LASTMOD = {}
for fn, title, desc, body, active, *head in PAGES:
    path, out = os.path.join(OUT, fn), page(fn, title, desc, body, active, *head)
    if fn not in REVIEW_CONTROLS:
        out = quiet_snippets(out)
    previous = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    LASTMOD[fn] = _old_lastmod.get(page_url(fn)) if previous == out and page_url(fn) in _old_lastmod else date.today().isoformat()
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)
with open(_sitemap_path, "w", encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    for fn, *_ in PAGES:
        if fn not in NOINDEX:
            f.write(f"  <url><loc>{page_url(fn)}</loc><lastmod>{LASTMOD[fn]}</lastmod></url>\n")
    f.write("</urlset>\n")
with open(os.path.join(OUT, "robots.txt"), "w") as f:
    f.write(f"User-agent: *\nAllow: /\nDisallow: /tools/\nDisallow: /docs/\nDisallow: /README.md\n\nSitemap: {SITE}/sitemap.xml\n")
print("built", len(PAGES), "pages + sitemap.xml + robots.txt")
_reviews_age = (date.today() - date.fromisoformat(REVIEWS_CHECKED)).days
if _reviews_age > 35:
    print(f"reminder: the Google review count ({REVIEW_COUNT}) was last checked {_reviews_age} days ago; see README.md")
