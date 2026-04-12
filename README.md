# Benji Brand Operating System

This repository is the operating system for `@super.schnoodle`.

It does not replace your raw media archive. Instead, it becomes the canonical layer that:

- indexes the local archive and the mirrored Google Drive folders
- assigns stable IDs to assets and planned posts
- keeps the voice, rules, cadence, and templates in one place
- exports Notion-ready CSV files for dashboard ingestion
- powers draft-first automations for content packets, captioning, audio research, and reputation work
- scaffolds the real weekly posting folders you use for manual Instagram posting

## Brand stack

- Account brand: `Super Schnoodle`
- Main character: `Benji`
- Persona layer: `Mr. Dog`
- Canonical handle: `@super.schnoodle`

## Repository layout

- `brand/` - canonical voice bible, posting cadence, and content rules
- `config/` - source roots, taxonomy, and scheduling rules used by scripts
- `content/templates/` - reusable packet formats
- `content/packets/` - generated weekly and post-level packets
- `content/weekly-plans/` - mirrored weekly schedule and planning docs that match the live weekly posting folders
- `data/seed/` - hand-curated connected-source inventory such as Google Drive folder metadata
- `data/manifests/` - generated canonical manifests, sync maps, and post-slot schedules
- `exports/notion/` - CSV files that mirror the Notion database schemas
- `scripts/` - local tooling for ingest, packet generation, exports, metrics imports, and weekly post scaffolding

## Source-of-truth model

The repository owns:

- IDs
- metadata
- voice rules
- posting cadence
- packet templates
- export schemas
- automation prompts and outputs

The sibling workspace folders remain the raw source archive:

- `../All_Monthly_Pictures`
- `../All_Instagram Posts_Weekly`
- `../All_Strategy_Docs`

Google Drive is treated as the archive and ingest source. Notion is treated as the editorial review surface.

## Commands

Build or refresh the operating system:

```powershell
python scripts/build_benji_os.py
```

Scaffold the actual weekly posting folders, Saturday planning docs, and per-post shot lists:

```powershell
python scripts/plan_weekly_posts.py
```

Generate a packet for a specific week folder:

```powershell
python scripts/generate_packet.py --week-folder "Week 1_2026-04-11"
```

Generate an on-demand packet from one asset or a hand-picked group:

```powershell
python scripts/generate_packet.py --asset-id "ASSET-202604-0076"
python scripts/generate_packet.py --asset-id "ASSET-202603-0480" --asset-id "ASSET-202603-0468" --label "bond carousel"
```

Import future Instagram export files into the canonical insights schema:

```powershell
python scripts/import_instagram_metrics.py --input "C:\path\to\instagram-export.csv"
```

## Main outputs

After a refresh, the most important files are:

- `data/manifests/assets.json`
- `data/manifests/sync_map.json`
- `data/manifests/weekly_campaigns.json`
- `data/manifests/post_slots.json`
- `exports/notion/asset_library.csv`
- `exports/notion/content_calendar.csv`
- `exports/notion/post_pipeline.csv`
- `exports/notion/audio_shortlist.csv`
- `exports/notion/reputation_queue.csv`
- `exports/notion/performance_insights.csv`
- `exports/notion/dashboard_links.md`
- `content/weekly-plans/master_schedule.md`

## Editorial rule

This system is intentionally draft-first.

It may suggest:

- content ideas
- caption options
- audio directions
- reputation comments and replies
- weekly post slots and filming checklists

It must never auto-post, auto-comment, auto-follow, or auto-engage on Instagram.
