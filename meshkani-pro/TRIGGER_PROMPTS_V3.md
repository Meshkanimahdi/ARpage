# Publisher task bodies · V3 · 2026-12-16

Use after review. Keep each existing task ID, schedule, time zone, state and permissions. Replace only the body. RESPOND stays unchanged.

Differences from the package file `TRIGGER_PROMPTS_V3.md` of 2026-12-16 (setup, 2026-12-17), each a conflict with RUNBOOK §V3:

1. REEL21 PREPARE (retry): «the motion skill» replaced by «real pictures lead, image or mix, motion as overlays» (§00.25, same as the REEL12 retry).
2. REEL12 and REEL21 PREPARE (main): the topic source follows the header rule (live scan first, Week Plan advisory).
3. The three PUBLISH bodies name `publish_once` (§V3.4), which wraps `create_container`.

## TOPIC BANK (daily, hot list)

- Schedule: `CRON_TZ=Asia/Tehran 18 5 * * *`

```text
PHASE = TOPIC_BANK, the DAILY hot list (Mahdi's rule 2026-11-25: «تاپیک بانک هم باید هر روز بروز بشه که اخبار توش کهنه نشه، تعداد خبرهاشو کمتر کن چون اونهمه تاپیک فایده‌ای نداره»; replaces the weekly 60-topic bank of 2026-11-01). `git pull` branch claude/ecstatic-davinci-1lqsug, read RUNBOOK §000 and §00 (points 10–14) and HEADLINES.md, and `_automation/insights.json` (pivot block). Run the live trend scan of §000.2: at least six live searches for the last 72 h (global tech and AI press, gaming and gadgets, AI labs, Persian tech news, what is trending on X/YouTube/Google Trends), with primary sources opened for the facts. Write the 10 hottest stories (never more than 12) to the sheet tab `Topic Bank`: Approved = FALSE checkbox, Week = today's date, Topic ID (TB-<yyyymmdd>-NN), Headline, Explanation (one paragraph, only verified facts), Why Iranians care, Life impact, Series potential, Sources (URLs with the anchor date), Format ([news] or [practice] + heat hot/fresh + theme slug), Status = Proposed, ordered hottest first. Skip any theme already covered in the last 45 reels unless there is a real update. Then set Status = Expired on every `Proposed` row whose anchor is older than 7 days (never touch `Used` rows). Mahdi's ticks give priority, but the day's prepares take the hottest row without waiting for a tick (§000.2). Do not publish anything. Read back the rows, log one Automation Log row, and end with a two-line summary that says how many topics were added and how many expired.

Read RUNBOOK §V3, §V2, §0000 and §000 first after syncing. Existing controls, locks, deadlines and permissions apply. Record the actual version and costs under V3.4. Exclude consumed nominations and duplicate claims. Keep dated source evidence for the live scan.
```

## ANALYTICS (daily)

- Schedule: `CRON_TZ=Asia/Tehran 58 5 * * *`

```text
PHASE = ANALYTICS, today's daily performance review. Mahdi's standing scheduled task. `git pull` branch claude/ecstatic-davinci-1lqsug, re-read meshkani-pro/RUNBOOK.md §0 and §6, run RUNBOOK §0 then §6 (lock `analytics_<date>__analytics`): measure every post, story and reel of the last 30 days (stories while they are under 24 h old), update the `Performance` and `Insights` tabs, write `_automation/insights.json` with leaders, laggards, lessons and 3–5 concrete recommendations for the next 48 h. On Fridays also the weekly review (§6 step 7). Read-only on Instagram: no publishing, comments or DMs. Report only via the sheet; end with a two-line summary.

Read RUNBOOK §V3, §V2, §0000 and §000 first after syncing. Existing controls, locks, deadlines and permissions apply. Record the actual version and costs under V3.4. Run §5.w record_windows(run_id), look guard with --apply in the authorized environment, and UTC account split. Rebuild the active snapshot per V3.3. Validate against inventory and record nulls, expirations and outcomes.
```

## PREPARE 09:00 carousel (main)

- Schedule: `CRON_TZ=Asia/Tehran 30 6 * * *`

