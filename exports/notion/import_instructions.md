# Notion Import Notes

The repository owns the data model. Notion is the review and planning surface.

## CSV files

- `asset_library.csv`
- `content_calendar.csv`
- `post_pipeline.csv`
- `audio_shortlist.csv`
- `reputation_queue.csv`
- `performance_insights.csv`

## Intended databases

- `Asset Library`
- `Content Calendar`
- `Post Pipeline`
- `Audio Shortlist`
- `Reputation Queue`
- `Performance & Insights`

## Schema note

The live Notion databases use the exact CSV header names as their property names so imports and future sync logic can stay deterministic.

## Recommended workflow

1. Run `python scripts/build_benji_os.py`
2. Import or sync the CSV outputs into the matching Notion databases
3. Review the generated packet in `content/packets/`
4. Approve, rewrite, or reject drafts in Notion without changing the repo-owned IDs

## Rule

Never treat Notion as the canonical place to invent new IDs. IDs should originate in this repository so future Instagram exports can reconcile cleanly.
