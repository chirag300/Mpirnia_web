# mpirnia.com

Website of Dr. Mehrdad Pirnia's lab at the University of Waterloo. A static site: plain HTML, CSS and JavaScript, served by GitHub Pages.

A home page with his expertise, the places he has worked, the projects by field and the team; a journey page built from his LinkedIn posts (his career path, dated moments, trips and the people he met); a page for each project; the team, publications and teaching.

## Pages

- `index.html`: home. Hero with the Waterloo logo, expertise and numbers, logos of where he has worked, the projects as flip cards, the career line, photos, the team on lanyard badges, latest papers.
- `journey.html`: the career in seven stages, the moments from his posts with filters, trips, people met, media.
- `projects.html` and `projects/<slug>.html`: one page per project, with an interactive diagram, findings, photos, people, partners and papers.
- `team.html`, `publications.html`, `teaching.html`.
- `research/*.html`: the old research pages, now redirects to the matching project page.

## Editing

Every page is generated from the files in `data/`. Change the data, then rebuild (Python 3.12 or newer):

```
python3 scripts/build.py
```

- `data/people.json`: team members (role, years, topic, research areas, photo).
- `data/publications.json`: every publication. The weekly update appends to it; you can also edit it by hand.
- `data/projects.json`: the projects (field, title, question, approach, findings, photos, people, partners, which papers belong to each).
- `data/journey.json`: the career stages, moments, trips, people met and media, taken from his LinkedIn posts.
- Page layout and the diagrams: `scripts/build.py`. Styles: `css/site.css`. Motion: `js/site.js` (GSAP, ScrollTrigger and Lenis, in `js/vendor`).

### Adding a photo

People: save a square photo as `img/people/<name>.webp`, set `"photo": "<name>"` for that person in `data/people.json`, and rebuild. Moments and projects: save a WebP in `img/moments/` and name it in `data/journey.json` or `data/projects.json`.

## Publications update themselves

`.github/workflows/update-publications.yml` runs every Monday, and on demand from the Actions tab (Run workflow). It:

1. reads OpenAlex for Dr. Pirnia and for every person in `data/people.json`,
2. reads Dr. Pirnia's Google Scholar profile when Google allows it (Scholar often blocks automated reads; OpenAlex covers the rest),
3. adds anything new to `data/publications.json`, tagged "New from sync" for 90 days,
4. rebuilds the pages and commits the change, which republishes the site.

Papers with Dr. Pirnia go on the publications page and the research pages. A member's other papers show on their entry on the team page. If a member is matched to the wrong OpenAlex profile, add `"openalex": "A..."` (their OpenAlex author id) to that person in `data/people.json`.

## Publishing

Settings, Pages, Build and deployment: Source "Deploy from a branch", branch `main`, folder `/ (root)`. The site then lives at https://chirag300.github.io/Mpirnia_web/ (GitHub Pages needs the repository to be public, or a GitHub Pro account for a private one). To use mpirnia.com, enter it under Custom domain and point the domain's DNS at GitHub Pages.

## Credits

- Poppins by Indian Type Foundry, SIL Open Font License, self-hosted in `fonts/`.
- Logos in `img/logos/` belong to their organizations and mark Dr. Pirnia's affiliations. The GE mark comes from Simple Icons.
- GSAP and ScrollTrigger (GreenSock standard license, free for all uses) and Lenis (MIT), in `js/vendor/`.
- Photographs from Dr. Pirnia's LinkedIn posts, the University of Waterloo and Waterloo News, used with his permission.