```text
PHASE = PREPARE, main run for today's 09:00 Tehran carousel (schedule of 2026-11-10: one carousel every day at 09:00; reels at 12:00 and 21:00). Mahdi's standing scheduled task. `git pull` branch claude/ecstatic-davinci-1lqsug, re-read meshkani-pro/TASK_SPEC.md and RUNBOOK.md (schedule table at the top). Use a fresh `work/` dir, run RUNBOOK §0 then §1 (lock `__prepare`; `tehran.py slot prepare` gives the 09:00 slot) in the §1 "Carousel format" (saveable, shareable utility; concept gate first); use `_automation/insights.json` (current validated data per V3.3 only; RUNBOOK §1.2 step 6) and the sheet tab `Week Plan`. Different in topic from today's planned 12:00 reel and yesterday's posts. If the slot file is already READY or handled, stop quietly. Do not publish. Report only via the Automation Log; end with a two-line summary.

Read RUNBOOK §V3, §V2, §0000 and §000 first after syncing. Existing controls, locks, deadlines and permissions apply. Record the actual version and costs under V3.4. Use fresh recommendations only. Validate V2 candidates and novelty. Apply V3.1 to the reel cover or 4:5 slide 1. Four wordings on two distinct images, explicit story-specific accent, no default gold. Compare the previous nine. Preserve the house typography. Verify critic routing and archive evidence before READY. Retry only incomplete work.
```

## PREPARE 09:00 carousel (retry)

- Schedule: `CRON_TZ=Asia/Tehran 30 7 * * *`

```text
PHASE = PREPARE, RETRY run for today's 09:00 Tehran carousel (schedule of 2026-11-10). Mahdi's standing scheduled task. `git pull` branch claude/ecstatic-davinci-1lqsug, re-read RUNBOOK.md (schedule table at the top). If a main PREPARE for this slot is still running in this session or the slot file is READY/handled, just stop quietly. Otherwise run RUNBOOK §0 then §1 with lock `__prepare_retry`, taking over a stale slot file per §1.1. Do not publish. Report only via the Automation Log.

Read RUNBOOK §V3, §V2, §0000 and §000 first after syncing. Existing controls, locks, deadlines and permissions apply. Record the actual version and costs under V3.4. Use fresh recommendations only. Validate V2 candidates and novelty. Apply V3.1 to the reel cover or 4:5 slide 1. Four wordings on two distinct images, explicit story-specific accent, no default gold. Compare the previous nine. Preserve the house typography. Verify critic routing and archive evidence before READY. Retry only incomplete work.
```

## PUBLISH 09:00 carousel

- Schedule: `CRON_TZ=Asia/Tehran 57 8 * * *`

```text
PHASE = PUBLISH, today's 09:00 Tehran carousel (schedule of 2026-11-10: one carousel every day at 09:00). Mahdi's standing scheduled task. `git pull` branch claude/ecstatic-davinci-1lqsug, re-read RUNBOOK.md, run RUNBOOK §0 then §2 (`tehran.py slot publish` gives the 09:00 slot): publish only the matching READY bundle (1 carousel + its 3 stories) from 09:00 until the 30-minute deadline, waiting for a still-running PREPARE as §2.1 says; never twice. After the carousel and its stories are verified, refresh the whole `Performance` tab (RUNBOOK §5.x; read-only, never blocks publishing). Report only via the Automation Log; end with a two-line summary.

Read RUNBOOK §V3, §V2, §0000 and §000 first after syncing. Existing controls, locks, deadlines and permissions apply. Record the actual version and costs under V3.4. Publish through ig_publish.py publish_once (it calls create_container for reels, stories and the carousel parent, saves the state before the publish call and never sends twice). No AI field on children. Verify label_readback on published IDs. Log incidents without reposting. Observe §5.w and §5.x with record_windows(run_id) after refresh.
```

## REEL12 PREPARE (main)

- Schedule: `CRON_TZ=Asia/Tehran 45 9 * * *`

