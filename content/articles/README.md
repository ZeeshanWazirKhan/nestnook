# content/articles/ — article source files

Article bodies arrive here as Markdown files, one file per article (a batch
file may contain several articles separated by a line containing only `---`).
`build.py` renders each file into a full HTML page at `/ideas/{slug}/`.

## File format (the contract — do not change it)

```markdown
# ARTICLE 01
Slug: budget-home-makeover-ideas
H1: Budget Home Makeovers: Refresh Your Home Without Starting Again
SEO title: Budget Home Makeover Ideas on a Modest Budget
Meta description: ... (150-160 chars)
Primary keyword: budget home makeover ideas
Word count: 1450
## Intro
(100-150 words)
## <H2 heading>
(body paragraphs, lists where useful)
## FAQ
Q: ...?
A: ...
(repeat)
## Internal links
- slug: anchor text
## Featured image
- note describing the image (pin number if it reuses a pin image)
```

Rules the renderer enforces:

- One file per article, named `{slug}.md`. A batch file with several
  articles separated by a lone `---` line is split by `build.py` before
  rendering; each part must carry its own `# ARTICLE NN` header.
- `Slug` must exist in `content/register.json` with status `live` before
  the page is linked from a hub or listed in `sitemap.xml`. A file whose
  slug is not live is still rendered (so it can be previewed), but
  `build.py` reports it as unlinked and excludes it from hub lists and
  the sitemap.
- `Meta description` must be 130–160 characters (plan §7). The build
  fails QA if it is outside that range.
- The SEO title is used verbatim as the `<title>` with ` | NestNook`
  appended when the total stays within 65 characters.
- `## Intro` must be 100–150 words (plan §11).
- `## FAQ` is optional. Only include questions a reader genuinely still
  has after the article. FAQ answers are shown on the page; no FAQPage
  schema is emitted (Google stopped showing FAQ rich results in 2026 —
  see plan §2.4).
- `## Internal links` lists slugs only. `build.py` renders a link only
  when the destination article is live; other entries are reported in
  the QA output as "pending" and are not rendered.
- `## Featured image` describes the image. Image files live under
  `assets/img/{article-id}/` (see `assets/img/README.md`). If the image
  file is missing, `build.py` reports it and the page is rendered
  without a hero image rather than with a broken one.
- Dates: `date_published` comes from `content/register.json`. Set it
  (YYYY-MM-DD) when an article goes live; until then the renderer uses
  the file's modification date and flags it in the QA report.
- Files starting with `_` (for example `_sample.md`) are ignored by the
  build. `_sample.md` is the worked format example — do not publish it.
- British English throughout. No invented prices, measurements,
  testimonials, reviews, credentials or before/after claims. Any price
  or measurement must be verifiable at writing time; if it cannot be
  verified, leave it out.
