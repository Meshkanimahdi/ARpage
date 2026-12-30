---
name: persian-ai-dialogue-writing
description: "Write natural, correctly-pronounced Persian dialogue/scripts for AI video generation (TTS and lip-sync) — English loanwords, diacritics, short sentences, punctuation for pauses, numbers/abbreviations, separating dialogue from scene direction, multi-character format, and a pre-production test checklist. Use when writing Persian dialogue lines for an AI-generated video."
---

# Persian Dialogue Writing for AI Video

Goal: dialogue the AI model pronounces clearly, naturally, and without error. Apply these 18 rules when writing any Persian line meant to be spoken by an AI video/voice model.

1. **Write English-origin words in Latin script**, not transliterated Persian — e.g. write `Instagram`, `YouTube`, `ChatGPT`, not اینستاگرام/یوتیوب/چت‌جی‌پی‌تی. Pronunciation of English words varies by model, so test the sentence first.
2. **Use Arabic diacritics (اعراب: فتحه/کسره/ضمه/تشدید) to fix mispronunciation** — only on the specific syllable that's wrong, not the whole sentence (over-diacritizing sounds unnatural).
3. **Replace problem words with an alternative phrase** if diacritics don't fix it — rewrite to convey the same meaning without the troublesome word. Simple/common words are usually pronounced better than formal/complex ones.
4. **Keep sentences short and direct** — one main idea per sentence, roughly 5–12 words; long sentences increase mispronunciation, mistimed pauses, and bad prosody.
5. **Use punctuation to control pauses** — period/comma/ellipsis create natural pauses; comma for a short pause, ellipsis (…) for a longer emotional pause. Don't overuse punctuation or the audio can sound choppy/artificial.
6. **Write numbers as words when they must be spoken** — "پانزده ثانیه" not "15 ثانیه"; also check the spoken form for dates, phone numbers, prices, and percentages ("ده درصد" not "۱۰٪").
7. **Spell out abbreviations the way they should be read** — AI → اِی‌آی, API → اِی‌پی‌آی, URL → یو‌آر‌اِل; if the English pronunciation feels unnatural inside a Persian sentence, prefer the Persian equivalent (e.g. "هوش مصنوعی" instead of "AI").
8. **Separate dialogue from scene/character-movement directions** — write character actions (e.g. "دختر با لبخند به دوربین نگاه می‌کند") separately from the exact quoted dialogue line, so the model doesn't read stage directions as speech.
9. **Put the exact spoken line inside quotation marks**, and optionally instruct the model explicitly: "شخصیت باید دقیقاً همین جمله را بگوید؛ هیچ کلمه‌ای اضافه، حذف یا جایگزین نشود."
10. **Specify language, accent, and delivery style explicitly** — don't just say "in Persian"; specify: spoken language, accent (e.g. "فارسی معیار ایران"), tone, speaking speed, register (colloquial vs. formal), pronunciation notes, and emotion.
11. **Avoid overly formal phrasing** — formal/bureaucratic phrasing sounds artificial in social-media-style videos and is often harder to pronounce correctly; prefer everyday spoken register matched to the character and context.
12. **Never put emojis, hashtags, or extra symbols inside the dialogue text** — they can cause mispronunciation or odd pauses; keep them outside the spoken portion entirely.
13. **Disambiguate homographs (هم‌نوشت)** — Persian words that share spelling but differ in pronunciation/meaning (e.g. کَرَم vs. کِرِم) need diacritics or a rewrite to force correct reading.
14. **Write separate dialogue blocks per character**, naming the speaker before each line (e.g. `دختر: "..."` / `مرد: "..."`) — never mix multiple characters' lines in one paragraph.
15. **Split long dialogue into multiple short shots/segments** instead of one long block — improves pronunciation and lip-sync accuracy.
16. **Test sensitive/problem words before the final render**, in this order: (1) test the problem word alone, (2) test a short sentence containing it, (3) test the full dialogue, (4) render the final video — this avoids re-rendering the whole video to fix one word.
17. **Build a per-project pronunciation glossary** for recurring brand/product/person names (e.g. `Flash Omni: فِلَش‌آمنی`) and reuse it consistently across every video in the project.
18. **Test multiple phrasings of a sentence** when one version, though grammatically correct, sounds unnatural spoken — write 2–3 alternative structures and pick the simplest, most natural-sounding output.

## Suggested prompt template
```
زبان گفتار: فارسی معیار ایران
لحن: طبیعی، دوستانه و واضح
سرعت صحبت: متوسط
هماهنگی لب‌ها: دقیق و طبیعی
تلفظ: واضح، بدون حذف یا تغییر کلمات

حرکت شخصیت:
[توصیف حرکت/نگاه/حالت شخصیت — بدون دیالوگ]

دیالوگ دقیق:
"[متن دقیق داخل گیومه]"

قوانین دیالوگ: شخصیت باید دقیقاً همین متن را بگوید. هیچ کلمه‌ای اضافه، حذف یا جایگزین نشود. توضیحات صحنه نباید خوانده شوند.
```

## Pre-render checklist
- [ ] English words written in Latin script?
- [ ] Hard words diacritized?
- [ ] Sentences short and simple?
- [ ] Pauses marked with periods/commas?
- [ ] Numbers spelled as words?
- [ ] Dialogue separated from scene directions?
- [ ] Language, accent, speed, tone specified?
- [ ] Exact text placed inside quotation marks?
- [ ] Problem words tested separately first?
- [ ] Model instructed not to alter the words?

> No single approach works for every AI video model — what's correct in one model may mispronounce in another. Testing short sentences and preparing alternative phrasings is a core part of the Persian video-production workflow.