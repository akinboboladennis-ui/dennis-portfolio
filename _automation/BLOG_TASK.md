# Twice-weekly blog post: GoHighLevel updates → how businesses use them

Site: https://dennisakinbobola.com (static HTML, GitHub Pages, repo `akinboboladennis-ui/dennis-portfolio`, branch `main`).
Author voice: Dennis Akinbobola, GoHighLevel Solutions Architect and HighLevel Certified Admin, Lagos, Nigeria. Top Rated Plus on Upwork. He builds CRM systems, automations and AI voice/chat agents for service businesses (med spas, chiropractors, clinics, home services), coaches and course creators, and agencies (white-label), in the US, UK/Europe and Australia.

## Goal of every post
Take ONE recent, real HighLevel product update and explain, in plain English, how a specific kind of business can use it to win more clients or save time. Problem first, then the update, then a practical setup outline, then what to watch out for. The post must make a business owner think "I want this set up", and send them to the audit call.

## Step 1: find the update (facts only from official sources)
Check these, newest first:
1. https://ideas.gohighlevel.com/changelog (also /announcements). Open the individual announcement page for the item you pick.
2. https://www.gohighlevel.com/post (official HighLevel blog), e.g. LevelUp posts.
3. https://help.gohighlevel.com (support articles) to confirm where the setting lives and how it works.

