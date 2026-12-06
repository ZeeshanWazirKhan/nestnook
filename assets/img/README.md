# assets/img/ — article images

No images are shipped with the scaffold yet. Images are copied in at
assembly time, one folder per article ID:

    assets/img/01/hero-1200.webp      (featured image, 1200×800, 3:2)
    assets/img/01/hero-800.webp       (same image at 800px wide)
    assets/img/01/hero-480.webp       (same image at 480px wide)
    assets/img/01/diagram-800.webp    (in-article illustration, 800×600)
    assets/img/01/pin-105-1000x1500.webp (optional Pinterest-ready 2:3 graphic)

Naming rules (plan §7):

- Descriptive filenames, lowercase, hyphens, no spaces.
- WebP where quality permits, JPEG fallback where needed.
- Every image used in an article is listed in that article's
  `## Featured image` / body notes so build.py can check it exists.
- Hero images: 3:2, ≤150 KB at the mobile size, ≤250 KB desktop.
  Editorial images: typically 60–120 KB.
- Only use images with verified rights. Pin images reused as article
  illustrations must be labelled honestly in the caption (they are
  Pinterest graphics, not photographs of a real room). AI concept
  imagery must be labelled as illustrative, never presented as a
  documented makeover.
- Never bake text into a hero image. The Pinterest-ready 2:3 graphic
  is a separate file, shown below the intro or at the end of the
  article, and is never the only hero image.