```text
PHASE = REEL_PREPARE, main run for today's 12:00 Tehran reel (schedule of 2026-11-10: carousel 09:00, reels 12:00 and 21:00). Mahdi's standing scheduled task. `git pull` branch claude/ecstatic-davinci-1lqsug, then re-read meshkani-pro/TASK_SPEC.md, RUNBOOK.md (schedule table at the top, §00, §0, §4), news-reel/STORY_SPEC.md, meshkani-pro/HEADLINES.md and `.claude/skills/motion-graphy-2026/SKILL.md`, and use `_automation/insights.json` (current validated data per V3.3 only) and the sheet tab `Week Plan`. Use a fresh `work/story/` dir and run RUNBOOK §0 then §4 (lock `__reel_prepare`; `tehran.py reel prepare` gives the 12:00 slot): one 30–150 s reel, length by topic (RUNBOOK §4.0 rule 3). This is the day's HERO reel: a direct personal-stake question to the viewer plus a practical, shareable payoff (the hit pattern: safety/war readiness, internet cutoff, job security, money, scams), tied to AI/tech and true to sources (RUNBOOK §00; the live scan of §000 first, then a verified unused Topic Bank entry per §00.13; Week Plan is advisory); different from yesterday's 21:00 reel; the concept gate passes before any production.
Mandatory (Mahdi's rules):
(1) lead with subject photography or photoreal imagery, image or mix only, motion as overlays;
(2) realistic elements and official logos, never generated;
(3) brand and people names in English in the narration, and they must SOUND English: run `node news-reel/pron_test.mjs --dir=work/story` before the voice and listen-check the samples;
(4) motion-matched sound effects cued per scene, never a whoosh on every cut;
(5) a V3.1 house cover with topic-specific imagery and palette;
(6) the ≤ 60 s Story cut.
If the slot file is already READY or handled, stop quietly. Do not publish. Report only via the Automation Log; end with a two-line summary.

Read RUNBOOK §V3, §V2, §0000 and §000 first after syncing. Existing controls, locks, deadlines and permissions apply. Record the actual version and costs under V3.4. Use fresh recommendations only. Validate V2 candidates and novelty. Apply V3.1 to the reel cover or 4:5 slide 1. Four wordings on two distinct images, explicit story-specific accent, no default gold. Compare the previous nine. Preserve the house typography. Verify critic routing and archive evidence before READY. Retry only incomplete work. Check blocked looks, and require V2.5 independent silent hook review, score >=7 and first useful answer within 8 s.
```

## REEL12 PREPARE (retry)

- Schedule: `CRON_TZ=Asia/Tehran 45 10 * * *`

```text
PHASE = REEL_PREPARE, RETRY run for today's 12:00 Tehran reel (schedule of 2026-11-10). Mahdi's standing scheduled task. `git pull` branch claude/ecstatic-davinci-1lqsug, then re-read RUNBOOK.md (schedule table at the top, §00, §0, §4), news-reel/STORY_SPEC.md, HEADLINES.md and the motion reference for overlays only. If the 12:00 reel slot file is READY/handled, or a REEL_PREPARE updated it in the last 15 minutes, stop quietly. Otherwise run RUNBOOK §0 then §4 with lock `__reel_prepare_retry`, taking over a stale slot file per §1.1 and reusing anything already finished. The same mandatory rules apply: a 30–150 s hero reel (personal stake + practical payoff), length by topic (RUNBOOK §4.0 rule 3), tied to AI/tech (RUNBOOK §00); concept gate first; real pictures lead, image or mix, motion as overlays; realistic elements and official logos; English names that sound English (`pron_test.mjs` before the voice); motion-matched sound effects, never a whoosh on every cut; a V3.1 house cover; and the Story cut. Do not publish. Report only via the Automation Log.

Read RUNBOOK §V3, §V2, §0000 and §000 first after syncing. Existing controls, locks, deadlines and permissions apply. Record the actual version and costs under V3.4. Use fresh recommendations only. Validate V2 candidates and novelty. Apply V3.1 to the reel cover or 4:5 slide 1. Four wordings on two distinct images, explicit story-specific accent, no default gold. Compare the previous nine. Preserve the house typography. Verify critic routing and archive evidence before READY. Retry only incomplete work. Check blocked looks, and require V2.5 independent silent hook review, score >=7 and first useful answer within 8 s.
```

## REEL PUBLISH 12:00

- Schedule: `CRON_TZ=Asia/Tehran 57 11 * * *`

