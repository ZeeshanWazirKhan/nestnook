#!/usr/bin/env python3
"""NestNook static site builder.

Renders the NestNook site from templates + content/register.json +
article Markdown files in content/articles/.

Usage:
    python3 build.py [--site-url URL] [--base-path PATH] [--clean]

Configuration (edit these two constants before first deploy):
    SITE_URL  — production origin, e.g. https://OWNER.github.io
                (replace OWNER with the real account; see BUILD-NOTES.md)
    BASE_PATH — "" for a root site (OWNER.github.io), or "/nestnook" for a
                GitHub Pages project site at OWNER.github.io/nestnook/

Outputs are written into the repository root (this directory is both the
repo root and the publishable site root). Generated pages are committed
so the site is deployable as-is.

Article Markdown format — see content/articles/README.md. Files starting
with "_" are ignored (e.g. _sample.md, the format example).
"""
import argparse
import datetime
import html
import json
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE_URL = "https://zeeshanwazirkhan.github.io"  # bare origin; BASE_PATH carries the /nestnook prefix
BASE_PATH = "/nestnook"                   # "" for root site, "/nestnook" for project site
YEAR = datetime.date.today().year

# ---------------------------------------------------------------------------
# Site copy that is not in the register (hub blurbs, info pages)
# ---------------------------------------------------------------------------
HUB_BLURBS = {
    "B": "Small refreshes, reuse-first ideas and honest budgets for every room.",
    "L": "Layouts, lighting and storage that make a small living room work harder.",
    "R": "Reversible decorating that makes a rented flat feel like home.",
    "C": "Warmth, light and texture for small bedrooms on a modest budget.",
    "S": "Measured, no-drill storage for flats and small homes.",
}

INFO_PAGES = {
    "about": {
        "file": "content/pages/about.html",
        "path": "/about/",
        "title": "About NestNook — Practical Home Ideas for Real Homes",
        "description": "NestNook is a small, independent home décor publication for UK homes: budget makeovers, small living rooms, renter-friendly décor, cosy bedrooms and storage.",
        "h1": "About NestNook",
    },
    "contact": {
        "file": "content/pages/contact.html",
        "path": "/contact/",
        "title": "Contact NestNook — Corrections, Ideas and Questions",
        "description": "How to reach NestNook: corrections, article ideas and image queries. Email is the only channel, and it is checked by the person who runs the site.",
        "h1": "Contact NestNook",
    },
    "editorial-policy": {
        "file": "content/pages/editorial-policy.html",
        "path": "/editorial-policy/",
        "title": "NestNook Editorial Policy — How Our Guides Are Made",
        "description": "How NestNook articles are researched and checked, what the site will and will not claim, how images are used, and how corrections are handled.",
        "h1": "Editorial Policy",
    },
    "privacy-policy": {
        "file": "content/pages/privacy-policy.html",
        "path": "/privacy-policy/",
        "title": "NestNook Privacy Policy — What We Collect and Why",
        "description": "NestNook collects almost no personal information: no analytics, no tracking scripts and no cookies of its own. This policy explains what little is collected.",
        "h1": "Privacy Policy",
    },
    "terms": {
        "file": "content/pages/terms.html",
        "path": "/terms/",
        "title": "NestNook Terms of Use — Reading and Sharing Our Guides",
        "description": "Terms for using the NestNook website: general guidance, not professional advice, accuracy, reuse of content, and limits of liability.",
        "h1": "Terms of Use",
    },
}

HOME_TITLE = "NestNook | Affordable Home Décor Ideas for UK Homes"
HOME_DESCRIPTION = (
    "NestNook is a small home décor publication for UK homes: budget makeovers, "
    "small living room layouts, renter-friendly decorating, cosy bedrooms and "
    "storage."
)


# ---------------------------------------------------------------------------
# Small utilities
# ---------------------------------------------------------------------------
def esc(text):
    return html.escape(text, quote=True)


