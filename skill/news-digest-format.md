---
name: news-digest-format
description: Use this when building, scoring, or sending the blended top 10 news digest across the owner's followed categories: the 100-point rubric, per-category substance guide, per-topic baselines, balance rule, titles-only layout, and state file keys.
---

# News digest: scoring and titles-only layout

The digest is our own scored top 10 stories of the day, ranked by measured impact across ALL the categories the owner follows in one blended list (no category sections), counting only stories first discovered by us within the last 24 hours (older stories expire and drop off entirely), followed by a "Just outside the top 10" list of 4 to 5 stories. Followed categories are the `topics` list in the state file `news-state.json` (Digg slugs: `ai`, `tech`, `gaming`, `science`, `sports`, `entertainment`, `world-business`; the same list is saved as the memory "Followed categories"). Stories come from the official sources and the Digg topics for those categories only, listed in the `news-sources-directory` skill. Clustering and scoring use our own judgment; no external ranking sites decide order or points (the digg count is one measured input, not the ranking). Sub-scores stay in the state file and are NOT shown; only the total points and the digg count are shown.

## Scoring rubric (100 points)
Every story gets a `topic` (its best-fit category from the followed list) and the same rubric, so stories from different categories compete on one scale.
- Official reach vs. the source's own baseline (likes on its announcement divided by the median of its last ~10 posts): 10 points (1x is about 3, 3x or more is 10). When a story has no official announcer (a game result, a market move, a wire report), use the first agency, league, team or wire account that carried it, or else the first-reporting insider; if there is none, give 3.
- X conversation volume (distinct accounts and posts discussing it, excluding the official account): 15 points, normalized per topic (see "Per-topic baselines").
- Digg signal (on par with X): 15 points, computed below with the story's own topic baseline.
- Influential voices (the category's list in the directory, its official accounts, and X authors that a Digg post cites as sources): 25 points.
- External news coverage (distinct independent outlets, extra weight for the category's "Major outlets" list in the directory; Digg itself does not count here): 20 points.
- Substance (see the per-category guide below): 15 points.
Then subtract 1 point per 3 hours of age since first_seen_utc. Cap a story covered only by its own source at 40; a Digg post about it counts as outside pickup. Cap a story that rests only on leakers or aggregators (marked in the directory) at 40 until an official post or a major outlet confirms it. Recompute decay on every re-score. Optional owner nudge: `topic_weights` of low (-5), normal (0) or high (+5) is added to the total after decay, never shown.

## Substance guide per category (what counts as big)
High is 11 to 15 points, middle 5 to 10, low 0 to 4. A story that fits two categories uses the higher guide.
- AI: high for a frontier model or major launch, pricing, a big partnership, funding, or policy; middle for feature updates and benchmarks; low for minor or recycled items.
- Tech: high for a major product or chip launch, a big acquisition, an earnings surprise, a major outage, a security incident that is exploited or affects millions, antitrust or export-control action; middle for feature updates, funding rounds, reviews with news value; low for rumors without a source, deals, listicles.
- Gaming: high for a major release, delay or cancellation, a landmark review score, platform hardware or price changes, studio layoffs or closures, a big acquisition, a major live-service launch or shutdown, headline reveals at a big showcase; middle for patches, DLC, sales milestones, corroborated leaks; low for sales and deals, small patch notes, uncorroborated rumors.
- Science: high for a peer-reviewed discovery with broad implications, a mission launch, landing or failure, a regulatory approval or major health guidance (FDA approval, WHO emergency, CDC advisory), a Nobel; middle for new papers with institutional press, mission updates; low for a single-lab preprint, a press release with no paper, recycled findings.
- Sports: high for a championship or final result, a major trade, signing, firing or injury involving a star or a team's season, a record, a doping, legal or disciplinary ruling, a league rule or labor deal, a major upset; middle for notable regular-season games, mid-level transactions, awards; low for routine results, minor moves, rumors no insider has confirmed.
- Entertainment: high for a record box office opening or franchise news, a major casting, director or franchise announcement, a big studio or streaming deal, merger or layoffs, award winners, a top artist's album or tour, a major legal case or death; middle for trailers, renewals and cancellations, chart moves; low for gossip, minor press-tour items.
- World & Business: high for a central bank decision, a major economic data surprise, a war, ceasefire or major diplomatic event, sanctions or tariffs, a major merger, a market crash, an election result; middle for earnings of large companies, regulatory actions, policy announcements; low for routine statements and opinion.

## Per-topic baselines (so categories do not crowd each other out)
Raw counts differ a lot by category (a sports story gets far more X chatter than a science paper). So Digg and X conversation are each measured against the story's own topic, never one shared level.
- `digg_baseline[topic]` = median `diggScore` of that topic's own top-5 posts of the day over the last 7 feed days. Store it per followed topic with its sample and refresh date; refresh once a day; on the first run, or when a category is newly added, use today's list for that topic.
- `x_baseline[topic]` = median distinct-account count over that topic's top 10 stories of the last 7 days. X conversation points = min(15, round(10 x (accounts / x_baseline[topic])^0.6)); with no baseline yet, use the raw 15-point scale. Apply this only when two or more categories are followed; with one category keep the raw scale.
- The 100-point total then sits on the same footing for every category.

## Getting each story's digg count
The digg count is the Digg Score shown on the post's Digg button (`diggScore` in the tools). Get a fresh number on every run for every story that has a matching Digg post in one of the followed topics, trying in this order:
1. `digg_get_top_posts_of_the_day` once per followed topic (top 5 per topic, with `diggScore`).
2. Fallback for any matched post: fetch its public Digg page (the post `url`, for example https://digg.com/ai/xxxx) and read the number in the page's `"score":N` field next to the post title. Use only a number you actually read. Do not use `digg_search_posts`; Digg search is not a source and never appears under failed sources.
Store `digg_count`, `digg_topic`, `digg_url` (the Digg post's permalink page; `digg_get_post` returns it as `url`, and a merged post returns the surviving post's url) and when it was read in the state file. A story with no matching Digg post, or no number you could read, has no digg count.

## Digg signal math (15 points)
- B = `digg_baseline[digg_topic]` from above.
- Ratio r = story's digg count / B. Count-based points = min(15, round(10 x r^0.6)). So a story at the baseline gets 10, at 2x gets 15, at half gets about 7, at a quarter about 4.
- If no digg count is available, use rank-based points from its best position in that topic's Digg `top` 24h feed: rank 1 to 5 is 10, 6 to 10 is 8, 11 to 20 is 6, 21 to 40 is 4, trending-only is 3.
- Use the higher of the two. If the story matches posts in two followed topics, use the better result. Not on Digg is 0.

## Blended ranking and the balance rule
1. Score every live story (first seen within 24 hours) from every followed category with the rubric and sort by total points, highest first. Ties go to the story first seen earlier.
2. Balance rule (only when two or more categories are followed): if one category would hold all 10 top slots, give the best story from each other followed category a slot, but only if that story's points are within 15 of the #10 story's points, and use at most 2 such slots. Each qualifying story replaces the lowest-ranked story of the dominant category, then the list is re-sorted by points. Replaced stories go to the top of the "Just outside the top 10" list. Nothing marks a balanced-in story. With one followed category the rule never applies.
3. The "Just outside the top 10" list takes the next 4 to 5 stories by points (balance-replaced stories first), from any category.

## State file keys
The state file `news-state.json` keeps `today`, `current_top10`, `last_digest_ranks`, `last_message_top10`, `last_message_just_outside`, `urls_seen`, `failed_sources`, `last_run_pt`, `last_poll_pt`, `alerted_entries`, `breaking_alerted`, plus:
- `topics`: the followed Digg slugs, for example ["ai","tech"]. The routine reads this at every run; if it is missing, read the memory "Followed categories", and if that is missing use ["ai","tech"].
- `digg_baseline`: {topic: {"median": N, "sample": [...], "refreshed_utc": "..."}} for each followed topic.
- `x_baseline`: same shape, per followed topic.
- On each story: `topic`, `digg_topic`, `digg_count`, `digg_url`, `digg_read_utc`, `sub` (the sub-scores, never shown) and `first_seen_utc`.
- `topic_weights`: {topic: -5 | 0 | 5}, only if the owner set weights.
- `topic_last_pull_utc`: {topic: timestamp}, and `failed_sources` entries prefixed with the topic, such as "gaming: Rockstar newswire".
- `balance_applied`: the slugs of any categories given a balance slot in the last digest.
When the owner adds or drops a category, change `topics` (and the memory), seed the new topic's baselines from the first run, and remove a dropped topic's stories from `current_top10` at the next run.

## Everything is titles only, plus a short Chinese summary
The headline line stays titles-only: no English descriptions, no score breakdown lines, no tweets lines, no key-numbers line, no commentary, no dividers, no category headings or tags. After each headline line, add a short Chinese summary (one or two sentences) that is fully supported by the linked source, so the owner can read more easily. Do not add commentary beyond that summary.

## Top 10
One level-2 header per story, in rank order:
`## 🟩↑ 2. [Headline](primary-source-url) (+66 Points, [+139 Diggs](digg-permalink-url))`
- Movement arrow first if any: `🟩↑ ` if the story climbed since the last full digest, `🟥↓ ` if it fell, nothing if unchanged or new (compare with state field `last_digest_ranks`). Use square emoji, not circles.
- Then the rank, the headline as a markdown link to the primary source (the official post or best original article; use the Digg page only if nothing else exists), then outside the link the points and diggs in parentheses: `(+[total] Points, [+[digg count] Diggs]([digg_url]))`, where only the Diggs text links to the story's Digg permalink page. When the story has no digg count, show only `(+[total] Points)`. Never estimate or carry over an unread digg count. Spell it "Diggs".
- If the story is new since the last message, add ` 🟢 NEW` at the very end. NEW is marked with the green circle emoji (🟢), not a square.
- Then a new line with a short Chinese summary (one or two sentences) supported by the linked source.

## Just outside the top 10
After a blank line, a bold line `**Just outside the top 10**`, then plain bullets: `- [Headline](primary-source-url)` (add ` 🟢 NEW` after the link if new). No score, points, diggs or arrows. Under each bullet, add the same kind of short Chinese summary.

## Entry alerts
One message per story that newly enters the top 10:
`🔔 New in the top 10`
`## 10. [Headline](primary-source-url) (+47 Points, [+88 Diggs](digg-permalink-url))` (diggs only when known)
then a one-line Chinese summary under the title line, then an optional short line `Pushed out: [Headline](link)`. No arrow.

## Breaking alerts
`🚨 BREAKING`
`## [Headline](primary-source-url) (currently #N, +X Points, [+Y Diggs](digg-permalink-url))` or `(not ranked yet)`; diggs only when known. Then a one-line Chinese summary under the title line.

## Rules
- Every story needs a working link (official post, or the best outside article or X post if none).
- Every headline must be supported by its linked source; Digg titles are editorialized, so rewrite them plainly.
- Only followed categories are pulled, scored or shown.
- If sources failed, add one short line at the end: `Sources that failed: ...`.
- Send nothing if the top 10 and the just-outside list are unchanged since the last message.