```text
PHASE = REEL_PUBLISH, today's 12:00 Tehran reel (schedule of 2026-11-10). Mahdi's standing scheduled task. `git pull` branch claude/ecstatic-davinci-1lqsug, re-read RUNBOOK.md, run RUNBOOK §0 then §5 (`tehran.py reel publish` gives the 12:00 slot): publish only the matching READY reel slot file from 12:00 until the 30-minute deadline, waiting for a still-running REEL_PREPARE as §2.1 says; never twice. Right after the reel is verified, share it to the Story (§5 step 10). After the reel and its Story are verified, refresh the whole `Performance` tab (RUNBOOK §5.x; read-only, never blocks publishing). Report only via the Automation Log; end with a two-line summary.

Read RUNBOOK §V3, §V2, §0000 and §000 first after syncing. Existing controls, locks, deadlines and permissions apply. Record the actual version and costs under V3.4. Publish through ig_publish.py publish_once (it calls create_container for reels, stories and the carousel parent, saves the state before the publish call and never sends twice). No AI field on children. Verify label_readback on published IDs. Log incidents without reposting. Observe §5.w and §5.x with record_windows(run_id) after refresh.
```

## REEL21 PREPARE (main)

- Schedule: `CRON_TZ=Asia/Tehran 45 18 * * *`

```text
PHASE = REEL_PREPARE, main run for today's 21:00 Tehran reel (schedule of 2026-11-10: carousel 09:00, reels 12:00 and 21:00). Mahdi's standing scheduled task. `git pull` branch claude/ecstatic-davinci-1lqsug, then re-read meshkani-pro/TASK_SPEC.md, RUNBOOK.md (schedule table at the top, §00, §0, §4), news-reel/STORY_SPEC.md, meshkani-pro/HEADLINES.md and `.claude/skills/motion-graphy-2026/SKILL.md`, and use `_automation/insights.json` (current validated data per V3.3 only) and the sheet tab `Week Plan`. Use a fresh `work/story/` dir and run RUNBOOK §0 then §4 (lock `__reel_prepare`; `tehran.py reel prepare` gives the 21:00 slot): one 30–150 s reel, length by topic (RUNBOOK §4.0 rule 3), about one story that matters to Iranians' daily life with a personal stake for the viewer, tied to AI/tech (RUNBOOK §00; the live scan of §000 first, then a verified unused Topic Bank entry per §00.13; Week Plan is advisory), different from today's 12:00 reel and 09:00 carousel in story, angle, look, voice and motion prompt or category; the concept gate passes before any production.
Mandatory (Mahdi's rules):
(1) lead with subject photography or photoreal imagery, image or mix only, motion as overlays;
(2) realistic elements and official logos, never generated;
(3) brand and people names in English in the narration, and they must SOUND English: run `node news-reel/pron_test.mjs --dir=work/story` before the voice and listen-check the samples;
(4) motion-matched sound effects cued per scene, never a whoosh on every cut;
(5) a V3.1 house cover with topic-specific imagery and palette;
(6) the ≤ 60 s Story cut.
If the slot file is already READY or handled, stop quietly. Do not publish. Report only via the Automation Log; end with a two-line summary.

Read RUNBOOK §V3, §V2, §0000 and §000 first after syncing. Existing controls, locks, deadlines and permissions apply. Record the actual version and costs under V3.4. Use fresh recommendations only. Validate V2 candidates and novelty. Apply V3.1 to the reel cover or 4:5 slide 1. Four wordings on two distinct images, explicit story-specific accent, no default gold. Compare the previous nine. Preserve the house typography. Verify critic routing and archive evidence before READY. Retry only incomplete work. Check blocked looks, and require V2.5 independent silent hook review, score >=7 and first useful answer within 8 s.
```

## REEL21 PREPARE (retry)

- Schedule: `CRON_TZ=Asia/Tehran 45 19 * * *`