def slugify(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "section"


def render(template, mapping):
    out = template
    for key, value in mapping.items():
        out = out.replace("{{" + key + "}}", value)
    return out


def load_template(name):
    return (ROOT / "templates" / name).read_text(encoding="utf-8")


def canonical_url(path, site_url):
    """Absolute canonical URL for a site path (path starts with '/')."""
    return site_url.rstrip("/") + path


def page_path_to_file(path):
    """'/ideas/slug/' -> 'ideas/slug/index.html'; '/' -> 'index.html'."""
    rel = path.strip("/")
    return "index.html" if not rel else rel + "/index.html"


def read_text(path):
    return Path(path).read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Minimal Markdown -> HTML (paragraphs, lists, bold, italic, links, headings)
# ---------------------------------------------------------------------------
def md_inline(text):
    text = esc(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)
    return text


def md_blocks(text):
    """Convert a Markdown body (paragraphs/lists only) to HTML."""
    lines = text.strip().splitlines()
    out, buf, list_kind = [], [], None

    def flush_para():
        nonlocal buf
        if buf:
            out.append("<p>" + " ".join(md_inline(l.strip()) for l in buf) + "</p>")
            buf = []

    def flush_list():
        nonlocal list_kind
        if list_kind:
            out.append("</ul>" if list_kind == "ul" else "</ol>")
            list_kind = None

    for line in lines:
        stripped = line.strip()
        if not stripped:
            flush_para()
            flush_list()
            continue
        m_ul = re.match(r"^[-*]\s+(.*)$", stripped)
        m_ol = re.match(r"^\d+[.)]\s+(.*)$", stripped)
        if m_ul or m_ol:
            flush_para()
            kind = "ul" if m_ul else "ol"
            if list_kind != kind:
                flush_list()
                out.append("<ul>" if kind == "ul" else "<ol>")
                list_kind = kind
            out.append("<li>" + md_inline((m_ul or m_ol).group(1)) + "</li>")
        else:
            flush_list()
            buf.append(stripped)
    flush_para()
    flush_list()
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Article parsing
# ---------------------------------------------------------------------------
FRONT_FIELDS = ("Slug", "H1", "SEO title", "Meta description",
                "Primary keyword", "Word count")


def split_batch(text):
    """Split a batch file on lines containing only '---'."""
    parts, current = [], []
    for line in text.splitlines():
        if line.strip() == "---":
            parts.append("\n".join(current))
            current = []
        else:
            current.append(line)
    parts.append("\n".join(current))
    return [p for p in parts if p.strip()]


def parse_article_md(text, source_name, qa):
    """Parse one article. Returns dict or None (with QA note)."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    lines = text.splitlines()
    header = {}
    i = 0
    article_id = None
    # Front matter: "# ARTICLE NN" then "Field: value" lines, up to first "## "
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("## "):
            break
        m = re.match(r"#\s+ARTICLE\s+(\S+)", line)
        if m:
            article_id = m.group(1)
        elif ":" in line:
            key, _, value = line.partition(":")
            if key.strip() in FRONT_FIELDS:
                header[key.strip()] = value.strip()
        i += 1
    if article_id is None:
        qa["warnings"].append(f"{source_name}: no '# ARTICLE NN' header — skipped")
        return None
    if "Slug" not in header or "H1" not in header:
        qa["errors"].append(f"{source_name}: article {article_id} missing Slug or H1")
        return None
    # Sections: split the remainder on "## " headings.
    rest = "\n".join(lines[i:])
    sections = []  # (heading, body)
    current_heading, current_body = None, []
    for line in rest.splitlines():
        m = re.match(r"##\s+(.*)$", line)
        if m:
            if current_heading is not None:
                sections.append((current_heading, "\n".join(current_body).strip()))
            current_heading, current_body = m.group(1).strip(), []
        else:
            current_body.append(line)
    if current_heading is not None:
        sections.append((current_heading, "\n".join(current_body).strip()))

    intro = ""
    body_sections = []  # (heading, body)
    faqs = []
    internal_links = []
    featured_notes = []
    for heading, body in sections:
        low = heading.lower()
        if low == "intro":
            intro = body
        elif low == "faq":
            q, a = None, []
            for fline in body.splitlines():
                fline = fline.strip()
                if fline.startswith("Q:"):
                    if q is not None:
                        faqs.append((q, " ".join(a).strip()))
                    q, a = fline[2:].strip(), []
                elif fline.startswith("A:"):
                    a.append(fline[2:].strip())
                elif fline and q is not None:
                    a.append(fline)
            if q is not None:
                faqs.append((q, " ".join(a).strip()))
        elif low == "internal links":
            for lline in body.splitlines():
                m = re.match(r"^\s*-\s*([\w-]+)\s*:\s*(.+?)\s*$", lline)
                if m:
                    internal_links.append((m.group(1), m.group(2)))
        elif low == "featured image":
            for lline in body.splitlines():
                m = re.match(r"^\s*-\s*(.+?)\s*$", lline)
                if m:
                    featured_notes.append(m.group(1))
        else:
            body_sections.append((heading, body))
    word_count = None
    if "Word count" in header:
        try:
            word_count = int(header["Word count"])
        except ValueError:
            qa["warnings"].append(
                f"{source_name}: article {article_id} has non-numeric Word count")
    return {
        "id": article_id,
        "slug": header["Slug"],
        "h1": header["H1"],
        "seo_title": header.get("SEO title", header["H1"]),
        "meta_description": header.get("Meta description", ""),
        "primary_keyword": header.get("Primary keyword", ""),
        "word_count_declared": word_count,
        "intro": intro,
        "sections": body_sections,
        "faqs": faqs,
        "internal_links": internal_links,
        "featured_notes": featured_notes,
        "source": source_name,
    }


def count_words(text):
    clean = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    clean = re.sub(r"[#>*`\-]", " ", clean)
    return len([w for w in re.split(r"\s+", clean) if w.strip()])


# ---------------------------------------------------------------------------
# Page rendering
# ---------------------------------------------------------------------------
class Builder:
    def __init__(self, site_url, base_path):
        self.site_url = site_url.rstrip("/")
        self.base = base_path.rstrip("/")
        self.qa = {"errors": [], "warnings": [], "notes": []}
        self.pages = []  # (path, title, description, is_indexable)
        self.live = {}   # slug -> article dict (rendered, live)
        with open(ROOT / "content" / "register.json", encoding="utf-8") as f:
            self.register = json.load(f)
        self.articles_by_id = {a["id"]: a for a in self.register["articles"]}
        self.articles_by_slug = {a["slug"]: a for a in self.register["articles"]}
        self.hubs = self.register["site"]["hubs"]

    # -- shared fragments -------------------------------------------------
    def abs_url(self, path):
        # Canonical / OG / JSON-LD / sitemap URLs carry the base path too,
        # so a project site at /nestnook/ canonicalises under /nestnook/.
        return self.site_url + self.base + path

    def href(self, path):
        return self.base + path

    def rewrite_links(self, html):
        # Prefix root-absolute href/src in authored body content with the
        # base path, so a project site under /nestnook/ links correctly.
        # Links the builder already prefixed, anchors and protocol-relative
        # URLs are left alone.
        if not self.base:
            return html
        prefix = re.escape(self.base.lstrip('/'))
        return re.sub(r'(href|src)="/(?!/|' + prefix + r'/)',
                      r'\1="' + self.base + '/', html)

    def og_tags(self, og_type, title, description, url, image=None, published=None):
        tags = [
            f'  <meta property="og:type" content="{og_type}">',
            f'  <meta property="og:title" content="{esc(title)}">',
            f'  <meta property="og:description" content="{esc(description)}">',
            f'  <meta property="og:url" content="{esc(url)}">',
            '  <meta property="og:locale" content="en_GB">',
        ]
        if image:
            tags.append(f'  <meta property="og:image" content="{esc(image)}">')
        if published:
            tags.append(f'  <meta property="article:published_time" content="{published}">')
        return "\n".join(tags) + "\n"

    def json_ld(self, data):
        return ('  <script type="application/ld+json">\n'
                + json.dumps(data, indent=2, ensure_ascii=False)
                + "\n  </script>\n")

    def breadcrumb_ld(self, crumbs):
        items = [{"@type": "ListItem", "position": i + 1,
                  "name": name, "item": self.abs_url(path)}
                 for i, (name, path) in enumerate(crumbs)]
        return {"@type": "BreadcrumbList", "itemListElement": items}

    def full_title(self, seo_title):
        # Append the brand only when it is not already there and it fits.
        if "NestNook" in seo_title:
            return seo_title
        titled = seo_title + " | NestNook"
        return titled if len(titled) <= 65 else seo_title

    def render_page(self, template_name, path, title, description,
                    main_html, og_type="website", og_image=None,
                    json_ld_data=None, published=None, indexable=True,
                    body_class=""):
        base_tpl = load_template("base.html")
        og = self.og_tags(og_type, title, description,
                          self.abs_url(path), image=og_image, published=published)
        ld = self.json_ld(json_ld_data) if json_ld_data else ""
        # Authored body content may carry root-absolute links (/contact/);
        # prefix them with the base path so they work on a project site.
        main_html = self.rewrite_links(main_html)
        # Non-indexable pages (404, not-yet-live article previews) must not
        # be indexed and must not canonicalise themselves.
        if indexable:
            robots_tag = ""
            canonical_tag = ('  <link rel="canonical" href="'
                             + esc(self.abs_url(path)) + '">\n')
        else:
            robots_tag = '  <meta name="robots" content="noindex">\n'
            canonical_tag = ""
        page = render(base_tpl, {
            "page_title": esc(self.full_title(title)),
            "meta_description": esc(description),
            "robots_tag": robots_tag,
            "canonical_tag": canonical_tag,
            "og_tags": og,
            "json_ld": ld,
            "base": self.base,
            "year": str(YEAR),
            "body_class": body_class,
            "main": main_html,
        })
        out_path = ROOT / page_path_to_file(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(page, encoding="utf-8")
        self.pages.append((path, self.full_title(title), description, indexable))
        return out_path

    def card_html(self, article, badge=None):
        """One article card (title, 20–35-word preview, hub name)."""
        preview_words = []
        intro = article.get("intro", "")
        if intro:
            preview_words = intro.split()[:30]
        preview = " ".join(preview_words)
        if len(preview_words) == 30:
            preview += "…"
        if not preview:
            reg = self.articles_by_id.get(article["id"])
            preview = reg["primary_keyword"] if reg else ""
        badge_html = f'<span class="card-badge">{esc(badge)}</span>' if badge else ""
        media_class = "card-media"
        return (
            '          <article class="card">\n'
            f'            <div class="{media_class}"><span>{esc(article["id"])}</span></div>\n'
            '            <div class="card-body">\n'
            f'              {badge_html}\n'
            f'              <h3 class="card-title"><a href="{self.href("/ideas/" + article["slug"] + "/")}">{esc(article["h1"])}</a></h3>\n'
            f'              <p class="card-text">{esc(preview)}</p>\n'
            f'              <p class="card-meta">{esc(self.hubs[article["hub"]]["name"] if article.get("hub") else "")}</p>\n'
            '            </div>\n'
            '          </article>\n'
        )

    # -- homepage ----------------------------------------------------------
    def build_home(self):
        live = sorted(self.live.values(),
                      key=lambda a: a.get("date_published") or "", reverse=True)
        hub_cards = []
        for hid in ("B", "L", "R", "C", "S"):
            hub = self.hubs[hid]
            hub_cards.append(
                '          <article class="card">\n'
                '            <div class="card-media"><span>' + esc(hub["short_label"]) + '</span></div>\n'
                '            <div class="card-body">\n'
                f'              <h3 class="card-title"><a href="{self.href(hub["path"])}">{esc(hub["name"])}</a></h3>\n'
                f'              <p class="card-text">{esc(HUB_BLURBS[hid])}</p>\n'
                '            </div>\n'
                '          </article>\n'
            )
        featured = ""
        featured_articles = [a for a in live if a["id"] in ("01", "02", "03", "04", "05")]
        if featured_articles:
            cards = "".join(self.card_html(a, badge="Start here" if a["id"] == "01" else None)
                            for a in featured_articles)
            featured = (
                '    <section class="section" aria-labelledby="featured-heading">\n'
                '      <div class="container">\n'
                '        <h2 id="featured-heading">Start with these practical guides</h2>\n'
                '        <div class="card-grid">\n' + cards + '        </div>\n'
                '      </div>\n'
                '    </section>\n'
            )
        howto = ""
        howto_articles = [a for a in live if a["id"] in ("06", "07", "08")]
        if howto_articles:
            cards = "".join(self.card_html(a) for a in howto_articles)
            howto = (
                '    <section class="section" aria-labelledby="howto-heading">\n'
                '      <div class="container">\n'
                '        <h2 id="howto-heading">Small changes, big everyday difference</h2>\n'
                '        <div class="card-grid">\n' + cards + '        </div>\n'
                '      </div>\n'
                '    </section>\n'
            )
        latest = ""
        if live:
            cards = "".join(self.card_html(a) for a in live[:6])
            latest = (
                '    <section class="section" aria-labelledby="latest-heading">\n'
                '      <div class="container">\n'
                '        <h2 id="latest-heading">Latest from NestNook</h2>\n'
                '        <div class="card-grid">\n' + cards + '        </div>\n'
                '      </div>\n'
                '    </section>\n'
            )
        main = render(load_template("home.html"), {
            "base": self.base,
            "hub_cards": "".join(hub_cards),
            "featured_section": featured,
            "howto_section": howto,
            "latest_section": latest,
        })
        ld = [
            {"@type": "WebSite", "name": "NestNook", "url": self.abs_url("/"),
             "inLanguage": "en-GB",
             "description": HOME_DESCRIPTION},
            {"@type": "Organization", "name": "NestNook", "url": self.abs_url("/"),
             "description": "Independent home décor publication for UK homes."},
        ]
        self.render_page("home", "/", HOME_TITLE, HOME_DESCRIPTION, main,
                         og_type="website", json_ld_data=ld, body_class="home")

    # -- hub pages ---------------------------------------------------------
    def build_hubs(self):
        for hid in ("B", "L", "R", "C", "S"):
            hub = self.hubs[hid]
            live_hub = sorted(
                (a for a in self.live.values() if a.get("hub") == hid),
                key=lambda a: a["id"])
            start_here = ""
            cornerstone = next((a for a in live_hub if a.get("cornerstone")), None)
            if cornerstone:
                start_here = (
                    '      <section class="start-here" aria-labelledby="start-here-heading">\n'
                    '        <h2 id="start-here-heading">Start here</h2>\n'
                    '        <div class="card-grid">\n'
                    + self.card_html(cornerstone, badge="Start here")
                    + '        </div>\n'
                    '      </section>\n'
                )
            groups_html = ""
            grouped_ids = set()
            for group in hub.get("groups", []):
                members = [a for a in live_hub if a["id"] in group["articles"]]
                if len(members) < 2:
                    continue
                grouped_ids.update(a["id"] for a in members)
                cards = "".join(self.card_html(a) for a in members)
                groups_html += (
                    '      <section class="hub-group" aria-labelledby="'
                    + slugify(group["heading"]) + '">\n'
                    f'        <h2 id="{slugify(group["heading"])}">{esc(group["heading"])}</h2>\n'
                    '        <div class="card-grid">\n' + cards + '        </div>\n'
                    '      </section>\n'
                )
            leftovers = [a for a in live_hub if a["id"] not in grouped_ids
                         and not (cornerstone and a["id"] == cornerstone["id"])]
            if leftovers:
                cards = "".join(self.card_html(a) for a in leftovers)
                groups_html += (
                    '      <section class="hub-group" aria-labelledby="more-in-category">\n'
                    '        <h2 id="more-in-category">More in this category</h2>\n'
                    '        <div class="card-grid">\n' + cards + '        </div>\n'
                    '      </section>\n'
                )
            empty_note = ""
            if not live_hub:
                empty_note = (
                    '      <div class="empty-note">\n'
                    '        <p><strong>No guides published in this category yet.</strong> '
                    'NestNook is a new publication and the first guides are still being '
                    'written. The introduction above explains what this category will cover. '
                    'Please check back soon.</p>\n'
                    '      </div>\n'
                )
            related = "".join(
                f'          <li><a href="{self.href(self.hubs[o]["path"])}">{esc(self.hubs[o]["name"])}</a></li>\n'
                for o in ("B", "L", "R", "C", "S") if o != hid
            )
            main = render(load_template("hub.html"), {
                "base": self.base,
                "hub_name": esc(hub["name"]),
                "h1": esc(hub["name"]),
                "intro": esc(hub["intro"]),
                "start_here": start_here,
                "groups": groups_html,
                "empty_note": empty_note,
                "related_hubs": related,
            })
            items = [{"@type": "ListItem", "position": i + 1,
                      "name": a["h1"], "item": self.abs_url("/ideas/" + a["slug"] + "/")}
                     for i, a in enumerate(live_hub)]
            ld = [self.breadcrumb_ld([("Home", "/"), (hub["name"], hub["path"])])]
            if items:
                ld.append({"@type": "CollectionPage",
                           "name": hub["name"],
                           "url": self.abs_url(hub["path"]),
                           "hasPart": [{"@type": "ItemList", "itemListElement": items}]})
            self.render_page("hub", hub["path"], hub["seo_title"],
                             hub["meta_description"], main,
                             og_type="website", json_ld_data=ld,
                             body_class="hub hub-" + hid.lower())

    # -- articles ----------------------------------------------------------
    def load_articles(self):
        articles_dir = ROOT / "content" / "articles"
        parsed = []
        for path in sorted(articles_dir.glob("*.md")):
            if path.name.startswith("_") or path.name.lower() == "readme.md":
                self.qa["notes"].append(f"skipped non-article file {path.name}")
                continue
            text = path.read_text(encoding="utf-8")
            mtime = datetime.date.fromtimestamp(path.stat().st_mtime)
            for part in split_batch(text):
                art = parse_article_md(part, path.name, self.qa)
                if art is None:
                    continue
                art["mtime"] = mtime
                parsed.append(art)
        seen_slugs = {}
        for art in parsed:
            reg = self.articles_by_slug.get(art["slug"])
            if art["slug"] in seen_slugs:
                self.qa["errors"].append(
                    f"duplicate slug '{art['slug']}' in {art['source']} and "
                    f"{seen_slugs[art['slug']]}")
            seen_slugs[art["slug"]] = art["source"]
            if reg is None:
                self.qa["warnings"].append(
                    f"article {art['id']} ('{art['slug']}') is not in "
                    "content/register.json — page will be built but not linked "
                    "from any hub or the sitemap")
                art["hub"] = None
                art["cornerstone"] = False
                art["date_published"] = art["mtime"].isoformat()
            else:
                art["hub"] = reg["hub"]
                art["cornerstone"] = reg.get("cornerstone", False)
                if reg.get("status") == "proposed":
                    self.qa["errors"].append(
                        f"article {art['id']} ('{art['slug']}') is PROPOSED in the "
                        "register (N01) and must not be published yet")
                if reg.get("date_published"):
                    art["date_published"] = reg["date_published"]
                else:
                    art["date_published"] = art["mtime"].isoformat()
                    self.qa["warnings"].append(
                        f"article {art['id']} has no date_published in the register; "
                        "using the file modification date")
                if reg.get("status") == "live":
                    self.live[art["slug"]] = art
            # Word-count check: intro + sections + FAQ answers.
            body_text = art["intro"] + "\n" + "\n".join(
                b for _, b in art["sections"]) + "\n" + "\n".join(
                a for _, a in art["faqs"])
            actual = count_words(body_text)
            art["word_count_actual"] = actual
            if art["word_count_declared"] is not None and art["word_count_declared"] != actual:
                self.qa["warnings"].append(
                    f"article {art['id']}: declared word count "
                    f"{art['word_count_declared']} does not match counted {actual}")
            intro_words = count_words(art["intro"])
            if not (100 <= intro_words <= 150):
                self.qa["errors"].append(
                    f"article {art['id']}: intro is {intro_words} words "
                    "(plan §11 requires 100–150)")
            md_len = len(art["meta_description"])
            if not (130 <= md_len <= 160):
                self.qa["errors"].append(
                    f"article {art['id']}: meta description is {md_len} characters "
                    "(plan §7 requires 130–160)")
            if len(self.full_title(art["seo_title"])) > 65:
                self.qa["errors"].append(
                    f"article {art['id']}: page title exceeds 65 characters")
        return parsed

    def hero_image(self, art):
        """Return (html, absolute_image_url) for the hero image if files exist."""
        img_dir = ROOT / "assets" / "img" / art["id"]
        hero_note = None
        pin_note = None
        for note in art["featured_notes"]:
            low = note.lower()
            if low.startswith("hero:"):
                hero_note = note[len("Hero:"):].strip()
            elif low.startswith("pinterest-ready graphic"):
                pin_note = note
        if hero_note is None:
            return "", None, pin_note
        sizes = []
        for width, fname in ((480, "hero-480.webp"), (800, "hero-800.webp"),
                             (1200, "hero-1200.webp")):
            if (img_dir / fname).exists():
                sizes.append((width, fname))
        if not sizes:
            self.qa["warnings"].append(
                f"article {art['id']}: hero image described but no hero-*.webp "
                f"found in assets/img/{art['id']}/ — page rendered without a hero image")
            return "", None, pin_note
        srcset = ", ".join(
            f"{self.href('/assets/img/' + art['id'] + '/' + fn)} {w}w"
            for w, fn in sizes)
        largest = sizes[-1][1]
        alt, _, caption = hero_note.partition(". ")
        figcap = f"<figcaption>{esc(caption.strip())}</figcaption>" if caption else ""
        image_url = self.abs_url(f"/assets/img/{art['id']}/{largest}")
        html_out = (
            '          <figure class="featured-image">\n'
            f'            <img src="{self.href("/assets/img/" + art["id"] + "/" + largest)}"\n'
            f'                 srcset="{esc(srcset)}"\n'
            '                 sizes="(min-width: 800px) 720px, 100vw"\n'
            '                 width="1200" height="800" fetchpriority="high"\n'
            f'                 alt="{esc(alt)}">\n'
            f'            {figcap}\n'
            '          </figure>\n'
        )
        return html_out, image_url, pin_note

    def build_article(self, art):
        reg = self.articles_by_slug.get(art["slug"])
        hub_id = art.get("hub")
        hub = self.hubs.get(hub_id) if hub_id else None
        hub_name = hub["name"] if hub else "NestNook"
        hub_path = hub["path"] if hub else "/"
        path = "/ideas/" + art["slug"] + "/"
        date_iso = art["date_published"]
        date_long = datetime.date.fromisoformat(date_iso).strftime("%-d %B %Y")

        hero_html, image_url, pin_note = self.hero_image(art)

        toc = ""
        if len(art["sections"]) >= 3:
            items = "".join(
                f'            <li><a href="#{slugify(h)}">{esc(h)}</a></li>\n'
                for h, _ in art["sections"])
            toc = (
                '        <nav class="toc" aria-label="Contents">\n'
                '          <h2>On this page</h2>\n'
                '          <ol>\n' + items + '          </ol>\n'
                '        </nav>\n'
            )
        sections_html = ""
        for heading, body in art["sections"]:
            sections_html += (
                f'        <section id="{slugify(heading)}">\n'
                f'          <h2>{esc(heading)}</h2>\n'
                + md_blocks(body)
                + '\n        </section>\n'
            )
        faq_html = ""
        if art["faqs"]:
            items = ""
            for q, a in art["faqs"]:
                items += (
                    '          <div class="faq-item">\n'
                    f'            <h3>{esc(q)}</h3>\n'
                    f'            <p>{md_inline(a)}</p>\n'
                    '          </div>\n'
                )
            faq_html = (
                '        <section class="faq" aria-label="Frequently asked questions">\n'
                '          <h2>Frequently asked questions</h2>\n'
                + items +
                '        </section>\n'
            )
        # Related articles: only live destinations, from the .md internal links.
        related_items = []
        for target_id, anchor in art["internal_links"]:
            target = self.articles_by_id.get(target_id)
            dest = self.live.get(target["slug"]) if target else None
            if dest:
                related_items.append(
                    f'            <li><a href="{self.href("/ideas/" + target["slug"] + "/")}">{esc(anchor)}</a></li>\n')
            elif target is None:
                self.qa["notes"].append(
                    f"article {art['id']}: internal link to unknown article "
                    f"'{target_id}' — not rendered")
            else:
                self.qa["notes"].append(
                    f"article {art['id']}: internal link to '{target_id}' is not live "
                    "yet — not rendered")
        related_html = (
            '        <aside class="related-articles" aria-labelledby="related-heading">\n'
            '          <h2 id="related-heading">More ideas from NestNook</h2>\n'
            '          <ul>\n'
            f'            <li><a href="{self.href(hub_path)}">Explore the {esc(hub_name)} hub</a></li>\n'
            + "".join(related_items) +
            '          </ul>\n'
            '        </aside>\n'
        )
        share_html = (
            '        <div class="share-block">\n'
            '          <p><strong>Save this guide</strong></p>\n'
            '          <p><a href="https://pinterest.com/pin/create/button/?url='
            + esc(self.abs_url(path)) + '&amp;description=' + esc(art["h1"])
            + '">Save to Pinterest</a> — opens Pinterest with this page ready to pin.</p>\n'
        )
        if pin_note:
            share_html += (
                '          <p>The Pinterest-ready graphic for this guide is the 2:3 image '
                'described in the article notes; it is a share graphic, not a photograph '
                'of a real room.</p>\n'
            )
        share_html += '        </div>\n'

        sources_html = ""
        # A "## Sources" section in the .md renders as a normal H2 section
        # above; nothing extra is needed here.

        main = render(load_template("article.html"), {
            "base": self.base,
            "hub_path": hub_path,
            "hub_name": esc(hub_name),
            "breadcrumb_label": esc(art["seo_title"]),
            "h1": esc(art["h1"]),
            "date_iso": date_iso,
            "date_long": date_long,
            "modified_note": "",
            "featured_image": hero_html,
            "intro": md_blocks(art["intro"]),
            "toc": toc,
            "sections": sections_html,
            "faq": faq_html,
            "sources": sources_html,
            "share": share_html,
            "related": related_html,
        })
        ld = [
            {"@type": "BlogPosting",
             "headline": art["h1"],
             "mainEntityOfPage": self.abs_url(path),
             "author": {"@type": "Organization", "name": "NestNook",
                        "url": self.abs_url("/about/")},
             "publisher": {"@type": "Organization", "name": "NestNook",
                           "url": self.abs_url("/")},
             "datePublished": date_iso,
             "dateModified": date_iso,
             "inLanguage": "en-GB"},
            self.breadcrumb_ld([("Home", "/"), (hub_name, hub_path),
                                (art["seo_title"], path)]),
        ]
        if image_url:
            ld[0]["image"] = [image_url]
        indexable = art["slug"] in self.live
        self.render_page("article", path, art["seo_title"],
                         art["meta_description"], main,
                         og_type="article", og_image=image_url,
                         json_ld_data=ld, published=date_iso,
                         indexable=indexable, body_class="article-page")
        return indexable

    # -- info pages --------------------------------------------------------
    def build_info_pages(self):
        for key, info in INFO_PAGES.items():
            body = read_text(ROOT / info["file"])
            main = render(load_template("info.html"), {
                "base": self.base,
                "breadcrumb_label": esc(info["h1"]),
                "h1": esc(info["h1"]),
                "body": body,
            })
            ld = {"@type": "WebPage", "name": info["h1"],
                  "url": self.abs_url(info["path"]), "inLanguage": "en-GB"}
            self.render_page("info", info["path"], info["title"],
                             info["description"], main,
                             og_type="website", json_ld_data=ld,
                             body_class="info-page-" + key)

    def build_404(self):
        main = render(load_template("404.html"), {"base": self.base})
        base_tpl = load_template("base.html")
        page = render(base_tpl, {
            "page_title": esc("Page not found | NestNook"),
            "meta_description": esc("The page you asked for does not exist on NestNook. Try one of the home idea categories instead."),
            "robots_tag": '  <meta name="robots" content="noindex">\n',
            "canonical_tag": "",
            "og_tags": self.og_tags("website", "Page not found",
                                    "The page you asked for does not exist on NestNook.",
                                    self.abs_url("/404.html")),
            "json_ld": "",
            "base": self.base,
            "year": str(YEAR),
            "body_class": "error-page",
            "main": main,
        })
        (ROOT / "404.html").write_text(page, encoding="utf-8")
        self.pages.append(("/404.html", "Page not found | NestNook", "", False))

    # -- robots + sitemap ---------------------------------------------------
    def build_robots_sitemap(self):
        robots = ("User-agent: *\n"
                  "Allow: /\n"
                  f"Sitemap: {self.abs_url('/sitemap.xml')}\n")
        (ROOT / "robots.txt").write_text(robots, encoding="utf-8")
        today = datetime.date.today().isoformat()
        urls = []
        for path, _title, _desc, indexable in self.pages:
            if not indexable or path == "/404.html":
                continue
            urls.append((path, today))
        sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                   '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for path, lastmod in sorted(urls):
            sitemap += (f'  <url><loc>{esc(self.abs_url(path))}</loc>'
                        f'<lastmod>{lastmod}</lastmod></url>\n')
        sitemap += '</urlset>\n'
        (ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8")
        return len(urls)

    # -- QA -----------------------------------------------------------------
    def qa_checks(self):
        # Duplicate page titles.
        titles = {}
        for path, title, _desc, indexable in self.pages:
            if title in titles:
                self.qa["errors"].append(
                    f"duplicate page title '{title}' on {path} and {titles[title]}")
            titles[title] = path
        # Title / meta length on every generated page.
        for path, title, desc, indexable in self.pages:
            if not indexable:
                continue
            if len(title) > 65:
                self.qa["errors"].append(f"{path}: title is {len(title)} characters (>65)")
            if not desc:
                self.qa["errors"].append(f"{path}: missing meta description")
            elif not (130 <= len(desc) <= 160):
                self.qa["errors"].append(
                    f"{path}: meta description is {len(desc)} characters (want 130–160)")
        # Internal link check across all generated HTML. The "built" set is
        # every file that exists in the deployable tree (HTML pages plus
        # assets), excluding source-only folders and build files.
        built = set()
        for f in ROOT.rglob("*"):
            if not f.is_file():
                continue
            parts = f.relative_to(ROOT).parts
            if parts[0] in ("templates", "content"):
                continue
            if f.name in ("build.py", "BUILD-NOTES.md", "README.md"):
                continue
            rel = "/" + str(f.relative_to(ROOT))
            built.add(rel)
            if f.name == "index.html":
                parent = str(f.parent.relative_to(ROOT))
                built.add("/" if parent == "." else "/" + parent + "/")
        for html_path in ROOT.rglob("*.html"):
            if "templates" in html_path.parts:
                continue
            text = html_path.read_text(encoding="utf-8")
            for href in re.findall(r'href="([^"]+)"', text):
                if href.startswith(("http://", "https://", "mailto:", "#", "data:")):
                    continue
                target = href.split("#")[0].split("?")[0]
                if not target:
                    continue
                if self.base and target.startswith(self.base):
                    target = target[len(self.base):] or "/"
                if target in built:
                    continue
                if target + "/" in built or target + "/index.html" in built:
                    continue
                self.qa["errors"].append(
                    f"{html_path.relative_to(ROOT)}: broken internal link to '{href}'")
        # Images referenced in generated HTML that do not exist on disk.
        for html_path in ROOT.rglob("*.html"):
            if "templates" in html_path.parts:
                continue
            text = html_path.read_text(encoding="utf-8")
            for src in re.findall(r'(?:src|srcset)="([^"]+)"', text):
                for part in src.split(","):
                    url = part.strip().split(" ")[0]
                    if url.startswith(("http://", "https://", "data:")):
                        continue
                    rel = url[len(self.base):] if self.base and url.startswith(self.base) else url
                    if rel.startswith("/"):
                        if not (ROOT / rel.lstrip("/")).exists():
                            self.qa["errors"].append(
                                f"{html_path.relative_to(ROOT)}: missing image '{url}'")
        # Asset budget checks.
        css = ROOT / "assets" / "css" / "main.css"
        js = ROOT / "assets" / "js" / "navigation.js"
        if css.exists() and css.stat().st_size > 30 * 1024:
            self.qa["warnings"].append(
                f"main.css is {css.stat().st_size} bytes (plan budget ≤30 KB compressed)")
        if js.exists() and js.stat().st_size > 10 * 1024:
            self.qa["warnings"].append(
                f"navigation.js is {js.stat().st_size} bytes (plan budget ≤10 KB)")
        # No unreplaced template placeholders, and non-indexable pages must
        # carry a noindex meta tag.
        for html_path in ROOT.rglob("*.html"):
            if "templates" in html_path.parts:
                continue
            text = html_path.read_text(encoding="utf-8")
            if "{{" in text:
                self.qa["errors"].append(
                    f"{html_path.relative_to(ROOT)}: unreplaced template placeholder")
        for path, _title, _desc, indexable in self.pages:
            if indexable:
                continue
            # build_404 writes straight to 404.html; every other page uses
            # page_path_to_file.
            file_path = (ROOT / "404.html" if path == "/404.html"
                         else ROOT / page_path_to_file(path))
            if file_path.exists():
                text = file_path.read_text(encoding="utf-8")
                if 'name="robots" content="noindex"' not in text:
                    self.qa["errors"].append(
                        f"{path}: non-indexable page is missing its noindex meta tag")

    def run(self, clean=False):
        if clean:
            for d in ("ideas",):
                shutil.rmtree(ROOT / d, ignore_errors=True)
                (ROOT / d).mkdir(exist_ok=True)
        articles = self.load_articles()
        # Register live status: an article is live only if the register says so
        # AND its .md file exists. Update register entries that are live.
        for art in articles:
            reg = self.articles_by_slug.get(art["slug"])
            if reg and reg.get("status") == "live":
                self.live[art["slug"]] = art
        self.build_home()
        self.build_hubs()
        for art in articles:
            self.build_article(art)
        self.build_info_pages()
        self.build_404()
        sitemap_count = self.build_robots_sitemap()
        self.qa_checks()
        # Report.
        indexable = [p for p in self.pages if p[3]]
        print("=" * 64)
        print("NestNook build complete")
        print("=" * 64)
        print(f"Site URL:      {self.site_url}{self.base or '/'}")
        print(f"Pages built:   {len(self.pages)} total, {len(indexable)} indexable")
        print(f"Articles:      {len(articles)} parsed, {len(self.live)} live, "
              f"{len(articles) - len(self.live)} not live (preview only)")
        print(f"Sitemap URLs:  {sitemap_count}")
        for note in self.qa["notes"]:
            print(f"  note: {note}")
        for warn in self.qa["warnings"]:
            print(f"  WARNING: {warn}")
        for err in self.qa["errors"]:
            print(f"  ERROR: {err}")
        print(f"Errors: {len(self.qa['errors'])}  "
              f"Warnings: {len(self.qa['warnings'])}")
        return 1 if self.qa["errors"] else 0


def main():
    parser = argparse.ArgumentParser(description="Build the NestNook static site.")
    parser.add_argument("--site-url", default=SITE_URL,
                        help="Production origin, e.g. https://OWNER.github.io")
    parser.add_argument("--base-path", default=BASE_PATH,
                        help="Subpath for project sites, e.g. /nestnook (default: root)")
    parser.add_argument("--clean", action="store_true",
                        help="Remove generated article pages before rebuilding")
    args = parser.parse_args()
    builder = Builder(args.site_url, args.base_path)
    sys.exit(builder.run(clean=args.clean))


if __name__ == "__main__":
    main()
