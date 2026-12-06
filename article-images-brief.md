# NestNook article images — draft brief (ready for ChatGPT optimisation pass)

Prepared: 5 Dec 2026, ~12:10 PST (1:10 AM PKT Sun 6 Dec).
Status: DRAFT. Per Ziddi's standing prompt-optimisation rule, these prompts must go
through a ChatGPT optimisation pass BEFORE they are used for generation — do not
send them to ChatGPT as-is.

## Why this exists

The NestNook site is built (10 articles, homepage, 5 hubs, sitemap, builds clean)
but `assets/img/` holds ZERO images — only the README. The side-chat report at
19:35 UTC 5 Dec said the pages render without pictures. The GitHub sign-in is the
push blocker; images are the other blocker before the site looks professional live.

## What is needed

One clean 3:2 hero image per article (10 total), plus one in-article illustration
each if the budget allows. Specs from `assets/img/README.md` (plan §7):

- Hero: 3:2, 1200×800 master, plus 800px and 480px versions; ≤250 KB desktop,
  ≤150 KB mobile. WebP where quality permits.
- NEVER bake text into a hero image (no headlines, no words on the image).
- AI concept imagery must be labelled as illustrative, never presented as a
  documented makeover.
- File layout: `assets/img/<NN>/hero-1200.webp`, `hero-800.webp`, `hero-480.webp`,
  `diagram-800.webp` (illustration, 800×600), optional `pin-105-1000x1500.webp`
  (Pinterest-ready 2:3 graphic, separate file, never the only hero).

## The 10 heroes (from the articles' own `## Featured image` notes)

Style for all: photographic editorial interior photo, modest UK home, natural
daylight, realistic (not luxury, not staged-showroom), no people, no text,
no logos, no watermarks, 3:2 landscape.

1. **01 — budget-home-makeover-ideas** (`assets/img/01/`)
   A modest winter living room with rearranged seating, a folded throw, a softly
   lit reading corner and reused artwork.
2. **02 — narrow-living-room-layout** (`assets/img/02/`)
   An elevated editorial view of a modest UK terraced lounge with a bay window,
   sofa, compact chair and unobstructed floor route.
3. **03 — renter-friendly-decorating-ideas** (`assets/img/03/`)
   A modest rented lounge with a table lamp on a stable surface, washable
   cushions, rug, small portable side table and freestanding framed artwork.
4. **04 — cosy-bedroom-ideas-on-a-budget** (`assets/img/04/`)
   A modest winter bedroom with cream and sage bedding, a folded textured throw,
   curtains, a softly lit bedside table and clear surfaces.
5. **05 — small-flat-storage-without-drilling** (`assets/img/05/`)
   A modest flat with low, correctly installed shelving, a neatly organised
   existing cupboard and accessible under-bed storage.
6. **06 — window-sill-makeover-ideas** (`assets/img/06/`)
   A modest styled window sill with a slim tray, small plants and unobstructed
   window access. (Article note: "Use Pin 105 as the featured image if suitable"
   — see reuse note below.)
7. **07 — living-room-alcove-ideas** (`assets/img/07/`)
   Unequal chimney-breast alcoves with a compact reading chair and low
   freestanding cabinet. (Related Pin 165 is conditional, queued Round 28 —
   do NOT use it as the hero.)
8. **08 — hang-pictures-without-nails** (`assets/img/08/`)
   A rented flat with small freestanding framed prints on a stable sideboard
   and an existing picture rail displaying lightweight artwork, without new
   nail holes.
9. **09 — bedside-table-alternatives** (`assets/img/09/`)
   A small bedroom with a compact flat-topped stool within easy reach of the
   bed, a clear walking route and a neatly organised nearby chest.
10. **10 — small-hallway-shoe-storage** (`assets/img/10/`)
    Shallow shoe storage in a realistic narrow hallway with a clear walkway
    and door access. (Article note: "Use Pin 89 as the featured image if
    suitable" — see reuse note below.)

## Pin-reuse note (06 and 10) — check before deciding

- Pin 105 file exists: `pins/batch-17/nestnook-105.png`
- Pin 89 file exists: `pins/batch-13/nestnook-89.png`
- Both are 1000×1500 portrait Pinterest graphics WITH headline text baked in.
  Per the README they can be the optional 2:3 graphic in the article, but they
  CANNOT be the hero (no baked text in heroes; a 2:3 graphic is never the only
  hero). So 06 and 10 still need a clean 3:2 hero each; the pin can sit below
  the intro or at the end, honestly captioned as a Pinterest graphic.
- Verify on disk (open the two PNGs) that the pictured sill / hallway actually
  matches the article before reusing either.

## Generation route (to confirm at run time — NOT verified)

- ChatGPT first (standing image route; Canva AI only while ChatGPT is capped).
  First account rechargemybattery123 (Plus, default cloud profile): its image
  limit was due to lift ~11:19 AM PST Sat 5 Dec (12:19 AM PKT Sun 6 Dec), and
  the article batches finished after that — but the image allowance RIGHT NOW
  is unverified. The generation task must check the allowance first and stop
  on a cap, never loop code requests.
- ChatGPT image generation is portrait-native; heroes here are 3:2 landscape,
  so request landscape explicitly and crop/resize to 1200×800 / 800 / 480 on
  disk, ffprobe-verify every file, and check each hero against its article
  note before assembly.
- Do NOT start this until Ziddi approves: the choice is (a) generate the 10
  heroes now and push a finished-looking site, or (b) push photo-less as soon
  as the GitHub sign-in is done and add images after.

## Sources

- Articles: `content/articles/nestnook-articles-01-05.md`,
  `content/articles/nestnook-articles-06-10.md` (titles, slugs, Featured image
  notes quoted above).
- Image spec: `assets/img/README.md` (plan §7).
- Site built, no photos: side-chat report 5 Dec 2026 ~19:35 UTC.
- Pin files verified on disk 5 Dec ~12:10 PST.
