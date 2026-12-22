# Pirnia Lab website

Website of Dr. Mehrdad Pirnia's lab at the University of Waterloo, live at https://chirag300.github.io/Mpirnia_web/. A static site built by a small Python script and published by GitHub Pages.

**The site updates from his CV.** Upload a new CV and the site rebuilds itself in about two minutes: new students, graduations, papers, talks, grants, his title and a News section on the home page all come from it. Every Monday it also picks up new papers from Google Scholar and OpenAlex.

## Updating the site (no coding)

1. Save the CV as a PDF named `cv.pdf`. **Use a public version:** this repository is public, so take out the phone number, the references and anything else that should not be online.
2. On GitHub, open the `content` folder, click **Add file → Upload files**, drop `cv.pdf` in, and click **Commit changes**. It replaces the old one.
3. Wait about two minutes. The **Actions** tab shows the run, "Build and publish the site"; a green tick means the site is updated.

If the run shows a red cross, nothing changed on the live site: usually the new CV's layout confused the reader (see "What the CV reader expects"). Send Chirag the link to the run.

### What comes from the CV

| On the site | From the CV section |
|---|---|
| Team page: who is current, alumni, years, topics, co-supervisors | HQP training (postdocs, PhD, MASc, undergraduate researchers) |
| Home page News | people who joined or graduated, new journal papers, new grants |
| Publications | published journal papers, book chapters, pedagogical and conference papers, technical reports (any the site does not have yet) |
| Talks | invited presentations and seminars |
| Research funding (projects page) | funding, awarded grants only |
| His title on the home page | current position |

Submitted and under-review papers, grant applications, reviewing service, references and contact details are never read.

### What stays hand-written

The project write-ups (`content/projects.json`), the journey page (`content/journey.json`), the course list and the photos. Edit those files on GitHub with the pencil icon, or ask Chirag.

### Photos of new people

Save a square photo as `img/people/<first-last>.webp` (for example `img/people/maxwell-lou.webp`) and upload it. The team page picks it up on the next build; people without a photo get their initials.

### When the CV is out of date for someone

The CV is the source of truth for people. If the site should say something different for a person (for example a defence that happened after the CV was written), add a `keep` list to that person in `content/people.json` naming the fields the CV must not change:

```json
"keep": ["current", "role", "years"]
```

## Forking and staying in sync

The repository is split so that a fork can take Chirag's later improvements without conflicts:

- **His content** lives in `content/` (the CV and the JSON files) and `img/`.
- **The template** is everything else: `scripts/`, `css/`, `js/`, `fonts/` and `.github/workflows/`.
- The built pages are never committed; GitHub Actions builds them on every push. So the fork and the original never edit the same files.

### For Dr. Pirnia: making the fork

1. Sign in to GitHub, open https://github.com/chirag300/Mpirnia_web and click **Fork**, then **Create fork**.
2. In the fork, open the **Actions** tab and click **I understand my workflows, go ahead and enable them**.
3. **Settings → Pages → Build and deployment → Source: GitHub Actions.**
4. Upload the CV as above. The site goes live at `https://<your-username>.github.io/Mpirnia_web/`. A custom domain such as mpirnia.com goes under Settings → Pages → Custom domain.

### For Dr. Pirnia: getting Chirag's updates

On the fork's main page, click **Sync fork → Update branch**. The site rebuilds with the new code and your own content. Because you only change `content/` and `img/`, and Chirag only changes the template, there is nothing to merge by hand.

### For Chirag: the one rule

After the fork exists, change only the template files upstream. If you edit `content/` or `img/` here as well, the professor's **Sync fork** can stop with a conflict. Content changes for his site go into his fork (as a pull request to it, if he adds you).

A simpler alternative to a fork: **Settings → Collaborators → Add people** to give him write access here, or **Settings → Transfer** to move the repository to his account. Either way there is only one copy to keep up to date.

## For developers

Build locally with Python 3.12 or newer:

```
pip install pdfplumber                  # only to read a CV
python3 scripts/read_cv.py content/cv.pdf   # writes content/cv.json
python3 scripts/build.py                # writes the site to _site/
python3 -m http.server -d _site
```

- `scripts/read_cv.py` reads the CV's sections by their headings in the left column and writes `content/cv.json`. `content/cv.json` is committed, so the site builds without the PDF; when `content/cv.pdf` exists, the workflow reads it again on every build. `python3 scripts/read_cv.py --selftest` checks the parser.
- `scripts/build.py` merges `content/cv.json` with the hand-written files and writes every page. Curated wording wins while it says the same thing as the CV; the CV wins on dates, roles and who is current.
- `scripts/update_publications.py` fetches new papers from OpenAlex and Google Scholar at build time. Papers with Dr. Pirnia go on the publications page; a member's other papers show on their team entry. If a member is matched to the wrong OpenAlex profile, add `"openalex": "A..."` to that person in `content/people.json`.
- `.github/workflows/site.yml` runs on every push to `main`, every Monday, and on demand (Actions → Build and publish the site → Run workflow). It reads the CV, fetches papers, builds and deploys to Pages. It never commits, which keeps forks clean.

### What the CV reader expects

Section headings in bold capitals in the left margin, as in the current CV. The reader knows a section by a word in its heading: POSITION, JOURNAL, BOOK, PEDAGOGICAL, CONFERENCE, REPORT, PRESENTATION (or TALK, SEMINAR), FUNDING (or GRANT) and HQP (or SUPERVISION, TRAINING). Headings with REVIEW in them are skipped. Each journal paper starts with J1, J2 and so on; each person's line ends with their dates (for example `Sep 2022 - present`). A section with a heading it does not know is skipped.

## Credits

- Poppins by Indian Type Foundry, SIL Open Font License, self-hosted in `fonts/`.
- Logos in `img/logos/` belong to their organizations and mark Dr. Pirnia's affiliations. The GE mark comes from Simple Icons.
- GSAP and ScrollTrigger (GreenSock standard license, free for all uses) and Lenis (MIT), in `js/vendor/`.
- Photographs from Dr. Pirnia's LinkedIn posts, the University of Waterloo and Waterloo News, used with his permission.
