from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any


MEDIA_EXTENSIONS = {
    ".jpg": "image",
    ".jpeg": "image",
    ".png": "image",
    ".webp": "image",
    ".heic": "image",
    ".dng": "image",
    ".mov": "video",
    ".mp4": "video",
}

DOC_EXTENSIONS = {
    ".md": "markdown",
    ".txt": "text",
    ".pdf": "pdf",
    ".docx": "docx",
}

MANUAL_PUBLISH_WINDOW = "Sat 4:30 PM optional / Sun 6:30 PM / Tue 1:00 PM / Wed 7:00 PM / Fri 3:00 PM"

SOURCE_PRIORITY = {
    "monthly_archive": 0,
    "weekly_campaign": 1,
    "cleaned_archive": 2,
    "undated_archive": 3,
    "strategy_doc": 4,
}

THEME_RULES = [
    ("superman", ["superman", "athletic-chaos"], "viral_reach", 28),
    ("leap", ["superman", "athletic-chaos"], "viral_reach", 20),
    ("harness", ["superman"], "viral_reach", 8),
    ("wiggle", ["wiggle-butt"], "engagement", 16),
    ("walk", ["walk-refusal", "tiny-adventures"], "viral_reach", 12),
    ("mailbox", ["walk-refusal", "tiny-standoffs"], "viral_reach", 20),
    ("stoop", ["tiny-standoffs"], "engagement", 12),
    ("shadow", ["shadow-dog", "bond"], "community", 20),
    ("following", ["shadow-dog", "bond"], "community", 16),
    ("laying on me", ["shadow-dog", "bond"], "community", 18),
    ("me and benji", ["bond"], "community", 20),
    ("vet", ["anxiety-journey", "health"], "community", 22),
    ("meds", ["anxiety-journey", "health"], "community", 24),
    ("anxiety", ["anxiety-journey", "health"], "community", 24),
    ("afraid", ["anxiety-journey"], "community", 16),
    ("shaking", ["anxiety-journey"], "community", 18),
    ("sleep", ["medicated-homebody", "nap-architecture"], "engagement", 14),
    ("sleeping", ["medicated-homebody", "nap-architecture"], "engagement", 18),
    ("blanket", ["medicated-homebody"], "engagement", 10),
    ("couch", ["medicated-homebody"], "engagement", 10),
    ("bed", ["medicated-homebody"], "engagement", 10),
    ("chilling", ["medicated-homebody"], "engagement", 10),
    ("cozy", ["medicated-homebody"], "engagement", 12),
    ("snack", ["food-politics"], "engagement", 12),
    ("eating", ["food-politics"], "engagement", 12),
    ("kibble", ["food-politics"], "engagement", 18),
    ("dutch bros", ["tiny-adventures", "brand-ritual"], "engagement", 14),
    ("car", ["tiny-adventures"], "engagement", 10),
    ("drive", ["tiny-adventures"], "engagement", 10),
    ("mountain", ["tiny-adventures"], "engagement", 12),
    ("outside", ["tiny-adventures"], "engagement", 8),
    ("toy", ["chaos-play"], "viral_reach", 10),
    ("puzzle", ["chaos-play"], "engagement", 10),
    ("trick", ["chaos-play"], "engagement", 12),
    ("zoomies", ["chaos-play"], "viral_reach", 18),
    ("haircut", ["grooming-arc"], "engagement", 12),
    ("shaggy", ["grooming-arc"], "engagement", 12),
]


@dataclass
class RepositoryContext:
    repo_root: Path
    workspace_root: Path
    config: dict[str, Any]
    taxonomy: dict[str, Any]
    drive_inventory: dict[str, Any]


def load_context() -> RepositoryContext:
    repo_root = Path(__file__).resolve().parents[1]
    config = json.loads((repo_root / "config" / "source_roots.json").read_text(encoding="utf-8"))
    taxonomy = json.loads((repo_root / "config" / "taxonomy.json").read_text(encoding="utf-8"))
    drive_inventory = json.loads((repo_root / "data" / "seed" / "drive_inventory.json").read_text(encoding="utf-8"))
    workspace_root = (repo_root / config["workspace_root"]).resolve()
    return RepositoryContext(
        repo_root=repo_root,
        workspace_root=workspace_root,
        config=config,
        taxonomy=taxonomy,
        drive_inventory=drive_inventory,
    )


def slugify(value: str) -> str:
    value = value.lower().replace("&", "and")
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-")


def normalize_filename(name: str) -> str:
    stem = Path(name).stem.lower()
    stem = stem.replace("_", " ").replace("-", " ")
    stem = re.sub(r"\s+", " ", stem)
    return stem.strip()


def parse_week_folder(folder_name: str) -> tuple[str | None, str | None]:
    match = re.search(r"Week\s+(\d+)_([0-9]{4})-([0-9]{2})-([0-9]{1,2})", folder_name)
    if not match:
        return None, None
    week_label = f"Week {match.group(1)}"
    week_date = f"{match.group(2)}-{match.group(3)}-{int(match.group(4)):02d}"
    return week_label, week_date


def extract_week_number(folder_name: str) -> int | None:
    week_label, _ = parse_week_folder(folder_name)
    if not week_label:
        return None
    try:
        return int(week_label.split()[-1])
    except (IndexError, ValueError):
        return None


