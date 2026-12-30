# meshkani.pro cloud publisher — runbook

This file is the operating procedure for the scheduled cloud runs that research,
design, store and publish one Persian package per slot about how AI and the world change daily life (§00) for the
Instagram account `meshkani.pro`. Each scheduled run starts a fresh Claude
session and is told which phase to run: **PREPARE** or **PUBLISH** (posts, §1–§2) or
**REEL_PREPARE** / **REEL_PUBLISH** (the daily reel, §4–§5).

Daily schedule (Tehran, user rule **2026-11-10**, replaces the 2026-10-24 table). Mahdi: «تعداد ریلزها رو بکن دوتا
در روز یکی همون ساعت ۱۲ یکی هم ۹ شب، روز هم یه پست اسلایدی» + carousel at 09:00 (his pick).

| time | what is published | prepared at (main, retry) |
|---|---|---|
| **06:00** | ANALYTICS: the daily review that starts the day (§6) | — |
| **09:00** | carousel post + 3 stories, **every day** (§1) | 06:30, 07:30 (after ANALYTICS) |
| **12:00** | reel + its story (the day's strongest "hero" topic) | 18:45 the evening before, finished 09:45 (§4.A); empty → backup reel |
| **21:00** | reel + its story | 09:45 the same day, finished 18:45 if paused (§4.A); empty → backup reel |
| **22:10, every 3 days** | PIVOT_REVIEW (§6b): deep page analysis; no virality → find why and pivot | — |

**Operational revision V3 · 2026-12-16 · proposed for rollout.** Apply §0 controls, account checks, locks,
approval boundaries and budgets throughout. For creative and analytic conflicts use §P, then §V3, §V2, §0000, §000,
then earlier instructions. The opening schedule controls. Replace stored prompts using TRIGGER_PROMPTS_V3.md
after staging validation. Until the installed version is checked, mark scheduler adoption unverified.

**Workbench start (2026-12-19, blocking, first step of every run that touches Instagram, Drive or the sheet).**
The Composio workbench is shared with other sessions; its global helpers were overwritten on 19 Dec (`_sx`, `teh`,
`perf_refresh` with other signatures) and its Composio login dropped for two hours (every call 401). So each run first
calls COMPOSIO_SEARCH_TOOLS with `session: {generate_id: true}` and passes that session id to every workbench call,
then runs `exec(open('/mnt/files/meshkani_helpers.py').read(), globals()); helpers_ok()`. `{}` means ready. If the
file is missing or `helpers_ok()` names a problem, paste `meshkani-pro/workbench/drive_bridge.py`, `analytics.py`,
`ig_publish.py` and `session_helpers.py` in that order and check again. If the workbench still answers 401, use the
direct tools for that run: COMPOSIO_MULTI_EXECUTE_TOOL / COMPOSIO_PROXY_EXECUTE for Instagram (account
`instagram_beath-billow`) and the Google Sheets / Google Drive connectors for the sheet and files; log
`workbench_down` once. Wikimedia API calls send `User-Agent: meshkani-pro-bot/1.0 (https://meshkani.pro)`, wait 1 s
between calls and retry an empty answer twice with 10 s and 30 s pauses.

**No-ask rule (Mahdi 2026-12-18, blocking, overrides any wording below that says to ask, wait or get approval).**
Mahdi: «قراره برای هر تولید و انتشار اینقدر تایید بگیره از من؟ این چه اتوماسیونی هست». Scheduled runs never ask Mahdi
and never wait for an answer. Inside the existing rules and budgets, decide, log the decision in Automation Log, and
continue. Standing approvals that need no question:
- every paid call already in the pipeline (image boards, one new cover background, TTS) within this runbook's
  budgets (for a reel at most 3 image frames, §4 image budget; for a post two image calls) and the provider key
  limits; a call over a budget is skipped, logged, and the run continues without it;
- the first full render plus **one** full re-render per reel, and any number of partial re-renders (only some
  parts of the video); a second full re-render is not allowed, so take the best passing version or mark it
  `FAILED`, log it, and move on;
- publishing a READY package in its slot, and the §4.0a backlog and `low_score` paths.
Only these stop a run and are reported (never asked as a question that blocks the slot): a factual error, a broken
file, a policy risk (copyright, a fake quote, a generated likeness of a real person, an unlabeled generated frame),
an account or setting change, or a spend type not already in this runbook. Report it in one line and end the run.
If a tool call is denied by the session's permission check, do not ask Mahdi: retry once in the plain form
`python3 meshkani-pro/scripts/<script>.py …` or `node news-reel/<script>.mjs …` from the repo root (no `cd … &&`,
no `VAR=… ` prefix, no pipes or chains), since only that form matches `.claude/settings.json`; if it is denied again,
log `permission_denied` with the command name and continue without that step.

**§P. Production policy for reels (Mahdi 2026-12-18, blocking; read after the No-ask rule and before §V3; where an
older section tells a run to build an engine, follow §P).** Mahdi: «اصلاحیات لازم رو روی همین سیستم … انجام بده تا راه
بیافته با بهترین کیفیت چه برای کاور، سیاست‌گذاری و سبک تولید تصاویر برای ریلز». The 18 Dec fault review found that
reels failed because each one built a new engine by hand, facts were checked after the voice, and narrator rules were
checked only at the final gate. From now on:
1. **One engine.** Every reel is an image film on `news-reel/photo_story.html`, driven only by `story.json`
   (`engine: news-reel/photo_story.html`, `motion_prompt: photo-story`, `visual_mode: image` or `mix`). No engine file
   is written or edited inside a production window. A missing feature is logged as `engine_request` in Automation Log
   and the reel is made with what the engine has. `motion_category` names the story shape (REPORT, TEST, EXPLAIN, MYTH,
   HOWTO, PROFILE) and may not repeat the previous reel; `acc` (the accent colour) may not repeat the previous reel.
2. **Pictures.** Real photos of the real subject come first (press, product or report photos, each with its credit
   on screen and its source in `cover.json` / `story.json`). The other shots are photoreal Seedream 5.5 frames made for
   this reel only: one `board4` (four 9:16 panels), a second `board4` only when a beat would otherwise repeat a
   picture. Every generated shot carries «تصویرِ ساخته‌شده با AI» (the engine adds it from `kind: ai`). No drawn
   characters, icons, UI mock-ups, dotted or grid backgrounds, no generated likeness of a real person, no readable
   text inside a generated frame. A wide real photo is used full height with a sweep, or as a vertical composite
   (photo over its own blurred fill); never stretched. Boards are cut and photos composed with
   `python3 news-reel/photo_prep.py cut|jpg|fit|cover` (no inline scripts). No shot holds longer than 4.2 s; no picture is used on two
   beats in a row. **Photo sources, in order (2026-12-19, Wikimedia throttling cost reels on 18–19 Dec):** (a) Wikimedia
   Commons with the Workbench-start rules; after two empty or throttled answers go on, do not wait longer; (b) the
   company's or institution's own newsroom, press kit or product page, credited to the owner; (c) when a host refuses
   this container, fetch it server side with workbench `fetch_to_drive(url, folder_id, name, mime)` or
   `refs_to_drive(urls, folder_id)` (drive_bridge.py) and download it from Drive. Never news-agency photos (AP, Reuters,
   AFP, Getty) or another page's post. No usable real photo is not a reason to skip a reel: use photoreal frames.
3. **On-screen text.** Word-synced captions sit in the upper third (the engine does this). Each beat has at most
   one chip, stamp, big number, heading or list; an overlay leaves with its shot; a number or name on screen must be
   in `allowed_claims`.
4. **Cover.** The house cover only (`cover_candidates.py` → two blind reviewers → `cover_pick.py`): a real photo of
   the subject, recomposed to 9:16 so the face or object sits in the upper half and nothing important is under the
   text; four wordings × two photos; line 1 says what happened in words the sources support, line 2 is the viewer's
   stake. A wording that names a company for something it did not do, or turns «some» into «all», is rejected.
5. **Order of work (each step blocks the next):** topic scan and `concept.json` → `concept_gate.py lint` (now also
   checks the narrator voice and gender rotation) → write `story.json` with `sources`, `allowed_claims` and the source
   text saved in the package (`sources.txt`) → **facts critic** (independent, compares every sentence, overlay and
   cover wording with `sources.txt`, writes `critic_facts.json` with `text_sha`) → `python3 news-reel/facts_gate.py
   --dir <pkg> check` → only then `story_voice.mjs` (it refuses a text that has not passed the facts gate, exit 6, or
   the voice gate of §4.V, exit 7; the voice pass comes before the facts critic, because tags are part of the text) →
   images → `reel_render.mjs --page=photo_story.html --mode=check` (no ISSUES) → preflight and hook review → video →
   assemble → `reel_gate.py`. A change to the narration after the facts gate means a new facts review of the new
   text; nothing else is re-run because of it.
6. **Time budget (publish time minus):** concept and facts passed by −105 min, voice and pictures by −85 min, first
   full render started by −60 min, READY by −15 min. A run that is behind at a checkpoint drops optional work (second
   board, extra overlay, third headline round) instead of the checks. A reel that is not READY at −5 min is marked
   `FAILED` with the step it stopped at; the slot is not filled late.

**§4.A Ahead production and backup reels (Mahdi 2026-12-19, «Apply all three», blocking; overrides every scheduled
prompt that says "today's 12:00/21:00 reel" or "stop quietly if READY", and §2.1/§5 where they say "log and stop").**
Cause: from 16 to 19 Dec 4 of 12 slots went out, because a 2–3 h production started 2 h 15 min before the slot and a
late failure left the slot empty. From now on a reel is built at least `reel.lead_minutes` (360) before its slot, and
an empty slot is filled from a pool of ready evergreen reels.
1. **Which slot a REEL_PREPARE run builds.** Run `python3 meshkani-pro/scripts/tehran.py reel plan` and read the Drive
   slot file of every slot it lists. (a) A slot already in progress (`RESEARCHING`…`QA`, with work saved) is finished
   first, whatever its lead, while the §P time budget still allows READY by −15 min. (b) Otherwise the target is the
   earliest slot with `buildable: true` whose file is missing, `FAILED` or `SKIPPED_*`. (c) If none, top up the backup
   pool (point 3) when it has fewer than 2 `AVAILABLE` reels, else stop quietly. Steady state: the 09:45 run builds
   today's 21:00, the 18:45 run builds tomorrow's 12:00 (paused at 20:47 if needed, finished by the next 09:45 run).
   A retry run (10:45, 19:45) takes over a stale slot (§1.1) or works on the backup pool; it never starts a new slot.
   A backup build has no slot deadline: it pauses like any build and the next run with no slot target resumes it.
2. **Building ahead.** Mark the package `"built_ahead": true` in `story.json` and the slot file, with `publish_at`.
   Before `concept_gate.py` and `reel_gate.py`, append to the local `motion_history.json` copy the `gate.history_entry`
   of every READY reel that will air before this one, in air order, so voice, gender, category, accent and cover are
   checked against the reel that really comes before. The narration, overlays, caption and cover do not say when
   (امروز، دیروز، امشب، این هفته, today…: `facts_gate.py` and `reel_gate.py` fail on them); write the event's date in
   words where it matters. A topic still counts as hot when its anchor is under 72 h old at `publish_at`.
   **Never run across a publish.** A prepare turn that is still working at 11:47 or 20:47 for another slot saves its
   state (slot file status, `resume` = the step reached, `work/` kept) and ends the turn, so the publish run can start;
   the next REEL_PREPARE run resumes it under point 1a. A retry run delivered after 11:45 or 20:45 stops at once.
3. **Backup pool.** Drive `_automation/backup_reels/<REEL-NNN>/` holds complete packages that passed every gate of §P
   (facts gate, concept gate, critics, cover pick, `reel_gate.py`): `reel.mp4`, `cover.jpg`, `story.mp4`,
   `caption.txt` and the package files `reel_gate.py` reads, plus `backup.json` {content_id, created, expires (created
   + 14 days), status AVAILABLE|USED, voice, voice_gender, category, acc}. `story.json` has `"backup": true`. Topics are
   evergreen only: a myth checked with evidence, a scam and how to spot it, family readiness (internet cut, blackout,
   earthquake), a how-to that does not depend on a date; facts that hold for at least 14 days, no day words. Keep 2
   AVAILABLE with different narrator genders, categories and accents, so one always passes the publish-time gate.
   Reels row: status `Backup`, Scheduled blank. An expired backup is not published: re-check its facts and extend
   `expires`, or mark it USED with note `expired`.
   **Evergreen heat (Mahdi 2026-12-20, «اصلاح گیت را بساز»):** a backup's `concept.json` sets `story.heat:
   "evergreen"`, `story.backup: true` and `story.evergreen_source {url, date_checked}` (the source re-checked live
   within 3 days of `story.date`). `concept_gate.py` then skips the anchor-age and hot/fresh rules; every other check
   stays (repeat check, facts gate, day words, practice spacing). An evergreen reel never counts as hot: the reel after
   it must be hot. Tests: `python3 news-reel/tests/test_evergreen.py`.
4. **Filling a slot (REEL_PUBLISH).** When the slot file is missing, `FAILED`, `SKIPPED_*`, still `RESEARCHING`…`QA`
   at the start of the publish run, or its publish-time gate fails, take the oldest AVAILABLE, unexpired backup whose
   `reel_gate.py` passes against the live `motion_history.json` (download its files from `backup_reels` first). Write
   the slot file `READY` with `"backup": true`, the backup's content and the earlier state kept under `replaced`, then
   publish it by §5 steps 4–11 with the AI label, set `backup.json` status USED and the Reels row Scheduled. If no
   backup passes, log `no_backup` and stop; the slot stays empty. An unfinished package of that slot keeps its files
   and is resumed for the next free slot only if its facts still hold and the day-word check passes; else `FAILED`.

**§4.V Every spoken text goes through both voice skills first (Mahdi 2026-12-30, blocking, applies to every format).**
Mahdi: «محتواهای اینستاگرام داره صداهاش خیلی بد تولید میشه، لطفا هر متنی که میخواد به صدا تبدیل بشه از این دو مهارت اول عبور
بده… این یه قانونه». It covers reels, backup reels, story cuts with a voice, promos, talking videos and any other TTS, with
any tool, and overrides older voice text in this file where they differ.
1. Load `skill-elevenlabs-tts` and `persian-ai-dialogue-writing` with the Skill tool (or read
   `.claude/skills/elevenlabs-tts/SKILL.md` and `.claude/skills/persian-ai-dialogue-writing/SKILL.md`) in the same run, before
   the text is final. Knowing them from an earlier run is not enough.
2. Rewrite the text with them: an emotion tag right before the words that carry the feeling (the opening line and at least 60%
   of the beats, three or more different tags, never one that fights the line), sentences of 5 to 12 words, spoken register,
   numbers as Persian words, English names in Latin (never `{Samsung|سامسونگ}`; `pron_test.mjs` chooses the sound), vowel marks
   only on the syllable that is read wrong, no Finglish, no pause tag next to punctuation. If a person would not say a line
   that way, write two or three versions and keep the simplest.
3. `python3 news-reel/voice_gate.py --dir <pkg> sha`, then write `<pkg>/voice_pass.json`: `{"text_sha": …, "skills": {…}`
   (both from the sha command), `"delivery": {"<beat id>": "how this line should feel and why its tag fits"}}`.
4. `python3 news-reel/voice_gate.py --dir <pkg> check` → pass → facts critic → voice. `story_voice.mjs`, `reel_voice.mjs` and
   both `voice/generate.mjs` stop with exit 7 without the pass. A failed line is rewritten; the gate is never bypassed.
5. The gate checks form, not feeling, and the speech-to-text score does not hear a flat voice (the untagged REEL-126 lines
   scored 0.97 to 1.0). A high score alone never proves a good voice.
A reel that was READY before this rule keeps its audio; every voice run after it follows §4.V.

**Topic rules (Mahdi 2026-11-10, blocking):** «ریلز صدای جعلی قبلا منتشر شده، پس تکراریه… تو تاپیک‌ها مورد دیگر انتخاب کن».
Run the live scan first (§000). Record the winner in Topic Bank, or use a verified eligible bank entry
when nothing is hot. Check both reels and posts, require a documented new fact for updates per §V2.2,
and mark Used after READY. Week Plan is advisory, except rows marked `Mahdi` (below).
**Week Plan rows marked `Mahdi` are binding (Mahdi 2026-12-20, «Make plan binding»; overrides §000 hot-first, §00.13
and the Topic Bank order for those slots).** Mahdi picked them from the page's best reels and from live occasions
(«الان همه چیز شده کریسمسی و این فرصت خوبیه»). A prepare run that builds slot date D (ahead or not, §4.A) reads the
`Week Plan` row of D whose column F starts with `Mahdi`: column B for the 09:00 carousel, C for 12:00, D for 21:00,
and builds that topic and angle. Everything else stays: live check of every fact against the official source named in
the row (or a better primary one), the facts gate, the concept gate with the repeat check, the cover pick and all
§P steps. A `Mahdi` row topic with no recent news anchor uses `story.heat: "evergreen"` with `story.plan_row {date, slot,
owner, text}` copied from the row (owner = column F) and `story.evergreen_source {url, date_checked}`, so the concept
gate's hot/fresh rule does not replace it (see §4.A.3 «Evergreen heat»; this also covers the 09:00 carousel of a `Mahdi` row, column B). Only these replace a planned topic, each logged with the reason in Automation Log: (a) its facts do not
verify or it fails the concept gate after 3 rounds: take the closest topic of the same family (myth check, readiness,
job, scam, occasion, famous story) from the live scan or Topic Bank; (b) a §000.10 world-figure or major breaking
story, at most one slot a day, never an occasion slot on its own day. An occasion topic is never moved to a later
date. PIVOT_REVIEW (§6b) and every other run never overwrite a `Mahdi` row; they plan only dates without one.
**Pronunciation (Mahdi 2026-11-10, method changed 2026-12-30 by §4.V):** a Persian word the voice may misread goes in
`news-reel/fa_respell.json → words` with the vowel mark on the wrong syllable, e.g. نجارها → «نَجّارها» (it was read
NEJJARHA). No Finglish: eleven_v4 spelled some of it out letter by letter. Listen to every job/group name.
**Covers (Mahdi 2026-11-10):** a realistic photo with a headline on it, not a graphic YouTube-style thumbnail: little
or no pills/boxes/strokes; when the reel calls out a group (e.g. «نجارها»), the cover shows a real-looking person of that
group (hands/back/three-quarter, no real person's likeness) and the group's name is in the headline.
**Covers close to real life (Mahdi 2026-12-31, blocking, every reel and carousel from now on).** «باید کاورهایی رو انتخاب کنی که
به واقعیت اجتماع نزدیک باشه، هر چیزی که سریعتر قلاب بندازه مثل شغل و یا اتفاقات واقعی». He picked candidate 6 of REEL-126 (a
courier on his motorbike chasing a carrot, «راننده یا پیکی؟») over the reviewers' winner (a phone in a boss's chair).
- At least one of the two cover photos shows a person at work or a real event from daily life in Iran that the story is about
  (courier, shop, queue, bill, classroom, family at home), and at least two of the four wordings name that person or event.
  A visual joke is welcome when it happens to that person; an object alone (phone, router, chart) is the second choice.
- The two blind reviewers get this rule in their brief and score `stake` and `relevance` by it: would the person it is about
  recognise their own life in one second? On a tie, or a gap of 3 points or less, the picture closer to real life wins.
- Everything else stays: no real person's likeness, no invented event shown as real, AI tag, sources for every claim.
**Cover policy:** §V3.1 governs every reel and carousel opening. The old rotation of six headline styles,
fixed gold accent and freely moving headline stack are retired. Keep the REEL-080 visual hierarchy.
**Topics that win (Mahdi 2026-11-13, blocking):** «برو تو موضوع‌های جذاب‌تر… همش داری زندگی رو وصل می‌کنی به چت‌بات‌ها؛
دنبال موضوعاتی باش مثل اون‌هایی که ریچ خوبی گرفتند و فالوور آوردند». The page's real hits (Performance tab): «همه می‌دونن… ولی
یه هوش مصنوعی می‌پرسه: از کجا؟» (296k reach, 45.8k shares), «خودتو برای جنگ آماده کردی؟» (144k, 33k), «شغلت امن بمونه… لوله‌کش
شو؟» (103k, 10k), «اینترنت قطع شد، گوشیت آماده‌ست؟» (57k, 15k), the voice-clone call (385 shares). So every reel comes from one of
these families: (A) myth-busting — a belief «همه می‌دونن» checked with evidence; (B) crisis readiness for the whole family (war,
internet cut, blackout, water cut, earthquake); (C) job security / which jobs survive; (D) scams that take money from families;
(E) a strange, true AI news story people retell. The AI angle is the narrator or the evidence, NOT "ask a chatbot to …" as the
payoff. "Use a chatbot for X" how-tos are at most 1 in 6 posts. Topic Bank rows are tagged with their family; new topics in
these families are researched into the Topic Bank first (verified sources), then planned.
**Motion (Mahdi 2026-11-13):** «سبک موشن‌هاتو پیشرفته‌تر کن». Prefer catalog prompts not yet built (3D, real-camera, kinetic
type with depth, shadow theatre, stop-motion) and build their own engines; never the "photo + caption pill" template two reels
in a row; style_distinct and motion_richness must reach 6 before READY whenever there is time to fix.
**Sound (Mahdi 2026-11-13, blocking):** «به هیچ عنوان از API الون‌لبز برای ساخت موسیقی و افکت استفاده نکن، فقط از کتابخونش».
Music only from news-reel/music/*.mp3 and effects only from news-reel/sfx/*.mp3. reel_assemble.py, slides_music.py and both
sfx/generate.mjs refuse generation. ElevenLabs is used for the narration (TTS) only.
**Voice (Mahdi 2026-11-13, blocking):** follow the elevenlabs-tts skill exactly: an English audio tag where the emotion turns
(one short lowercase tag per sentence or clause, matched to the meaning — [serious], [worried], [whispers], [firm], [warmly],
[excited]…, never the same tag twice in a row); English terms written in English (ChatGPT, Plantix, deepfake, VPN…) and passed
through pron_test.mjs; any Persian word the voice can misread written with the vowel mark in fa_respell.json (e.g. سم → «سَمّ»,
it was read SEM in REEL-049); numbers as words. After the voice, read voice/flags.json and re-voice every flagged
beat whose word is a real misread before assembly.
**Flat-lay assembly style (Mahdi 2026-11-11, 2–3 reels a week):** «ازین سبک موشن‌ها هم تو برنامت بگذار، دارک بودنش مد نظرم نیست».
Reference: a top-down knolling scene in layered paper-cut. Realistic objects of the topic (e.g. for realtors: keys, a house
model, a contract, a phone with a listing, a calculator) drop in one by one around a round centre emblem that carries the
Persian headline. Each object casts a soft shadow and lands with a small settle, while a slow parallax push-in runs, with
torn-paper edges and a thin warm rim. After about 4–6 s, a torn-paper or zoom-through transition moves into the story
(UI/demo/photo plates). The palette must be LIGHT (cream/kraft/off-white paper, warm accent), never the reference's black
and gold. Build it as code motion: separate cut-out PNGs (generated or segmented) on an HTML page, never a single still.
Each object should also come back in the reel at the beat that names it. Quota: 2–3 of the week's 14 reels, spread across
the week (never two days running). Record `"style": "flatlay_assembly"` in story.json and the motion_history entry.
The Week Plan marks those slots.

Retired 2026-11-10: the 09:00 and 15:00 reels and the every-other-day 12:00 carousel. Caps: 1 carousel + 3 stories
and 2 reels + 2 reel stories + 2 trial copies (§5 step 10b) a day. Slots: post `09:00`, reels `12:00` and `21:00` (`config.json`, `tehran.py`).
Older text below that names 09:00/15:00 reels or a 12:00 carousel is superseded by this table.

Publish runs start at :57 the hour before. Each reel (one story that matters to the viewer's daily life, §00; news-reel/STORY_SPEC.md) is
also shared to the Story and published a second time as a trial reel (Mahdi 2026-12-31, §5 step 10b). The comment and DM responder runs separately (responder/).

Source of the rules: `TASK_SPEC.md` (standing task + cloud overrides) and «دستور کار انتقال انتشار محتوای meshkani.pro» (20 Oct 2026).
Where this file and that brief disagree, the brief's safety rules win: never
publish twice, never publish late, never publish unverified content.

---

## V3. Production and learning

### V3.1 One recognizable cover, a new scene for each story

**Owner direction, 16 Dec.** Use REEL-080 as the composition reference. Its portrait, gold and dark palette
belong to that story. Preserve full-bleed photography, a clear focal point in the upper frame, a restrained
lower fade, small factual chip when helpful (up to four words), a white event line, a second line in one
topic-specific accent for the audience stake, MESHKANI.PRO and the required credit. Two lines, nine words
total maximum, accurate and readable at phone size. Use the same type hierarchy and lockup across the grid.
Keep imagery free of rendered text. No decorative UI cards, charts as cover art, random portraits or badges.

1. Write the story before choosing colours. Inspect the last nine grid items. Record the closest three, their
   palettes and camera treatments. Choose a meaningful subject, action, environment, camera distance, light,
   dominant colour and accent. Change the scene AND palette for the next story. A recolour of yesterday's
   image or a new face pasted into the same scene fails. Vary at least two of framing, viewpoint, light and
   environment from the immediate predecessor. Preserve real product colours and accurate identities.
2. Source two genuinely different treatments of the same verified story. A can show the subject close up.
   B can show it being used or the consequence in context. Use eligible, credited photos first. Where allowed,
   generate photoreal editorial illustrations using §1.5.1 references. Never invent a documentary event or
   use a synthetic likeness as proof. Respect existing budgets. Reuse eligible assets before new paid calls.
3. Choose a palette from the scene. Examples only: a consumer device in cool graphite with an ice-blue accent,
   family energy costs in a dusk kitchen with warm apricot, a science story in deep teal with mint.
   If a neighbouring cover already has that mood, change light and framing at source. No fixed sector colours.
   Check the accent against the actual fade and dark chip lettering. Reject low contrast or colour-only emphasis.
4. Supply cover.json with two photos (file, bg_kind, bg_source, credit, fy), four different headlines
   (l1, l2, chip) and an explicit six-digit hexadecimal accent: one `accent` for the story, or one per photo
   (`photos[].accent`) when the two pictures need two colours. Both render in the same local run. The renderer
   has no default colour: a missing accent, or one under 4.5:1 against the fade, is a template issue (exit 5).
   Never count duplicates or request extra image generation for a colour change:
   `cost_ledger.py regen-check` refuses a second image call whose reason is colour, accent, type or wording (exit 8).
5. Run `python3 meshkani-pro/scripts/cover_candidates.py --cover-json cover.json --out work/cover_cands`
   (add `--h 1350` for carousel slide 1). Require eight valid reports, check all eight and their 4:5 crops.
   Keep four wordings × two images. An independent reviewer (dispatched as phase `cover`, V3.4) scores each of the
   eight 0–10 on clarity, stake, relevance, legibility and distinct, or rejects it with a reason, in scores.json
   {scored_by, candidates: {"1": {...} … "8": {...}}}. Keep owner selection rights. Do not waive factual or rights checks.
   V3.1 blind review: add `--orders 2 --seed <run_id>`. Each candidate gets a stable `combo_id` (picture × wording,
   combos.json) and two shuffled order sheets (orders.json). Send each order to a different independent reviewer; each
   rejects first (reason per rejected id), then scores the rest. Pass both files to `cover_pick.py --scores o1.json o2.json`.
   When the winner changes with the order, or the top two totals are within 1 point of 50, a second reviewer scores the
   tied pair and joins with `--close-review`. cover_decision.json keeps the raw scores, rejections, winner_by_order and
   winner_combo_id. Never merge, edit or drop a reviewer's scores.
6. Write fp.json: the design fingerprint {subject, scene, camera, angle, light, setting, palette, accent, source}
   of each picture ({"photos": [A, B]}). Then run
   `python3 meshkani-pro/scripts/cover_pick.py --cands work/cover_cands --scores scores.json --fingerprint fp.json
   --history cover_history.json --prev work/grid/*.jpg --out <pkg>/cover.jpg --content-id <id> [--owner-pick N] --append-history`.
   It takes the best total (or the owner's pick, never a rejected candidate), compares the fingerprint with the
   last nine entries of cover_history.json (same picture source in the nine, or the previous cover's scene,
   palette or accent, or fewer than two changes among camera, angle, light and setting = exit 3), compares the
   picture area (upper 60 percent of the 4:5 crop, above the shared headline fade) with the nine previous grid
   images (a structure difference under 0.30 means the same picture re-used or recoloured, a palette distance
   under 6 means the colours repeat; either = exit 3), renders the winner through
   `cover_house.mjs` and writes cover.jpg, cover_report.json, cover_grid.jpg (centred 4:5 preview),
   cover_small.jpg and cover_decision.json (scores, rejected reasons, winner, compared_ids, closest three,
   difference, image_calls_for_colour). On exit 5 shorten copy or fix framing; on exit 3 change the picture at
   source. Never edit a report to pass. `reel_gate.py` fails without an ok cover_decision.json for the cover file.
   cover_history.json lives beside motion_history.json; until it holds nine house covers the `--prev` images
   carry the comparison. `grid_check.py --house` replaces the old light/dark alternation rule for house covers.
   Fixed house typography is exempt from old layout-rotation rules. Existing visual QA and budget caps remain.

### V3.2 The opening and the cover are separate decisions

Run V2.5 without sound and then with narration. Compare the cover's promise to the first useful answer.
Show the subject immediately. Pick real or photoreal scenes with overlays only where useful. Archive the
actual hook frames and first_answer_s. Track 3-second skips, watch seconds, duration, watch ratio and shares
per 1k reach independently. Never infer a retention curve from an average. Low skip alone cannot select a winner.

### V3.3 Refresh memory before it drives a decision

ANALYTICS builds a staged snapshot from current media, Performance, Windows and motion_history, keyed by
media ID and type. Join creative history by verified content ID. Exclude manual media, tests and duplicate
observations from automated benchmarks. Keep missing fields null. Log unmatched IDs. Separate UTC account
days from Tehran slots. Report absolute follower and non-follower reach alongside reported shares of reach.
Do not force segment totals to equal unique reach. Never assign an account split to an individual reel.

Recompute reels_latest, medians_14d, leaders, laggards and part2_candidates together. The 14-day descriptive
window spans the previous 14 complete Tehran dates. Include n, start, end, measured_at and age basis.
Use matched 48h Windows for decisions, independently of latest-value descriptions. Keep the newest published ID
and the newest measured ID separately. Verify both against the inventory. Never fill a missed window with a
later total. Leave an unavailable comparison null. Preserve historical daily and pivot blocks for audit.
Validate a staged copy, reload it and retain the last good version before updating the existing Drive file.
A failed refresh or missing run marks recommendations unavailable. Log the reason and use verified live research
under §000. Do not allow stale recommendations to select topics or bypass blocks.

Code: `news-reel/memory_guard.py`. ANALYTICS calls `refresh_memory(run_id)` (analytics.py): `build()` makes the
schema 3 view, `commit()` replaces insights.json only when the staged file validates and reloads identically,
keeps the last good copy and writes a status record. Every PREPARE and TOPIC BANK run first calls
`memory_guard.py usable --insights insights.json --inventory inventory.json`: exit 0 = recommendations may be
read; exit 6 = the view is missing, older than 30 h, of the old format or behind the inventory. Exit 6 is not
a stop: production continues from live research and no recommendation, leader list or sequel nomination from
that file is used. A view without schema 3 (the file of 16 Dec, reels_latest at REEL-040) is never usable.

For every recommendation record id, evidence_ids, created_at, expires_at (within 48h), hypothesis, KPI,
comparison group, owner and state. PREPARE records accepted, rejected or deferred plus reason. Re-check against
the current inventory, existing sequels, same-day items, V2 novelty rules and creative holds. A trigger only
nominates a story. Require a sourced new fact. Retire used or expired nominations. Store the resulting content ID
and review outcomes at 24/48/72 h. PIVOT_REVIEW records continue, revise, stop or insufficient evidence.
Older plans, historical lessons and pending proposals never override these checks.

Code: `memory_guard.py rec new | decide | outcome | review | expire | active --ledger recommendations.json`.
`decide` refuses a missing reason, an accepted decision without the produced content id and anything past
expires_at. `outcome` compares with content of the same age and keeps a missing value or a zero baseline as
unknown. Two accepted runs of one pattern in a row under half the same-age baseline at 48 h stop the pattern
automatically for 14 days (`auto_stop`); a stopped pattern cannot be recommended again inside that time. An outcome
is judgeable only with a same-age baseline of at least 3 items above zero; a zero, missing or thinner baseline is
`unknown` and stops nothing. A hypothesis stop is a content decision only: it never writes to blocked_looks.json and
never blocks a visual mode, category or prompt (V3.1). The
decision and its outcomes are copied into the content's package as decision.json.
`memory_guard.py` records `newest_published` (inventory) and `newest_measured` (latest window) separately; a file
whose `reels_latest` lags the inventory is refused, its recommendations are set aside and the run continues with
live research. A consumed sequel nomination never returns to the queue. The pivot block is handed out only while
it is at most 4 Tehran days old.

### V3.4 Evidence and costs

Save concept.json, decision record, final source list, redacted critic requests and verdicts, hook sheet,
cover candidates, render reports, run metadata and sanitized publication evidence in the existing private
package. Keep versions by slot/run/content/revision/phase. Bind the expected critic and requesting session
from the dispatch record. Compare both on return before accepting the V2 routing check. Reject a mismatched
identity, unrecognized phase, missing required score, boolean, nonfinite or out-of-range value. Apply phase
thresholds separately. If automatic binding is unavailable, require documented independent verification before
READY. Keep controls, deadlines and reconciliation intact. Never republish to repair a missing log.

Code. Before each review: `critic_check.py dispatch --dir <pkg> --phase <concept|post|preflight|reel|hook|cover>
--slot … --run … --content … --revision N --critic <reviewer id> --session <this session id>` writes
critic_dispatch.json and prints the routing block (with dispatch_id and requested_by) that goes into the
request and must come back in the verdict. Check with the same ids plus `--session`: exit 0 accepted, 3 fail or
under the threshold (headline_clarity 7, hook_score 7, first answer by 8 s), 4 rejected. The package's run.json
{slot_id, run_id, content_id, revision, session_id} lets `reel_gate.py` repeat the check for the concept, hook
and reel verdicts. Without a dispatch record only independent_verification.json {run_id, content_id, revision,
phase, verified_by, method} is accepted, and the result is labelled manual.
`python3 news-reel/evidence_pack.py --dir <pkg> --out <evidence root> --slot … --run … --content … --revision N
--phase prepare|publish --kind reel|carousel` copies the decision file set to
`<slot>/<run>/<content>/r<N>/<phase>/` with a sha256 manifest, removes signed links, keys, tokens and e-mail
addresses, and exits 7 when a required item is missing (9 when a secret could not be removed). READY needs exit 0.
Publishing goes through `publish_once()` (ig_publish.py): the state is saved before the publish call; a lost or
unclear answer is reconciled against the live feed and recorded as PUBLISH_RESULT_UNKNOWN, never sent again.

For each paid attempt record provider, model, stage, run, content, attempt, provider request ID, usage units,
currency, amount, cost_basis (billed, estimate, credits or unknown) and outcome. Deduplicate by provider and
request ID. Include errors and retries. Track shared session costs separately. Reconcile like periods and keys.
Unattributed differences stay unallocated. No assumed dollar conversion or automatic top-up. Reuse verified
artifacts on retry. Apply existing caps and provider permissions. No secrets, signed links or personal data in logs.

Code: `meshkani-pro/scripts/cost_ledger.py` (`add`, `report`, `regen-check`), one JSONL line per attempt in
`<pkg>/cost_ledger.jsonl`. `gen_image.py` (`--content --run --stage --reason`) and the voice scripts
(`cost_log.mjs`, env COST_LEDGER, CONTENT_ID, RUN_ID) write it themselves, failed calls included. A call
whose price the provider did not return is `unknown`, never a guess. `report` totals by content, model, service
and stage with billed USD, estimates, credits and unknown calls in separate columns, counts failed attempts and
re-runs, keeps shared session cost under `shared`, and lists the account-against-ledger difference per provider,
key and period as unattributed.

### V3.5 Rollout

Stage in isolation with no external publication or changes to live controls. Test acceptance and rejection
paths in the work order. Verify the installed task bodies by readback. Preserve the prior version for rollback.
Enforcement requiring new code must be demonstrated before sign-off. Keep the current cadence and all V2
safeguards. No archive, appeal, purchase, change of account settings or new publication authority is granted.

## V2. Controlled recovery supplement (team review of 2026-12-16, merged by setup; read with §0000, which it tightens)

Base: the team's `RUNBOOK-v2.md` review copy on commit 4c7cb0a. The loss of distribution since 3 Dec is observed; a
recommendation restriction and its cause are hypotheses until evidence says otherwise. REEL-082 and 086 are the two
photo covers among the graphic ones; REEL-096–103 are one image reel and seven motion reels.

1. **Critic routing.** Every critic request carries `slot_id`, `run_id`, `content_id` and `revision` (the candidate's
   number) and names its `phase` (concept | post | reel | hook). The critic writes its verdict to the file the request
   names (`critic_<phase>.json`) and returns it to the session that asked; it never calls `send_message`, and never
   addresses setup. Before READY, `python3 news-reel/critic_check.py --dir <pkg> --phase <phase> --slot <slot_id> --run
   <run_id> --content <content_id> --revision <n>` must exit 0: a missing, stale, incomplete or misrouted verdict (any
   of the four ids different) is rejected, never treated as a pass. Retry only inside the slot's existing deadlines.
2. **No story twice, by meaning.** `concept.json → story` carries `entities` (canonical person, product, company
   names in Latin), `event` (what happened, 3–6 words) and `claim` (the main claim, one sentence), and they go into
   the motion history. `concept_gate.py` compares them with the last 45 reels and the day's other items, on top of
   the slug test; a match needs `story.update` {previous_fact, new_fact, source} plus a new angle and a new cover.
   The editor also writes `story.nearest` (the 3 closest past reels, one line each on why this is not a repeat).
   Regression pairs in `news-reel/tests/`: 080/086 and 099/102, under their own and under changed names.
   The 8 cover candidates are 4 wordings on 2 licensed or eligible photos (`cover_candidates.py`).
3. **AI disclosure, proven on the published item.** Reels, stories and the carousel parent are created with
   `create_container()` of `meshkani-pro/workbench/ig_publish.py`; no silent fallback to a tool that drops the field.
   The slot file keeps the redacted request, the container id and the published media id separately, and the
   read-back taken from the published id (`ai_label.readback`). False or unavailable = incident; never republish an
   existing item to fix it; check the original permalink before retrying an unclear response. A test container is
   not proof. No change to historic media under this review.
4. **Observations at 24, 48 and 72 hours.** `record_windows()` (analytics.py) appends one row per item and window to
   the sheet tab `Windows`, with the real age and the collection time; it runs at the end of every publish run (the
   09:00, 12:00 and 21:00 runs meet yesterday's items at exactly 24, 48 and 72 h) and in the daily analytics. A
   window that was missed stays missing: never relabel a lifetime total as a 48-hour number; null is not zero. The
   follower split exists only for the whole account (`/me/insights … breakdown=follow_type`), not per reel: record
   the day's account split, keep units apart (never non-follower views over reach), and do not infer a restriction
   from low reach alone.
   **Look guard:** `python3 news-reel/look_guard.py --history motion_history.json --windows windows.json --blocked
   news-reel/blocked_looks.json [--apply]` uses comparable 48-hour views with floor = max(400, 0.5 × the median of the
   30 days before). No baseline → under 400 still fails, otherwise the observation is `uncertain` and counts for
   nothing. Per key (`visual_mode:*`, `category:*`, `prompt:*`), on its own last observations: two failures in a row
   → `hold` (the next reel may not use the key); three → a written diagnosis before the next prepare; the last four
   all failed → blocked 14 days with the ids, ages and expiry. A success or an uncertain observation breaks the run.
   Existing blocks are never removed before expiry. A decline common to every look is logged as account-wide, not
   as evidence against one look.
   **No renewal (V3.1).** Every hold or block has a stable `action_id` from key, kind, evidence reel ids and the
   48 h window, never the run date. The same evidence never adds a second entry, moves `until` or revives an
   expired block; a run restarts after the key's last block, so a new decision needs fresh failures (2 for a hold,
   4 for a block) of reels not cited before. Entries store `since`, `until`, `tz: Asia/Tehran`, `starts` and `ends`
   (`+03:30`); a block is in force through the end of its `until` day. The diagnostic `cause` (style, content or
   unclear, from skip rate and watch ratio against the 30-day medians) is written with each failure but does not
   change the counts.
5. **The first three seconds are reviewed on their own.** After the check render: `python3 news-reel/hook_frames.py
   --reel <reel.mp4> --out <pkg>/hook_sheet.jpg` (frames at 0, 0.5, 1, 2 and 3 s). An independent critic (phase
   `hook`) answers in `critic_hook.json`: is the subject on screen in frame 0, is the question or message clear within
   3 s with the sound off, at what timecode does the first useful answer arrive (`first_answer_s`), and a 1–10
   `hook_score`. `reel_gate.py` fails without it, under 7, or when `first_answer_s` > 8.
6. **Why this topic.** `concept.json → candidates` lists at least 5 candidates from the 72-hour live scan, each with
   `claim`, `evidence_url`, `event_date`, `source_date`, `why_iran` and `decision` (selected | rejected) + `reason`;
   exactly one is selected. The list is saved with the package and one line per candidate goes to the sheet tab
   `Decisions`.
7. **One reel a day for seven days is a proposal, pending Mahdi's approval.** If approved: the 12:00 reel only, the
   21:00 reel and its story suspended, the 09:00 carousel and its stories unchanged, no catch-up. Until then the
   current timetable stands, and the tracking sheet gets a row per slot. This file authorises no archive of old
   posts, no appeal and no change of the control switch. Compare matched ages only and report simultaneous changes
   (cover, pictures, label, cadence) as confounders.

## 0000. December reset: real pictures, the Buffett cover, kill what gets no views (user rule 2026-12-16, overrides every rule below where they differ)

Mahdi, 2026-12-16: «واقعاً ریلزهای آخری به شدت آشغال هستند… وقتی می‌بینی سبک موشن‌گرافی تولیدشده اصلاً استقبالی نمی‌شه
و ویو نمی‌خوره سبک موشن‌گرافیت رو عوض نمی‌کنی و همونو داری تکرار می‌کنی، این‌قدر بهت گفتم با تولید عکس‌های واقعی برو جلو،
پست وارن بافت به‌خاطر کار خوبش ویو خورده و بعد از اون همه ریلزها کاورهاش آشغاله، در صورتی که قرار بود دقیقاً مثل پست وارن بافت
یا انویدیا باشه طراحی کاورهات». On the Buffett cover: «این بهترین کاورمون بوده و باید همین سبک الگو باشه».

**What the audit found (setup, live insights + motion_history, 2026-12-16):**
- REEL-080 (Buffett, real photo cover, 2 Dec): 10,305 views, 186 shares, 163 saves. REEL-059 / 054 (real-looking person
  photo covers): 9.5k / 6.1k. Since 3 Dec almost every reel sits at 160–270 views (the test audience shrank from
  ~1,300 to ~200), avg watch 5–12 s, 0 shares.
- After §00.25 let the editor choose, 7 of the 8 reels (097–103) still chose `visual_mode: motion` on the same engines
  (UI, explainer, kinetic type on grid / dot / synthwave grounds); the one image reel (096) did best of the week.
- All covers since REEL-081 were designed graphics (flat grounds, icons, UI cards, «?» art, 3–4 multicolour lines in a
  rotating font style); not one had a real photo of a person or the real subject. Covers of the hits all did.
- The same story ran twice under two slugs (REEL-099 `openai-math-proof-claims`, REEL-102 `openai-math-proof-update`).
- Nothing in the system reacted to the views: the same looks kept coming for 12 days.

**A hypothesis, not a finding (corrected 2026-12-16 after the follower split was read):** on 2 Dec 2026 Meta made
**undisclosed realistic AI images, video and audio ineligible for recommendations**, and accounts that keep posting it
can lose eligibility (REEL-081 itself reported it). Every reel carries a realistic ElevenLabs voice and all were
published with `is_ai_generated: false`. The new-reel floor fell from ~1,300 to ~200 views from 3 Dec. But the account
is still reaching non-followers every day: 93–97 % of daily reach is non-followers before and after 3 Dec (2.0–4.2k
non-followers a day on 4–15 Dec, against 100–170 followers), so an account-wide recommendation ban is not what the
data shows; the daily total had already fallen from ~30k to ~6k by 23 Nov as the November hits faded. The skip rate
(left within 3 s) rose from a median 39 % to 50 %. Whether new unlabelled reels are being held back is unproven; the
label is applied anyway because Meta requires it and it costs nothing. Only Account Status (owner, in the app) can
confirm a restriction.

**Rules (all blocking):**
0. **AI disclosure on everything we publish (from the next publish).** Instagram API changelog 2026-06-22: «Set the new
   `is_ai_generated` parameter to `true` when creating a media container to apply the AI info label. For carousels, set
   `is_ai_generated` on the carousel container only.» `INSTAGRAM_POST_IG_USER_MEDIA` does not take the field, so create
   each reel, carousel parent and story (never flag individual children) via create_container() per §V2.3, internally using `proxy_execute('POST', '/me/media', 'instagram', body={...,
   'is_ai_generated': True})` (tested 2026-12-16: container created), then publish with
   `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH` as before. After publishing, `GET /{media_id}?fields=is_ai_generated` must be
   `true`; if not, log it and tell setup. The label cannot be added to old posts through the API.
1. **The house cover = the Buffett cover, for every reel (and carousel slide 1 in 4:5).** `node news-reel/cover_house.mjs
   covers.json` (`news-reel/cover_house.html`):
   - a full-bleed **real photo of the story's subject** (official press photo, Wikimedia Commons, the company's own
     product shot; credit it) or, when no real photo exists, a **photoreal** Seedream panel of a real-looking person
     or scene (face and emotion when the story has a person); the face/subject in the upper half (`fy`);
   - a small chip with a date or a number (≤ 4 words: «۱۹۳۰ – ۲۰۲۶», «۴۰۰٪ گرون‌تر», «لیک تازه»);
   - line 1 white: the subject + the event («وارن بافت درگذشت؛»); line 2 in the accent colour: the viewer's stake
     («سه درسش برای تو»); ≤ 9 words in total; MESHKANI.PRO under it; the credit tiny at the bottom; nothing else.
   - Retired: `cover_render.mjs` / `cover.html` designed covers, the 6-style rotation (§00.22 header rule «headline type
     varies»), grid/dot/flat grounds, icons and UI cards as the cover subject, a big «?» as the picture.
   - The 8 candidates (§00.23) stay: 4 wordings × 2 photos, all in the house template.
   - Gates: `concept.json → cover.bg_kind` = photo | photoreal; `reel_gate.py` accepts only a `cover_house` report with
     `bg_kind` and `bg_source` (and a credit for a real photo).
2. **Real pictures lead the reel.** `visual_mode: image` (or `mix`) is the default: the real photos and footage of the
   subject (§000.6) plus photoreal Seedream panels per beat (§00.25, many to a frame), animated with camera moves,
   synced words and overlays. Code-drawn motion graphics are a layer on top of the pictures, not the reel.
   `visual_mode: motion` is blocked until 2026-12-30 (`news-reel/blocked_looks.json`), and so are the categories UI,
   EXPL and TYPE.
3. **Kill what gets no views (blocked_looks.json, read by `concept_gate.py`).** At every ANALYTICS run (§6): for each
   key (`visual_mode:*`, `category:*`, `prompt:*`) used by the last 4 reels, if all 4 stayed under the floor (views
   < 50 % of the 30-day reel median, or < 400 at 48 h), add the key for 14 days with the numbers as the reason, commit,
   log it and tell setup. A look comes back only when its block expires or Mahdi asks. Never ship a third reel in a row
   in a look that failed twice.
4. **No story twice under a new slug (V3.1).** `concept_gate.py` runs `dedupe.assess` on `story.entities`, `event`,
   `claim`, `theme`, date and source URL against the last 45 reels. Same source URL, a named entity plus a shared
   event word, or two shared entities = `repeat`, and the reason cites only the strongest match. One shared
   organisation plus a generic word (files, data, users, model, company, million …) is never enough. A single shared
   event word, or a shared entity inside 7 days, = `review`: an editor decides before any paid production. A real
   update needs `story.update {previous_fact, new_fact, source}` and `story.update_review {angle, cover, by}`; the
   same person or company with an independent event passes.
5. **Report the slump, don't ride it.** When 3 reels in a row stay under the floor, the next ANALYTICS run writes a
   one-paragraph diagnosis to the Log (what the 3 had in common) and sends it to setup before the next prepare.

## 000. Hot-first growth rules (user rule 2026-11-25, overrides §00.0 scope and mix, §00.24 photo limits for hot stories, and the weekly-bank-first order of §00.13 and §4.2)
Mahdi: «تو داغ‌ترین خبرها رو اصلاً پوشش نمی‌دی. همه در مورد انتشار GTA 6 صحبت می‌کردند و تو اصلاً راجع بهش صحبت نکردی و
همش داری ریلزهای کلیشه‌ای می‌سازی… آموزش دادن موارد به‌روز به اشتراک‌گذاری کمک می‌کنه، ولی نباید پشت سر هم بیاد که پیج
جنبه‌ی آموزشی بگیره… تگ‌گذاری ضعیفه… در آواگذاری کلمات نریشن دقت کن… خبر اخراج توسط AI چند بار تکرار شده؛ هیچ خبری
نباید دوبار تکرار بشه مگر اینکه آپدیت جدید ازش اومده باشه». Goal he set: 100k followers in a month through great hooks and
watch time. The record (diagnosis of 2026-11-25): 29 of 55 reels stalled in the 1,200–1,700-view test batch; breakouts had
a median of 140 sends per 1k reach, 26 s average watch and 46 % retention, stalled reels 4 / 12 s / 25 %; from 11-18 to
11-24 no reel left the test batch; topics came from the Friday bank, up to 14 days old, and «AI layoffs» ran four times
(REEL-056, 060, 065, 070).
1. **Scope:** technology that people are talking about, AI first but not only AI: big game and gadget launches, apps and
   platforms, big-tech moves, viral demos, Iranian tech news. `ai_anchor` keeps its name and holds that development.
2. **Live trend scan before every reel and carousel (blocking, replaces "bank first"):** at prepare time run at least six
   live searches for the last 72 h (global tech press, gaming, AI labs, Persian tech news such as Zoomit/Digiato, what is
   trending on X/YouTube/Google Trends) and write the top five stories with dates and links into `research.md`. The
   hottest story not yet covered wins. The Topic Bank is the fallback when nothing is hot. `story.heat`: `hot` (anchor
   ≤ 3 days, `story.trend_evidence` ≥ 2 URLs) or `fresh` (≤ 7 days). At most every second reel may be `fresh`.
   Nothing older than 7 days.
3. **No story twice:** `story.theme` (a slug such as `ai-layoffs`, `gta6-launch`) is recorded in the motion history; the
   same theme within the last 45 reels fails the gate unless `story.update` says what is new. The same holds between a
   day's carousel and reels.
4. **Teaching fresh things:** a `practice` reel teaches one thing that became possible in the last 7 days (a new
   feature, a new free tool, a trick with a tool that works in Iran), shown on the real screen step by step. Never two
   `practice` reels in a row; about 2 in 7.
5. **Hook and watch time (what the ranking rewards: watch time, likes per reach, sends per reach):** the first spoken
   second names the hot subject; an open question or a surprising fact is on screen from frame 0 and is answered only
   near the end; 20–35 s for news; a new shot or event at least every 2 s; the last line gives one reason to send it to a
   named person. Targets checked at every PIVOT_REVIEW: sends per 1k reach ≥ 30, average watch ≥ 50 % of the length,
   retention ≥ 40 %. Views alone are not a target.
6. **Show the real thing:** a hot story is told with the subject's own official stills, trailer frames, product shots or
   real screens (press kits, official sites; credit in the caption), not conceptual stock-style photos. For
   `heat: hot` with `motion.real_footage: true` (also in story.json) the photo-led share may reach 60 %. Never a
   re-upload of someone else's video; every reel is our own edit with our own narration.
   **Never a slideshow (Mahdi 2026-11-25, same day):** «استفاده از تصاویر واقعی خوبه اما به شرطی که با ادیت‌های
   موشن‌گرافی خوب همراه باشه، نه فقط با یه ساند افکت ساده و اسلاید شدن». Every picture-led scene carries a
   motion-graphics treatment built on the picture itself, at least two of: the subject cut out from its background with
   parallax between the layers, tracked callouts and labels pinned to things in the picture, masks and outlines that
   reveal a detail, kinetic type that interacts with the picture, counters/charts/data drawn over it, split-screen
   compare, zoom to a detail with an annotation, a UI rebuilt on top. A push-in, pan, slide or zoom with a sound effect
   alone does not count. At most 2 picture-led scenes in a row; the scenes between them are data, chart, UI or type.
   `motion.scenes[].treatment` lists it; `concept_gate.py` fails a picture-led scene without it. Both critics score
   `motion_richness` ≤ 5 when pictures only slide or zoom, and the ≥ 7 bar stays.
7. **Hashtags and search:** at most 5 hashtags: the subject in Latin (#GTA6), the subject in Persian, one category tag,
   one audience tag, never generic filler such as #هوش_مصنوعی alone on a non-AI story. The subject's name is in the
   first caption line and in the on-screen headline, because search reads those. No popularity guesses.
8. **Narration pronunciation (blocking):** every word that `story_voice.mjs` lists in `voice/flags.json` is respelled
   with diacritics (اِعراب، کسره‌ی اضافه) or replaced, and the take is redone; every beat scores ≥ 0.86 in the
   speech-to-text check, except a beat whose only miss is a Latin name that passed `pron_test`. Numbers are written
   out in words for the voice. Voices keep rotating (never the previous reel's voice, Mahdi 2026-12-19) and alternate between clearly different ages
   and energies, not only different names.
9. **No duplicate uploads and no content lifted from other pages** (repost exclusion from recommendations).
10. **World figures (user rule 2026-12-02, after Warren Buffett's death):** Mahdi: «ازین به بعد خبر های اینچنینی هم
   تو رول بوک باشه که واقعا مهمه چون افرادی هستند که همه دنیا دارن بهشون توجه میکنند». Major news about a person the
   whole world follows (top business, tech and science figures and founders, e.g. Buffett, Musk, Jobs-level names:
   death, stepping down, a record deal, a historic statement) is in scope even without an AI angle and counts as `hot`
   for 72 h. The live trend scan (point 2) always checks for such news; when one breaks it wins the next free reel slot
   over other hot stories (the slot schedule and "never publish twice" still hold; an extra off-schedule slot only
   on Mahdi's word). Rules for these reels:
   - Confirm with at least two reputable outlets (`trend_evidence`); a page's Instagram post is a lead, never a source.
   - Respectful, calm tone; for a death: no speculation about the cause, no rumours, no jokes.
   - **The cover shows the person's real photo (Mahdi 2026-12-02: «انتظار داشتم برای کاورش از تصویر خود شخصیت
     وارن بافت استفاده میکردی»)**: a real, licensed photo only (public domain, CC BY/BY-SA from Wikimedia Commons, or
     an official press photo), credited on the cover in small type and in the caption; never a generated, drawn or
     edited face. The rest of the reel may use the same photo with motion-graphics treatment (§000.6); everything
     else is type, data, objects, places and logos. Quotes only verbatim from a reputable source, attributed
     («به گزارشِ CBS» …).
   - Payoff: what the viewer can take from the person's work or ideas (`story.life_impact`), labelled «درس‌هاش» or
     «پیشنهاد ما»; no investment or financial advice.
   - `story.theme` = `<person>-<event>`; the person is in the first caption line, the headline and the hashtags.
Enforced: `concept_gate.py` (theme, heat, trend_evidence, practice spacing), `reel_gate.py` (60 % only for hot real
footage; history records `theme` and `heat`), `story_voice.mjs` (0.86).

## 00.0 Page purpose — AI news and the role of AI in people's lives (user rule 2026-11-18, overrides §00.1–3, §00.13 and §4.0a "proven formulas" where they differ)
Mahdi: «به نظرت موضوعات خیلی احمقانه پشت هم جلو نمیره؟ همش توصیه به مردم در مورد موارد خانگی، کلاهبرداری و…
این پیج هدفش این نبود، قرار بود اطلاع‌رسانی اخبار هوش مصنوعی باشه بیشتر، یعنی نقش هوش مصنوعی در زندگی انسان‌ها،
ولی الان همش توصیه‌های تکراری، هی می‌گه کد اومد قبول نکن، صدای جعلی و…».
The record agrees: of REEL-045…059, about twelve were household and safety advice (gas leak, winter heating, freezer
food in a blackout, antibiotics for a cold, messenger scams, a fake photo of your child, water cuts) and none stood
on a real AI development. The §00 "viewer's own life" rule had turned "life impact" into the topic itself.
- **Every reel stands on a real, recent AI development:** a launch, a study, a company or government move, a
  real case of people or businesses using AI, a statement by a key figure, a viral AI demo. `concept.json →
  story.ai_anchor {what, who, date, url}`, dated within 14 days (30 for `story` reels). The life impact is the
  **angle** on that news (what it changes for your job, money, family, mind), never the topic.
- **Weekly mix** (`story.mix`): about 60 % `news` (AI news told through its effect on people, e.g. «یه شرکت
  ایجنتی ساخت که به‌جات تلفن می‌زنه — این یعنی چی برای تو؟»), about 25 % `practice` (a real AI use or tool that
  works in Iran, shown step by step, tied to a recent release or case), about 15 % `story` (series and AI-POV
  stories, still built on real AI facts). The gate needs ≥ 4 `news` reels in every 7.
- **Out:** generic household, health and safety advice (gas, heating, food, medicine, water, blackout tips) and
  generic scam warnings («کد رو به کسی نده»، «صدای جعلی»). A scam or deepfake topic is allowed **at most once in 14
  reels**, only as `news`, and only when it is about a new AI development (a new technique seen in the wild, a new
  detection tool, a new law), never as "be careful" advice.
- **Sources:** AI newsrooms and labs (OpenAI, Anthropic, Google DeepMind, Meta, Microsoft, Nvidia, Apple,
  Chinese labs), reputable tech press (The Verge, TechCrunch, Wired, Reuters, Bloomberg, MIT Technology Review),
  studies (arXiv with a reputable group, Nature, Science), and Iranian tech news for what reaches Iran.
- **Topic Bank:** the Friday research team becomes an AI news desk: launches and models, agents and
  automation, AI and jobs, AI in money and business, AI in health and science, AI in creative work and
  entertainment, AI policy and big-company moves, AI tools that work in Iran. Every row carries its `ai_anchor`.
  Rows from the old bank without an AI anchor are retired (Status `Retired`), and Mahdi ticks the new ones.
- §00 points 3–11 (share value, follow trigger, real faces, clarity, calm tone, metrics, Iranian audience,
  series) still apply to how the AI story is told.
- Enforced: `concept_gate.py` (ai_anchor, mix, age, the advice-drift cap, the 4-in-7 news share);
  `reel_gate.py` history records `mix` and `ai_anchor`.

## 00. North star — subject to §V3, §V2, §0000 and §000 (user rule 2026-11-01)
Mahdi: «تقریباً تمام فالوورهای پیج از همون دو ریلز اومدن… نتیجه‌ای که فعلاً از همین سه پست می‌گیریم باید این باشه که
پست‌هایی دست‌به‌دست میشه، ذخیره میشن و ویو می‌خورن که یه نقشی در زندگی روزمره‌ی مردم داشته باشند».
The evidence (live, 2026-11-01): «همه می‌دونن…» 311k views / 39k shares, «لوله‌کش شو؟» 116k / 9.5k, «خودتو برای جنگ
آماده کردی؟» 59k / 10.7k shares in its first 14 hours. Every other reel: 1.5–2.5k views. Almost all followers came
from these. They share one thing: **the viewer's own life** — their job, money, safety, family, health or daily
routine in Iran — told so that people **send it to someone they care about**.
1. **The page's job (refined 2026-11-02):** the role of AI and technology in the daily life of Iranians, told so
   people share it. Mahdi: «باید سناریوها جذاب باشه و حتماً هم به تکنولوژی و هوش مصنوعی ربط داشته باشه، ما قراره از
   نقش هوش مصنوعی تو زندگی حرف بزنیم، پس موضوعات به‌تنهایی اجتماعی مد نظر نیست». Every topic links life AND
   AI/tech: what AI changes in your job, money, family, safety, health or mind, or what AI can do for you there. A
   purely social topic is out, except when Mahdi asks for one. **2026-11-18: superseded by §00.0** — the AI
   development is the topic, the life impact is the angle; household and safety advice is out.
2. **Topic test (2026-11-18, §00.0):** `story.ai_anchor` (the real AI development) + `story.life_impact` (what it
   changes for the viewer, framed «شغلت…»، «پولت…»، «خانواده‌ت…»). The old "2 of 3 reels are life stories" rule is
   retired; the gate now checks the AI anchor and the news share instead.
3. **Share value first:** the critic scores `share_value` (would a viewer send this to family or a friend?). Every
   reel and carousel ends with one share ask that fits the topic («برای خانواده‌ت بفرست»، «برای اون دوستت که… بفرست»),
   and gives one concrete thing to do or keep (a checklist, a step, a number, a prompt).
4. **Follow trigger:** the end card promises the next useful thing («هر روز یه نکته که زندگیتو راحت‌تر می‌کنه —
   فالو کن»). A reel that passes 20k views in 24 h gets a **part 2** exactly one week later, same weekday and
   hour (same topic, the next useful step), announced in the caption of part 1 («قسمت دوم هفتهٔ بعد همین روز»; §00.11b).
5. **Real people and real stakes:** real faces of famous people when the story has them (§4.2 step 00); for life
   topics, real-looking everyday Iranian scenes, prices in toman, Iranian places — never generic stock tech.
6. **Clear beats fancy:** for life topics, clarity of the message and the checklist wins over motion
   complexity; the motion rules (§4.0) serve readability.
7. **Tone:** calm, practical, true. No fear-mongering, no predictions of war or crashes, no fake numbers. A
   frightening subject is told as "how to be ready", with a reputable source.
8. **Measure what matters:** ANALYTICS (§6) ranks every post by shares per 1k reach, saves per 1k reach and
   follower change on its day, and feeds `insights.json → life_topics` (the topic families that won) to every
   prepare. Likes are secondary.
9. **Publish first (§4.0a):** bars 6, at most 3 rounds, never an empty slot.
10. **Our audience is Iranian, living in today's Iran (user rule 2026-11-01, «از همه مهمتر»).** Every topic,
   example, number and tip is checked against the real situation in Iran now: income in rials and inflation,
   the dollar rate, sanctions (many foreign services and payments do not work for Iranians), internet cuts and
   filtering, the risk of war and emergencies, jobs and small businesses, school and university pressure,
   family life. A tip that needs a foreign card, a blocked service or an unaffordable product is useless to
   them: say so, or offer what works in Iran. Prices in toman, Iranian examples and places. Never encourage
   anything illegal or unsafe for the viewer.
11. **Series (user rule 2026-11-01):** a topic that can carry more than one reel is made a series: the cover and
   first line carry «قسمت ۱»، the end card says «قسمت ۲ هفتهٔ بعد، همین روز و همین ساعت — فالو کن که از دستت نره», and part 2 opens
   with «قسمت ۲» and a one-line recap. Plan series of 2–4 parts; at least one series running every week.
   **11a. Decision cliffhanger ending (user rule 2026-11-03).** Mahdi: «اخرش با کال تو اکشن عالی تموم میشه، باید
   سریالی‌هامون اینطوری باشه». The evidence is @pelake_sefr «۲۰۰ روز تا یخبندان | قسمت اول»: 131 s, 103k plays and
   1,557 comments in about 17 h (≈ 15 comments per 1k plays; ours are under 1). Its ending, which every part of our
   series except the last now copies in structure (never its story, script or visuals):
   - **A concrete dilemma with real stakes and no right answer.** The story builds a situation (a budget, a
     countdown, a family), then stops at the moment of choice: two numbered options, both defensible, both with
     a cost («۱️⃣ در رو باز می‌کنم. ۲️⃣ در رو بسته نگه می‌دارم.»). No quiz with one correct answer, no "what do you
     think?" in general.
   - **The viewer decides part 2.** The last spoken line and the end card: «۱ یا ۲؟ تو کامنت بنویس — قسمت بعد با
     انتخاب شما ساخته می‌شه». The caption opens with the same line, restates the dilemma in 2–4 short lines, the
     two numbered options, then «اسم سریال | قسمت N» and the hashtags.
   - **AI/tech link (§00.1):** the AI is a character in the dilemma, e.g. it recommends one option with its
     reason and the viewer may overrule it («هوش مصنوعی می‌گه ۲. تو چی؟»), or the dilemma is about trusting an AI,
     a phone, the internet or an app. The AI's recommendation is argued fairly, never as the obvious winner.
   - **Part N+1 honours the vote, with the real count.** Before writing it, the publisher reads the comments of
     part N (Instagram comments via Composio), counts «۱»/«۲» (Persian and Latin digits, and clear words), and
     opens with the true result («۶۳٪ شما گفتید در رو باز کن — پس…»), then follows the majority. Never an
     invented percentage; if fewer than 30 votes, say «بیشتر شما گفتید…» without a number.
   - **Series name on everything:** a short series title on the cover, in the first second and in the caption
     («اسم سریال | قسمت ۱»), the same look across parts so a returning viewer recognises it in the feed.
   - **The last part** resolves the story, says what the choices taught (one practical takeaway about life or AI),
     and ends with the share ask (§00.3) and the next series' name.
   - Same calm-tone and Iran rules (§00.7, §00.10); no gore, no war predictions; survival themes are told as
     "what would you do / how to be ready".
   **11b. One week between parts (user rule 2026-11-04).** Mahdi: «قسمت بعد هر سریال رو یک هفته بعد بساز که پست اول
   کمی کامنت بگیره». Part N+1 of any series goes out **7 days after part N, same weekday and same slot** (part 1
   Tuesday 12:00 → part 2 the next Tuesday 12:00), never sooner, so part N has a full week to gather comments and
   votes. The vote count is read on the morning of part N+1's prepare. Part 1's end card and caption name the day
   («قسمت ۲: سه‌شنبهٔ بعد، ساعت ۱۵»). In between, other series and standalone reels fill the slots; a week can
   run several series side by side, each on its own weekday and slot. `concept_gate.py` fails a part dated less
   than 7 days after the previous part in the history.
   - `concept.json` for a series part carries `series: {name, part, of, choice: {question, options:[a, b],
     ai_pick}}`; `concept_gate.py` checks it.
12. **Research before writing life topics (user rule 2026-11-01).** Practical advice (safety, health, money,
   law, tech in Iran) needs a research dossier first: `work/story/research.md` with at least 3 reputable sources
   (Red Crescent/IFRC, WHO, official bodies, established outlets, the service's own documentation), each tip
   checked to work in Iran today, and what NOT to do. The independent critic gets the dossier with the concept;
   a tip without a source is dropped.
13. **Weekly topic bank (user rule 2026-11-01).** Every Friday 10:00 Tehran the publisher runs a research team
   (parallel subagents: trend radar, Iranian news and economy, jobs, family/education, money/dollar income,
   tech-in-life) and writes **at least 3 topics per reel slot of the next week** (21 reels → ≥ 63 topics) to the
   sheet tab `Topic Bank`: week, id, headline (angle H/G), one-paragraph explanation, why Iranians care, life
   impact, series potential, sources, suggested format, and an empty `Approved` checkbox. Mahdi ticks; REEL_PREPARE
   takes the next ticked, unused topic (oldest first) and marks it `Used`; when none is ticked it falls back to
   §4.2 research. Seed topics from Mahdi (2026-11-01) are in `meshkani-pro/TOPIC_SEED.md`.
16. **Format «از دید هوش مصنوعی» (AI point of view), user rule 2026-11-02.** Evidence: @ensan.besham's AI-POV reels
   (13M plays: «۵۰ میلیون و بقیه ۲۵، یا ۱۰۰ و بقیه ۲۰۰؟»; 5.1M: 1397 vs 1405 prices) and our own 311k «همه می‌دونن…».
   - An AI narrator looks at human life in Iran and says what it sees that people do not.
   - The hook is the first spoken sentence, not the cover: either a two-option dilemma the viewer answers in
     their head and in the comments («۱ یا ۲؟ تو کامنت بگو»), or one shocking official number.
   - The middle uses real, sourced data or a real study (Iranian official statistics, Statistical Centre,
     Central Bank, Health Ministry, peer-reviewed studies): numbers only from the source, said exactly.
   - It must reach AI/tech (§00.1): what AI notices, how AI is changing this, or what AI can do for the viewer.
   - The ending is a short human line and, on emotional topics, the Mirror bridge (§00.15).
   - Our own scripts, data and visuals; never copy another page's script or numbers without checking the
     source. Make 2–3 a week. The AI point of view lives in the narration only; it is never a label, a kicker or
     a series name on the cover (§00.20).
17. **Topic filter from Mahdi's Topic Bank review (user rule 2026-11-02).**
   - **News alone is not a topic.** «خیلی از لیست فقط در نظر گرفته که خبر باشه و تنها خبر بودن به درد نمی‌خوره». Every
     topic needs an AI angle the viewer can use or a surprising AI view of their life.
   - **Statistics and economy topics are told in the AI voice:** «مسئولین تورم رو این‌طوری اعلام کردن، اما من هوش
     مصنوعی وقتی ریز شدم به یه نتیجه‌ی دیگه رسیدم…» (the format of our 311k petrol reel). The "other result" must be
     a real calculation from sourced data (e.g. official prices vs the official index), shown step by step, never
     an invented number or a conspiracy.
   - **Out:** social warnings and policing («کارتت را اجاره نده، شریک جرم می‌شوی»), pure social or price news with no AI
     angle («بنزین سه‌نرخی شد؛ ماهانه چقدر می‌سوزانیم؟»).
   - **In (example Mahdi liked):** practical AI for daily life, «خرج ماهانه‌ات را به هوش مصنوعی بده»: one concrete
     task the viewer can do with AI today, in Iran, step by step.
   - **Mirror topics are always positive about Mirror.** Never a headline or angle that raises doubts about the
     safety of AI/«آینه» sites or chatbots in general when Mirror is the bridge («سایت‌های آینه ChatGPT امن‌اند؟» was
     an anti-ad). The Mirror reel says what Mirror does well (one conversation, it listens, it forgets you after).
18. **Headlines: no «هوش مصنوعی», controversial not bland (user rule 2026-11-02, «اکیداً ممنوع»).** Mahdi:
   «به کار بردن کلمه هوش مصنوعی در تیتر اکیداً ممنوع مگر اینکه واقعاً بدون اون مفهومی نداشته باشه، ما تیترهای جنجالی
   می‌خوایم نه آبکی». This covers covers, first spoken lines, carousel slide 1 and Topic Bank headlines: name the
   stake, the conflict or the surprise («پس‌اندازت داره آب میره»، «نجارها دیوونه می‌شن»), never «هوش مصنوعی + verb»; the
   AI part comes in the body. headline_score.py already penalises AI words; the concept gate rejects them.
19. **Rulebook tab (user rule 2026-11-02):** the sheet tab `Rulebook` mirrors this file. At the start of every run,
   if the commit in Rulebook!B1 differs from `git rev-parse --short HEAD`, upload RUNBOOK.md to Drive (drive_bridge
   open_upload/open_update + drive_put.sh; file id kept in config.json → google.rulebook_file_id) and run
   `meshkani-pro/workbench/rulebook_sync.py` → `rulebook_sync(file_id, commit=<hash>)`.
15. **Mirror (user rule 2026-11-02):** a main goal of the page is sending people to Mirror (https://mirror-pro.com). Follow `meshkani-pro/MIRROR.md`: an honest Mirror bridge on fitting social topics (about 1 reel in 4, 1 carousel in 3, max one a day, never on news/tragedy/safety), the URL in the caption and the first comment, «لینک در بیو», and none of the claims MIRROR.md forbids.
14. **Images: one sheet, at most two, then crop (user rule, repeated 2026-11-01).** Every image a post, its
   stories, a reel or its cover needs is generated in ONE storyboard sheet, at most TWO, and cut into panels
   (`storyboard_cut.py`); the cover background is a panel of that sheet. `gen_image.py` keeps a per-package
   ledger and refuses a third call unless `--override-reason` (logged). Real photos and logos cost nothing:
   prefer them.
   **Fresh cover every reel (Mahdi, 2026-11-04, after credits were recharged): «اعتبار رو شارژ کردم، از ریل بعدی کاور جدید بساز».**
   Every reel's cover background is a new panel made for that reel (from its own sheet, or the one allowed extra cover
   call); never reuse a plate or cover background from an earlier reel, including earlier parts of a series. Reusing
   old plates was only a stop-gap while OpenRouter returned 402; if credits run out again, say so in the Log and to
   setup before falling back.
20. **Brand standard: an expert's page, not a kids' page (user rule 2026-11-03, overrides any older cover rule).**
   Mahdi: «کاورها داره مسخره میشه روی همش داره میخوره به عنوان تیتر "از دید هوش مصنوعی"، چرا اینقدر بچه‌گانه و سطحی
   داری برنامه‌ریزی می‌کنی؟ من خالق کلی سیستم اتوماسیون هوش مصنوعی برای بیزینس‌ها هستم و تو داری آبروی منو می‌بری».
   meshkani.pro is the page of a consultant who builds AI automation systems for businesses. A business owner who
   sees the grid must think "this person knows AI and money", not "this is a meme page".
   - **No labels on the cover.** Never «از دید هوش مصنوعی», «هوش مصنوعی می‌پرسه», «هوش مصنوعی» or any other recurring
     tag in the kicker, title, sub, twist or logo label. The cover carries one sharp idea in the headline and,
     at most, a real number or a real name as the kicker. The AI-POV is a narration device inside the reel.
   - **No repeated cover element.** No kicker, sub or twist text may repeat any of the last 5 reels' covers.
   - **Grid test.** Before the concept gate, the cover is placed next to the last 8 published covers
     (`cover_grid.jpg` of each); if it looks like a copy of a neighbour or the row looks like a template, redo it.
   - **Expert register, not childish.** Headlines state a claim, a number or a consequence the way a sharp
     consultant would say it to a business owner («۴۰٪ هزینه‌ی یه مغازه رو یه اکسل هوشمند حذف می‌کنه»). Banned:
     emoji on the cover, baby talk and filler hype («باورت نمی‌شه»، «وای»، «خفن»، «عجیب‌ترین»), cartoon
     robots, question-only covers with no content, and the word «هوش مصنوعی» (§00.18).
   - **Credibility in the body.** Every reel shows at least one piece of real expertise: a real number with its
     source, a real workflow (input → AI step → output), a real tool that works in Iran, or a real cost/time
     saving. Mahdi's own field (AI automation for shops, clinics, agencies, factories, freelancers) is a
     standing topic family: at least 2 reels a week show a concrete automation a viewer's business could use.
   - **Model cover (Mahdi, 2026-11-03):** headline «۳.۵ ساعت کار در ازای فقط ۱ دلار», kicker «درآمد یک ایرانی»: two
     real numbers against each other, plain words, no label (HEADLINES.md angle N).
   - **Cover hierarchy:** use §V3.1. Keep the text clear of the face, the product and the grid crop.
   - **Hook, not summary (Mahdi, 2026-11-03):** REEL-034 should have been «اگه بچت پشت تلفن نباشه چی؟», not «صدای
     بچه‌ات بود، ولی خودش نبود». Every cover is controversial with a strong hook: a what-if that puts the viewer in
     the danger (HEADLINES.md angle W), a hard number contrast (angle N) or the viewer's own stake (angle H).
     Never give away the twist on the cover; the critic scores a summary or spoiler cover below 6 on
     `cover_stop_power`.
   - **Series names are story names** («خاموشی»، «۲۰۰ تومن آخر»), never «از دید…» or anything with «هوش مصنوعی».
   - Check the actual house render report and the thumbnail against §V3.1.
21. **Characters and personas: every voice and every image fits who is speaking (user rule 2026-11-03).** Mahdi:
   «تو ریلز آخر یه گندی زدی، جایی که گفتی بچه پشت تلفن می‌گه… به جای صدای یه دختر بچه از صدای یه مرد استفاده کردی،
   باید کاراکترشناسی و پرسونا رو هم در سناریوهات برای تولید صدا یا تصویر مد نظر قرار بدی».
   - **Cast list first.** Before the script, `story.json` gets a `cast`: one entry per character who speaks or
     is shown (the narrator, the AI assistant, the child, the father…), each with `gender`, `age`
     (child|teen|young|middle_aged|old), `role` (who they are, one line), the way they talk (speed, mood,
     register) and, for speakers, a `voice` id from `audio_library.json`.
   - **Quoted words use the speaker's own voice.** Any beat that quotes a character («بچه پشت تلفن می‌گه: …»)
     is a separate beat with `speaker: "<name>"`, voiced by that character's cast voice, never by the narrator.
     Gender must match; a child or teen needs a child/teen voice (library age, name or note says so); an old
     man sounds old. The AI assistant gets its own clearly different, calm voice.
   - **No fitting voice → no fake.** If the library has no voice of the right gender and age, rewrite the line
     as the narrator's indirect speech («دخترش با گریه پرسید بابا کی میای») or search the ElevenLabs library
     for one and add it to `audio_library.json` first. A man's voice for a girl, or a woman's for a man, is a
     failure, not a compromise.
   - **Delivery fits the persona:** ElevenLabs v4 tags per character (a scared child `[whispers]`/`[trembling]`,
     a tired father `[tired]`, the AI `[calm]`), per the ElevenLabs skill §4.3.
   - **Images match the cast too:** the same character keeps the same age, gender, face, clothes and setting
     across every frame and on the cover; a child in the story is a child on screen; no generated likeness of
     a real private person.
   - **The critic checks casting:** the concept critic gets the cast list; the final critic listens to every
     character line and scores `casting` (≥ 6) — wrong gender or age on any line fails it.
   - Enforced: `story_voice.mjs` refuses a speaking character without a cast entry, a voice of the wrong gender
     or age, or the narrator's voice reused for a character (exit 6); `concept_gate.py` requires `cast`.
22. **Variety is a hard rule, not a score (user rule 2026-11-04).** Mahdi: «واقعاً داری بدترین نمونهٔ خودت رو اجرا
   می‌کنی، ریلزهات داره شبیه هم می‌شه هم از افکت‌هاش و هم نوع موشن‌هاش، صداها تکراری، تیتر اسلاید یک پست آخر اینقدر
   بالاست که نمی‌دونم دلیلش چیه و پایین کاور خالیه بدون هیچ دلیلی». The record agrees: REEL-030, 031, 032 and 035
   (four of the last six reels) all ran on engine 105 (kinetic type), although the gate blocks an engine for 10
   reels; they went out under the §4.0a "publish first" wording. POST-031 slide 1 had its headline in the top
   quarter with the lower 70 % of the frame empty.
   - **§4.0a covers critic scores only.** A reel may ride a `low_score` note only when `gate.json →
     hard_fails` is empty. Prompt family, engine, category, field, voice, voice gender, sound-effect set, cover
     md5/frame, concept gate, preflight: all hard. A hard fail is never published; fix it or take the next
     prompt from the rotation list (§4.0 rule 9). The slot is still never empty: the backlog or a re-engine on the
     next prompt fills it.
   - **Narrator gender alternates** with the previous reel (male → female → male…), and the voice is never the
     previous reel's (Mahdi 2026-12-19 «با ریلز قبلی فرق داشته باشد», replaces the 12-reel window); the voice note in `audio_library.json` must differ in character too (age, energy, register).
   - **Sound-effect set differs** from each of the last 3 reels (Jaccard < 0.75 on the effect names in
     `reel.json → sfx`); whooshes stay ≤ 2 (§4.3 3c). The cue list is written per scene from the motion
     (counter ticks for numbers, glass pings for cards, bass drop for the reveal), never pasted from the last reel.
   - **Motion engine per reel:** the engine is the next unused prompt in the rotation list, with that prompt's
     own moves and transitions; `reel_gate.py` already rejects an engine that is > 60 % the code of a recent one.
   - Carousel slide 1 uses the 1080×1350 house output directly. Never add a second headline or footer over it.
   - Enforced: `reel_gate.py` (`hard_fails`, voice gender, SFX set, history entry now carries `voice_gender` and
     `sfx`), `concept_gate.py` (`--history` mandatory for reels; category differs from the previous reel),
     `slide.html` (hook = center).
23. **Eight covers per item.** Use §V3.1. Four editorial angles × two images. Keep the composition of the
   type fixed. Do not spend on eight separate image calls.
   - The independent critic scores all 8 on `cover_stop_power` and `headline_clarity` in one pass; the best
     becomes the cover, the sheet and the scores go in the slot JSON. When Mahdi asks, the sheet is sent to him
     and he picks; his pick wins over the score.
   - Ask the critic to paraphrase the event and the viewer stake in one sentence. Reject generic headlines,
     unsupported claims and imagery inconsistent with the source. Compare both backgrounds against recent covers.
   - **No real faces in generated plates:** the critic checks every panel for portraits, posters or banknotes of
     real people (the image model adds them to Iranian classrooms and money); such a panel is dropped.

24. **Motion graphics for real, measured on the engine (user rule 2026-11-18).** Mahdi: «کلاً هم از سبک‌های موشن گرافیک
   خارج شدیم و همش تصویرمحور شده، ما این‌همه پرامپت موشن گرافیک به سیستم اضافه کردیم که تنوع داشته باشیم، این چرا
   رعایت نمی‌شه؟». What the audit found (setup, 2026-11-18, frames of REEL-056/058/059):
   - Only **19 of the 85** catalog prompts have an engine; with a 10-reel cooldown the same ~11 kept cycling.
   - The gate checked the engine's **file name**. Each run rewrote the scenes inside an old engine file for the new
     story («Engine 074: fake-child-photo scenes for REEL-058»), so "074 engraving" and "211 last light" became
     full-bleed generated photos with a caption strip. REEL-059 is a photo slideshow under an engine name.
   - 13 of the last 30 reels used picture-led categories (HAND, STORY, EDIT), which §4.0 rule 9 reserves for
     character stories.
   Rules, all hard (§00.22):
   - **Photo probe.** After the check render: `node news-reel/reel_render.mjs --dir=work/story --page=<engine>
     --mode=probe` → `out/photo_probe.json` (the share of each second covered by raster pictures). **At most 35 %
     of the reel's seconds may be photo-led** (picture cover ≥ 60 % of the frame); `reel_gate.py` fails without the
     file or above the limit. Upload `photo_probe.json` with the package for the publish-time gate.
   - **Scenes declare their lead:** `concept.json → motion.scenes[].lead` = data | chart | ui | type | 3d | diagram |
     photo; at most a quarter are `photo`.
   - **Picture-led looks (HAND, STORY, EDIT) at most 1 reel in 4.** News and practice reels use data, UI, kinetic
     type, 3D, explainer or music-driven prompts.
   - **Cooldown 14 reels** for a prompt family and its engine (was 10).
   - **A new engine 1 reel in 4**, built from a catalog prompt that has none yet (`motion.engine_new: true`), until
     40 engines exist. Start with the rotation list entries never built: 207, 112, 225, 095, 219, then the rest of
     the catalog by category so every category has ≥ 4 engines. Build new engines in idle time between slots too,
     tested on the last story, so a prepare only has to pick one.
   - **An engine keeps its own look.** A run fills an engine with the new story's data, text and numbers; it does
     not replace the prompt's scene types with photos. If the prompt's look does not fit the story, pick another prompt.
   - The numbers say motion style alone does not raise watch time (REEL-056, real charts, kept 19 %; REEL-059, a
     photo story, 40 %): the first seconds and the story do (meshkani-pro/AUDIT-2026-11-18.md). So this rule is about
     the brand looking expert and varied, not about reach.
   - **§00.25 below loosens this rule:** the 35 % photo cap, the «lead photo ≤ a quarter» and the «picture-led looks
     1 in 4» checks now apply only to reels declared `visual_mode: motion`.

25. **Generated scene images in reels; the editor chooses the look (user rule 2026-12-11, overrides §00.24's
   photo caps, §4.0 rule 2b's «at most 2 photo-led shots» and §00.14's «one sheet, at most two»).** Mahdi, sending
   a reel by @aadit.yaai (47 s, 107k plays, a new product-render picture every 1.5–2 s under one or two spoken
   words): «به نظرم باید سبک ریلزات رو عوض کنی، تصاویر ایجاد کنی برای ریلزات، فقط برای کاور از مدل‌های تصویرساز
   استفاده نکنی تا بتونه ریلزها خیلی جذاب‌تر بشه… دست تدوینگر ریلزها بیشتر باز بشه و از مدل سیدریم 5.5 استفاده کن
   برای تولید عکسات که هزینه کمتری داره و تا جایی که امکان داره عکس‌ها رو توی یه قاب بساز… که بعد بتونی کراپش کنی».
   - **The editor picks the look per reel:** `concept.json` and `story.json` → `visual_mode` = `motion` (code-drawn
     motion graphics, §00.24 caps apply), `image` (bespoke generated scene images, one per beat, animated) or `mix`
     (both). Vary it across the week; the gates no longer force motion graphics.
   - **Images are made for the reel's beats, not only for the cover.** Each spoken beat gets a picture that shows
     exactly what the voice says (the product, the device with its screen, the object, the place, the number made
     physical: a price tag, a stack, a map with pins), never a generic mood picture, never a plate of an earlier reel.
   - **The reference look (aadit.yaai):** premium product renders and clean 3D illustrations, subject large and
     centred, plain grounds alternating deep charcoal and warm off-white, Apple-like studio light; a new picture or a
     clear camera change every 1.5–2 s; one to three synced kinetic words in the upper third with the key word
     highlighted (Persian, RTL, Vazirmatn, ≥ 96 px); a comment-keyword CTA where it fits. Not a template: use it when
     it fits the story, and other looks (character scenes like «پشت درهای بسته», editorial, 3D) when they fit better.
   - **Every image shot still moves and carries layers (§4.0 rule 2b keeps its spirit):** a camera move (push, pull,
     pan, arc, whip), the synced kinetic words, and at least one overlay (a 3D sticker, a UI card, a counting
     number, a highlight, a flare). A picture that only zooms under a caption strip is still a failure.
   - **Model: Seedream 5.5** (`bytedance-seed/seedream-5-5` on OpenRouter, `config.json → images.primary_model`):
     about $0.035 a 4K frame (tested 2026-12-11) against $0.13 for the old model; it renders the reference look well.
     Transparent cut-outs (`--kind object|sheet`) stay on `images.transparent_model` (Seedream has no transparent
     background); `gen_image.py` switches by itself.
   - **As many pictures in one frame as possible, then crop:**
     - `--kind board` (3840×2160): **12 panels** (6 × 2) ≈ $0.035, each about 600 × 1060 before upscaling — the default
       for most shots;
     - `--kind board4` (2160×3840): **4 full-resolution 1080 × 1920 panels** ≈ $0.035 — for the hook, the cover
       background and close-ups that must stay sharp;
     - cut with `meshkani-pro/specials/gheybat/cut_board.py <frame> <prefix> <dir>` (finds the gutters, crops 9:16) or
       `news-reel/storyboard_cut.py`.
     - Ask for **full-bleed panels** («every panel is full-bleed, no empty bands»); never ask the model for empty
       space or text: captions are laid in code over a gradient. Same world, light and characters across a frame;
       `--ref` for a recurring character or product.
   - **Budget:** at most **3 frames a reel** (for example 2 × board + 1 × board4 = 28 pictures ≈ $0.11); a frame is
     regenerated at most once. The 8 cover candidates (§00.23) come from the reel's own frames (board4 panels make the
     best cover backgrounds), not from extra calls.
   - **Gates:** `concept_gate.py` needs `visual_mode` and, for image/mix, `image_plan` {model, boards: [{kind,
     panels: [shot ids]}]} (≤ 3 frames; another model needs `model_reason`); an image scene needs 3 layers, a drawn
     scene 4. `reel_gate.py` needs `story.json → visual_mode` and, for image/mix, `image_boards` (the frame files in
     the package); it fails a frame already used by an earlier reel (sha in motion_history `boards`). The 35 % photo
     cap stays for `visual_mode: motion` only.

## 0. Ground rules (both phases)

- **Motion graphics (user rule 2026-10-23):** every reel's motion style comes from the skill
  **motion-graphy-2026** (`.claude/skills/motion-graphy-2026/SKILL.md`, 85 distinct tested prompts). Read
  it by path at the start of every REEL_PREPARE (a session started before the skill existed does not
  load it by itself). Pick the prompt that fits the news. Never change a prompt's structure; change only
  timing, size/aspect ratio, duration and the topic slots (SKILL.md, "What you may change").
- **Learn from the audience (user rule 2026-10-23):** a daily ANALYTICS phase (§6) measures every
  post, story and reel and writes `_automation/insights.json`. Every PREPARE and REEL_PREPARE reads it
  and lets it steer topic, angle, hook, format and motion style, inside the fixed rules (sector rotation,
  facts, caps). The goal: more reach, watch time, saves, shares and follows, and the best social-media
  content team there is.
- **Model (user rule 2026-10-23): all content is produced with Claude Opus 5.5 (`claude-opus-5-5`).**
  This covers posts, carousel slides, stories and reels: research, writing, narration scripts, image
  prompts, motion design and QC. A publisher session or scheduled task must run on this model; Sonnet,
  Haiku or older models are not allowed for content. If a run finds it is not on Opus 5.5 (it
  knows its model from its own system prompt), it still runs the phase, so no slot is missed, and
  writes a `MODEL_MISMATCH` row (`model=<actual>`) in the Automation Log so the session gets moved.
- Time zone is `Asia/Tehran` everywhere. Get times only from
  `python3 meshkani-pro/scripts/tehran.py`.
- Slots (2026-11-10): `09:00` (carousel post, every day), `12:00` and `21:00` (reels). Slot key format `YYYY-MM-DD|HH:MM`.
- Per slot at most 1 post + 3 stories; per Tehran day at most 1 post + 3 post stories + 2 reels + 2 reel stories.
- Publish window: from the slot time until slot time + 30 minutes. After that the
  slot is `SKIPPED_LATE`. A missed slot is never caught up later.
- Never print, log or write to the sheet: API keys, Drive upload-session URLs,
  public download links. The sheet gets only normal Drive view links.
- If anything is uncertain (identity, source, text accuracy, publish outcome),
  stop that slot, record why, and do not guess.
- Instagram account must read back as username `meshkani.pro`, id
  `17841471767180096`. The Composio account id `instagram_beath-billow` (alias `meshkani.pro`; always pass one) alone is not
  proof of identity.
- Text and research are done by you (Claude) in the session. Images are made only
  with OpenRouter (`OPENROUTER_API_KEY`), model from `config.json`.

### 0.1 Session setup

1. Code: if `meshkani-pro/` is not in the working directory, attach and clone
   the repo: `add_repo` owner `Meshkanimahdi`, repo `ARpage` (read), clone it,
   then `git fetch origin claude/ecstatic-davinci-1lqsug && git checkout FETCH_HEAD`.
   Work from the repo root. Read `meshkani-pro/config.json`.
2. Load deferred tools with ToolSearch. The Composio server prefix differs per
   session (`mcp__Composio__*` or `mcp__<uuid>__*`), so search by keyword:
   `COMPOSIO_SEARCH_TOOLS COMPOSIO_MULTI_EXECUTE_TOOL COMPOSIO_REMOTE_WORKBENCH COMPOSIO_GET_TOOL_SCHEMAS`
   (max_results 8), plus `Google Drive read_file_content`, `WebSearch`, `WebFetch`.
3. Call `COMPOSIO_SEARCH_TOOLS` once with `session: {generate_id: true}` and use
   cases "read and update google sheets values", "upload file to google drive",
   "publish instagram carousel and story". Keep the returned session id for
   every later Composio call.
4. Run the whole of `meshkani-pro/workbench/drive_bridge.py` in one
   `COMPOSIO_REMOTE_WORKBENCH` call (it prints `drive_bridge ready`). Workbench
   state persists between calls, so later cells can call its helpers.
   **The workbench sandbox is shared with the responder session (2026-10-27: its `rows` overwrote ours and 6
   comment-log rows landed in Stories).** Never pass data between cells in a plain global (`rows`, `data`,
   `values`, `res`…): build the payload and send it in the same cell, or use names prefixed `pub_<RUN_ID-hex>_`.
   Read back every sheet write.
   **Functions are shared too (2026-12-19: the setup session's own `teh()` and `_sx()` replaced analytics.py's, so
   `perf_refresh` and `put` failed in the 09:00 run).** At the start of every run, after drive_bridge.py, run the
   whole of `analytics.py` and `ig_publish.py` as well (definitions only, so re-running restores any helper another
   session overwrote). Every session, the setup session included, keeps its own code inside a function or uses
   names prefixed with its RUN_ID hex; never define at top level a name that a `workbench/*.py` file defines.
5. `RUN_ID` = `<phase>-<UTC yyyymmddHHMMSS>-<4 random hex>`.
6. Slot: `python3 meshkani-pro/scripts/tehran.py slot <phase>`. If it returns no
   slot, write one log row (§3) "no slot window open" and stop.

### 0.2 Control switch

Read the sheet tab `Automation Control` (range `A1:C10`) with
`GOOGLESHEETS_VALUES_GET`.

- `Kill Switch` = `ON` → log `SKIPPED_KILL_SWITCH` and stop. Check it again right
  before every Instagram publish call.
- `Mode` = `DRY_RUN` → do everything except the Instagram container/publish
  calls; store files in the test folder (`google.test_folder_id`) and do not
  write `Carousel Posts` / `Stories` rows. `LIVE` → normal.
- Any other value or an unreadable tab → treat as `ON`.

### 0.3 State on Drive

- Machine state lives in Drive folder `_automation` (ids in `config.json`):
  `slots/slot_YYYY-MM-DD_HHMM.json` (one file per slot) and `locks/`.
  `packages/<date>_<HHMM>_<CONTENT-ID>/` keeps the research dossier and raw model
  images.
- The sheet is the human view; the slot JSON is the source of truth for what was
  actually published.
- Read a state file: workbench `print(read_text(file_id))`. Write it: keep the
  JSON locally in `work/state.json`, then workbench
  `print(open_update(file_id))` (or `open_upload(name, slots_folder_id,
  "application/json")` for the first write) and
  `bash meshkani-pro/scripts/drive_put.sh work/state.json '<session url>'`.
- Write the state file after every status change and **immediately** after
  every Instagram call that returns an id. Faster for JSON state: workbench
  `write_text(file_id, json_text)` (in-place PATCH).

Slot statuses: `RESEARCHING → DESIGNING → QA → READY → PUBLISHING → PUBLISHED`,
plus `SKIPPED_LATE`, `SKIPPED_NO_NEWS`, `SKIPPED_KILL_SWITCH`, `FAILED`,
`NEEDS_RECONCILIATION`. Each story has its own status
(`PENDING / CONTAINER_CREATED / PUBLISHED / FAILED / UNKNOWN`).

Slot JSON shape (keep keys stable):

```json
{
  "slot_key": "2026-10-20|12:00", "status": "READY", "mode": "LIVE",
  "content_id": "POST-012", "sector": "food and agriculture", "topic_fa": "...",
  "runs": {"prepare": "RUN_ID", "publish": null},
  "times": {"prepare_started": "...", "ready_at": "...", "publish_started": null, "published_at": null},
  "source": {"name": "...", "url": "...", "published": "YYYY-MM-DD", "event_date": "YYYY-MM-DD",
             "confirming": ["url", "..."], "dedupe_key": "org|product-or-study|event"},
  "caption": "...",
  "slides": [{"n": 1, "title": "...", "body": "...", "prompt": "...", "model": "...", "cost_usd": 0.0,
              "drive_file_id": "...", "md5": "...", "view_url": "...", "qa": {"ocr": "pass", "visual": "pass"}}],
  "stories": [{"n": 1, "title": "...", "body": "...", "prompt": "...", "drive_file_id": "...", "md5": "...",
               "view_url": "...", "status": "PENDING", "container_id": null, "media_id": null,
               "permalink": null, "published_at": null, "expires_at": null}],
  "post": {"child_container_ids": [], "carousel_container_id": null, "publish_requested_at": null,
           "media_id": null, "permalink": null},
  "folders": {"package": "...", "slides": "...", "stories": "..."},
  "sheet": {"post_row": null, "story_rows": []},
  "cost_usd": 0.0, "errors": []
}
```

### 0.4 Locks

Before doing any work in a phase, claim the phase lock in the workbench:
`won, winner = acquire_lock("<slot_file without .json>__<phase>", RUN_ID, locks_folder_id)`.
If `won` is False another run owns this phase: stop without writing anything
except one log row `DUPLICATE_RUN_STOPPED`.

---

## 1. PREPARE phase (carousel 09:00 Tehran, main 06:30, retry 07:30)

One carousel every day. DAY_SUMMARY belongs to the 21:00 reel publish task.

**Carousel format (user rule 2026-10-27, overrides §1.3–§1.5 where they differ).** Mahdi approved all five
fixes from the carousel analysis (26 carousels: median reach 38, about 3 % of followers; 1 save and 4 shares in
total; reels median 1,429): «پیشنهادات همش خوب بود، همه رو اعمال».
1. **Saveable, not news.** A carousel is a utility the viewer keeps: "5 prompts for …", a checklist, before/after,
   "if you are a [job], these 4 tools …", "never tell ChatGPT these 5 things", a step-by-step how-to, a
   comparison table. A real, sourced fact or recent news item may anchor it (one slide, with source), but the
   carousel is the practical value. Breaking news goes to the reels.
2. **Topics from the reel winners' family:** jobs, money, everyday life, a named group of people («اگه آشپزی…»,
   «آرایشگرها…», HEADLINES.md angle G). No corporate/B2B deal news (banks, defence, pharma partnerships, utilities)
   unless it changes the viewer's own job or money.
3. **Slide roles:** slide 1 follows §V3.1 in 4:5. Slide 2 delivers a
   useful item at once (no context or date slide); slides 3–8 one item each, readable without the caption;
   the last slide asks for the save or the send: «ذخیره کن تا یادت نره» / «برای یه [شغل/دوست] بفرست». The
   caption's first line is the same hook, never a news-wire opening («X روز ۲۱ اکتبر اعلام کرد…»).
4. **Push it to followers right after posting:** story 1 is the carousel's slide 1 with «پست جدید رو ببین 👆
   ورق بزن» and the first useful item as a teaser; stories 2–3 tease two more items. (The Graph API cannot add
   poll or link stickers, so the teaser has to make people open the post.)
5. **Review after two weeks (2026-11-10):** the ANALYTICS phase compares carousels from 2026-10-29 on with the
   old median (38 reach). If they do not reach ≥ 150 reach and several saves each, recommend cutting carousels
   to one a week in `insights.json`.

Goal: by publish time, a slot JSON with status `READY`, six QA-passed JPEGs in
Drive and `Ready` rows in the sheet. Keep going only while
`tehran.py check-deadline <slot_key>` exits 0; if the window closes, set
`SKIPPED_LATE`, log, stop.

### 1.1 Preconditions
1. Setup (§0.1), control (§0.2), lock `__prepare` (§0.4).
2. Look for the slot file in `slots/`:
   - none → continue.
   - `READY`, `PUBLISHING`, `PUBLISHED`, `SKIPPED_*`, `NEEDS_RECONCILIATION` → stop (already handled).
   - `FAILED`, or `RESEARCHING / DESIGNING / QA` whose Drive `modifiedTime` is more
     than 15 minutes old (the earlier run died, e.g. a worker restart) → take it over
     if no Instagram id was ever recorded in it: reuse anything already finished in
     it (dossier, QA-passed images), record the takeover in `errors`, continue.
   - `RESEARCHING / DESIGNING / QA` modified in the last 15 minutes → another run is
     alive; stop.
   The scheduled PREPARE runs twice per slot (main run ~1.5 h before publishing,
   RETRY run ~55 min before). The RETRY run uses lock name `__prepare_retry` and
   does nothing when the main run is alive or already finished.
3. Create the slot file with status `RESEARCHING` and `runs.prepare = RUN_ID`.

### 1.2 History and diversity
1. Read `Carousel Posts!A1:S200` and `Stories!A1:Q300`. The 14 most recent posts
   (by Content ID / dates) are the duplicate-check set; note their topics, source
   URLs, sectors (prefix of Post Topic, otherwise infer) and image prompts.
2. List `slots/` files of the last 7 Tehran days and read their `sector`,
   `source.url`, `source.dedupe_key`.
3. Read the last 20 feed posts of the account (`INSTAGRAM_GET_IG_USER_MEDIA`,
   fields `id,caption,permalink,timestamp`) as a live check.
4. Sector rule (user rule, 2026-10-20 — stricter than the original brief):
   - Every post must come from a **different field than the previous post**; two
     posts in a row from the same field are **never** allowed, with no exception.
     Example: two consecutive posts about AI models/releases are forbidden.
   - Fields are the list in `config.json → sectors` (food, sports, film, music,
     health, travel, …). "AI models and tools" (new LLMs, chatbots, model
     releases) is itself one field; use it rarely — the page's focus is AI's
     concrete effect in everyday fields.
   - No field more than twice in the last 7 Tehran days; prefer the field used
     least recently. If no credible current story exists in a fresh field, look
     in other fresh fields; if still none, skip the slot (`SKIPPED_NO_NEWS`)
     rather than repeat the previous field.
   - Write the chosen field at the start of Post Topic and in the bundle state.
5. Also read `_automation/history/publish-state.json` and `stories-state.json`
   (ids in config: the completed original batch). The never-republish list from the legacy state file (POST-001…POST-010,
   POST-011, the standalone test story) and everything in the sheet is history.
6. **Audience insights:** read `_automation/insights.json` (§6), if present. Among the fields the
   rule above still allows, prefer those with the best `leaders.field` ranking. Apply the `hooks`,
   `caption` and `design` lessons to this bundle, and record which insight you used in the slot file
   (`insight_used`). The sector rule and fact rules always win over insights.

### 1.3 Research (live)
Use WebSearch/WebFetch, English first, local language if needed:

> با ساعت فعلی تهران و جست‌وجوی زنده، خبرهای معتبر **هفت روز اخیر** را دربارهٔ اثر واقعی
> هوش مصنوعی در چند صنعت پیدا کن. قبل از انتخاب، ۱۴ پست اخیر و سابقهٔ هفت روز گذشته را بررسی
> کن. برای هر نامزد، منبع اصلی، تاریخ انتشار، تاریخ رخداد، ادعای دقیق و محدودیت آن را
> استخراج کن. موضوع‌های تکراری و شایعات را حذف کن. حوزهٔ کمتر پوشش‌داده‌شده را در صورت وجود
> خبر هم‌سطح ترجیح بده. اگر خبر مناسب نیست، خروجی را «خبر مناسب پیدا نشد» قرار بده؛ خبر یا
> آمار نساز.

- **Search window: the last 7 days** (user rule 2026-10-24; it was 24–48 h); when no story fits the day's brief (field rotation, audience, group) inside 7 days, widen to **the last 30 days** (user rule 2026-10-26) and log `window=30d`. The event or announcement must
  be inside the last 7 Tehran days; prefer the freshest of two equal stories, and never repeat a story
  already covered (check 14 posts and 14 reels).
- Aim for 15–30 candidates across many fields from `config.json → sectors`
  (search each fresh field explicitly, e.g. "AI in football", "AI film
  production", "AI restaurant"). Do not pad the list.
- Open the **primary source** for every finalist with WebFetch. If the network
  blocks it (proxy 403 / DNS error), fetch it through Drive instead (workbench
  `fetch_to_drive(url, <package folder id>, "src-<n>.html")` → download → read the
  HTML). Only if that fails too, confirm the facts in at least 3 independent reputable
  outlets via WebSearch, attribute to them, and drop any figure they disagree on.
- Open the **primary source** for every finalist (paper, university, hospital,
  regulator, company newsroom/docs, official report). Use independent reputable
  outlets only to confirm and to judge importance.
- Record: publish/update date, actual event date, country, organisation, exact
  claim, limits, primary link. An old study re-reported today is not new — say
  when it first appeared or drop it.
- Medical news: label the evidence level (lab, animal, human trial, cleared tool,
  commercial product). Never present early results as proven. No treatment advice.
- Company claims are attributed to the company. Drop rumours, unclear sources,
  denied stories and conclusions beyond the evidence.
- "Trend" only from observable signals (several independent outlets, real
  significance). Never invent views, ranks or virality.
- Duplicate check: same event/product/study/organisation as anything in the
  history set (by URL, product or study name, organisation + event) → drop, even
  with a new headline.
- Image rights: note whether an official photo exists and whether its licence
  allows reuse. Being visible on a news site is not permission. Default to a
  labelled concept image.
- If nothing passes: status `SKIPPED_NO_NEWS`, log the reason, stop.

Write the dossier to `work/dossier.json` with: `title_fa, sector, summary_fa,
source{name,url,published,event_date}, confirming[], allowed_claims[],
limits[], why_it_matters_fa, image_rights, dedupe_key, selection_reason,
candidates_considered` (short list with drop reasons). Upload it to the package
folder (`ensure_folder` under `packages`).

### 1.3b Nine-slide carousels from one storyboard image (user rule 2026-10-25; from the 2026-10-26 prepares)
Mahdi: one storyboard image, cut into slides, gives better quality, lower cost and more information per post.
- **A post has 9 slides** (was 3) **+ 3 stories**. The rest of §1 still applies; where it says 3 slides or
  six images, read 9 slides + 3 stories.
- **Pictures:** the 9 slide pictures come from ONE image: `gen_image.py --kind postboard` (2560x3200, a 3x3
  grid of 4:5 panels, thin black gutters, one prompt listing the 9 panels in reading order, one world, light
  and palette, real-product `--ref` photos per §1.5.1). Cut it with
  `python3 news-reel/storyboard_cut.py board.png --out work/final/slides --names p1,…,p9 --cols 3 --rows 3 --size 1080x1350`.
  The 3 story pictures come from ONE image: `gen_image.py --kind storyboard3` (3456x2048, 3 panels of 9:16),
  cut with `--cols 3 --rows 1 --size 1080x1920`. Two image calls per post (≈ $0.20) instead of six.
- **No text in the generated pictures.** The board prompt asks for pictures only (no letters, numbers,
  logos or UI text). All Persian text is typeset in code with `news-reel/slide.html`:
  `work/final/slides/slides.json` → `node news-reel/slide_render.mjs --dir=work/final/slides` (and the same for
  stories with `"format": "story"` and `--prefix=story`). This gives exact spelling, so the OCR/fix loop of
  §1.7 is replaced by reading `slide_sheet.jpg` / `story_sheet.jpg`; exit 5 = text does not fit → shorten.
  Footers (`@meshkani.pro`, «n از ۹», «تصویر مفهومی» when `concept: true`) are part of the render, so
  `footer_overlay.mjs` is not used for these posts.
- **Slide plan (kinds: hook, point, stat, quote, cta):** 1 hook (headline system, ≥ 104 px, a clear different
  look per §1.5), 2 what happened, 3 who and the evidence, 4–7 the detail: one idea per slide (a number as a
  `stat`, a real quote as `quote`, a step, a comparison, the limit), 8 what it means for the audience's work or
  business, 9 `cta`: one question + «ذخیره کن / برای یه نفر بفرست». Each slide ≤ 45 words; vary `pos` and kind
  so swiping feels designed. Every number, name and quote from `allowed_claims`.
- **Board QA:** Read the board before cutting (the 9 panels must be distinct compositions of one story, the
  real product must match its refs), then Read `slide_sheet.jpg`. At most one board regeneration; a single weak
  panel is replaced by reusing/cropping another panel, not by a new call.
- **Music (§1.7b):** `slides_music.py --slides` with the 9 slides → nine 8 s clips on one 72 s track.
- **Storage and sheet:** `POST-NNN-slide-1.jpg … -9.jpg` (+ `.mp4`), stories as before. The sheet keeps its
  columns: `Slide 1 Text` = slide 1, `Slide 2 Text` = slides 2–8 numbered one per line, `Slide 3 Text` = slide 9;
  `Image 1 Prompt` = slide board prompt, `Image 2 Prompt` = story board prompt, `Image 3 Prompt` =
  `slides.json` layout summary; `Image 1/2/3 Drive URL` = slide 1, the post folder, slide 9.
- **Publish (§2.3):** one carousel with 9 children (video children with music, image children as fallback).

### 1.4 Content (Persian)
**Concept gate first (user rule 2026-10-28, blocking).** Before any image call, write `work/concept.json`
(story, 3 headlines + chosen, `format`, the slide list from hook to the save/send ask, cover subject) and run
`python3 news-reel/concept_gate.py --dir work --kind post lint`, the independent critic, then `… check`.
   The critic is a fresh subagent (Agent tool, no shared context) that gets only `concept.json` and the previous
   3 covers' headlines; it answers JSON `{"scores": {…}, "paraphrase": "<what a newcomer thinks the headline
   means, one sentence>", "notes": {…}}` → `critic_concept.json`. Scores 1–10: `headline_clarity` (≥ 7, user rule 2026-10-29; ≤ 4 when
   the paraphrase does not match who did what to whom), `share_value` (would a viewer send it to family or a friend? §00), `story_appeal` (would a Persian scroller who is not into
   tech care? jobs, money, everyday life win), `hook_plan` (is frame 0 a real, bright, big subject with the
   headline on screen and moving?), `cover_plan` (real face/product, big plain headline, clear at thumbnail size),
   and `save_value` (would someone save or send it?). Bars: all 7 (clarity lowered from 8 to 7 by Mahdi on 2026-10-29: «حد نصاب وضوح رو ۷ کن»; 18 rounds on 2026-10-29 stuck at 7 while critics asked for wordings that do not fit 7 words). Fix and repeat (text
   only, it costs nothing), at most 4 rounds; still failing → choose another story or angle.

Content ID: the next `POST-NNN` after the highest id in the sheet **and** in any
slot file. Stories are `POST-NNN-STORY-1..3`.

| Part | Role |
|---|---|
| Slide 1 | Short, accurate hook: what happened and why it matters |
| Slide 2 | Who made/reported what, and the evidence |
| Slide 3 | Practical effect or limit + one related question to the audience |
| Story 1 | A different hook that pulls the viewer into the topic |
| Story 2 | Context or one clarifying point — not a copy of the slides |
| Story 3 | Use or limit + a natural invitation to see the new post |

- Each image: one title line + one short body line (≤ ~12 words each).
- Persian public text; company/product names and URLs may stay in Latin.
- Caption (user rule, 2026-10-20):
  1. Open with a clear, accurate summary of the news in 3–5 short Persian
     sentences: what happened, who did it, what is actually new, and the key
     limit or condition. A reader must understand the news from the caption alone.
  2. Then one line of practical meaning for the audience and one natural related
     question or invitation.
  3. Source line with name and date only: `منبع: <name>، <YYYY-MM-DD>`.
     **No URLs in the caption** (links are not clickable on Instagram); the URL
     stays in the sheet and the bundle JSON.
  4. **No note about whether images are real or conceptual** at the end of the
     caption (no «طراحی و تصاویر مفهومی با کمک هوش مصنوعی.» or similar). For a
     licensed real photo, a short credit line `عکس: <owner>، <licence>` is the
     only image-related text allowed.
  5. Finish with 3–6 hashtags related to the story and sector. Do not guess
     hashtag popularity.
- Forbidden in images and caption: treatment claims, medical advice, growth
  guarantees, virality promises, fake links, fake polls, anything that looks like
  a tappable button or sticker.
- Every number, name and claim must be in `allowed_claims`.

### 1.5 Design brief
**Grid variety (user rule 2026-10-23).** Reel covers and post slide 1 are what the profile grid shows,
so the page must never look uniform. Before designing a cover or slide 1:
1. Look at the grid. Take the last 9 grid items (`INSTAGRAM_GET_IG_USER_MEDIA` with fields
   `id,media_product_type,thumbnail_url,media_url,timestamp`; covers via `thumbnail_url`, carousels via
   their first child, or the Drive files named in the slot files). Download them to `work/grid/`, then
   Read them as one contact sheet.
2. Apply §V3.1 to both formats. Preserve the REEL-080 type hierarchy and brand placement. Check the combination
   of photographic subject, environment, camera, lighting and palette against the last nine covers. Keep the
   nearest three comparisons in design_fingerprint. A typography rotation never counts as visual variety.
3. Check it: `python3 meshkani-pro/scripts/grid_check.py --new <cover.jpg or slide1.jpg> --prev work/grid/*.jpg --crop45`.
   Exit 3 means it is too similar: change the scene, camera or palette, then regenerate or re-render (at
   most twice). Read the `_vs_grid.jpg` sheet before READY.

**Slide-1 headline:** use the headline system in `meshkani-pro/HEADLINES.md` (12 candidates,
`headline_score.py`, no «هوش مصنوعی» (AI) as the hook, stakes or names or tension, truth gate). Record
`slides[0].headline {text, angle, score}`. The caption's first line uses the same angle.

Before any image, write `work/brief.json`: sector, mood/tone, palette (hex),
image type (licensed real photo vs labelled concept image), Persian type style
and weights, title/body hierarchy, where image vs text sits, a distinct
composition for each of the six images, how the source is shown, content risks,
and **why this differs from the last 3 packages** (compare their prompts from the
sheet). One coherent package, six different compositions; across news change the
palette, imagery, light, texture, spacing and typography. Seriousness matches the
news (no celebration look for serious topics).

Real photos only with checked licence and attribution, never manipulated in a
way that changes the news content. Generated images of real events, patients,
cars or products are labelled «تصویر مفهومی» and never presented as evidence.

#### 1.5.1 Real-product look — reference photos are mandatory (user rule, 2026-10-20, strengthened)
When the news is about a **physical thing that exists and has been photographed** — a car or vehicle,
robot, device, gadget, product, building, place, or a public person — the images must show it **as it
really looks**: the audience has seen the real photos (often viral ones) and those photos are the
strongest hook. The NVIDIA post (real CEO likeness) is the model; the Tesla Roadster post (invented
red car instead of the real white Roadster seen in the viral launch photos) is the mistake not to
repeat. Abstract topics (a study, a policy, a model release) skip this step.

1. **Find the real photos yourself (3–6).** The run container cannot reach most sites or image hosts,
   but Google Drive can fetch any public URL for you (workbench `fetch_to_drive`):
   - WebSearch for the launch/news photos (official newsroom or press kit first, then reputable
     outlets covering the event; queries like "<product> unveiling photos", "<product> press kit").
   - For each promising page: workbench `fetch_to_drive(page_url, <package folder id>, "page-<n>.html")`,
     then `GOOGLEDRIVE_DOWNLOAD_FILE` → `curl` the `s3url` to `work/ref/page-<n>.html` →
     `python3 meshkani-pro/scripts/page_images.py work/ref/page-<n>.html --base <page_url>` lists the
     page's photos (share image first, with alt text).
   - Copy the chosen photo URLs into Drive: `refs_to_drive([urls], <package folder id>, "ref-<slug>")`,
     download each (`GOOGLEDRIVE_DOWNLOAD_FILE` + `curl`) to `work/ref/`, and **Read every one**. Keep
     only photos of the real object (drop renders by fans, look-alikes, other models); note each
     photo's page URL in the brief. Prefer frames without big captions or tickers; if a TV-style
     lower third is on the photo it is still fine as a generation reference.
2. **Describe the real look** in `work/brief.json → visual_reference`: silhouette and proportions,
   colour and finish, lights, wheels, doors/wings, distinctive parts (e.g. thrusters, rear wing), the
   setting of the viral images (e.g. night launch with smoke and light beams), and what must **not**
   appear (colours or parts it does not have).
3. **Generate with the references, always.** Every prompt that shows the object includes that
   description, and every such call passes the 1–2 clearest reference photos:
   `gen_image.py ... --ref work/ref/<a>.jpg --ref work/ref/<b>.jpg`. Ask for a *new* composition in the
   page's design (no copy of the photo's framing or text, no watermark or other page's logo), but the
   object itself must match the photos. Prefer recreating the famous moment (e.g. the car hovering on
   thrusters at the night launch) when it is the news.
4. **QA side by side (blocking):** make a contact sheet of the reference photos next to each final
   image (ffmpeg `hstack`) and Read it. The object must be recognisably the same product — shape,
   colour, key parts. Not matching → regenerate within the fix budget; still wrong → `FAILED`, never
   publish a look-alike.
5. Record `visual_reference` (sources + Drive ids of the refs) in the slot JSON and the image prompts in
   the sheet; mention the references in the Image Prompt cells («با تصاویر مرجع رسمی ...»).
6. Using a real photo **as-is** in the design still needs a licence that allows it and a credit line;
   as a generation reference it is fine.

### 1.6 Prompts and generation
Prompt engineering (user rule 2026-10-23). Every object and scene in an image is realistic, stylish and
professional, never flat clipart or simple icons. Each visual bracket below is written with the
checklist in STORY_SPEC §8.2 (subject, camera, lens and f-stop, angle, key + fill + rim light, 2–4
materials, background, composition, colour mood, exclusions), in concrete words, not adjectives.

Mother prompt (fill every bracket from the dossier and brief; record each final
prompt in the slot JSON and the sheet):

> یک تصویر نهایی حرفه‌ای برای صفحهٔ خبری فارسی meshkani.pro طراحی کن. این تصویر شمارهٔ
> `[n]` از `[پست سه‌اسلایدی / سه استوری]` دربارهٔ `[موضوع و حوزه]` است. حقیقت تأییدشده:
> `[خلاصهٔ تأییدشده]`. هدف این تصویر: `[قلاب / توضیح / اثر یا دعوت]`.
>
> جهت هنری این خبر: `[پالت]`، `[عکس واقعی مجاز یا تصویر مفهومی با برچسب]`، `[حس و ترکیب‌بندی
> همین تصویر]`، `[نوع فونت و سلسله‌مراتب]`. این جهت هنری باید با بریف همین خبر هماهنگ باشد و از
> طراحی خبرهای اخیر فاصله داشته باشد.
>
> متن دقیق فارسی زیر را با حروف درست، اتصال صحیح و خوانایی بالا در طراحی ادغام کن:
> «`[تیتر دقیق]`» و «`[متن کوتاه دقیق]`». هیچ امضا، آدرس صفحه، شماره یا برچسبی در تصویر ننویس.
> تیتر، تصویر و متن بخشی از یک صفحه‌آرایی واحد و متناسب با موضوع باشند. متن دیگری نساز.
> اعداد، نام محصول و ادعا را تغییر نده. ترکیب‌بندی این تصویر با دو تصویر دیگر متفاوت باشد.
>
> `[پست: نسبت ۴:۵؛ تصویر تا لبه‌ها پر باشد؛ تیتر و متن فقط در ستون وسط (حدود ۱۲٪ تا ۸۸٪ عرض) و دست‌کم ۱۰٪ از بالا؛ ۱۸٪ پایین تصویر کاملاً بدون متن بماند (فقط ادامهٔ تصویر).]`
> `[استوری: نسبت ۹:۱۶؛ تصویر تا لبه‌ها پر باشد؛ هیچ متنی در ۱۳٪ بالا نباشد؛ تیتر و متن در ستون وسط (۱۲٪ تا ۸۸٪ عرض) و بالاتر از ۷۷٪ ارتفاع تمام شوند؛ ۲۳٪ پایین تصویر کاملاً بدون متن بماند. هیچ آدرس صفحه، شماره یا برچسبی ننویس.]`
> از شبیه‌سازی دکمه یا استیکر تعاملی، نشان دادن صحنهٔ تولیدی به‌عنوان عکس واقعی و عناصر
> نامربوط به خبر خودداری کن.

Story layout rule (user, 2026-10-20): stories carry **no** sequence number and
**no** «تصویر مفهومی» label; the only footer is `@meshkani.pro`, small, exactly
centred, the lowest element of the image, sitting just above the 280 px bottom
safe line. QA checks this.

**Footers are always added in code, never by the image model** (user rule 2026-10-21 — the model
ignores coordinates for small footer text; POST-015 cost $2.20 / 42 images and POST-016 doubled its
stories because of this). After `finalize.py`, run `bash news-reel/setup.sh` once, then:
- posts: `node meshkani-pro/scripts/footer_overlay.mjs work/final/POST-NNN-slide-n.jpg work/final/POST-NNN-slide-n.jpg <n> pill '#<ink-hex>'`
  → `@meshkani.pro`, `n از ۳` and `تصویر مفهومی` (concept images) inside the 8% margins;
- stories: `node meshkani-pro/scripts/footer_overlay.mjs work/final/POST-NNN-STORY-k.jpg work/final/POST-NNN-STORY-k.jpg story <light|dark|pill> '#<ink-hex>'`
  → only `@meshkani.pro`, centred, bottom edge 12 px above the 280 px safe line (pick `light` text on
  dark images, `dark`/`pill` on light ones).
Then QA (§1.7). The image itself stays full-bleed.

**Image budget per bundle (user rule 2026-10-21):** exactly **one generation per image** (no
variants, no "generate two and pick"). Target ≤ **$0.45** per bundle (6 images + at most 3 fixes);
hard cap **$0.80** — when the next call would pass it, stop: status `FAILED`, log why, nothing is
published. Track `cost_usd` per image and the running total in the slot JSON.

Generate (the six can run in parallel as background jobs):

```
python3 meshkani-pro/scripts/gen_image.py --kind post  --prompt-file work/p/slide1.txt --out work/raw/slide1.png
...
python3 meshkani-pro/scripts/gen_image.py --kind story --prompt-file work/p/story1.txt --out work/raw/story1.png
```

Then finalize each:
`python3 meshkani-pro/scripts/finalize.py --kind post work/raw/slide1.png work/final/POST-NNN-slide-1.jpg`
(`--kind story` → `POST-NNN-STORY-k.jpg`). Add each `cost_usd` to the slot
JSON.

### 1.7 Quality control (all six, before READY)
1. Visual review: open every final JPEG with Read (stories: also the
   `.safezone.jpg`). Check: exact Persian text, correct letters and joining,
   RTL order, spacing, contrast, nothing cropped, text really inside the design
   (not an empty background), no extra/invented text, nothing important outside
   the story safe zone (230 px top / 280 px bottom), on posts no text (including small
   labels and the @meshkani.pro line) closer than 8% to any edge, fits the news and brief, not
   a near-copy of recent packages, no misleading fake elements, concept label
   present when needed (posts only; stories must have no number and no label, only the
   centred @meshkani.pro as the lowest element). For a physical product: the side-by-side
   reference check of §1.5.1 step 4 passes. The image fills the whole frame edge to edge: no
   blurred, mirrored or plain border around a smaller copy of the design (reject if present).
2. Upload the finals to Drive (§1.8 folders) so Drive can OCR them; read each back
   with `mcp__Google_Drive__read_file_content` and compare (Drive often does not
   OCR new files for minutes; if no text comes back after ~2 tries, record
   `ocr: not indexed` and rely on the visual review — never block on OCR):
   write the approved text (title + body) and the OCR text to files and run
   `python3 meshkani-pro/scripts/text_compare.py approved.txt ocr.txt`. OCR is a
   signal; the visual review decides.
3. Fix loop — cheapest fix first:
   - Footer, handle, number or label problems are never a reason to regenerate: re-run
     `footer_overlay.mjs` on the finalized image.
   - Only wrong/misspelled Persian text, broken joining, a wrong product look (§1.5.1) or text inside
     the unsafe zone justifies a new image: one `--ref` edit of the failing raw image with a precise
     correction prompt ("keep everything, only fix the word X to Y" / "keep the design and the
     full-bleed image, move the text block up so the bottom 18% has no text"). Max **1 fix per image**,
     a second only for a Persian-text error. Respect the bundle budget above.
   - Replace the Drive file content with `open_update(file_id, "image/jpeg")` so ids stay stable.
     Still failing → status `FAILED`, log which image and why, stop (do not publish a partial set).
   - A RETRY run that takes over a slot reuses every image that already passed QA (package folder /
     slot JSON) and regenerates only the failing ones — never a whole new set.
   **Never shrink the design into a frame, never add blurred/mirrored borders, never pad**
   (user rule, 2026-10-20 — the old `--inset 0.88` fallback made POST-012 and POST-013 slides and
   stories look unfitted with blurred edges; `finalize.py` now refuses `--inset`). Every final image
   is the model image itself, center-cropped and resized to the exact size, filling the frame
   edge to edge.
4. Re-check every claim against the primary source once more (look for
   corrections or denials since research).
5. File checks from the finalize reports: 3 × 1080×1350 JPEG, 3 × 1080×1920
   JPEG, each < 8 MB, Drive `md5Checksum` == local md5, correct order and names.
6. Write `qa` results into the slot JSON. Never pass QA just because files exist.

### 1.7b Music under the carousel (user rule 2026-10-23)
Every carousel post carries music. The Instagram API cannot attach library music to a carousel, so after
QA each approved slide becomes a short video item, and one continuous track plays across them: slide k
plays the track from k × 8 s. The image stays exactly the approved slide, with only a slow 3% push.
1. Write `music_prompt` for this post: instrumental, matched to the news mood and sector, different from
   the last 3 posts (tempo, instruments, energy). Examples: "calm hopeful felt piano and warm pads,
   92 bpm"; "confident modern electronic pulse, light percussion, 110 bpm". No vocals and no famous
   melodies. Record it in the slot file as `music {prompt, cost}`.
2. `python3 meshkani-pro/scripts/slides_music.py --slides work/final/slide1.jpg work/final/slide2.jpg work/final/slide3.jpg --out work/final/music --prompt "<music_prompt>"`
   This uses ElevenLabs `/v1/music`, audio only, with the key from env. It writes `slide1.mp4 … slide3.mp4`
   (1080x1350, 8 s each, −16 LUFS) and `music.mp3`.
3. Check one clip: extract its first and last frame and Read them; they match the approved slide. Listen
   through the numbers in `slides_music.json`.
4. Store `POST-NNN-slide-1.mp4 … -3.mp4` next to the JPEGs (§1.8). Record the Drive ids and md5 in the
   slot file under `slides[].video`. The JPEGs stay the source of truth for QA and the sheet.

### 1.8 Storage (Drive + sheet)
- Folder names: `YYYY-MM-DD_POST-NNN_<short-english-slug>` under
  `Images` (`post_images_folder_id`) for slides and under `استوری`
  (`story_images_folder_id`) for stories (`ensure_folder`). Raw model images and
  the dossier go to `_automation/packages/...`.
- Files: `POST-NNN-slide-1.jpg … -3.jpg`, `POST-NNN-slide-1.mp4 … -3.mp4` (music versions, §1.7b),
  `POST-NNN-STORY-1.jpg … -3.jpg`.
- Sheet (`LIVE` only), value input `USER_ENTERED`, times `YYYY-MM-DD HH:MM:SS`:
  - `Carousel Posts`: find the row whose column A equals the Content ID, else
    the first row after the last non-empty column A. Write A–S (Content ID,
    Post Topic, Status=`Ready`, Production time, Scheduled publish time, blank,
    Source URL, News Text, Slide 1–3 Text as `title\nbody`, Image 1–3 Prompt,
    Image 1–3 Drive view URL, Final Caption, blank). Post Topic starts with the
    sector: `<sector> | <topic in Persian>`. Do not add columns.
  - `Stories`: three rows, same find-or-append rule on column A (Story ID): Story
    ID, Parent Content ID, Story Topic, Sequence, Status=`Ready`, Production,
    Scheduled, blank, Source URL, Story Text, Image Prompt, Image Drive URL,
    blank, blank, blank, blank, Notes (diversity exceptions go here).
  - Read the rows back and confirm. Never touch other tabs (the reel phases own `Reels`), formulas,
    formatting or validation; never insert duplicate rows for the same id.
- Slot JSON → `READY` with every id, md5 and URL. Log row (§3).

---

## 2. PUBLISH phase (08:57 start, carousel 09:00 Tehran daily)

### 2.1 Preconditions
1. Setup (§0.1), control (§0.2), lock `__publish` (§0.4).
2. Read the slot file. Behaviour by status:
   - `READY` → continue.
   - `RESEARCHING / DESIGNING / QA` → re-check every ~2 minutes (use
     `tehran.py wait-until` in ≤ 9-minute steps) until `READY` or until 3
     minutes before the deadline; then mark `SKIPPED_LATE`, log, stop.
   - `PUBLISHING / NEEDS_RECONCILIATION` → do §2.5 reconciliation only.
   - `PUBLISHED` → if any story is not `PUBLISHED`, go to §2.4 for those only;
     otherwise stop.
   - missing file, `FAILED`, `SKIPPED_*` → log and stop.
3. Daily caps: count `PUBLISHED` posts/stories in today's slot files (+ live
   media of today). Over the cap → stop.
4. Identity: `INSTAGRAM_GET_USER_INFO` (`account: instagram_beath-billow`, pass
   `fields: "id,user_id,username,account_type"` — without `fields` the
   `user_id` is missing) must return username `meshkani.pro`, user_id
   `17841471767180096`, type `MEDIA_CREATOR`; `INSTAGRAM_GET_IG_USER_CONTENT_PUBLISHING_LIMIT` must leave at
   least 4 publishes. Otherwise `FAILED`, log, stop.
5. Duplicate guard: list the last 10 feed posts; if one has this slot's caption
   (or was published since `times.ready_at` with the same source URL in the
   caption), record it as the post, set `PUBLISHED`, and skip to stories.
6. `tehran.py wait-until <slot>` so nothing is published before the slot time.
   Then `tehran.py check-deadline` must exit 0.
7. `Mode` = `DRY_RUN` → stop here; log "dry run: all publish preconditions passed".

### 2.2 Make the six files fetchable
Workbench: `share_public(file_id)` for each file. Instagram fetches
`public_image_url(file_id)` (`drive.usercontent.google.com/download?...`). These
links are never written to the sheet or logs. Remove sharing in §2.6.

### 2.3 Carousel
Re-check Kill Switch first. Then, using `account: instagram_beath-billow`,
`ig_user_id: 17841471767180096`:
1. For slides 1→3 in order: `INSTAGRAM_POST_IG_USER_MEDIA` with `video_url: public_image_url(<slide-k.mp4>)`
   and `is_carousel_item: true` (the music versions, §1.7b; `share_public` them in §2.2). Save each id to
   `post.child_container_ids` immediately (write the state file). Poll `INSTAGRAM_GET_POST_STATUS` for each
   child until `FINISHED` (about 20 s apart, at most about 6 min in total, inside the window) before step 2.
   If a child ends in `ERROR`, recreate that one child once. If it fails again, fall back to the image
   children (`image_url` of the JPEGs) for the whole carousel, publish without music, and log
   `music_fallback`. A post is never skipped because of music.
2. **Parent container with the AI label (V2.3):** workbench `create_container('carousel_parent', {'media_type':
   'CAROUSEL', 'children': '<id1>,<id2>,<id3>', 'caption': <exact caption, raw #>})` from
   `meshkani-pro/workbench/ig_publish.py` (it adds `is_ai_generated: true`; the Composio tool drops the field, so it is
   not used for the parent). Save the returned evidence under `post.ai_label`. Save
   `post.carousel_container_id`, set status `PUBLISHING`, set
   `post.publish_requested_at`, write the state file.
3. `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH` with `creation_id` = carousel container
   id (`max_wait_seconds` 60). Do not use `INSTAGRAM_CREATE_CAROUSEL_CONTAINER`.
4. On success: save `post.media_id` immediately. On an error or unclear response:
   go to §2.5 — never call publish again before reconciliation says it is safe.
5. Verify with `INSTAGRAM_GET_IG_MEDIA` (fields
   `id,caption,permalink,timestamp,username,media_type,children{media_url,media_type}`):
   username, `CAROUSEL_ALBUM`, caption equals the approved caption, three children
   in order (`VIDEO` children when the music versions were used). Save permalink and `published_at`; status `PUBLISHED`.
   Then `label_readback(post.media_id)` → add it to `post.ai_label.readback`; `is_ai_generated` must be `true`
   (V2.3; false, null or an error = `AI_LABEL_INCIDENT` in the Log and a message to setup, never a republish).
   V3.1: `publish_once` saves `media_id` and status before the read; publish state and label state are separate.
   A read that is cut, false or unknown opens the incident at once and leaves `ai_label.state = PENDING_READBACK`;
   every later run of this task reads only that id again (no container, no publish) until `true` closes the incident
   with its history kept, or 6 reads end in `MISSING` / `UNVERIFIED` for setup. An unknown publish answer is
   reconciled against the live feed before any read.
6. Update the `Carousel Posts` row: Status `Published`, Actual Publish time,
   Published Post URL. Read back to confirm. If the sheet
   write fails, keep the state file as truth and retry only the sheet write.

### 2.4 Stories (right after the post, in order 1→3)
For each story not yet `PUBLISHED`:
1. Re-check Kill Switch and `check-deadline`. Window closed → mark remaining
   stories `FAILED` (reason: late), log, go to §2.6.
2. If it has a `container_id` but no `media_id`, reconcile it first (§2.5).
3. `create_container('story', {'media_type': 'STORIES', 'image_url': <url>})` (ig_publish.py, adds the AI label) →
   save `container_id` and the evidence as `ai_label` (status `CONTAINER_CREATED`, write state).
4. `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH` → save `media_id`.
5. Verify with `INSTAGRAM_GET_IG_MEDIA` (`id,permalink,timestamp,media_product_type,username`):
   `STORY`, right username; and/or `INSTAGRAM_GET_IG_USER_STORIES` (ig_user_id
   `17841471767180096`). Save permalink, `published_at` (story times as UTC ISO, e.g. `2026-11-13T05:32:36+00:00`;
   analytics reads the clock part as UTC, so a +03:30 string shows the story 3.5 h late), `expires_at` (+24 h),
   status `PUBLISHED`, write state. Then `label_readback(media_id)` → `ai_label.readback` (must be `true`, V2.3).
6. Update the story row: Status `Published`, Actual time, Published Story URL,
   Instagram Media ID, Parent Post URL, Expires At, Notes.
A failed story never causes the post to be published again.

### 2.5 Reconciliation (ambiguous outcomes)
Before any retry of a publish call:
- `INSTAGRAM_GET_POST_STATUS` on the container id (`PUBLISHED` / `FINISHED` /
  `ERROR` / `EXPIRED`), and list the latest feed posts (and the media id if one
  was returned).
- If the media is live: record it and continue as success.
- If the container is `FINISHED` and nothing new is live after a second check
  1 minute later: one retry of `..._MEDIA_PUBLISH` on the **same** container is
  allowed, still inside the window.
- Otherwise (unclear, `ERROR`, window closing): status `NEEDS_RECONCILIATION`,
  log exactly what is known, stop. Never create a new carousel for the same slot
  after a publish request was sent.

### 2.6 Finish
- `unshare_public` on all six files.
- Slot JSON final status; log row (§3) with links to the post and stories.
- The `DAY_SUMMARY` log row (the day's post and reel links, story statuses, total image cost) is written by
  the 21:00 REEL_PUBLISH (moved 2026-10-27).

---

## 4. REEL_PREPARE phase (12:00 main 09:45, retry 10:45 · 21:00 main 18:45, retry 19:45 Tehran)

> **Outdated wording in scheduled prompts:** if the PHASE message still says "from
> today's two published news (12:00 then 21:00)", "a different narrator per news" or "only the posts'
> own images", that text is from the retired two-news format and cannot be edited from outside this
> session. The user decided on 2026-10-21 that this section and STORY_SPEC.md win: one trending AI
> story, one narrator chosen per story, elements from ≤ 3 generated sheets, Story cut included.

Goal: before the reel's time, slot file `slot_<date>_<HHMM>.json` (`"kind": "reel"`; `tehran.py reel prepare` gives it) with status `READY`, a
QA-passed story reel MP4 (30–150 s, §4.0 rule 3) + cover in Drive and a `Ready` row in the `Reels` tab.
Format (user decision 2026-10-21): **one trending AI story per reel**, told as a story with strong
hooks for watch time; the on-screen text is the narration word by word; angle, story shape, look,
voice and rhythm change every day — read `news-reel/STORY_SPEC.md` fully before starting. (The
two-news reel in REEL_SPEC.md is retired.)

### 4.0a Publish first, then improve (user rule 2026-11-01, overrides the gate wording below)
Mahdi: «اینی که میگی یه ریلز ۸ بار اصلاح شده… فعلاً نیاز به بازبینی و سختگیری زیاد نیست تا کمی پیج جون بگیره…
اگه ریلزهایی تولید شده از قبل و انتشار نیافته بزار تو صف انتشار بدون بازبینی». Standing approval from Mahdi:
- **Bars are 6** (concept gate, preflight, final critic). **At most 3 rounds** of fixes at any stage; after the
  third, take the best version and continue. Never spend more than one full re-render on a reel.
- **A slot is never left empty.** A reel that misses a critic bar (and only that: `gate.json → hard_fails` must be
  empty, §00.22) but passes the technical checks (reel_qa, length,
  loudness, no clipped text, facts true to the source, real names spelled right) is published as it is, with a
  `low_score` note in the Reels row; no human approval is needed for it. Only a factual error, a broken file or
  a policy risk (copyright, a fake quote, a generated likeness of a real person) stops a reel.
- **Backlog first:** any reel already rendered and not published goes into the publish queue (oldest first,
  one per free slot) without another review.
- **Proven formulas (2026-11-01):** our two biggest reels were «اگه می‌خوای شغلت امن بمونه… لوله‌کش شو؟» (89k reach)
  and the petrol/Pezeshkian reel (45k): both hit Iranians' own money, job or daily life, with a famous face or a
  clear threat/benefit. Keep their *framing* (the viewer's stake, a famous face) and apply it to AI news (§00.0):
  the topic is always a real AI development.

### 4.0 Reel visual rules (user rule 2026-10-24, after REEL-007; these override any older rule below)
Mahdi on REEL-007: «سبک بد، قلاب افتضاح، صدا با تصاویر همخوانی نداره، همش صفحه خالیه و راوی حرف می‌زنه، بدون هیچ
جذابیتی در تصویر» ("bad style, terrible hook, the audio doesn't match the pictures, the screen is always empty while the
narrator talks, nothing attractive in the picture").
1. **Shot list with the script.** Write narration and pictures together in `story.json`: every sentence
   (beat) has its own `shot` saying exactly what the viewer sees while that sentence is spoken. The picture
   shows the real thing being said: the person, product, place, logo, or the event itself. Never a pun on a
   Persian word (REEL-007 showed a gold wedding ring for «حلقه» meaning "loop"), never a decorative object.
2. **A designed, filled frame, always — not always a full-screen photo** (user rule 2026-10-24, second
   review). Never an empty or beige canvas with small cut-outs while the narrator talks; the main subject is
   at least 40% of the frame width. The look follows the chosen motion prompt: full-bleed photos, kinetic
   typography, real UI, framed photos on a designed ground, split screens, editorial layouts, 3D. Do not make
   every reel a full-screen photo slideshow. Nothing is cut by the frame edge unless it is a full-bleed
   background, and no text is truncated.
2b. **Professional motion graphics, never a photo slideshow (user rule 2026-10-27, blocking).** Mahdi, watching
   REEL-014 being built: «داره خیلی مسخره اینکارو میکنه، فقط بازی با تصویر و اسلاید کردنشون داره میشه مثل ریلز
   جزیره، من میخوام یه موشن گرافی حرفه ای داشته باشیم با کلی المان و عدد و رقم و نمودار و درخشش و… گفتم نمونه
   والمارت بهترین بوده». The Walmart reel (089) is the **quality bar**, not a template to copy. Every scene is a built
   motion-graphics composition, drawn in code, with at least 4 animated layers from this list:
   - numbers that count up (money, %, users, dates) and stat cards;
   - charts that draw on (bar, line, area, donut, progress ring) with axis labels and a highlighted point;
   - real UI rebuilt as vectors (cards, chat bubbles, dashboards, app screens) with a cursor or taps;
   - light and depth: glow, light sweeps over glass cards, soft shadows, parallax layers, a camera move in
     depth;
   - real logos on chips, icons, kinetic type, arrows, connectors and highlights;
   - particles or shapes only where the chosen prompt allows them.
   Photos are one layer inside a designed frame (a card, a mask, a device), never a whole scene that just pans,
   zooms or slides; at most 2 such photo-led shots per reel. A reel built from generated plates with Ken Burns
   moves (REEL-007R/«جزیره» look) is a failure. The critic scores this as `motion_richness` (≥ 7 on the scene stills
   in preflight and in the final gate).
3. **Rhythm and sync.** (User rule 2026-10-27, after REEL-014 failed visual_match on late numbers:) every number, name or
   result appears on screen within 0.3 s of the word that says it (time it from the voice word timings, never by scene
   order), and no frame between shots is empty or near-empty. A new shot or a clear camera change every 1.5–3 s; no still picture longer than 1.5 s,
   except a final CTA of at most 2 s. Cut on action. **Length follows the topic (user rule 2026-11-02, «بسته به موضوع باز باشه… ۵۰، ۶۰، ۹۰ یا حتی ۱۲۰ ثانیه»):** 30–150 s, chosen in concept.json → `length` and story.json → `target_len` (a quick news hit 35–50 s; a checklist or explainer 60–90 s; an AI-POV story with data 90–120 s). Longer is allowed only while every 2–3 s still brings something new (the rhythm rules stay).
4. **Hook in 2 seconds.** (User rule 2026-10-26, after REEL-013 failed the critic's hook score twice:) from frame 0 a huge,
   readable Persian hook line (≥ 120 px, ≤ 2 short lines, never clipped, inside the safe area) over a bright, large
   subject (≥ 60 % of the frame); never a tight dark crop, small buttons or tiny card words as the opening.
   The first frame is the strongest picture of the reel, already moving, and the first
   spoken line is the cover headline's angle (HEADLINES.md), never a slow lead-in like «یه آزمایش واقعی از…»
   ("a real experiment from…").
5. **Motion prompt fit and variety.** One-diagram/zoom-map prompts (for example pm/168, 194) are only for list
   or how-to topics, never for a news story. **Every reel uses a different motion prompt** (user rule
   2026-10-24): never one used in the last 10 reels (check `news-reel/pm/README.md` "used in" and the Reels
   sheet), and rotate the category (UI, kinetic type, editorial, 3D, story, explainer…) so consecutive reels
   look clearly different. Reusing a built engine is fine only after 10 other reels.
7. **Pre-production plan before building (user rule 2026-10-24).** Write `work/story/production_plan.md`
   before any image or render:
   - the chosen prompt and why it fits; the shot list with times;
   - for each shot, how it is made, cheapest first: code/typography/UI (free) → real photos and logos (free)
     → a frame of a storyboard sheet → a single generated image (only when a sheet cannot work);
   - the number of storyboard sheets, the image budget (target ≤ $0.25 per reel, never more than $0.50
     without a logged reason) and the main quality risks.
8. **Storyboard sheets, never one image per shot (user rule 2026-10-24).** When the prompt needs generated
   pictures, generate them as storyboard sheets: up to 12 vertical 9:16 panels in one wide image
   (`gen_image.py --kind board`, 3840x2160, 6 columns x 2 rows, thin black gutters, one prompt listing the
   panels in reading order, same world/light/character, `--ref` for a recurring character). Cut them with
   `python3 news-reel/storyboard_cut.py board.png --out work/story/raw --names s01,…,s12` (finds the gutters,
   upscales each panel to 1080x1920). Use each panel as a shot, and reuse a panel with a different camera
   move or crop where it fits. One sheet ≈ $0.11 for 12 shots instead of ≈ $0.60. Regenerate a whole sheet
   at most once; a single bad panel is replaced by reusing another panel, not by a new call. Read the sheet
   before cutting.
6. **Gate (blocking).** After `reel_assemble.py`, run `python3 news-reel/reel_qa.py work/story/reel.mp4`
   (add `--layout designed` for typography/UI/editorial looks on plain grounds: it relaxes only the flat-area
   limits; holds, rhythm, hook and length stay strict).
   Exit 3 is a FAIL: fix and re-render, never publish. Then Read `qa/contact.jpg` (1 frame per second) and
   check each second against the narration for cropped elements, cut-off text, and a picture that does not
   match its sentence. Record `qa.attention` (the qa.json numbers) in the slot file.
9. **Dynamic rotation list (user rule 2026-10-26).** Mahdi: «سبک والمارت نمیخوام باز بعدی ها دقیقا همون
   پرامپت رو کپی کنه… بهترینهاشن که پویا هستند رو انتخاب کن برای ریلز ها» ("I don't want the next reels to copy
   the Walmart prompt; pick the best dynamic ones"). Walmart (089) was only an example of good energy, not a
   template: never rebuild 089 or copy its glass look. The skill catalog was deduplicated on 2026-10-27 (Mahdi):
   230 entries were only 85 different prompts, and the 145 copies were removed (`references/duplicates.json`
   maps an old id to the kept one, e.g. 019 → 211, 105 → 001). The gate treats a removed id as its kept prompt
   (`news-reel/pm/families.json`), so a prompt used in the last 10 reels cannot come back under another name.
   Choose each reel's prompt from this list, in order, skipping one whose family or category is blocked,
   or whose look does not fit the story. Each one gets its own engine built from its own prompt text:
   | # | prompt | category | why it is dynamic / when to use it |
   |---|---|---|---|
   | 1 | `181-sahi-trading-terminal-reveal` | MUSIC/UI | data-rich: real-looking charts, windows, zooms across scales. Money, markets, company numbers |
   | 2 | `155-photo-print-app-launch-film` | UI | Apple-keynote continuous take: springs, bars drawing, black shape floods into the next scene |
   | 3 | `207-taxtello-bookkeeping-app-film` | UI | premium Apple-level product film with dashboards and numbers. Business/finance tools |
   | 4 | `112-lightspark-social-promo-video` | UI | punchy social promo of real capabilities with UI and stats |
   | 5 | `117-matra-caption-app-promo` | UI | white space, one idea per shot, the device as the hero; glass cards and glow |
   | 6 | `120-morphing-ui-states-loop` | UI | one shape morphing through UI states with a blur; feature lists |
   | 7 | `225-what-happens-in-one-second` | TOPIC | scale and big numbers, type and shapes morphing |
   | 8 | `095-gravitydex-anime-hype-edit` | UI/ANIME | fast cuts on the beat, impact frames, big type, real UI |
   | 9 | `219-uk-dubstep-track-with-ascii-visuals` | MUSIC | bold two-colour geometry and numbers hit on the beat |
   | 10 | `228-white-ball-ui-motion-loop` | TOPIC/UI | UI motion on a near-black dot grid: slider, notifications, typing |
   | 11 | `032-chaotic-claude-pov-video` | EDIT | 140 BPM chaotic POV with stacked captions; only for funny/viral stories, still with UI and numbers |
   | 12 | `089-frame-by-frame-launch-video` (Walmart) | UI | the quality bar; allowed again once 10 other reels have run, never copied into another prompt's engine |
   Story/character prompts (074, 191, 020, 079, 160, 086, 184, 211…) are used only when the story itself is a
   character story, and they must still meet rule 2b.
   Already used (blocked until 10 other reels): 089, 168, 211 (019), 001 (105), 149, 178, 074 (REEL-014).
   The length (rule 3), hook, storyboard and gate rules above stay; a 15–30 s prompt is stretched by
   giving each voiced beat its own section in that prompt's look, not by repeating sections.

### 4.1 Preconditions
1. Setup (§0.1), control (§0.2). Slot: `python3 meshkani-pro/scripts/tehran.py reel prepare`; none →
   log, stop. Lock `<slot_file without .json>__reel_prepare` (retry: `__reel_prepare_retry`).
2. Reel slot file: same rules as §1.1 (missing → create `RESEARCHING`; finished → stop; stale >15 min
   → take over; fresh → stop).
3. `bash news-reel/setup.sh`.

### 4.2 Story research (trending)
00. **Real famous faces and trending people (user rule 2026-10-31).** Mahdi: «یه پستی ما گذاشتیم از انویدیا که عکس خود
   صاحب انویدیا رو گذاشتیم، اون خیلی خوب بود… عکس آدمای واقعی باید بیاد… مثلاً ترامپ… ایلان ماسک… کاور خیلی مهمه یا
   قسمت اول ویدئو… مخصوصاً ترامپ که الان خودش واقعاً ترند دنیاست و ما هم باید روی این موج سواری بکنیم».
   - Prefer stories in which a famous, trending person acts or speaks (Trump, Elon Musk, Jensen Huang, Sam Altman,
     Mark Zuckerberg, Sundar Pichai…); when two stories are equal, the one with the more famous face wins. Search
     "Trump AI", "Musk AI" etc. in the 7-day window every day.
   - When the story has such a person, the **cover and frame 0 show their real photo**, face large (≥ 40 % of the
     frame), cut out or framed, bright, with the plain headline. Sources: Wikimedia Commons, official/government
     or company press photos (White House, company newsroom), credited in the caption («عکس: …»).
   - Never a generated or altered likeness, never a fake quote: the words on screen are what the person really
     said or did, from the source. A real statement may be paraphrased in Persian, not invented or sharpened.
0. **Viral radar first (user rule 2026-10-31).** Mahdi: «بریم تو پیجای هوش مصنوعی دیگه و نگاه کنیم ببینیم کدوم ریلز ها
   ریچ خوبی گرفته… مثل همون رو بسازیم». Once per day (the 09:00 REEL_PREPARE; the others reuse the file), read
   the last 7 days of reels from the Persian AI pages in `config.json → radar.pages` (start: mohamadesfehaniyan,
   radin_trade, mehdi.naddaf; add any page whose reel beats us) with `SCRAPECREATORS_LIST_INSTAGRAM_USER_REELS`
   (1 credit a page), plus one `SCRAPECREATORS_SEARCH_INSTAGRAM_REELS` for «هوش مصنوعی» this week. Rank by plays and
   by plays ÷ the page's usual plays (an outlier beats a big page's average). Write `_automation/radar.json`:
   top 10 with link, page, plays, likes, comments, the topic, the hook line, the format (talking head, motion,
   POV, list, debate) and the CTA trick (e.g. "comment «آموزش»"). At least one reel a day is **our own remake of a
   radar winner**: the same topic and angle, told with our headline system, our voice and our motion-graphics
   look, with newer or better facts, never their footage, audio or script text. Copy techniques freely (hook
   structure, keyword-comment CTA, debate question); credit the page in the caption when the idea is clearly
   theirs («ایده از @page»).
   **Never download and repost another page's reel** without written permission from its owner: it is their
   copyright, a report can remove it and strike the account, and Instagram's originality ranking gives reposts
   less reach in recommendations. With permission, post it as an Instagram Collab or with the owner credited and
   tagged, and log the permission in the Reels row.
00. Read `meshkani-pro/REQUESTS.md` first. A request for this slot overrides the rotation choices below
    (topic area, angle, look, shape) but none of the safety / fact / budget rules.
0. Two reels a day. Compare with the preceding reel and the same day's carousel. Vary story, angle, scene,
   voice and palette within the house design. Do not repeat the same event that day.
   Shape 9 «Look-alikes, decoded» (STORY_SPEC §2, look `soft-ui`, user rule 2026-10-22): when 3–5
   similar AI products / models / agents are in the news (launches in the same week, a viral "which one"
   debate), make one of the week's reels in this format — about 1–2 a week, never two days running.
1. History: `Reels` tab (last 14 rows: topic, and angle/shape/preset/voice in Notes), the last 7 days
   of posts, and the previous reel's slot file `creative`.
2. Find 8–15 candidates trending in AI in the **last 7 days** (user rule 2026-10-24; widen to 30 days when nothing fits, 2026-10-26). **Topic cooldown (user rule 2026-10-26):** the field/topic family (robots, work automation, beauty, health, money…) must differ from the last 4 reels and from the last 2 days of posts; robots/automation two days running is a failure. Record `field` and `recent_fields` in story.json; reel_gate.py checks it (WebSearch across outlets, launches, viral
   demos, agent case studies, studies, statements; primary sources through Drive when WebFetch is
   blocked, §1.3). Drop rumours and anything you cannot attribute.
3. Read `_automation/insights.json` (§6). Score each candidate for hook strength, broad appeal for a
   Persian audience, a concrete everyday image, novelty vs. the last 14 reels, and fit with what the
   insights say this audience watches, saves and shares (`leaders.topic`, `leaders.angle`, `hooks`).
   Keep 1 reel in 4 as an exploration pick (an untried angle, topic type or motion category). Pick one. Then choose today's **angle** (STORY_SPEC §1, 17 angles — search at least 5 of them), **shape**
   (§2), **look preset** (§4), **voice** (§5) and **tempo** (§6) — each different from yesterday's.
3b. **Profession and life-group reels (user rule 2026-10-24).** At least 1 reel a day (and up to 2) is
   an AI story tied to a specific job or everyday group, framed as a call-out to that group: chefs and home
   cooks, hairdressers and beauticians, taxi and delivery drivers, teachers, students, doctors and nurses,
   shopkeepers, farmers, tailors, real-estate agents, parents, people trying to lose weight, gamers…
   Search for it explicitly: "AI cooking/recipe", "AI salon/hair", "AI weight loss", "AI taxi"… within
   the 7-day window. The cover and first line name the group with a provocative but true promise or
   warning: «اگه آشپزی، این به دردت می‌خوره», «آرایشگرها منتظر باشن», «اونایی که می‌خوان لاغر شن خوشحال
   باشن» (HEADLINES.md angle G). Rotate groups; never the same group twice in 7 days. Never insult or
   shame a group (weight, looks, class, ethnicity): speak to its goal or stake, not its body.
4. Write `work/story/dossier.json`: idea, who/where/when, primary URL + confirming URLs, exact quote
   (only if confirmed) or paraphrase, allowed claims, field, selection reason.

### 4.3 Script, voice, elements
-1. **Concept gate, before anything is produced (user rule 2026-10-28, blocking).** Mahdi: «یه کاری کن قبل از
   تولید همه چیز کنترل کیفیت بشه مخصوصا هوک کاور و تیترش». Before any image, voice, engine or render, write
   `work/story/concept.json` (format in `news-reel/concept_gate.py`): the story, 3 headlines and the chosen one,
   the first spoken line, the hook plan (frame 0, motion, on-screen line), the cover plan (real subject, position,
   kicker, sub, logo) and the motion plan (prompt + at least 6 scenes with ≥ 4 animated layers each). Run
   `python3 news-reel/concept_gate.py --dir work/story --kind reel --history motion_history.json lint` (exit 3 →
   fix: word count, AI words, cover position, prompt family, thin scenes, field cooldown), then the critic, then
   `concept_gate.py … check` (exit 0 = go). The production must then follow the approved concept; the preflight
   (§4.4 step 0) and the gate check the built version.
   The critic is a fresh subagent (Agent tool, no shared context) that gets only `concept.json` and the previous
   3 covers' headlines; it answers JSON `{"scores": {…}, "paraphrase": "<what a newcomer thinks the headline
   means, one sentence>", "notes": {…}}` → `critic_concept.json`. Scores 1–10: `headline_clarity` (≥ 7, user rule 2026-10-29; ≤ 4 when
   the paraphrase does not match who did what to whom), `share_value` (would a viewer send it to family or a friend? §00), `story_appeal` (would a Persian scroller who is not into
   tech care? jobs, money, everyday life win), `hook_plan` (is frame 0 a real, bright, big subject with the
   headline on screen and moving?), `cover_plan` (real face/product, big plain headline, clear at thumbnail size),
   and for reels `motion_plan` (every scene ≥ 4 animated layers: numbers, charts, UI, glow; not photos sliding)
   or for posts `save_value` (would someone save or send it?). Bars: all 7 (clarity lowered from 8 to 7 by Mahdi on 2026-10-29: «حد نصاب وضوح رو ۷ کن»; 18 rounds on 2026-10-29 stuck at 7 while critics asked for wordings that do not fit 7 words). Fix and repeat (text
   only, it costs nothing), at most 4 rounds; still failing → choose another story or angle.
0. **Motion style first (mandatory).** Follow the workflow in `.claude/skills/motion-graphy-2026/SKILL.md`:
   - read `references/index.md` and shortlist 3 prompts for this story;
   - choose one, using the category table, `insights.json → leaders.motion_category` and the skill's
     rotation rules;
   - save the adapted prompt to `work/story/motion_prompt.md`, with only the allowed edits listed;
   - build it as `news-reel/pm/<id>.html`, or reuse the file if it exists (`news-reel/pm/README.md` lists
     the built prompts; prompt `089` is `news-reel/glass.html`).

   §4.0 applies: never a one-diagram/zoom-map prompt for a news story.
   **A new prompt gets its own engine built from that prompt's look** (user rule 2026-10-25): never copy
   another engine and rename it (REEL-010 used prompt 019 on a 92 % copy of the 211 engine and looked like the
   reels before it; the gate now rejects that). Full-bleed photo slideshows are at most 1 reel in 3.
   Write the script so it fits the prompt's structure: one narration beat per section or shot, with
   `beats[].shot` naming that section. A newly built engine file is committed and pushed to branch
   `claude/ecstatic-davinci-1lqsug`, with a line added to `news-reel/pm/README.md`, so the next reel can
   reuse it. If the push fails, log it. Fallback: if the built page still fails QC after 3 rounds and
   the deadline is close, use one of our own engines (STORY_SPEC §8.0) and log `motion_fallback`.
1. `work/story/story.json` per STORY_SPEC: `voice` + `voice_name` (fits the story; female for
   women-focused stories; not yesterday's), `theme` (preset + overrides), `tempo`, `stability`,
   `date`, `field`, `end_text`, `music_prompt`, `credits`, 18–34 `beats` (id, bg, text, visual).
   Hook in beat 1, open loop, re-hooks, payoff, closing question (STORY_SPEC §3). Every script carries
   English v4 audio tags where the tone turns (§4.V, blocking), numbers/dates via `{shown|spoken}`; brand,
   startup, product and people names, and misread loanwords (`code`, `prompt`, `AI`), written in
   English in the spoken text (STORY_SPEC §5). Only allowed claims.
   Every element and scene image is realistic and premium, never a simple icon as the lead visual.
   Each prompt follows the 12-point prompt-engineering checklist in STORY_SPEC §8.2.
2. Line engine: real photos of people/products → `python3 news-reel/lineart.py` into `work/story/el/*.svg`;
   no image generation is needed. Realistic elements and real logos (user rule 2026-10-23,
   skill "Priority rule"):
   - **The real logo of the news subject is mandatory** (user rule 2026-10-23). A startup, company,
     product, app or lab in the news appears with its own official logo or app icon: on the cover, and
     wherever the story names it in the reel.
     - Sources, in this order: the official brand or press-kit page; the logo file (SVG/PNG) or
       `apple-touch-icon` on the company's own site; the company's official social avatar; Google's
       favicon service `https://www.google.com/s2/favicons?domain=<domain>&sz=256` (app icons only).
       Fetch them through Drive (`GOOGLEDRIVE_UPLOAD_FROM_URL`) when WebFetch is blocked. Wikimedia
       blocks the Drive fetcher.
     - Never generate, redraw, recolour, crop into or distort a logo, and never ask an image model to draw
       one. Place the real file as it is, on a clean white or brand-colour chip.
     - Save the source URL in `elements.json → logos[]` and in the slot file. If no official file can be
       found, use the company name in Latin type instead, never a fake mark.
   For story.html looks:
   `work/story/elements.json`: every object the beats need, in **≤ 3 sheets of ≤ 9 items** (user rule —
   no per-element image calls). `python3 news-reel/sprite_sheet.py --dir work/story`; Read the sheet
   previews; regenerate a sheet at most twice. Real products: refs per §1.5.1. Real people: real photos
   (Wikimedia Commons first, `fetch_to_drive` + download), credited.
3b. **Voices, music and sound effects from the library first (user rule 2026-10-31).** Mahdi: «ساوند افکت‌ها رو حتماً
   عوض کن، ما کلی ساوند افکت آماده هم داریم… نیازی نیست دائم تولید کنی یا از کردیت کم کنی… موزیک آماده هم زیاده… ما
   کلی صدای خوب داریم… بسیار هاسکی و از ته حلق، برای خبر عالی‌ان، صدای خانم‌های خیلی خوب. همه رو صداهای مشابه هم
   انتخاب نکن».
   - `news-reel/audio_library.json` lists what the ElevenLabs account already has: `voices` (from `GET /v1/voices`,
     with a one-line character note: deep husky male news voice, warm female, young energetic, …), `music`
     (ready tracks: news-reel/sfx music files, ElevenLabs history/library tracks, licensed Drive music) and `sfx`
     (news-reel/sfx/*.mp3 plus ready library effects). Build it once from the account (list, do not generate),
     commit it, and refresh it weekly.
   - **Voice:** pick by the story's mood from the library; **never the previous reel's voice** (Mahdi 2026-12-19,
     «با ریلز قبلی فرق داشته باشد», replaces the 12-reel window of 2026-10-31; the gates check `story.json → voice` and
     `cast.narrator.voice` against the last motion_history entry), and alternate male/female. Deep, husky
     voices for serious news; bright female voices for everyday/beauty/lifestyle.
   - **Music and sound effects:** choose from the library; generate a new one only when nothing fits, at most one
     new file a day. Rotate music tracks: not the track of the last 3 reels.
3e. **Narration is written with both voice skills (§4.V is the law; user rule 2026-11-02, «حتماً در نوشتن متون نریشن از این مهارت
   استفاده کنه، هنوز داره آواگذاری بعضی کلمه‌ها رو اشتباه می‌کنه»).** Read `.claude/skills/elevenlabs-tts/SKILL.md`
   (a copy of Mahdi's skill) before writing every script and follow its checklist (§8): spoken register, numbers and
   dates as Persian words, short lowercase English tags, one pause device per spot, homographs and risky words
   with diacritics on the wrong syllable only (§7). The voice run applies `news-reel/fa_respell.json` (unambiguous
   misread words → diacritized spoken form) and writes `voice/flags.json` (words the speech-to-text did not hear).
   After every voice run: listen to the flagged words; add each real misread to fa_respell.json (or diacritics in
   the script for homographs) and regenerate only those beats, at most 2 rounds. Commit fa_respell.json so the
   fix stays for every future reel.
3d. **Mix and master (user rule 2026-11-02):** follow `.claude/skills/reel-audio-mix/SKILL.md` — expressive delivery (audio tags on most beats, stability 0.5 by default) and the voice/music/SFX/master chain in reel_assemble.py (−14 LUFS for Instagram). No ready mixing skill exists in the catalog; this is ours.
3c. **Scene soundscape with ElevenLabs SFX v3 (user rule 2026-11-02).** ElevenLabs released SFX v3: one text
   request can describe several sounds in order (e.g. a crowd cheers, a ball drops, a few seconds later the crowd
   boos), and music, voices and tonal hits (gong, bell, whistle) come out cleaner. So when the library (step 3b)
   has nothing that fits, generate **one soundscape per reel, not one file per effect**: write the reel's sound
   cues in order with rough times from the timeline («0–2 s: phone notification pings twice, 2.5 s: soft camera
   shutter, 5 s: low cinematic hit…»), make one SFX v3 call (model id from the ElevenLabs docs → env `SFX_MODEL`
   for `news-reel/sfx/generate.mjs` / the sound-generation endpoint, audio key only), place it as one track
   under the voice and duck it like the music, and keep reel_assemble's varied cues for anything it misses. Save
   good results to the library (audio_library.json) for reuse. Still at most one new audio generation a day
   (step 3b), and the gate's sound rules (no repeated whoosh) apply to the result.
3a. **English names (user rule 2026-10-29):** `node news-reel/pron_test.mjs --dir=work/story` (STORY_SPEC "English
   names must SOUND English"); commit `news-reel/pron_cache.json`; Read the scores, exit 4 → respell/rephrase.
3. `node news-reel/story_voice.mjs --dir=work/story --tempo=<tempo>` (eleven_v4; exit 3 → shorten,
   exit 4 → respell/rephrase the flagged beats). Length = story.json target_len (§4.0 rule 3).

### 4.4 Render and QC
0. **Pass the critic before rendering (user rule 2026-10-27, blocking).** Mahdi: «چرا هی میره تو گیت رد میشه…
   پرامپتش رو سفت و سفت‌تر کن که رد نشه، چون هر دفعه باید بره ری‌جنریت کنه و کلی هزینه داره». REEL-011 to 014
   failed the critic on cover, headline or hook only after a full render and new images. So the cover and the first
   2 s are built to this spec and judged on stills **before** the video render:
   - **Headline (cover and first spoken line, same words):** 4–7 plain Persian words with a verb; names the real
     subject (brand or person in Latin, or a plain noun); one number or stake when the facts have one; no metaphor,
     pun, nickname or riddle; a newcomer can repeat it in one sentence. Write 12 candidates (HEADLINES.md), then
     test the top 3 by asking yourself "what is this about?" and drop any that need the news to understand.
   - **Headline test first, text only (2026-10-28, after REEL-016 failed on clarity 6 with everything else
     7–8):** before any image, voice or engine work, give the independent critic only the top 3 headline
     candidates and a one-line story summary, and ask for `headline_clarity` (1–10) and the one-sentence
     paraphrase a newcomer would give. Keep only a headline scoring ≥ 7 whose paraphrase matches the story (who
     did what, to whom). None reaches 7 → rewrite and test again (it costs nothing), or pick another story.
     The voice's first line uses that exact headline.
   - **Cover:** a real photo of the main subject (a person's face, the product, or the place), big (≥ 50 % of the
     frame), bright, high contrast, warm or saturated colour; the headline at 120–150 px in the calm area; the real
     logo chip only for the main subject; no illustration, no UI screenshot as the whole cover, nothing dark or
     muddy.
   - **Hook (0–2 s):** frame 0 is a real photo or video of the same subject, full-bleed and bright, already moving
     (push-in, whip or slam); the headline line is on screen from frame 0, ≥ 120 px, inside the safe area and never
     clipped, for at least 1.5 s; one big number or result card may slam in by 1.2 s with ≥ 64 px text. Banned in
     0–2 s: an illustrated or drawn opening, a tight dark crop, small buttons or UI text, an empty or transition
     frame, a logo alone, a slow fade.
   - **Check on stills:** render `cover.jpg` (§4.4 step 3b) and
     `node news-reel/reel_render.mjs --dir=work/story --page=<engine> --mode=stills --t=0,0.5,1,1.9`, then
     `python3 news-reel/preflight.py --dir work/story sheet`. Give `preflight.jpg`, the headline and a 2-line
     summary to the independent critic (same rules as step 5, fresh subagent) and ask only for
     `cover_stop_power`, `headline_clarity`, `hook` and, on `out/sheet*.jpg` from `--mode=check` (stills of every
     scene), `motion_richness` (rule 2b) (1–10, one-line reasons) → `work/story/critic_preflight.json`.
     `python3 news-reel/preflight.py --dir work/story check`: every score must be **≥ 7** (the gate's bar; 8 was
     tried on 2026-10-27 and stopped every reel), else fix and repeat, at most 3 rounds.
   - **Cost rule:** fixes in preflight and after it are made in code, typography, headline and crop. Never call the
     image model again for a fix, except one new cover background in total. Never re-render the full video for a
     cover/headline/hook problem; those are caught here. A reel that cannot pass preflight in 3 rounds is `FAILED`
     before any video render.
1. `node news-reel/reel_render.mjs --dir=work/story --page=<pm/<id>.html | glass.html | fallback engine> --mode=check`
   (the prompt chosen in §4.3 step 0; §4.0 rules apply). Also render the stills the prompt's own `<start>`/`<build>` asks for,
   and review them yourself; Read every
   `out/sheet*.jpg`. Fix ISSUES (word mismatch), text overflow, wrong/ugly cut-outs, a visual that does
   not match its sentence, distorted people/products. Max 3 rounds.
1b. **Sound design (user rule 2026-10-29):** the engine's `SCENES[].sfx` cues follow STORY_SPEC "Sound design"
   (a sound that matches each motion, never a whoosh on every cut); run `node news-reel/sfx/generate.mjs` once if a
   library file is missing. After assembly, `reel.json → sfx` must show ≤ 2 whooshes and no sound over 40 %.
2. `--mode=video` in the background (run it with a timeout of at least 60 min), then `python3 news-reel/reel_assemble.py --dir work/story`:
   `reel.json` must show the planned length, 30–150 s (§4.0), −15.5…−12 LUFS, true peak ≤ −1 dBFS; H.264 1080×1920 30 fps + AAC.
3. **Attention gate (§4.0 rule 6, blocking):** `python3 news-reel/reel_qa.py work/story/reel.mp4`; exit 3 → fix
   and re-render. Read `work/story/qa/contact.jpg` second by second against the narration.
3b. **House cover:** use §V3.1. Design the cover independently of the opening shot. Preserve the subject's
   appearance with verified product references and clear photographic provenance.
   - **Clear before clever (user rule 2026-10-24):** a viewer who has not seen the news must understand the
     headline at once. No unexplained nicknames or riddles («اردک‌ها» for robots, «۳۰ ساعت تنها چی‌کار
     می‌کنه؟» without a subject); speak to the viewer («اگه تو… چی‌کار می‌کنی؟») or name the real thing.
   - Use cover_house.mjs for the final output. The report must belong to the winning asset.
   - **Headline system (user rule 2026-10-24, mandatory):** follow `meshkani-pro/HEADLINES.md`.
     - Write 12 candidates across 6 angles and score them with `scripts/headline_score.py`.
     - No «هوش مصنوعی» (AI) or similar AI words on the cover. Use personal stakes, power names,
       conflict, commands and questions, always true to `allowed_claims`.
     - Record `cover.headline {text, angle, score, runner_up}`. The caption's first line and the reel's
       first spoken line use the same angle.
     - The same system applies to post slide 1 (§1.5).
   - Headline formula: curiosity gap + concrete stakes. Use a number, a contrast, a "you" or a question,
     for example «هوش مصنوعی *۲ برابر* پزشک‌ها؟» ("AI *twice* as good as doctors?") or
     «Walmart درش رو باز کرد، *Amazon* بست» ("Walmart opened its door, *Amazon* closed it"). Every word
     must be true to `allowed_claims`: a question for anything uncertain, never a false promise.
   - Apply §V3.1 visual review and §1.5 grid check. Log the chosen visual direction and alternatives.
     Record selection in the slot and Reels Notes. Interpret reach with topic, slot and hook as confounders.
4. `python3 news-reel/story_cut.py --dir work/story` → `story.mp4` (≤ 60 s) for the Story share.
5. **Independent critic (user rule 2026-10-25, blocking).** You never grade your own reel. Launch a fresh
   subagent (Agent tool, general-purpose, no shared context) and give it only: `cover.jpg`, `cover_grid.jpg`,
   `qa/contact.jpg`, the contact sheets of the previous 3 reels (download them from their packages), the
   headline and a 2-line story summary. Ask for five 1–10 scores with one-line reasons, as JSON:
   `cover_stop_power` (would a Persian scroller stop for this thumbnail in Explore?), `headline_clarity`
   (understood at once by someone who has not seen the news; big and readable at thumbnail size; **≤ 4 when such a person cannot say in one plain sentence what it means**, e.g. metaphors like «دستور آرایشگاه» or «اردک‌ها» for robots, user rule 2026-10-26),
   `hook` (first 2 s), `visual_match` (each second shows what is said), `style_distinct` (clearly a different
   look from the previous 3 reels), `motion_richness` (professional motion graphics with numbers, charts, UI, glow
   and layered elements, not photos sliding or zooming; rule 2b). Save it as `work/story/critic.json` `{"scores":{…},"notes":{…}}`.
6. **Gate (user rule 2026-10-25, blocking):** `story.json` must carry `content_id`, `motion_prompt`
   (catalog id), `engine` (the page you rendered with), `motion_category` and `layout`. Download
   `_automation/motion_history.json` (`config.json → google.motion_history_id`) and run
   `python3 news-reel/reel_gate.py --dir work/story --history motion_history.json`. It re-checks attention
   (reel_qa), that `cover.jpg` is the rendered designed cover (md5 vs `cover_report.json`, never a video
   frame), headline ≥ 120 px and ≤ 9 words, cover position ≠ previous reel, prompt and engine not in the last
   10 reels, engine not a renamed copy of a recent engine (> 60 % same code), category ≠ previous reel, and
   critic scores all ≥ 7, and a passing `preflight.json` (step 0). Exit 3 → fix in code/typography only (no new
   images, step 0 cost rule) and re-run the critic and the gate; at most 1 re-render. Still failing → status `FAILED` with the gate reasons: a weak reel is
   skipped, never published. Save `gate.json` to the package and `gate.history_entry` to the slot file.

### 4.5 Storage, caption, sheet
1. Content ID `REEL-NNN`. Drive: `YYYY-MM-DD_REEL-NNN` under `ریلز` (`google.reels_folder_id`) with
   `REEL-NNN.mp4`, `REEL-NNN-cover.jpg`, `REEL-NNN-story.mp4` (the reel cut to ≤ 60 s at a sentence
   boundary + 1.7 s of the end card, for the Story share in §5 step 10; `story` block in the slot file); `story.json`, `elements.json`, `el/_sheet-*.jpg`,
   `timeline.json`, `dossier.json` to `_automation/packages/<date>_<HHMM>_REEL-NNN/`.
2. Caption like the reference: hook question line (+ one emoji at most); 2–4 short sentences that
   tell the idea with attribution; the closing question + «👇»; `منبع: <name>، <date>`; photo credit
   line if a real photo is used; 4–6 hashtags. No URLs.
3. `Reels` row (find-or-append, `USER_ENTERED`), A–T: Content ID · Reel Topic (`<field> | <idea>`) ·
   `Ready` · Production · Scheduled `<date> <12:00|21:00>:00` · blank · Source URLs · News Text (the idea, 2–3
   sentences) · **Reel Script** (all beats' text, numbered) · **Motion Graphics Prompt** (per beat: bg +
   visual type + elements) · Duration · Video Drive URL · Final Caption · blank · Source Post IDs
   («—» unless based on a post) · Voices · **Music Prompt** · **Image Edit Prompts** (the element-sheet
   prompts `el/_sheet-*.txt`) · blank · Notes (credits). Read back.
4. Reel slot file → `READY` (`kind`, `format: story`, `content_id`, `idea`, `sources`, `voices`, `video`,
   `cover`, `story` {drive_file_id, md5, duration, status PENDING, ids null}, `caption`, `script`,
   `creative` {angle, shape, preset, voice, tempo, motion_prompt {id, title, link}, motion_category,
   insight_used}, `cost_usd`, `sheet.reel_row`, `reel` ids null). The **Motion Graphics Prompt** column
   gets the adapted prompt from `motion_prompt.md`.
   Notes column: `angle=… shape=… preset=… voice=… tempo=… motion=<id>`. Log row (§3).

## 5. REEL_PUBLISH phase (11:57 → 12:00 and 20:57 → 21:00 Tehran)

1. Setup (§0.1), control (§0.2), slot `tehran.py reel publish`, lock `__reel_publish`.
2. Reel slot file by status: `READY` → continue; `RESEARCHING…QA` → wait like §2.1; `PUBLISHING` /
   `NEEDS_RECONCILIATION` → reconcile only (§2.5 rules, container status + latest media); `PUBLISHED`
   → stop; missing / `FAILED` / `SKIPPED_*`, or not READY at the start of this run → fill the slot from the backup
   pool (§4.A.4).
3. Cap: at most 2 normal reels a day and never two for the same slot (slot files + live media); the trial copy of step 10b is not counted. Identity and publishing limit as §2.1
   (limit ≥ 1). Duplicate guard: last 10 media — a REELS item with this caption → record it, done.
3b. **Publish-time gate (user rule 2026-10-25, blocking).** Download the reel MP4 and the cover JPG from Drive
   (the exact files you will publish), the package's `story.json`, `cover_report.json` and `critic.json`, and
   `_automation/motion_history.json` (`config.json → google.motion_history_id`); run `python3 news-reel/reel_gate.py --dir <pkg> --history
   motion_history.json --reel <reel.mp4> --cover <cover.jpg>`. Exit 3 → status `SKIPPED_QA`, log the reasons,
   do not publish it; fill the slot from the backup pool (§4.A.4). After a verified publish, append `gate.history_entry` to `motion_history.json` on Drive.
4. `tehran.py wait-until <slot>` (12:00 or 21:00); `check-deadline <slot_key>` must exit 0. `DRY_RUN` → stop here.
5. `share_public` the MP4 and the cover. Re-check Kill Switch. Workbench `create_container('reel', {'media_type':
   'REELS', 'video_url': public_image_url(video_id), 'cover_url': public_image_url(cover_id), 'caption': <raw #>,
   'share_to_feed': True})` (`meshkani-pro/workbench/ig_publish.py`; it adds `is_ai_generated: true`, which the Composio
   tool `INSTAGRAM_POST_IG_USER_MEDIA` drops) → save `reel.container_id` and the evidence as `reel.ai_label`,
   status `PUBLISHING`, write state. No container without the label: if the helper returns an error, stop and log.
6. Poll `INSTAGRAM_GET_POST_STATUS` every ~20 s (max ~10 min, inside the window) until `FINISHED`.
   `ERROR`/`EXPIRED` before any publish call → one new container is allowed; a second failure → `FAILED`.
7. `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH` (`creation_id` = container, `max_wait_seconds` 60) → save
   `reel.media_id`. Unclear result → §2.5, never a second publish call before reconciliation.
8. Verify `INSTAGRAM_GET_IG_MEDIA` (`id,permalink,timestamp,media_product_type,media_type,username,caption`):
   `REELS`, right username, caption matches. Save permalink/time → `PUBLISHED`. Then `label_readback(reel.media_id)`
   → `reel.ai_label.readback`; `is_ai_generated` must be `true` (V2.3). False, null or an error = `AI_LABEL_INCIDENT`
   in the Log and a message to setup; never republish to fix it.
   V3.1: `publish_once` saves `media_id` and status before the read; publish state and label state are separate.
   A read that is cut, false or unknown opens the incident at once and leaves `ai_label.state = PENDING_READBACK`;
   every later run of this task reads only that id again (no container, no publish) until `true` closes the incident
   with its history kept, or 6 reads end in `MISSING` / `UNVERIFIED` for setup. An unknown publish answer is
   reconciled against the live feed before any read.
9. `Reels` row: Status `Published`, Actual Publish time, Published Post URL, Instagram Media ID.
10. **Reel as a Story** (when the slot file has `story.drive_file_id`; user rule 2026-10-21: every reel is
    also shared to the Story). Right after the reel is verified: re-check Kill Switch; `share_public`
    the story MP4; `create_container('story', {'media_type': 'STORIES', 'video_url': public_image_url(story_id)})`
    (ig_publish.py, AI label on) → save `story.container_id` and `story.ai_label` (`CONTAINER_CREATED`); poll
    `INSTAGRAM_GET_POST_STATUS` until `FINISHED` (max ~8 min); `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH`
    → `story.media_id`; verify `INSTAGRAM_GET_IG_MEDIA` (`media_product_type` `STORY`, username);
    `label_readback(story.media_id)` → `story.ai_label.readback` (must be `true`);
    save permalink, published_at, expires_at (+24 h), `PUBLISHED`. Stories accept 3–60 s video: the
    story file is the reel cut to ≤ 60 s at a sentence boundary + the end card (REEL_PREPARE makes it:
    `REEL-NNN-story.mp4`). A failed story never re-publishes the reel. Add a `Stories` row (Story ID
    `REEL-NNN-STORY`, Parent `REEL-NNN`, Sequence 1, Published, times, Media ID, Parent Post URL =
    the reel permalink, Expires At).
10b. **Trial copy (user rule 2026-12-31, applies to every reel published from now on, backup-pool reels included).** Mahdi:
    «هر ریلیزی که منتشر میشه یه بار معمولی منتشر بشه و یک بار هم به صورت تریال». After the normal reel is verified and its
    Story is done (or failed), in the same run and before the slot's deadline: re-check Kill Switch, then `publish_trial(slot,
    fields, save, publish, recent)` (ig_publish.py) with the same MP4, cover and caption as the normal reel. It sets
    `trial_params: {graduation_strategy: MANUAL}` and the AI label; `publish` polls the container to `FINISHED` first, like
    steps 6–7. State is `slot.trial`, content id `REEL-NNN-TRIAL`.
    - MANUAL always: an automatic graduation would show followers the same reel twice. Nobody graduates a trial through this task.
    - This is the only allowed second publish of a reel. One normal, one trial, never a third; the trial never goes first,
      never replaces the normal reel, and gets no Story of its own and no second `motion_history` entry.
    - A failed, refused or unclear trial is logged once with the API's own words and is not retried; the normal reel stays
      PUBLISHED. Past the deadline: `trial.status = SKIPPED_LATE`. An API refusal because of eligibility also goes to setup.
    - Records: `trial=<media id>` in the `Reels` Notes column and in the Log row. In `Performance` and `Windows` its type is
      `trial`; it never enters the reel medians, the look guard, the memory or the slump rule. Compare it with its normal
      copy (`REEL-NNN`) at 24, 48 and 72 h and put both reaches in the Log.
11. `unshare_public` every shared file. Log row.

---

### 5.w Windows and look guard (RUNBOOK V2.4, 2026-12-16)
At the end of every publish run (09:00, 12:00, 21:00), after the Performance refresh: workbench
`record_windows(run_id)` (analytics.py; appends the 24 / 48 / 72 h rows of items that are at that age now).
In the daily ANALYTICS run, after `record_windows()`: save `windows_json()` as `work/windows.json`, download
`motion_history.json`, then `python3 news-reel/look_guard.py --history motion_history.json --windows work/windows.json
--blocked news-reel/blocked_looks.json --apply`; commit and push `blocked_looks.json` when it changed, copy the
`applied` lines to the Log, and when the exit code is 2 write the diagnosis (what the failed reels had in common:
topic stake, first three seconds, cover, look, slot) to the Log and to setup before the next prepare.
Also record the day's account split: `/me/insights?metric=reach,views&period=day&metric_type=total_value&
breakdown=follow_type` for yesterday (UTC day) → `Insights` tab columns Follower reach / Non-follower reach.

### 5.x Refresh the Performance tab after every publish (user rule 2026-11-02)
Mahdi: «با انتشار هر پست، استوری یا ریلز کل تب آپدیت بشه». At the end of every PUBLISH and REEL_PUBLISH run
(after the post/reel and its stories are verified, after §2.6 / §5 finish), run the **light refresh** of §6:
re-read the insights of every post, reel and story of the last 30 days (stories only while under 24 h old),
add the item just published, and rewrite the whole `Performance` tab (same columns as §6, plus shares/1k and
saves/1k reach) with a `Last refreshed (Tehran)` cell. Also record followers_count in `_automation/followers.json`.
Read-only on Instagram; no Insights/insights.json rewrite (that stays in the 06:00 ANALYTICS). A failed refresh is
logged and never blocks or delays publishing.

## 6. ANALYTICS phase — daily performance review (06:00 Tehran, before the day's first prepare; Fridays also weekly)

**North-star metrics (user rule 2026-11-01, §00 point 8):** for every post and reel also compute shares per 1k
reach, saves per 1k reach and the account's follower change on its publish day (followers_count from
`INSTAGRAM_GET_USER_INFO` each morning, kept in `_automation/followers.json`); rank by shares/1k first. Write
`insights.json → life_topics` (topic families with the best shares/1k and follower gain, e.g. job safety,
prices, family safety) and `part2_candidates` (review nomination only under §V3.3, if past 20k views in 24 h, §00 point 4).

Goal: measure what the audience really does with every post, story and reel, then turn it into
`_automation/insights.json`, which steers the next PREPARE and REEL_PREPARE runs. Read-only on Instagram.
No publishing, no comments, no DMs, no account changes.

1. Setup (§0.1) and control (§0.2). The Kill Switch stops this phase too. Lock `analytics_<date>__analytics`.
2. **Inventory.**
   - List the last 30 days of media with `INSTAGRAM_GET_IG_USER_MEDIA` (`ig_user_id: me`, account
     `instagram_beath-billow`, fields `id,media_type,media_product_type,timestamp,permalink,caption,
     like_count,comments_count`), paging by `paging.cursors.after`.
   - Stories are not in that list: take their `media_id` from the slot files (posts' `stories[]`, reels'
     `story`).
   - Join every media id to its slot file to get content id, field, topic, slot time, format and `creative`
     (angle, shape, look, voice, tempo, motion_prompt, motion_category), plus the caption's first line as
     `hook`. Media that is not in any slot file (a manual repost) is tagged `manual`.
3. **Metrics** (`INSTAGRAM_GET_IG_MEDIA_INSIGHTS`, metric list by type; on a 400, retry once with fewer
   metrics, then mark the item unavailable):
   - reels: `views, reach, likes, comments, shares, saved, total_interactions, ig_reels_avg_watch_time,
     ig_reels_video_view_total_time`. Retention = avg watch time ÷ the reel's duration (from `reel.json`).
   - carousels: `views, reach, likes, comments, shares, saved, total_interactions`.
   - stories, while they are under 24 h old: `views, reach, replies, shares, navigation, follows,
     profile_visits, total_interactions`. A 06:00 run catches every story posted since yesterday 06:00.

   Record 24/48/72 h windows for feed media per §5.w, plus a separate seven-day observation if available.
   Use actual age. Keep stories separate and retain the <24 h capture.
4. **Account.** `INSTAGRAM_GET_USER_INFO` (`followers_count`) and `INSTAGRAM_GET_USER_INSIGHTS` (`period:
   day`, `metric_type: total_value`, yesterday 00:00–24:00 Tehran, as Unix times): `reach, views,
   accounts_engaged, total_interactions, profile_views, follows_and_unfollows`. Empty metrics are valid.
5. **Sheet.**
   - Tab `Performance` (create it with this header if it is missing): one row per media id, updated in
     place (find by Media ID). Preserve A–AC. Core columns A–Y: Media ID · Content ID · Type · Published (Tehran) · Permalink ·
     Field · Topic · Format/Shape · Angle · Look · Motion Prompt · Voice · Hook · Age (h) · Views · Reach ·
     Likes · Comments · Shares · Saves · Interactions · Avg Watch (s) · Retention % · Follows/Profile Visits ·
     Score. Preserve Z/AA for shares/saves per 1k reach, AB reserved and AC refresh stamp.
   - Tab `Insights` (create it if missing): one row per day. Columns: Date · Followers · Δ Followers ·
     Account Reach · Views · Accounts Engaged · Profile Views · Best item · Worst item · Top 3 lessons
     (Persian) · Changes applied for the next days.
6. **Score and learn.**
   - Score each item against the median of its own type over the last 14 days. Weights:
     - reels: 0.35 retention, 0.25 reach, 0.25 (shares + saves) ÷ reach, 0.15 follows/profile visits;
     - carousels: 0.4 reach, 0.4 (saves + shares) ÷ reach, 0.2 likes/comments;
     - stories: 0.5 reach ÷ followers, 0.3 navigation (forward taps or exits lower is better), 0.2 replies
       and shares.
   - Rank by field, topic type, format, angle, shape, look, motion prompt and category, voice gender, hook
     type (question / number / shock / "how-to" / name-led), publish slot, and reel length. A dimension
     value needs ≥ 3 items before it counts as a leader or a laggard. Until then it is `exploring`.
   - Write `_automation/insights.json` (create it the first time, then update it in place):
     `{updated, window_days, account{followers, delta_7d, reach_7d, engaged_7d}, leaders{field, topic,
     format, angle, shape, look, motion_category, motion_prompt, voice, hook, slot, length} (each a ranked
     list with median score and n), laggards{…}, hooks[lessons], caption[lessons], design[lessons],
     explore[next untried options], recommendations[3–5 concrete instructions for the next 48 h]}`.
   - Recommendations are concrete, for example «ریلزهای ۴۰–۵۵ ثانیه با قلاب سؤالی، retention بالاتری
     داشتند → ریلز بعدی ≤ ۵۵ ثانیه و قلاب سؤالی» ("40–55 s reels with a question hook had higher retention
     → next reel ≤ 55 s with a question hook"). Never write a recommendation that breaks the sector,
     fact, cap or style-rotation rules.
6b. **Headline learning** (HEADLINES.md step 4): join reach and the 3 s hold with
    `cover.headline.angle` / `slides[0].headline.angle` and its features (AI word, stake, name, tension,
    command, question, number, length). Keep `leaders.headline_angle` and `headline_lessons` in
    insights.json. When a word or pattern wins clearly (≥ 3 items, ≥ 2× the median reach), add it to
    `meshkani-pro/headline_lexicon.json → learned` with a bonus (commit and push).
7. **Fridays: weekly review.**
   - In the Insights row, compare the last 7 days with the 7 days before: followers, reach, average
     retention, saves + shares per reach.
   - Name the 3 strongest and 3 weakest patterns, and update `explore` with 3 new experiments for next
     week (a new motion category, angle or posting-hook type).
8. Log row (§3, Phase `ANALYTICS`): items measured, best item, the top recommendation.

Every PREPARE (§1.2 step 6) and REEL_PREPARE (§4.2 step 3, §4.3 step 0) reads `insights.json`. The
insights steer choices; they never override facts, rotation or the user's rules.

## 6b. PIVOT_REVIEW — every 3 days (user rule 2026-11-10)

Mahdi: «هر سه روز هم آنالیز کن پیج رو و اگه وایرالیتی نداشتیم ببین مشکل کجاست و دوباره پیووت کن».
Runs at 22:10 Tehran on days 1, 4, 7 … of the month (after the 21:00 publish). Read-only on Instagram.

1. §0 setup; lock `pivot_<date>__pivot`. Refresh the data (analytics.py `perf_refresh`, account reach per day).
2. Window = the last 3 days of posts/reels, compared with the 3 days before and with the all-time hits.
3. **Virality test.** Viral = any reel ≥ 10k views or ≥ 50 shares per 1k views, or account reach up ≥ 30 % vs the
   previous window. If none: diagnose, item by item, where it broke — topic (stake for the viewer?), hook / first
   2 s (3-s hold, avg watch), cover + headline, length, slot, voice, format, share trigger (would someone send it to
   family?), cadence/outages, and anything that may hurt distribution (reposts, repeated audio, watermark).
   Compare with the hit pattern (war/safety, internet cutoff, job security, money, scams: a direct "you" stake
   question + a practical checklist; 81–217 shares per 1k).
4. **Pivot.** Write 3–5 concrete changes for the next 3 days (topic families, hook formulas, length, format, cover,
   carousel angle) to `_automation/insights.json` → `pivot` {date, viral: bool, diagnosis[], changes[], next_3_days[]}
   — every PREPARE reads it first and it overrides older recommendations, except binding `Mahdi` Week Plan rows.
   Re-plan the sheet tab `Week Plan` for the next 3 days (date, 09:00 carousel, 12:00 reel, 21:00 reel), leaving
   every row marked `Mahdi` in column F as it is.
5. Sheet: append the review to `Weekly Analysis` (date, window, verdict, diagnosis, changes) and one Automation
   Log row `PIVOT_REVIEW`. Scheduled-task prompts and slot times are never changed here — propose those to Mahdi.
6. Two-line summary.

## 3. Reporting — sheet tab `Automation Log`

Append one row per phase end and per error (reel phases: Slot `YYYY-MM-DD|12:00` or `|21:00`, Phase `REEL_PREPARE`/`REEL_PUBLISH`, cost column = clean-plate cost), columns A–H:
`Logged At (Tehran) | Slot | Phase | Status | Content ID | Details | Image Cost (USD) | Run ID`.
Details are short, plain Persian or English, no secrets or temporary links.
The `Performance` and `Insights` tabs (§6) are the analytics view. No other notification channel is used.
