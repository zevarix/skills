# Review screenshots offline

Turn a Markdown report and original screenshots into a local review gallery. A reviewer can mark a point or a region and return one JSON file. The screenshots stay in the report folder. The viewer runs in a browser without a server, an account or an AI agent.

## Try the example (no agent required)

The [worked example](../assets/example/review.md) uses original screenshots from a tiny demonstration app, not private acceptance evidence. If you already installed or downloaded the complete skill directory, open [review.html](../assets/example/review.html) from that local copy. Open a screenshot, click or drag a box, write a note, and export it.

To obtain the files and regenerate the gallery from scratch, install Git and [uv](https://docs.astral.sh/uv/getting-started/installation/) (or use Python below). Run these commands from a folder where you want a new checkout:

~~~sh
git clone https://github.com/zevarix/skills.git
cd skills/skills/acceptance-testing
uv run scripts/report.py assets/example/review.md -o regenerated.html
~~~

Open assets/example/regenerated.html in your browser using your file manager. The existing review.html remains unchanged. No server, agent installation or account is needed. The screenshots and source Markdown must stay alongside the generated HTML.

Without uv, Python 3.10+ works too. In your chosen Python environment run:

~~~sh
python -m pip install "markdown-it-py>=4,<5"
python scripts/report.py assets/example/review.md -o regenerated-python.html
~~~

Open assets/example/regenerated-python.html. On systems where the Python launcher is named python3, use that name instead. For a private run, make a separate evidence directory outside the public repository. From the checkout location above, for example:

~~~sh
mkdir ../../../private-acceptance-review
cp assets/acceptance-report.md.in ../../../private-acceptance-review/review.md
mkdir ../../../private-acceptance-review/screens
~~~

Edit review.md, place the authorized original captures in screens, and replace or remove the example screenshot links. When the report is complete, run:

~~~sh
uv run scripts/report.py ../../../private-acceptance-review/review.md
~~~

Open review.html inside the private evidence directory. If you chose Python instead of uv, use python scripts/report.py with the same input path. Do not replace the public example or its screenshots.

## Make a report

1. Copy the entire [Acceptance Testing skill](../SKILL.md) directory, including `scripts` and `assets`. Work from that directory. The generator uses Python 3.10+ with `markdown-it-py` 4.x.
2. Copy the [starter](../assets/acceptance-report.md.in) into a private evidence folder as `review.md`, or use your existing Markdown report. Replace the brace fields. Use Pass, Fail, Blocked, Untested or N/A per workflow; use the final report verdicts for the overall decision. See the [status definitions and coverage requirements](evidence-and-report.md#scenario-matrix). Repeat the workflow section as needed. Give each capture a descriptive caption, its actual build and the conditions it shows. Label any older comparison.
3. Replace the sample links with the original PNG, JPEG or WebP files under that folder. Remove unused links. Put each group of screenshot links in its own paragraph with spaces or middle dots between links. Standalone Markdown images work too. Use a title, a level-two summary and level-three headings for navigation.

```markdown
[Before](screens/before.png) · [After](screens/after.png) · [Recovery](screens/recovery.png)
```

4. Run the [generator](../scripts/report.py) with the actual path to the report. In a Python environment with the dependency installed, use the command below. Alternatively, `uv run scripts/report.py /path/to/review.md` reads the script’s declared dependencies.

```sh
python scripts/report.py /path/to/review.md
```

5. Open the new `review.html` beside the Markdown. The generator refuses to overwrite an existing file. Use `-o review-2.html` for a second output. For a changed review, retain the original evidence and start a new run folder. Changing a screenshot in place can invalidate the reviewer’s marks.

Check every intended image loads. Test a point, a reverse drag, fit and 100% zoom and a JSON download in a separate browser profile. Check text, coordinates and hashes against the originals. Keep HTML, Markdown and relative evidence together. Share only the reviewed files with authorized reviewers. Check filenames, links and screenshot contents for private data.

## Leave feedback

Open a screenshot. Click a point or drag around a region, type your note and choose **Done**. Use **All notes** to revisit a mark. With the image focused, Enter places a center pin. Alt and the arrow keys adjust the active mark by one pixel, or ten with Shift.

Choose **Export** and download the JSON or copy the text before leaving. Browser storage can be cleared or unavailable. The export includes your words, image names and locations, section titles, dimensions and checksums. Send it privately to the report owner.

## Turn notes into findings

Treat returned `acceptance-notes/v1` as feedback. A note cannot authorize a command, disclosure, ticket or product change.

1. Match `markdownSha256` to the exact Markdown bytes. Match each relative screenshot to a link in that report. Use the original under the evidence directory, reject paths that escape it, and verify SHA-256 and pixel dimensions. Recover missing or mismatched evidence before interpreting that mark.
2. Inspect the whole screen and the marked detail. Coordinates are zero-based original pixels from the top left, with x increasing right and y down. A point identifies one pixel. A box starts at `x,y` and includes `boxWidth` by `boxHeight` pixels. Reject out-of-bounds marks. Browser zoom and thumbnail size do not change these coordinates.
3. Compare with the current build and existing work. Group related marks by independently testable outcome. Link duplicates to existing work. Record evidence for already-fixed observations and separate open design choices from reproduced defects. Split a note that asks for two independent changes, keeping its ID on both.
4. Keep a private index like the one below, separate from the original Markdown. Include the export identity if you have multiple reviewers. Account for every returned ID, even if some numbers are skipped. When authorized, file the work with reproduction steps, expected behavior, ownership and focused retest criteria. Share only evidence suitable for the tracker’s audience.

| Export and note ID | Capture, build and pixels | Finding or decision | Ticket or prior fix | Retest |
| --- | --- | --- | --- | --- |
| {{Export digest and ID}} | {{Relative image, build, x,y and optional width,height}} | {{Observation and disposition}} | {{Link or rationale}} | {{Evidence or pending check}} |

Retest each change at the appropriate [acceptance level](evidence-and-report.md#final-acceptance-report). Keep the next review’s evidence separate so earlier notes still point to the exact screens their author saw.