def build_content_week_code(folder_name: str, week_date: str | None) -> str:
    week_number = extract_week_number(folder_name)
    if not week_number:
        return slugify(folder_name)

    year = date.fromisoformat(week_date).year if week_date else date.today().year
    base_code = f"{year}-W{week_number:02d}"
    extra_match = re.search(r"Week\s+\d+_[0-9]{4}-[0-9]{2}-[0-9]{1,2}_(.+)", folder_name)
    if extra_match:
        return f"{base_code}-{slugify(extra_match.group(1))}"
    return base_code


def campaign_sort_key(folder: Path) -> tuple[str, str]:
    _, week_date = parse_week_folder(folder.name)
    return week_date or "9999-99-99", folder.name


def choose_active_campaign(campaigns: list[dict[str, Any]], today: date) -> dict[str, Any] | None:
    ready_campaigns = [campaign for campaign in campaigns if campaign["asset_count"] and campaign["week_date"]]
    if not ready_campaigns:
        return None

    def parse_campaign_date(campaign: dict[str, Any]) -> date:
        return date.fromisoformat(campaign["week_date"])

    current = [
        campaign
        for campaign in ready_campaigns
        if parse_campaign_date(campaign) <= today <= parse_campaign_date(campaign) + timedelta(days=6)
    ]
    if current:
        return sorted(current, key=parse_campaign_date)[0]

    upcoming = [campaign for campaign in ready_campaigns if parse_campaign_date(campaign) >= today]
    if upcoming:
        return sorted(upcoming, key=parse_campaign_date)[0]

    return sorted(ready_campaigns, key=parse_campaign_date)[-1]


def parse_month_bucket(path_parts: list[str]) -> str:
    for part in path_parts:
        if re.fullmatch(r"[0-9]{4}_[0-9]{2}", part):
            return part.replace("_", "")
        week_match = re.search(r"([0-9]{4})-([0-9]{2})-[0-9]{2}", part)
        if week_match:
            return f"{week_match.group(1)}{week_match.group(2)}"
    return "000000"


def parse_drive_inventory(ctx: RepositoryContext) -> tuple[dict[tuple[str, str | None], dict[str, Any]], dict[tuple[str, str | None, str], dict[str, Any]]]:
    folder_map: dict[tuple[str, str | None], dict[str, Any]] = {}
    file_map: dict[tuple[str, str | None, str], dict[str, Any]] = {}
    for top_name, details in ctx.drive_inventory.get("folders", {}).items():
        folder_map[(top_name, None)] = details
        for file_name, file_details in details.get("files", {}).items():
            file_map[(top_name, None, file_name)] = file_details
        for child_name, child_details in details.get("children", {}).items():
            folder_map[(top_name, child_name)] = child_details
            for file_name, file_details in child_details.get("files", {}).items():
                file_map[(top_name, child_name, file_name)] = file_details
    return folder_map, file_map


def infer_format_readiness(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".jpg", ".jpeg", ".png", ".webp", ".mp4"}:
        return "publish-ready"
    if suffix == ".mov":
        return "transcode-mov"
    if suffix in {".heic", ".dng"}:
        return "needs-edit"
    return "review-needed"


def infer_tags(filename: str, folder_name: str) -> tuple[list[str], str, int, bool, bool]:
    haystack = f"{normalize_filename(filename)} {normalize_filename(folder_name)}"
    tags: list[str] = []
    pillar = "engagement"
    hero_score = 35
    owner_in_frame = any(token in haystack for token in ["me and benji", "selfie", "with benji", "my 30th birthday", "post chemo"])
    health_flag = any(token in haystack for token in ["vet", "meds", "anxiety", "afraid", "shaking", "prozac", "reconcile"])

    for token, new_tags, suggested_pillar, bonus in THEME_RULES:
        if token in haystack:
            tags.extend(new_tags)
            hero_score += bonus
            if suggested_pillar == "community":
                pillar = "community"
            elif pillar != "community":
                pillar = suggested_pillar

    if owner_in_frame:
        tags.append("owner-in-frame")
    if health_flag:
        tags.append("health")
        pillar = "community"

    tags.append("super-schnoodle")
    deduped = sorted(set(tags))
    return deduped, pillar, max(5, min(hero_score, 99)), owner_in_frame, health_flag


def identify_source_bucket(top_name: str, folder_name: str) -> str:
    if top_name == "All_Monthly_Pictures":
        if folder_name == "PICS_CLEAN_SORTED":
            return "cleaned_archive"
        if folder_name == "Undated Images":
            return "undated_archive"
        return "monthly_archive"
    if top_name == "All_Instagram Posts_Weekly":
        return "weekly_campaign"
    return "other"


