"""ResumeDeck product demo (live site, real clicks, real time). Output: assets/demos/resumedeck.mp4 + .jpg (poster).

    python scripts/demo/resumedeck.py

Site: https://resumedeck.lakshpradhwani.com  (repo TheRealLaksh/ResumeDeck), a free ATS resume builder for students and freshers.
Everything shown is the real app reacting to real clicks and key presses. The resume is the fictional "Alex Sample" at example.com,
put in place through the app's own localStorage keys before the page loads (the site's default sample is replaced, the light theme
is chosen, and the "download a backup" reminder is silenced with the app's own "last backup" stamp). Nothing is exported, shared,
imported, uploaded or downloaded: the Share and Import windows are opened and closed without pressing their action buttons, and
the PDF buttons are only pointed at.

Storyboard (about 3 minutes; each state stays on screen about 2 s per caption):
  0:00  Title card: "ResumeDeck - Free ATS resume builder for students and freshers".
  Intro      The editor opens: content on the left, the A4 page on the right, "what you see is what you export".
  Content    Personal details: edit the headline, the page updates as you type. Sections list: open Experience, hide and show a
             section, reorder a section with the keyboard handle.
  Click edit Click straight into the page text and type; Undo steps it back.
  Design     17 templates with category filters; try several; colour swatches, paper tint, typography; Reset.
  Review     ATS check: readiness score, the real "columns get mixed together" problem, the parser view (basic and smart parser),
             then the one-click single-column fix and the new score.
             Keywords: paste a job post, live coverage ring, missing keywords, add one to Skills with one click.
             Job match: tailor with your own Claude chat, free copy-paste mode (nothing is sent from the page).
  Letter     Cover letter: company, role and recipient fill the letter live; starter draft.
  Export     Text PDF with quality and fit-to-one-page options, browser print (buttons only pointed at, not pressed).
  Share      Read-only share link: custom address and expiry (the window is closed without creating a link).
  Import     PDF / JSON / pasted text, basic on-device reader without AI (window closed without importing).
  Saved      Several resumes saved in the browser (switcher opened and closed).
  Finish     Zoom controls, dark theme, back to light. Closing card with the address.
"""
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from demokit import Demo, OUT_DIR  # noqa: E402

URL = "https://resumedeck.lakshpradhwani.com"
ORIGIN = URL
SEED = {
    "personal": {
        "name": "Alex Sample", "title": "Computer Science Student", "email": "alex.sample@example.com",
        "phone": "+1 555 010 0199", "location": "Sample City", "linkedin": "https://example.com/alex-sample",
        "portfolio": "https://example.com/", "github": "", "photoUrl": "",
        "summary": "Computer science student who builds small data tools and web apps. Comfortable with Python, SQL and React, and keen to join a team that ships useful software.",
    },
    "education": [
        {"id": 1, "institution": "Example University", "degree": "B.Sc. Computer Science", "year": "2023 – 2027",
         "details": "CGPA 3.8 out of 4.0. Coursework in data structures, databases and machine learning."},
        {"id": 2, "institution": "Sample High School", "degree": "Senior Secondary, Science", "year": "Completed 2023",
         "details": "Graduated with distinction. Captain of the robotics club."},
    ],
    "experience": [
        {"id": 1, "role": "Data Analyst Intern", "company": "Example Corp", "year": "Jun 2025 – Aug 2025",
         "details": "Built a sales dashboard that cut weekly reporting time by 40%. Cleaned 2M rows with pandas and SQL, and presented findings to the team every Friday."},
        {"id": 2, "role": "Web Developer Intern", "company": "Sample Studio", "year": "Jan 2025 – Mar 2025",
         "details": "Shipped a React booking page used by 300 customers. Wrote REST endpoints and unit tests, and cut page load time by half."},
        {"id": 3, "role": "Open-source Contributor", "company": "Example Data Library", "year": "2024 – Present",
         "details": "Fixed 12 issues, added CSV export, and reviewed pull requests from new contributors."},
    ],
    "skills": [
        {"name": "Python and pandas", "level": 90}, {"name": "SQL", "level": 85}, {"name": "React", "level": 80},
        {"name": "Git and GitHub", "level": 75}, {"name": "Data visualisation", "level": 70}, {"name": "REST APIs", "level": 70},
    ],
    "achievements": ["Finalist, Example University Hackathon 2025", "Dean's list, 2024 and 2025", "Open-source contributor to a small data library"],
    "community": ["Mentor at the Example University Coding Club", "Volunteer teacher for a weekend coding class"],
    "custom": {},
    "letter": {"recipient": "", "company": "", "role": "", "date": "", "body": "", "jobDescription": ""},
}

