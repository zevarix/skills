# Review screenshots offline

Turn a Markdown report and original screenshots into a local review gallery. A reviewer can mark a point or a region and return one JSON file. The screenshots stay in the report folder. The viewer runs in a browser without a server, an account or an AI agent.

## Try the example (no agent required)

The [worked example](../assets/example/review.md) uses original screenshots from a tiny demonstration app, not private acceptance evidence. If you already installed or downloaded the complete skill directory, open [review.html](../assets/example/review.html) from that local copy. Open a screenshot, click or drag a box, write a note, and export it.

To obtain the files and regenerate the gallery from scratch, install Git and [uv](https://docs.astral.sh/uv/getting-started/installation/) (or use Python below). Run these commands from a folder where you want a new checkout:

~~~sh
git clone https://github.com/zevarix/skills.git
cd skills/skills/acceptance-testing
uv run scripts/report.py assets/example/review.md --guides assets/example/guides.json -o regenerated.html
~~~

Open assets/example/regenerated.html in your browser using your file manager. The existing review.html remains unchanged. No server, agent installation or account is needed. The screenshots and source Markdown must stay alongside the generated HTML.

Without uv, Python 3.10+ works too. In your chosen Python environment run:

~~~sh
python -m pip install "markdown-it-py>=4,<5" "Pillow>=12,<14"
python scripts/report.py assets/example/review.md --guides assets/example/guides.json -o regenerated-python.html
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

1. Copy the entire [Acceptance Testing skill](../SKILL.md) directory, including `scripts` and `assets`. Work from that directory. The generator uses Python 3.10+ with `markdown-it-py` 4.x. Guided generation also uses Pillow 12 or 13. Reviewers need only a browser.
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

## Optional portable review

Keep the ordinary offline folder by default. For another device, make a single HTML copy only after reviewing the intended audience, filenames, full pixels, image metadata, captions, guide questions and every line of report text. Original bytes include embedded metadata. Visible text including link labels travels with the page. If anything needs redaction, prepare and approve a separate report before proceeding.

From the skill directory, run this command for the public example.

~~~sh
uv run scripts/report.py assets/example/review.md --guides assets/example/guides.json --portable-from assets/example/review.html
~~~

The generator compares a fresh ordinary rendering with the reviewed HTML before writing **review.portable.html** beside it. Supply the same guide file, or omit `--guides` for a plain gallery. A changed or missing capture, stale guide or different renderer can prevent a match. Inspect and approve a fresh ordinary report under a new name in that case. Never overwrite the original or its notes. Use `-o` for another new filename.

The copy embeds the gallery images at original resolution, captions and controls. Other links become text. The relative screenshot names, original image checksums and Markdown digest stay the same. Base64 adds about a third to image size. Open the copy alone in an empty directory with networking disabled to check all screens, guide positions and export. Check its SHA-256 after transfer. Keep the working folder, Markdown, return files and logs private.

### Temporary access in a browser

1. Obtain fresh explicit approval for the exact file, transport, reviewers and expiry including time zone. Prefer private file delivery when available. Creating the copy starts no service.
2. For a timed review, use an approved HTTPS gateway on a separate origin with named-recipient authentication and server-enforced expiry. Have the gateway return only this file at one route after checking authorization on every request. Disable caching (`Cache-Control: no-store`), directory listings, uploads, analytics and credential logging. Never serve the evidence directory or repoint another service. Share only a clean URL. Keep credentials out of URLs and logs and send any separate code privately.
3. Rehearse first with the public example. In a fresh profile confirm anonymous and incorrect sign-ins reveal no report, including through direct asset paths. Confirm the authorized reviewer can open the page, jump to an image, annotate and download the JSON. Check that an authenticated request for a sibling file fails. Check automatic expiry with a new request using a previously valid session. In a separate rehearsal stop access early and verify another fresh request fails. Resolve any failed check before sharing.
4. Ask the reviewer to export frequently and **before leaving**. Notes stay in that browser profile and origin when storage is available. A restricted or private browser may forget them on reload or exit. Download the JSON or copy the export text and return it privately through the agreed channel. A different device or link may start empty. Keep earlier exports and label each separately for reconciliation. The viewer has no server sync or import.
5. After return, revoke access and remove just the temporary delivery copy. Verify from a fresh connection that it is unavailable and existing services are unchanged. Expiry cannot recall a loaded page, saved files or screenshots. Keep the original gallery for checking the returned report digest, image names, dimensions, checksums and note coordinates.

## Point to a decision

Leave routine evidence unmarked. A marker helps when you need a decision on a specific control or a comparison within a screen. Ask one short question in plain text and name the target so a reader can understand it without seeing a shape. Related controls can share a question.

Make a separate JSON array like [the worked example](../assets/example/guides.json). Keep one object per marked screenshot. Use the original relative filename with forward slashes, its SHA-256 in lowercase hex and its displayed, unscaled pixel dimensions. Copy the values from the evidence manifest or check them against the original. Use zero-based coordinates from the top left. A pair places an arrow tip at a pixel. Four integers draw a rectangle from the given pixel with the given width and height.

```json
[
  {
    "screenshot": "after.png",
    "sha256": "8b0ada5e0eec3cc6faf507ab0d631fc4ec0d25b22aec060793ce94cd69561f01",
    "width": 800,
    "height": 450,
    "question": "Does the empty list make it clear that Add task creates the first task?",
    "marks": [[700, 155], [250, 282, 300, 65]]
  }
]
```

Pass `--guides path/to/guides.json` when generating the HTML. The generator checks the screenshot against the gallery, reads image dimensions with Pillow, and rejects stale hashes and invalid marks. Omit the option for a plain gallery. The guide is embedded in the HTML. Keep the original Markdown and images unchanged when adding one. They determine the report and note identities. Keep the original export as a backup, especially when changing the HTML filename or browser profile.

Open the marked screen, check the arrow or dashed box in Fit and 100%, then check an unmarked screen. **Hide markers** leaves the question readable. Author markers take no input and never count as notes or appear in exported JSON.

## Leave feedback

Gallery numbers follow report order. Open a screenshot and press **G** outside an editor, enter its number, and press **Enter** or choose **Go**. Press **Escape** in the field to cancel the jump. Use the left and right arrows outside text fields to step through images. Screenshot numbers and exported note IDs are independent.

Click a point or drag around a region, type your note and choose **Done**. Use **All notes** to revisit a mark. With the image focused, Enter places a center pin. Alt and the arrow keys adjust the active mark by one pixel, or ten with Shift.

To resize a saved box, select its number or its entry in the notes list. Drag a yellow corner in Fit or 100% and release to save. Press Escape during the drag to cancel. With the note selected, Ctrl + Alt + arrow keys adjust the right or bottom edge by one original pixel. Add Shift for ten. Dragging on an empty area starts a new note.

Choose **Export** before leaving. Use **Download JSON** and check that the named file appears in your downloads. Some embedded browsers silently suppress downloads. The viewer cannot confirm that the file was saved.

You can always choose **Copy JSON** instead. If clipboard access fails, copy the selected text with Ctrl+C, Command+C or your device’s Copy action. Paste the complete text, from the opening brace to the final closing brace, into your private conversation with the report owner. Check the pasted text or attachment before closing the report.

Browser storage can be cleared or unavailable. The export includes your words, image names and locations, section titles, dimensions and checksums. Images stay on your device.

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