def scan_media_instances(ctx: RepositoryContext) -> list[dict[str, Any]]:
    folder_map, file_map = parse_drive_inventory(ctx)
    instances: list[dict[str, Any]] = []
    source_paths = {
        "All_Monthly_Pictures": (ctx.workspace_root / "All_Monthly_Pictures").resolve(),
        "All_Instagram Posts_Weekly": (ctx.workspace_root / "All_Instagram Posts_Weekly").resolve(),
    }

    for top_name, root in source_paths.items():
        if not root.exists():
            continue
        for file_path in sorted(root.rglob("*")):
            if not file_path.is_file():
                continue
            media_type = MEDIA_EXTENSIONS.get(file_path.suffix.lower())
            if not media_type:
                continue
            relative_parts = list(file_path.relative_to(root).parts)
            source_folder = relative_parts[0] if relative_parts else ""
            week_label, week_date = parse_week_folder(source_folder)
            month_bucket = parse_month_bucket(relative_parts)
            source_bucket = identify_source_bucket(top_name, source_folder)
            local_rel = file_path.relative_to(ctx.workspace_root)
            drive_folder = folder_map.get((top_name, source_folder)) or folder_map.get((top_name, None), {})
            drive_file = file_map.get((top_name, source_folder, file_path.name)) or file_map.get((top_name, None, file_path.name)) or {}
            tags, pillar, hero_score, owner_in_frame, health_flag = infer_tags(file_path.name, source_folder)
            review_status = {
                "weekly_campaign": "in-review",
                "cleaned_archive": "approved",
                "undated_archive": "needs-triage",
            }.get(source_bucket, "hold")
            use_status = "planned" if source_bucket == "weekly_campaign" else "unplanned"
            instances.append(
                {
                    "local_path": str(local_rel).replace("\\", "/"),
                    "filename": file_path.name,
                    "normalized_name": normalize_filename(file_path.name),
                    "extension": file_path.suffix.lower(),
                    "media_type": media_type,
                    "source_root": top_name,
                    "source_bucket": source_bucket,
                    "source_folder": source_folder,
                    "month_bucket": month_bucket,
                    "week_label": week_label or "",
                    "week_date": week_date or "",
                    "size_bytes": file_path.stat().st_size,
                    "modified_at": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat(),
                    "fingerprint": f"{slugify(normalize_filename(file_path.name))}:{file_path.stat().st_size}:{file_path.suffix.lower()}",
                    "canonical_tags": tags,
                    "pillar": pillar,
                    "owner_in_frame": owner_in_frame,
                    "health_anxiety_flag": health_flag,
                    "hero_score": hero_score,
                    "format_readiness": infer_format_readiness(file_path),
                    "review_status": review_status,
                    "use_status": use_status,
                    "drive_folder_id": drive_folder.get("id"),
                    "drive_folder_url": drive_folder.get("url"),
                    "drive_file_id": drive_file.get("id"),
                    "drive_file_url": drive_file.get("url"),
                }
            )
    return instances


