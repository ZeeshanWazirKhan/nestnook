# NestNook — maintainer workflow

Static home-décor blog. Hand-written HTML + CSS, built by `build.py`.
Full notes: `BUILD-NOTES.md`. Master plan and pin mapping are outside
this repo (see `BUILD-NOTES.md` for their locations).

## Build

```bash
python3 build.py            # build + QA report (exit 1 on errors)
python3 -m http.server 8000 # preview at http://localhost:8000/
```

## Publish an article

1. Drop the article `.md` into `content/articles/` (format:
   `content/articles/README.md`).
2. In `content/register.json`, set that article's `status` to `"live"`
   and `date_published` to the publish date (`YYYY-MM-DD`).
3. Copy its images into `assets/img/{id}/` (see `assets/img/README.md`).
4. Run `python3 build.py` — it must report 0 errors.
5. Preview locally, commit, deploy (see `BUILD-NOTES.md`).

## Rules

- Never link to an article that is not live; `build.py` enforces this.
- British English everywhere. No invented prices, measurements,
  testimonials, reviews or credentials.
- No article for a proposed ID (N01) until the owner approves it.
- Keep `SITE_URL` in `build.py` correct for the live origin.