# A made-up job post for the Keywords chapter. The sample resume has Python, SQL and Git; it lacks Tableau and Excel.
JOB_POST = "Data Analyst Intern. Python, SQL, Tableau, Excel and Git. Clear communication."


def storage_state():
    import json
    return {"cookies": [], "origins": [{"origin": ORIGIN, "localStorage": [
        {"name": "resumedeck_data", "value": json.dumps(SEED)},
        {"name": "resumedeck_last_backup", "value": str(int(time.time() * 1000))},
        {"name": "resumedeck_theme", "value": "light"},
    ]}]}


CAPTION_CSS = """
#__demo_cap{left:calc(50% + 200px)!important;max-width:54%!important}
html,*{scroll-behavior:auto!important}
"""


def main():
    marks = {}
    with Demo("resumedeck", URL, context_kwargs={"storage_state": storage_state()}) as d:
        pg = d.page
        pg.add_style_tag(content=CAPTION_CSS)
        t0 = time.time()
        tab = lambda n: pg.get_by_role("tab", name=n)
        btn = lambda n, **k: pg.get_by_role("button", name=n, **k)
        PANEL_JS = ("(v) => { const el = [...document.querySelectorAll('.scroll-quiet')].find(e => e.getBoundingClientRect().x === 0"
                    " && e.getBoundingClientRect().width < 450); if (!el) return 0; if (v !== undefined) el.scrollTop = v; return el.scrollTop; }")
        LEFT = (200, 400)           # a point over the left panel, for wheel scrolling

        def cap(text, hold=2.4):
            d.caption(text)
            d.wait(hold)

        def reveal(loc, top=150, bottom=620):
            """Wheel-scroll the left panel until the locator sits comfortably inside the panel."""
            for _ in range(6):
                bb = loc.first.bounding_box(timeout=8000)
                cy = bb["y"] + bb["height"] / 2
                if top <= cy <= bottom:
                    return
                d.scroll(cy - (top + bottom) / 2, 0.8, at=LEFT)

        def panel_top():
            pg.evaluate(PANEL_JS, 0)
            d.wait(0.3)

        def paper_has(text):
            return pg.evaluate("t => document.body.innerText.includes(t)", text)

        # ------------------------------------------------------------- 0. title and intro
        d.title("ResumeDeck", "Free ATS resume builder for students and freshers", "No account. No watermark.")
        cap("ResumeDeck builds an ATS-friendly resume in your browser", 2.6)
        cap("Your content on the left, the A4 page on the right", 1.2)
        d.move((860, 330), 1.0)
        d.move((860, 520), 1.0)
        d.wait(0.8)
        cap("The page is what you export: what you see is what you get", 2.8)
        d.no_caption()
        d.wait(0.5)
        marks["poster"] = time.time() - d._t0 + 0.2          # a caption-free frame of the whole editor, for the poster
        d.wait(0.5)

        # ------------------------------------------------------------- 1. content
        cap("Content: fill in your details section by section", 1.4)
        d.click(btn("AS Alex Sample"))
        cap("Personal details: edit a field and the page updates as you type", 1.0)
        headline = pg.get_by_label("Headline")
        d.click(headline)
        pg.keyboard.press("End")
        d.type(" | Data and Web")
        d.wait(2.0)
        d.no_caption()
        d.click(btn("All sections"))

        cap("Sections: roles, education, skills, achievements and more", 1.2)
        d.click(btn(re.compile(r"^Experience\s*3 roles")))
        d.wait(1.0)
        cap("Each role keeps its title, company, dates and bullet points", 2.6)
        d.scroll(300, 1.4, at=LEFT)
        d.wait(1.0)
        d.scroll(-300, 1.0, at=LEFT)
        d.click(btn("All sections"))
        d.no_caption()

        cap("Hide a section without deleting it", 1.0)
        d.click(btn("Hide Volunteering"))
        d.wait(2.0)
        d.click(btn("Show Volunteering"))
        d.wait(1.0)
        cap("Reorder sections with the keyboard, or drag them", 1.0)
        handle = btn("Reorder Skills. Press up or down arrow to move.")
        d.click(handle)
        d.press("ArrowUp", after=0.8)
        d.press("ArrowUp", after=1.8)
        d.press("ArrowDown", after=0.8)
        d.press("ArrowDown", after=1.4)
        d.no_caption()

        # ------------------------------------------------------------- 2. click to edit on the page
        cap("Or click any text on the page and edit it right there", 1.2)
        summary = pg.locator("[data-resume-paper]").get_by_text("Computer science student who builds", exact=False).first
        d.click(summary)
        pg.keyboard.press("Control+End")
        d.type(" Currently learning cloud basics.")
        d.wait(2.2)
        cap("Every change can be undone and redone", 1.2)
        for _ in range(14):
            if not paper_has("learning cloud basics"):
                break
            d.click(btn("Undo"), secs=0.5, after=0.25)
        d.wait(1.6)
        d.click(btn("Redo"), secs=0.5, after=1.5)
        d.click(btn("Undo"), secs=0.4, after=1.2)
        d.no_caption()

        # ------------------------------------------------------------- 3. design
        cap("Design: 17 templates, each previewed with your own content", 1.0)
        d.click(tab("Design"))
        d.wait(2.0)
        cap("Filter by sidebar, single column, ATS-safe, serif or colour", 1.2)
        for chip in ("Single column", "ATS", "Serif", "All"):
            d.click(btn(chip, exact=True), secs=0.7, after=1.2)
        cap("Try any template: your own content flows into each one", 0.8)
        for name in ("Leafy", "Nordic", "Elegant", "Executive"):
            card = pg.locator("button", has_text=name).first
            reveal(card, 140, 560)
            d.click(card)
            d.wait(2.0)
        cap("Colour and paper tint", 0.4)
        reveal(btn("Ocean colour"), 150, 420)
        for name in ("Ocean colour", "Coral colour", "Emerald colour"):
            d.click(btn(name), secs=0.7, after=1.4)
        d.click(btn("Warm", exact=True), secs=0.7, after=1.6)
        cap("Typography, layout, section and entry styles, and details", 1.0)
        hdr = pg.get_by_text("Typography", exact=True).first
        reveal(hdr, 150, 480)
        d.click(hdr)
        d.wait(2.0)
        d.scroll(250, 1.2, at=LEFT)
        d.wait(1.5)
        d.no_caption()
        panel_top()
        d.click(btn("Reset"))
        d.wait(1.2)
        cap("Reset returns to the default look", 0.4)
        d.click(pg.locator("button", has_text="Modern").first)
        d.wait(1.6)
        d.no_caption()

        # ------------------------------------------------------------- 4. review: ATS check
        cap("Review: see how your resume reads to software", 1.0)
        d.click(tab("Review"))
        d.wait(1.0)
        cap("ATS check scores how a tracking system reads the page", 3.0)
        cap("It finds real problems: here, two columns get mixed together", 3.0)
        d.scroll(380, 1.6, at=LEFT)
        d.wait(1.2)
        cap("Plain checks for contacts, headings, dates and page length", 2.4)
        d.scroll(520, 1.8, at=LEFT)
        cap("The parser view shows what a basic parser actually reads", 3.0)
        d.click(btn("Smart parser"))
        d.wait(2.0)
        d.click(btn("Basic parser"))
        d.wait(1.0)
        d.no_caption()
        panel_top()
        cap("One click applies the fix: a single-column template", 1.0)
        d.click(btn("Use a single-column template"))
        d.wait(1.2)
        pg.wait_for_function("() => { const e = document.querySelector('[role=img][aria-label^=\"ATS score\"]');"
                             " return !!e && !/Good/.test(e.getAttribute('aria-label')); }", timeout=6000)
        cap("The score rises and the page now reads cleanly", 3.0)
        d.no_caption()

        # ------------------------------------------------------------- 5. review: keywords and job match
        cap("Keywords: paste a job post to see what your resume covers", 1.2)
        d.click(btn("Keywords", exact=True))
        d.wait(0.8)
        box = pg.locator("textarea").first
        d.click(box)
        d.type(JOB_POST, per_char=0.045)
        d.wait(1.8)
        cap("A live coverage score, with matched and missing keywords", 3.0)
        d.scroll(260, 1.2, at=LEFT)
        d.wait(1.0)
        cap("Add a missing keyword to Skills in one click", 1.0)
        d.click(pg.get_by_role("button", name=re.compile(r"^Add Tableau to Skills")))
        d.wait(2.4)
        d.no_caption()
        panel_top()
        cap("Job match: tailor your wording to one job with your own Claude chat", 1.2)
        d.click(btn("Job match", exact=True))
        d.wait(1.8)
        cap("Free copy-and-paste mode: nothing is sent from the page", 2.6)
        d.scroll(250, 1.2, at=LEFT)
        d.wait(1.8)
        d.no_caption()
        panel_top()

        # ------------------------------------------------------------- 6. cover letter
        cap("Letter: a matching cover letter in the same style", 1.0)
        d.click(tab("Letter"))
        d.wait(1.2)
        d.click(pg.get_by_placeholder("Acme Inc."))
        d.type("Example Corp")
        d.click(pg.get_by_placeholder("Frontend Intern"))
        d.type("Data Analyst Intern")
        d.click(pg.get_by_placeholder("Ms. Rao"))
        d.type("Ms. Lee")
        cap("Company, role and recipient fill the letter as you type", 2.8)
        reveal(btn("Starter draft"), 150, 560)
        d.click(btn("Starter draft"))
        d.wait(1.0)
        cap("A starter draft you can edit, or write with your own Claude chat", 3.0)
        d.no_caption()
        panel_top()

        # ------------------------------------------------------------- 7. export
        cap("Export: a PDF with real, selectable text", 1.0)
        d.click(tab("Export"))
        d.wait(1.6)
        cap("The text can be searched and read by tracking systems", 2.6)
        d.click(btn("High (sharper)"), secs=0.8, after=1.2)
        d.click(btn("Standard (faster)"), secs=0.5, after=0.8)
        cap("Fit to one page shrinks a slight overflow to fit", 2.4)
        reveal(btn("Print or save as PDF"), 150, 600)
        cap("Or print to a vector PDF from the browser", 1.2)
        d.move(btn("Print or save as PDF"), 0.9)
        d.wait(1.4)
        d.scroll(300, 1.2, at=LEFT)
        cap("Also here: a shareable link, and backups as JSON or JSON Resume", 3.0)
        d.no_caption()
        panel_top()

        # ------------------------------------------------------------- 8. share
        cap("Share: a read-only link to your resume", 1.0)
        d.click(btn("Share", exact=True))
        d.wait(1.4)
        cap("Choose a custom address and when the link expires", 1.0)
        d.click(pg.get_by_placeholder("priya-raman"))
        d.type("alex-sample")
        d.wait(1.2)
        sel = pg.locator("[role=dialog] select").first
        d.move(sel, 0.7)
        d.wait(1.4)
        cap("It is a snapshot, and you can turn it off at any time", 2.8)
        d.click(btn("Close", exact=True))
        d.wait(0.8)
        d.no_caption()

        # ------------------------------------------------------------- 9. import
        d.click(tab("Content"))
        cap("Import a PDF, a text file or a JSON backup", 1.0)
        d.click(btn("Import", exact=True))
        d.wait(1.6)
        d.click(btn("Paste text"))
        cap("A basic reader works on your device without any AI", 2.8)
        d.click(btn("Close", exact=True))
        d.wait(0.8)
        d.no_caption()

        # ------------------------------------------------------------- 10. saved resumes, zoom, theme
        cap("Keep several resumes in this browser and switch between them", 1.0)
        d.click(btn(re.compile(r"^Resume: ")))
        d.wait(2.4)
        d.press("Escape", after=0.8)
        d.no_caption()
        cap("Zoom the page, or fit it to the window", 1.0)
        d.click(btn("Zoom in"), secs=0.8, after=0.7)
        d.click(btn("Zoom in"), secs=0.4, after=0.7)
        d.wait(1.0)
        d.click(btn("Fit page to width"), secs=0.6, after=1.4)
        cap("A dark theme for late-night editing", 1.0)
        d.click(btn(re.compile(r"^Switch to dark theme")))
        d.wait(2.8)
        d.click(btn(re.compile(r"^Switch to light theme")))
        d.wait(1.6)
        d.no_caption()
        d.end("resumedeck.lakshpradhwani.com", "Free ATS resume builder for students and freshers",
              "github.com/TheRealLaksh/ResumeDeck", secs=4.0)
    mp4 = os.path.join(OUT_DIR, "resumedeck.mp4")
    jpg = os.path.join(OUT_DIR, "resumedeck.jpg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{marks['poster']:.2f}", "-i", mp4, "-frames:v", "1", "-q:v", "3", jpg],
                   check=True)


if __name__ == "__main__":
    main()