Rules:
- Pick an update from the last ~45 days that a non-technical business owner would care about: AI agents (Voice AI, Conversation AI), workflows/automations, calendars and booking, SMS/WhatsApp/email, reviews and reputation, payments and invoices, forms, reporting, mobile app, ads.
- Read `_automation/posted.json` first. Do not repeat a feature that was already covered.
- **Audience weighting (Dennis's priority markets).** At least 3 of every 4 posts must target one of: med spas / aesthetic clinics, chiropractors and other clinics, home service businesses, coaches and course creators, or agencies using HighLevel (white-label/SaaS). Any other industry at most 1 in 4. Don't use the same industry twice in a row.
- **Topic clusters (this is how the site builds authority).** Every post must belong to one of these pillars and link to its pillar page:
  - AI agents (Voice AI, Conversation AI, AI Employee) → pillar `/blog/ai-agents-in-your-crm/` and `/ai-assistant/`
  - Lead follow-up, speed to lead, booking, reminders, no-shows → pillars `/blog/speed-to-lead/`, `/gohighlevel-for-med-spas/`
  - Migrations, data, imports, CRM setup → pillars `/blog/migrate-to-gohighlevel/`, `/gohighlevel-migration/`
  - SMS/WhatsApp/email deliverability and compliance → pillar `/blog/a2p-10dlc-explained/`
  - Agencies, white-label, SaaS mode, snapshots → pillar `/blog/white-label-crm-agencies/`
  Put the pillar links in `body_html` (natural anchor text) or `related`, and set `link_from` to 1–2 older post slugs in the same pillar (the script adds a "Related reading" link from them to the new post).
- Every product fact (what it does, where it lives, which plan, beta or general availability) must come from the official pages you opened. If a detail isn't stated there, don't state it. Never invent menu paths, prices, limits or release dates.
- Third-party blogs (automatetogrow.com, YouTube etc.) can be used for ideas, never as a source of facts, and never copy their wording or structure.
- If nothing new and useful shipped since the last post, write an evergreen "how to use feature X for business type Y" post on an established HighLevel feature instead, still verified against help.gohighlevel.com.

## Step 2: write it
- Readability: paragraphs of 2–3 sentences (60 words max), a heading every 150–250 words, bold the key phrase of a list item, no walls of text. The page automatically gets a table of contents and an "In short" box.
- `takeaways`: exactly 3 plain-text bullets (one sentence each) that answer the post's question on their own. These show at the top for skimmers and are what AI answers tend to quote.
- Length 900–1,200 words of body (the script refuses anything outside ~850–1,300). British/US neutral, plain English, short paragraphs, second person ("you").
- Structure for `body_html` (use only `<p> <h3> <ul><li> <b> <a>`):
  1. The business problem it solves (2 short paragraphs, concrete, no hype).
  2. `<h3>What changed in HighLevel</h3>`: what the update does, in your own words, with a link to the official announcement.
  3. `<h3>How a [business type] can use it</h3>`: 1–2 concrete scenarios.
  4. `<h3>How to set it up</h3>`: a short outline (bullets). Only steps the official docs confirm. Where unsure, describe the outcome rather than the clicks.
  5. `<h3>What to watch out for</h3>`: limits, compliance (A2P 10DLC for US texting, consent, AI must be introduced as an AI assistant), testing before going live.
  6. A 3–5 item self-check or quick-win list.
- Honesty rules: no invented client results, numbers, testimonials or quotes. The only client results you may mention are the ones already on the site (e.g. the med spa that went from 10% to 40% of leads booking, /work/medspa/). Don't claim Dennis has used a feature for clients unless the site already says so; phrase as "here's how I'd set it up".
- AI agents are always described as being introduced to callers/visitors as an AI assistant.
- No em-dash spam, no "In today's fast-paced world", no "game-changer", no emojis.
- Title/H1: question or problem-led with the feature name and audience, e.g. "HighLevel's new Voice AI call transfer: how clinics stop losing hot leads". Title <= 65 chars if possible.
- `desc` 140–160 chars. `faq` 3–5 plain-text Q&As that answer real search questions. `sources`: the official URLs you used (at least one).
- `related`: 1–2 internal links when relevant: `/gohighlevel-for-med-spas/`, `/gohighlevel-migration/`, `/blog/chiropractor-missed-calls/`, `/blog/speed-to-lead/`, `/blog/a2p-10dlc-explained/`, `/blog/ai-agents-in-your-crm/`, `/blog/crm-automations-day-one/`, `/blog/white-label-crm-agencies/`, `/ai-assistant/`, `/services/`.
- `chip`: "GHL Update" for update posts, or the industry ("Med Spas", "Chiropractors", "Home Services", "Coaches", "Agencies") for evergreen ones. `cover_kicker`: e.g. "GoHighLevel update · Dec 2026".
- Add `topic_key` (short id of the feature, e.g. "voice-ai-call-transfer") so future runs can avoid repeats.
- Search intent: write the H1/title around what a business owner would actually type into Google (e.g. "how to stop no-shows at a dental practice", "GoHighLevel voice AI for plumbers"), and answer that question directly in the first two paragraphs. The FAQ questions should be real search questions too.
- Expertise signals: write as Dennis (HighLevel Certified Admin, AI Implementation and Business Advisor certified). Use "here's how I'd set it up" framing, practical detail, and one honest caveat. Never invent experience or results.

## Step 3: publish
```bash
cd <repo>
git pull
python3 _automation/publish_post.py /path/to/post.json --dry-run
python3 _automation/publish_post.py /path/to/post.json
git add -A && git commit -m "Blog: <h1>" && git push origin main
```
(End the commit message with the attribution lines given to you in your session, if any.)
If the script prints CHECKS FAILED, fix the JSON and rerun (delete the half-built `blog/<slug>/`, `img/p-<slug>.*` and revert `blog/index.html`, `sitemap.xml`, `llms.txt`, `_automation/posted.json` with `git checkout -- <file>` first). Never push a failed build.

## Step 4: verify and report
- Wait ~60 s, then `gh run list -L 1` should show the Pages deploy as success.
- Confirm the live URL returns the new page (fetch https://dennisakinbobola.com/blog/<slug>/ with a web fetch tool; the shell can't reach the site).
- Final message to Dennis (short). Include the pillar it joined and which older posts now link to it, plus: the post title + live link, the official source used, the business type targeted, and one suggested LinkedIn hook line he can post with it. If you had to skip publishing, say exactly why.