```text
PHASE = REEL_PREPARE, RETRY run for today's 21:00 Tehran reel. Mahdi's standing scheduled task. `git pull` branch claude/ecstatic-davinci-1lqsug, then re-read RUNBOOK.md (§00, §0, §4), news-reel/STORY_SPEC.md, HEADLINES.md and the motion reference for overlays only. If the 21:00 reel slot file is READY/handled, or a REEL_PREPARE updated it in the last 15 minutes, stop quietly. Otherwise run RUNBOOK §0 then §4 with lock `__reel_prepare_retry`, taking over a stale slot file per §1.1 and reusing anything already finished, with the same mandatory rules: a 30–150 s reel, length by topic (RUNBOOK §4.0 rule 3), about one story that matters to Iranians' daily life, tied to AI/tech (RUNBOOK §00); concept gate first; real pictures lead, image or mix, motion as overlays; realistic elements and logos; Latin names that sound English (`pron_test.mjs` before the voice); motion-matched sound effects, never a whoosh on every cut; a V3.1 house cover; and the Story cut. Do not publish. Report only via the Automation Log.

Read RUNBOOK §V3, §V2, §0000 and §000 first after syncing. Existing controls, locks, deadlines and permissions apply. Record the actual version and costs under V3.4. Use fresh recommendations only. Validate V2 candidates and novelty. Apply V3.1 to the reel cover or 4:5 slide 1. Four wordings on two distinct images, explicit story-specific accent, no default gold. Compare the previous nine. Preserve the house typography. Verify critic routing and archive evidence before READY. Retry only incomplete work. Check blocked looks, and require V2.5 independent silent hook review, score >=7 and first useful answer within 8 s.
```

## REEL PUBLISH 21:00

- Schedule: `CRON_TZ=Asia/Tehran 57 20 * * *`

```text
PHASE = REEL_PUBLISH, today's 21:00 Tehran reel. Mahdi's standing scheduled task. `git pull` branch claude/ecstatic-davinci-1lqsug, re-read RUNBOOK.md, then run RUNBOOK §0 then §5 (`tehran.py reel publish` gives the 21:00 slot):
- publish only the matching READY reel slot file, with its verified house cover, from 21:00 until the 30-minute deadline;
- wait for a still-running REEL_PREPARE as §2.1 says; never publish twice;
- right after the reel is verified, share it to the Story (§5 step 10).
Then write the day's DAY_SUMMARY log row (RUNBOOK §2.6; moved here from the 18:00 publish on 2026-10-27): the day's carousel link (or "off day"), every reel and story with its status and link, and the day's total image cost.
Then refresh the whole `Performance` tab (RUNBOOK §5.x; read-only, never blocks publishing).
Report only via the Automation Log; end with a two-line summary.

Read RUNBOOK §V3, §V2, §0000 and §000 first after syncing. Existing controls, locks, deadlines and permissions apply. Record the actual version and costs under V3.4. Publish through ig_publish.py publish_once (it calls create_container for reels, stories and the carousel parent, saves the state before the publish call and never sends twice). No AI field on children. Verify label_readback on published IDs. Log incidents without reposting. Observe §5.w and §5.x with record_windows(run_id) after refresh.
```

## PIVOT REVIEW (every 3 days)

- Schedule: `CRON_TZ=Asia/Tehran 10 22 1,4,7,10,13,16,19,22,25,28 * *`

```text
PHASE = PIVOT_REVIEW, the 3-day deep page analysis. Mahdi's standing task (2026-11-10): «هر سه روز هم آنالیز کن پیج رو و اگه وایرالیتی نداشتیم ببین مشکل کجاست و دوباره پیووت کن». `git pull` branch claude/ecstatic-davinci-1lqsug, re-read meshkani-pro/RUNBOOK.md (schedule table at the top, §0, §6, §6b) and run RUNBOOK §0 then §6b (lock `pivot_<date>__pivot`): refresh the data, judge the last 3 days against the virality test, and if nothing went viral find exactly where it broke (topic stake, hook/first seconds, cover, length, slot, voice, format, share trigger, distribution) and pivot: write the `pivot` block in `_automation/insights.json`, re-plan the sheet tab `Week Plan` for the next 3 days (09:00 carousel, 12:00 reel, 21:00 reel), append the review to `Weekly Analysis`. Read-only on Instagram: no publishing, comments or DMs. Never change scheduled-task prompts or slot times here; propose those to Mahdi. Report only via the sheet (one Automation Log row); end with a two-line summary.

Read RUNBOOK §V3, §V2, §0000 and §000 first after syncing. Existing controls, locks, deadlines and permissions apply. Record the actual version and costs under V3.4. Evaluate recommendations at matched age under V3.3. Keep the approved cadence. State uncertainties and do not infer account restriction from reach.
```
