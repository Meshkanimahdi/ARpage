# Scheduled-task prompt changes for V2 (2026-12-16)

The stored prompts can be changed only from the publisher conversation. When Mahdi asks there, replace the lines
below in the four REEL PREPARE tasks and add the lines to the publish and analytics tasks. Until then RUNBOOK §V2
and §0000 override the old lines (the note at the top of RUNBOOK.md says so).

## REEL12 PREPARE (main), REEL21 PREPARE (main)
Re-read list: add `§V2, §0000, §000` to the RUNBOOK sections.
Replace mandatory item (1) with:
> (1) real pictures lead the reel (RUNBOOK §0000 rule 2): real photos and footage of the subject plus photoreal
> panels made for each beat, `visual_mode` image or mix; code-drawn motion from the skill is a layer on top, never
> the reel; nothing that `news-reel/blocked_looks.json` blocks;

Replace mandatory item (5) with:
> (5) the cover is the house cover, the REEL-080 Buffett template (`news-reel/cover_house.mjs`), picked from 8
> candidates = 4 wordings on 2 photos (`meshkani-pro/scripts/cover_candidates.py`); no designed graphic covers;

Add:
> (7) the V2 controls: five candidates with a reason each, `story.entities` / `event` / `claim` and the repeat
> check, every critic verdict accepted only through `news-reel/critic_check.py` with this run's slot, run, content
> and revision (critics write their file and never use send_message), and the independent review of the first
> three seconds (`hook_frames.py`, `critic_hook.json`).

## REEL12 PREPARE (retry), REEL21 PREPARE (retry)
Replace «a motion prompt from the skill with its structure kept» / «the motion skill» and «a designed cover with the
headline system and grid variety» with:
> real photos, footage and photoreal panels lead the reel (`visual_mode` image or mix), code-drawn motion only as a
> layer, nothing in `news-reel/blocked_looks.json`; the house cover (`news-reel/cover_house.mjs`, the REEL-080
> template) picked from 8 candidates; the V2 controls (five candidates, the repeat check, `critic_check.py` on every
> verdict, the hook review)

## PUBLISH 09:00 carousel, REEL PUBLISH 12:00, REEL PUBLISH 21:00
Add:
> Create the reel, story and carousel-parent containers with `create_container()` of
> `meshkani-pro/workbench/ig_publish.py` (AI label on), read the label back from the published media id
> (`label_readback`, RUNBOOK V2.3), then run `record_windows(run_id)` (RUNBOOK §5.w).

## ANALYTICS (daily)
Add:
> Run `record_windows()`, the look guard with `--apply` and the account follower split (RUNBOOK §5.w, V2.4).

## PREPARE 09:00 carousel (main, retry)
Add:
> Slide 1 is the house cover in 4:5 (`cover_house.mjs` with `h: 1350`) when the story has a real photo of its
> subject; critic verdicts go through `critic_check.py`.