def canonicalize_assets(instances: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for instance in instances:
        grouped[instance["fingerprint"]].append(instance)

    counters: dict[str, int] = defaultdict(int)
    assets: list[dict[str, Any]] = []
    sync_map: list[dict[str, Any]] = []

    def group_key(item: tuple[str, list[dict[str, Any]]]) -> tuple[str, str]:
        fingerprint, members = item
        month = min(member["month_bucket"] for member in members)
        return month, fingerprint

    for fingerprint, members in sorted(grouped.items(), key=group_key):
        ordered = sorted(
            members,
            key=lambda member: (
                SOURCE_PRIORITY.get(member["source_bucket"], 99),
                member["local_path"],
            ),
        )
        primary = ordered[0]
        month_bucket = primary["month_bucket"]
        counters[month_bucket] += 1
        asset_id = f"ASSET-{month_bucket}-{counters[month_bucket]:04d}"
        asset_record = {
            "asset_id": asset_id,
            "canonical_name": primary["filename"],
            "normalized_name": primary["normalized_name"],
            "primary_local_path": primary["local_path"],
            "media_type": primary["media_type"],
            "extension": primary["extension"],
            "source_bucket": primary["source_bucket"],
            "source_folder": primary["source_folder"],
            "month_bucket": primary["month_bucket"],
            "week_label": primary["week_label"],
            "week_date": primary["week_date"],
            "canonical_tags": primary["canonical_tags"],
            "pillar": primary["pillar"],
            "owner_in_frame": primary["owner_in_frame"],
            "health_anxiety_flag": primary["health_anxiety_flag"],
            "hero_score": primary["hero_score"],
            "format_readiness": primary["format_readiness"],
            "review_status": primary["review_status"],
            "instance_count": len(ordered),
            "drive_folder_url": primary["drive_folder_url"],
            "drive_file_url": primary["drive_file_url"],
        }
        assets.append(asset_record)
        for member in ordered:
            sync_map.append(
                {
                    "asset_id": asset_id,
                    "local_path": member["local_path"],
                    "filename": member["filename"],
                    "source_root": member["source_root"],
                    "source_bucket": member["source_bucket"],
                    "source_folder": member["source_folder"],
                    "month_bucket": member["month_bucket"],
                    "week_label": member["week_label"],
                    "week_date": member["week_date"],
                    "media_type": member["media_type"],
                    "extension": member["extension"],
                    "size_bytes": member["size_bytes"],
                    "drive_folder_id": member["drive_folder_id"],
                    "drive_folder_url": member["drive_folder_url"],
                    "drive_file_id": member["drive_file_id"],
                    "drive_file_url": member["drive_file_url"],
                    "review_status": member["review_status"],
                    "use_status": member["use_status"],
                }
            )
    return assets, sync_map


def scan_strategy_docs(ctx: RepositoryContext) -> list[dict[str, Any]]:
    strategy_root = (ctx.workspace_root / "All_Strategy_Docs").resolve()
    _, file_map = parse_drive_inventory(ctx)
    docs: list[dict[str, Any]] = []
    counter = 0
    for file_path in sorted(strategy_root.rglob("*")):
        if not file_path.is_file():
            continue
        kind = DOC_EXTENSIONS.get(file_path.suffix.lower())
        if not kind:
            continue
        counter += 1
        relative_path = file_path.relative_to(ctx.workspace_root)
        source_folder = relative_path.parts[1] if len(relative_path.parts) > 1 else "All_Strategy_Docs"
        drive_file = file_map.get(("All_Strategy_Docs", None, file_path.name), {})
        docs.append(
            {
                "doc_id": f"DOC-STRAT-{counter:03d}",
                "local_path": str(relative_path).replace("\\", "/"),
                "filename": file_path.name,
                "doc_type": kind,
                "source_folder": source_folder,
                "drive_file_id": drive_file.get("id"),
                "drive_file_url": drive_file.get("url"),
                "modified_at": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat(),
            }
        )
    return docs


def build_weekly_campaigns(ctx: RepositoryContext, sync_map: list[dict[str, Any]]) -> list[dict[str, Any]]:
    folder_map, _ = parse_drive_inventory(ctx)
    weekly_root = (ctx.workspace_root / "All_Instagram Posts_Weekly").resolve()
    assets_by_folder: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in sync_map:
        if row["source_root"] == "All_Instagram Posts_Weekly":
            assets_by_folder[row["source_folder"]].append(row)

    campaigns: list[dict[str, Any]] = []
    for folder in sorted((p for p in weekly_root.iterdir() if p.is_dir()), key=campaign_sort_key):
        week_label, week_date = parse_week_folder(folder.name)
        if week_date:
            campaign_id = f"CAM-{build_content_week_code(folder.name, week_date)}"
        else:
            campaign_id = f"CAM-{slugify(folder.name)}"
        instances = assets_by_folder.get(folder.name, [])
        drive_folder = folder_map.get(("All_Instagram Posts_Weekly", folder.name), {})
        campaigns.append(
            {
                "campaign_id": campaign_id,
                "folder_name": folder.name,
                "local_folder_path": str(folder.relative_to(ctx.workspace_root)).replace("\\", "/"),
                "week_label": week_label or "",
                "week_date": week_date or "",
                "asset_count": len(instances),
                "image_count": sum(1 for row in instances if row["media_type"] == "image"),
                "video_count": sum(1 for row in instances if row["media_type"] == "video"),
                "drive_folder_id": drive_folder.get("id"),
                "drive_folder_url": drive_folder.get("url"),
                "status": "ready" if instances else "shell",
                "publish_window": MANUAL_PUBLISH_WINDOW,
            }
        )
    return campaigns


def build_caption_set(theme: str, asset_names: list[str]) -> dict[str, str]:
    asset_hint = ", ".join(asset_names[:2])
    variants = {
        "superman": {
            "hook_a": "He cleared three stairs and would like formal recognition.",
            "hook_b": "A brief flight followed by very civilian behavior.",
            "caption_a": "He did one dramatic launch and is now expecting a medal, a parade, and immediate cuddles. The management team is reviewing his request.",
            "caption_b": "Three stairs. One leap. Several unrealistic expectations afterward. This is the current state of operations.",
            "caption_c": f"Source material: {asset_hint}. Conclusion: he believes momentum is a personality trait.",
            "cta": "Tell me your dog's most unnecessary act of athletic confidence.",
            "keywords": "schnoodle, superman leap, funny dog reel",
            "hashtags": "#Schnoodle #DogHumor #FunnyDogReel #SuperSchnoodle",
        },
        "bond": {
            "hook_a": "He is not clingy. He is simply maintaining standards.",
            "hook_b": "A shadow with eyebrows.",
            "caption_a": "He keeps extremely close tabs on my location at all times. Some dogs fetch. Mine audits.",
            "caption_b": "Attachment style: immediate visual confirmation. Repeated as needed.",
            "caption_c": f"{asset_hint} feels less like a photo set and more like a custody arrangement.",
            "cta": "What does your dog do when you leave the room for eleven seconds?",
            "keywords": "velcro dog, schnoodle, owner bond",
            "hashtags": "#VelcroDog #Schnoodle #DogBond #ShadowDog",
        },
        "medicated-homebody": {
            "hook_a": "He has committed to stillness as a lifestyle.",
            "hook_b": "The couch has accepted him as its legal tenant.",
            "caption_a": "Nothing happened here and yet the emotional tone is very strong.",
            "caption_b": "A small domestic expert demonstrating the full range of indoor excellence.",
            "caption_c": f"{asset_hint} confirms that rest remains his most developed skill.",
            "cta": "Rate this nap posture on a scale from efficient to medically unnecessary.",
            "keywords": "sleepy schnoodle, cozy dog, funny dog post",
            "hashtags": "#SleepyDog #Schnoodle #CozyDog #FunnyDogPost",
        },
        "food-politics": {
            "hook_a": "He reviewed the snack situation and has several notes.",
            "hook_b": "This meeting could have been an email.",
            "caption_a": "He approaches food with the seriousness of a union negotiator and the flexibility of a stone wall.",
            "caption_b": "A brief update from the snack committee: demands remain unreasonable.",
            "caption_c": f"{asset_hint} suggests he believes flavor is a human rights issue.",
            "cta": "What is the most dramatic food opinion your dog has ever held?",
            "keywords": "funny picky dog, schnoodle snacks, dog treat drama",
            "hashtags": "#PickyDog #Schnoodle #DogTreats #DogHumor",
        },
        "tiny-adventures": {
            "hook_a": "He did agree to leave the house, which should count for something.",
            "hook_b": "A field trip, under protest.",
            "caption_a": "He likes a tiny outing as long as it remains professionally managed and free of surprises.",
            "caption_b": "This was the approved amount of adventure for one day.",
            "caption_c": f"{asset_hint} documents a controlled excursion with strong opinions throughout.",
            "cta": "What is your dog's most approved outing?",
            "keywords": "dog car ride, schnoodle adventure, funny dog outing",
            "hashtags": "#DogAdventure #CarRideDog #Schnoodle #DogOuting",
        },
        "walk-refusal": {
            "hook_a": "He supports walking in theory.",
            "hook_b": "The route was rejected on procedural grounds.",
            "caption_a": "He has one acceptable path and a very developed appeals process.",
            "caption_b": "This was technically a walk, if the definition has become very generous.",
            "caption_c": f"{asset_hint} captures another successful refusal of unnecessary movement.",
            "cta": "Tell me the smallest reason your dog has ever refused to continue.",
            "keywords": "stubborn schnoodle, dog walk refusal, funny dog walk",
            "hashtags": "#StubbornDog #DogWalk #Schnoodle #FunnyDog",
        },
    }
    return variants.get(
        theme,
        {
            "hook_a": "He had a moment and insisted it be documented.",
            "hook_b": "A very small man with a fully developed position.",
            "caption_a": "Another dispatch from the Super Schnoodle newsroom.",
            "caption_b": "The behavior was minor. The confidence was not.",
            "caption_c": f"{asset_hint} remains under review by Mr. Dog.",
            "cta": "Which version of Benji is this?",
            "keywords": "schnoodle, funny dog, benji",
            "hashtags": "#Schnoodle #FunnyDog #Benji",
        },
    )


def build_audio_choices(theme: str) -> dict[str, str]:
    if theme == "superman":
        return {
            "heroic": "Search Instagram for a rising orchestral or trailer-style audio with the beat drop in the first second. Verify that the sound is currently trending in-app.",
            "contrast/comedic": "Search for faux-epic retro pop or a deadpan hero soundtrack that makes the jump feel unnecessarily official. Verify live before use.",
            "understated/trend-aware": "Search for a currently trending minimal indie audio that leaves enough silence for a dry text hook. Verify live before use.",
        }
    if theme == "walk-refusal":
        return {
            "heroic": "Search for current audio that sounds like an over-serious mission briefing for a very small dispute. Verify live before use.",
            "contrast/comedic": "Search for lightly absurd retro or spoken-word trend audio that emphasizes the refusal. Verify live before use.",
            "understated/trend-aware": "Search for current understated beat-driven audio where the joke can live mostly in text. Verify live before use.",
        }
    return {
        "heroic": "Search for rising audio that gives a very small behavior more gravity than it deserves. Verify live before use.",
        "contrast/comedic": "Search for a current contrast track that makes the behavior seem formally ridiculous. Verify live before use.",
        "understated/trend-aware": "Search for current soft-spoken or minimal audio that lets the caption do most of the work. Verify live before use.",
    }


def infer_primary_theme(asset: dict[str, Any]) -> str:
    tags = set(asset["canonical_tags"])
    if "superman" in tags:
        return "superman"
    if "walk-refusal" in tags or "tiny-standoffs" in tags:
        return "walk-refusal"
    if "bond" in tags or "shadow-dog" in tags:
        return "bond"
    if "medicated-homebody" in tags or "nap-architecture" in tags:
        return "medicated-homebody"
    if "food-politics" in tags:
        return "food-politics"
    if "tiny-adventures" in tags:
        return "tiny-adventures"
    return "general-benji"


def build_concept(
    theme: str,
    selected_assets: list[dict[str, Any]],
    post_id: str,
    publish_target: str,
    format_override: str | None = None,
    pillar_override: str | None = None,
) -> dict[str, Any]:
    pack = build_caption_set(theme, [asset["canonical_name"] for asset in selected_assets])
    if format_override:
        content_format = format_override
    elif theme in {"superman", "walk-refusal", "food-politics", "tiny-adventures"}:
        content_format = "reel"
    elif len(selected_assets) > 1:
        content_format = "carousel"
    elif selected_assets[0]["media_type"] == "video":
        content_format = "reel"
    else:
        content_format = "single-image"

    pillar = pillar_override or ("community" if theme in {"bond", "medicated-homebody"} else selected_assets[0]["pillar"])
    if content_format == "carousel":
        cross_platform_rewrite = "Lead with the strongest frame, keep slide text sparse, and preserve the asset order so the joke lands by slide two."
    elif content_format == "single-image":
        cross_platform_rewrite = "Use the hook as on-screen text or alt text, then shorten the caption to one dry sentence for cross-platform reuse."
    else:
        cross_platform_rewrite = "Use the first line as on-screen text, shorten the caption to one sentence, and keep the joke visible within the first 1.5 seconds."

    return {
        "post_id": post_id,
        "theme": theme,
        "format": content_format,
        "pillar": pillar,
        "asset_ids": [asset["asset_id"] for asset in selected_assets],
        "hook_a": pack["hook_a"],
        "hook_b": pack["hook_b"],
        "caption_a": pack["caption_a"],
        "caption_b": pack["caption_b"],
        "caption_c": pack["caption_c"],
        "cta": pack["cta"],
        "keywords": pack["keywords"],
        "hashtags": pack["hashtags"],
        "audio": build_audio_choices(theme),
        "publish_target": publish_target,
        "cross_platform_rewrite": cross_platform_rewrite,
    }


def choose_concepts_for_campaign(campaign: dict[str, Any], assets: list[dict[str, Any]], sync_map: list[dict[str, Any]]) -> list[dict[str, Any]]:
    asset_index = {asset["asset_id"]: asset for asset in assets}
    campaign_assets = [
        asset_index[row["asset_id"]]
        for row in sync_map
        if row["source_root"] == "All_Instagram Posts_Weekly" and row["source_folder"] == campaign["folder_name"] and row["asset_id"] in asset_index
    ]
    deduped: dict[str, dict[str, Any]] = {asset["asset_id"]: asset for asset in campaign_assets}
    ranked = sorted(deduped.values(), key=lambda asset: (-asset["hero_score"], asset["asset_id"]))
    if not ranked:
        return []

    theme_priority = [
        "superman",
        "walk-refusal",
        "bond",
        "medicated-homebody",
        "food-politics",
        "tiny-adventures",
    ]
    concepts: list[dict[str, Any]] = []
    used_assets: set[str] = set()
    base_prefix = f"POST-{build_content_week_code(campaign['folder_name'], campaign['week_date'])}"

    for theme in theme_priority:
        themed_assets = [asset for asset in ranked if theme in asset["canonical_tags"] and asset["asset_id"] not in used_assets]
        if not themed_assets:
            continue
        selected = themed_assets[:2] if theme in {"bond", "medicated-homebody"} else themed_assets[:1]
        used_assets.update(asset["asset_id"] for asset in selected)
        concepts.append(
            build_concept(
                theme=theme,
                selected_assets=selected,
                post_id=f"{base_prefix}-{len(concepts) + 1:02d}",
                publish_target=campaign["publish_window"],
                pillar_override="community" if theme in {"bond", "medicated-homebody"} else "viral_reach",
            )
        )
        if len(concepts) == 5:
            break

    if not concepts:
        selected = ranked[:3]
        concepts.append(
            build_concept(
                theme="general-benji",
                selected_assets=selected,
                post_id=f"{base_prefix}-01",
                publish_target=campaign["publish_window"],
                format_override="carousel",
                pillar_override="engagement",
            )
        )
    return concepts


def choose_concepts_for_selection(selected_assets: list[dict[str, Any]], label: str | None = None) -> list[dict[str, Any]]:
    if not selected_assets:
        return []

    ranked = sorted(selected_assets, key=lambda asset: (-asset["hero_score"], asset["asset_id"]))
    theme_counts: dict[str, int] = defaultdict(int)
    for asset in ranked:
        theme_counts[infer_primary_theme(asset)] += 1
    dominant_theme = max(theme_counts, key=lambda theme: (theme_counts[theme], -ranked[0]["hero_score"]))
    format_override = "carousel" if len(ranked) > 1 else None
    post_id = f"POST-{date.today().strftime('%Y%m%d')}-OD-01"
    publish_target = f"On-demand draft for {label or 'asset selection'}"
    return [
        build_concept(
            theme=dominant_theme,
            selected_assets=ranked,
            post_id=post_id,
            publish_target=publish_target,
            format_override=format_override,
        )
    ]


def render_concept_sections(concept: dict[str, Any]) -> list[str]:
    lines = [
        f"## {concept['post_id']} - {concept['theme']}",
        "",
        f"- Format: `{concept['format']}`",
        f"- Pillar: `{concept['pillar']}`",
        f"- Asset IDs: {', '.join(f'`{asset_id}`' for asset_id in concept['asset_ids'])}",
        f"- Hook A: {concept['hook_a']}",
        f"- Hook B: {concept['hook_b']}",
    ]
    if len(concept["asset_ids"]) > 1:
        lines.extend(
            [
                "",
                "### Carousel ordering",
                "",
            ]
        )
        lines.extend(f"{index}. `{asset_id}`" for index, asset_id in enumerate(concept["asset_ids"], start=1))
    lines.extend(
        [
            "",
            "### Caption options",
            "",
            f"1. {concept['caption_a']}",
            f"2. {concept['caption_b']}",
            f"3. {concept['caption_c']}",
            "",
            "### Audio shortlist",
            "",
            f"- Heroic: {concept['audio']['heroic']}",
            f"- Contrast/comedic: {concept['audio']['contrast/comedic']}",
            f"- Understated/trend-aware: {concept['audio']['understated/trend-aware']}",
            "",
            "### SEO and CTA",
            "",
            f"- Keywords: {concept['keywords']}",
            f"- Hashtags: {concept['hashtags']}",
            f"- CTA: {concept['cta']}",
            "",
            "### Cross-platform note",
            "",
            concept["cross_platform_rewrite"],
            "",
        ]
    )
    return lines


def render_packet_markdown(campaign: dict[str, Any], concepts: list[dict[str, Any]]) -> str:
    lines = [
        f"# Weekly Content Packet - {campaign['folder_name']}",
        "",
        f"- Campaign ID: `{campaign['campaign_id']}`",
        f"- Week date anchor: `{campaign['week_date']}`",
        f"- Publish windows: {campaign['publish_window']}",
        f"- Drive folder: {campaign['drive_folder_url'] or 'not linked yet'}",
        "",
        "This packet is draft-first. Review, rewrite, and approve before publishing.",
        "",
    ]
    for concept in concepts:
        lines.extend(render_concept_sections(concept))
    return "\n".join(lines).strip() + "\n"


def render_selection_packet_markdown(label: str, selected_assets: list[dict[str, Any]], concepts: list[dict[str, Any]]) -> str:
    lines = [
        f"# On-Demand Content Packet - {label}",
        "",
        f"- Selection size: `{len(selected_assets)}` asset(s)",
        f"- Asset IDs: {', '.join(f'`{asset['asset_id']}`' for asset in selected_assets)}",
        "",
        "This packet is draft-first. Review, rewrite, and approve before publishing.",
        "",
    ]
    for concept in concepts:
        lines.extend(render_concept_sections(concept))
    return "\n".join(lines).strip() + "\n"


def build_reputation_queue(today: date) -> list[dict[str, Any]]:
    topics = [
        ("comment", "schnoodle reels", "Breed-adjacent reach", "Mr. Dog respects the texture profile here. Strong work."),
        ("comment", "anxious dog community", "Shared emotional niche", "He would like it noted that this level of vigilance is familiar."),
        ("comment", "small dog adventure posts", "Tiny adventure overlap", "A bold field operation. Mr. Dog approves the scale."),
        ("comment", "walk refusal content", "High-affinity behavior match", "This route objection appears legally sound."),
        ("comment", "grooming before/after posts", "Grooming arc pillar", "A dramatic transformation. He would still like to file a complaint."),
        ("reply", "existing follower reply", "Deepen community", "He appreciates the support and will let it affect his ego immediately."),
        ("reply", "existing follower reply", "Reward returning commenters", "Correct. He is difficult in a very specific and polished way."),
        ("reply", "existing follower reply", "Humanize the brand", "That is exactly the issue. He has standards and none of them are reasonable."),
        ("outreach", "pet or lifestyle micro creator", "Selective collaboration", "Mr. Dog believes our respective operations may be aligned. If your audience also respects small domestic absurdities, we should compare notes."),
    ]
    queue: list[dict[str, Any]] = []
    for index, (kind, target, reason, draft) in enumerate(topics, start=1):
        queue.append(
            {
                "queue_id": f"REP-{today.isoformat()}-{index:02d}",
                "date": today.isoformat(),
                "action_type": kind,
                "target_account_or_topic": target,
                "why_it_matters": reason,
                "draft_comment": draft if kind == "comment" else "",
                "draft_reply": draft if kind == "reply" else "",
                "draft_outreach": draft if kind == "outreach" else "",
                "tone_check": "dry / specific / non-thirsty",
                "outcome": "pending",
            }
        )
    return queue


def build_content_calendar(campaigns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for campaign in campaigns:
        rows.append(
            {
                "calendar_id": campaign["campaign_id"],
                "date": campaign["week_date"],
                "week_folder": campaign["folder_name"],
                "theme": "weekly packet",
                "publish_window": campaign["publish_window"],
                "status": "ready-for-packet" if campaign["asset_count"] else "hold",
                "campaign_drive_url": campaign["drive_folder_url"] or "",
            }
        )
    return rows


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def serialize_for_csv(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    serialized: list[dict[str, Any]] = []
    for row in rows:
        serialized.append(
            {
                key: (" | ".join(value) if isinstance(value, list) else json.dumps(value, ensure_ascii=True) if isinstance(value, dict) else value)
                for key, value in row.items()
            }
        )
    return serialized


def build_system() -> dict[str, Any]:
    ctx = load_context()
    media_instances = scan_media_instances(ctx)
    assets, sync_map = canonicalize_assets(media_instances)
    strategy_docs = scan_strategy_docs(ctx)
    campaigns = build_weekly_campaigns(ctx, sync_map)
    active_campaign = choose_active_campaign(campaigns, date.today())
    packet_rows: list[dict[str, Any]] = []
    packet_markdown = ""
    if active_campaign:
        packet_rows = choose_concepts_for_campaign(active_campaign, assets, sync_map)
        packet_markdown = render_packet_markdown(active_campaign, packet_rows)

    today = date.today()
    reputation_queue = build_reputation_queue(today)

    post_pipeline: list[dict[str, Any]] = [
        {
            "post_id": concept["post_id"],
            "pillar": concept["pillar"],
            "theme": concept["theme"],
            "asset_ids": concept["asset_ids"],
            "caption_draft": concept["caption_a"],
            "hook": concept["hook_a"],
            "on_screen_text": concept["hook_b"],
            "cta": concept["cta"],
            "audio_shortlist_notes": concept["audio"],
            "publish_target": concept["publish_target"],
            "approval_status": "draft-ready",
            "adaptation_status": "needs review",
        }
        for concept in packet_rows
    ]

    audio_shortlist: list[dict[str, Any]] = []
    for concept in packet_rows:
        for label, note in concept["audio"].items():
            audio_shortlist.append(
                {
                    "audio_id": f"{concept['post_id']}-{slugify(label)}",
                    "post_id": concept["post_id"],
                    "mode": label,
                    "selection_notes": note,
                    "verify_in_instagram": True,
                    "status": "needs-live-check",
                }
            )

    summary = {
        "generated_at": datetime.now().isoformat(),
        "asset_count": len(assets),
        "instance_count": len(sync_map),
        "strategy_doc_count": len(strategy_docs),
        "campaign_count": len(campaigns),
        "active_campaign": active_campaign["folder_name"] if active_campaign else None,
    }

    return {
        "context": ctx,
        "assets": assets,
        "sync_map": sync_map,
        "strategy_docs": strategy_docs,
        "weekly_campaigns": campaigns,
        "content_calendar": build_content_calendar(campaigns),
        "post_pipeline": post_pipeline,
        "audio_shortlist": audio_shortlist,
        "reputation_queue": reputation_queue,
        "performance_insights": [],
        "active_packet_markdown": packet_markdown,
        "active_campaign": active_campaign,
        "summary": summary,
    }


def persist_system(state: dict[str, Any]) -> None:
    ctx: RepositoryContext = state["context"]
    manifests_dir = ctx.repo_root / "data" / "manifests"
    exports_dir = ctx.repo_root / "exports" / "notion"

    write_json(manifests_dir / "summary.json", state["summary"])
    write_json(manifests_dir / "assets.json", state["assets"])
    write_json(manifests_dir / "sync_map.json", state["sync_map"])
    write_json(manifests_dir / "strategy_docs.json", state["strategy_docs"])
    write_json(manifests_dir / "weekly_campaigns.json", state["weekly_campaigns"])

    write_csv(exports_dir / "asset_library.csv", serialize_for_csv(state["assets"]))
    write_csv(exports_dir / "content_calendar.csv", serialize_for_csv(state["content_calendar"]))
    write_csv(exports_dir / "post_pipeline.csv", serialize_for_csv(state["post_pipeline"]))
    write_csv(exports_dir / "audio_shortlist.csv", serialize_for_csv(state["audio_shortlist"]))
    write_csv(exports_dir / "reputation_queue.csv", serialize_for_csv(state["reputation_queue"]))

    performance_file = exports_dir / "performance_insights.csv"
    with performance_file.open("w", encoding="utf-8", newline="") as handle:
        fieldnames = [
            "post_id",
            "post_url",
            "reach",
            "saves",
            "shares",
            "comments",
            "watch_time",
            "retention_notes",
            "next_action_insight",
        ]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()

    if state["active_campaign"] and state["active_packet_markdown"]:
        packet_path = ctx.repo_root / "content" / "packets" / f"{slugify(state['active_campaign']['folder_name'])}.md"
        packet_path.write_text(state["active_packet_markdown"], encoding="utf-8")


def run_build() -> dict[str, Any]:
    state = build_system()
    persist_system(state)
    return state


def generate_packet_for_week(week_folder: str) -> tuple[RepositoryContext, str]:
    state = build_system()
    ctx: RepositoryContext = state["context"]
    campaign = next((row for row in state["weekly_campaigns"] if row["folder_name"] == week_folder), None)
    if not campaign:
        raise SystemExit(f"Week folder not found: {week_folder}")
    concepts = choose_concepts_for_campaign(campaign, state["assets"], state["sync_map"])
    markdown = render_packet_markdown(campaign, concepts)
    packet_path = ctx.repo_root / "content" / "packets" / f"{slugify(week_folder)}.md"
    packet_path.write_text(markdown, encoding="utf-8")
    return ctx, str(packet_path.relative_to(ctx.repo_root)).replace("\\", "/")


def generate_packet_for_assets(asset_ids: list[str], label: str | None = None) -> tuple[RepositoryContext, str]:
    state = build_system()
    ctx: RepositoryContext = state["context"]
    asset_index = {asset["asset_id"]: asset for asset in state["assets"]}
    missing = [asset_id for asset_id in asset_ids if asset_id not in asset_index]
    if missing:
        raise SystemExit(f"Asset IDs not found: {', '.join(missing)}")

    selected_assets = [asset_index[asset_id] for asset_id in asset_ids]
    concepts = choose_concepts_for_selection(selected_assets, label)
    packet_label = label or selected_assets[0]["asset_id"]
    markdown = render_selection_packet_markdown(packet_label, selected_assets, concepts)
    packet_path = ctx.repo_root / "content" / "packets" / f"on-demand-{slugify(packet_label)}.md"
    packet_path.write_text(markdown, encoding="utf-8")
    return ctx, str(packet_path.relative_to(ctx.repo_root)).replace("\\", "/")


def import_metrics(input_path: Path, output_path: Path) -> int:
    rows: list[dict[str, Any]] = []
    if input_path.suffix.lower() == ".json":
        payload = json.loads(input_path.read_text(encoding="utf-8"))
        iterable = payload if isinstance(payload, list) else [payload]
    else:
        with input_path.open("r", encoding="utf-8-sig", newline="") as handle:
            iterable = list(csv.DictReader(handle))

    for index, row in enumerate(iterable, start=1):
        normalized = {slugify(str(key)): value for key, value in row.items()}
        rows.append(
            {
                "post_id": normalized.get("post-id") or normalized.get("post_id") or normalized.get("post") or f"IMPORT-{index:03d}",
                "post_url": normalized.get("post-url") or normalized.get("permalink") or "",
                "reach": normalized.get("reach") or normalized.get("accounts-reached") or "",
                "saves": normalized.get("saves") or "",
                "shares": normalized.get("shares") or "",
                "comments": normalized.get("comments") or "",
                "watch_time": normalized.get("watch-time") or normalized.get("watch_time") or normalized.get("average-watch-time") or "",
                "retention_notes": normalized.get("retention-notes") or "",
                "next_action_insight": normalized.get("next-action-insight") or "",
            }
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        fieldnames = list(rows[0].keys()) if rows else [
            "post_id",
            "post_url",
            "reach",
            "saves",
            "shares",
            "comments",
            "watch_time",
            "retention_notes",
            "next_action_insight",
        ]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        if rows:
            writer.writerows(rows)
    return len(rows)
