from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from benji_os import MEDIA_EXTENSIONS, RepositoryContext, parse_week_folder, run_build, slugify


@dataclass
class SlotDefinition:
    slot_id: str
    offset_days: int
    day_name: str
    time: str
    required: bool
    slot_role: str
    label: str
    format_hint: str


THEME_LIBRARY: dict[str, dict[str, Any]] = {
    "dutch-bros-arc": {
        "display_name": "Dutch Bros arc",
        "preferred_pillar": "engagement",
        "match_terms": ["dutch bros", "brand-ritual", "tiny-adventures", "car", "drive", "pup cup", "line"],
        "caption_angle": "Treat this like a recurring bit about an absurdly serious daily ritual, not a generic cute-dog coffee post.",
        "shot_list": [
            "One vertical photo or clip of Benji waiting in line or staring ahead like this is a formal appointment.",
            "One close photo of the pup cup handoff or his face when the order appears.",
            "One wide car shot so the ritual feels recurring and real, not isolated.",
        ],
        "filming_notes": [
            "Capture the approach, the wait, and the reaction so the arc has setup and payoff.",
            "Get one clean still and one short motion clip every time you go, even if you do not use both.",
        ],
    },
    "car-ride-ritual": {
        "display_name": "Car ride ritual",
        "preferred_pillar": "engagement",
        "match_terms": ["car", "drive", "tiny-adventures"],
        "caption_angle": "Frame the car ride like a regular operational check-in, not a dramatic outing.",
        "shot_list": [
            "One window or passenger-seat angle.",
            "One clip of him settling in or supervising the route.",
            "One detail shot that sells the routine: paws, beard, harness, or side profile.",
        ],
        "filming_notes": [
            "Take one in-motion clip and one static photo so you can choose between a reel and a still post later.",
        ],
    },
    "superman": {
        "display_name": "Superman but fragile",
        "preferred_pillar": "viral_reach",
        "match_terms": ["superman", "leap", "harness", "athletic-chaos"],
        "caption_angle": "Make the leap feel official and slightly over-recognized.",
        "shot_list": [
            "One wide clip that clearly shows the launch and landing.",
            "One tighter clip or still from the moment just before takeoff.",
            "One aftermath shot to contrast the athletic confidence with very domestic behavior.",
        ],
        "filming_notes": [
            "If you get new leap footage this week, film at least two attempts from different distances.",
        ],
    },
    "walk-refusal": {
        "display_name": "Walk refusal / route objection",
        "preferred_pillar": "viral_reach",
        "match_terms": ["walk-refusal", "tiny-standoffs", "walk", "mailbox", "outside"],
        "caption_angle": "Present the refusal like a formal legal objection from a very small client.",
        "shot_list": [
            "A wide shot that proves the route is simple and the objection is unnecessary.",
            "A close-up of the stop, side-eye, or planted paws.",
            "A short clip of the negotiation or eventual reluctant movement.",
        ],
        "filming_notes": [
            "Catch the exact moment the walk becomes a disagreement, not only the aftermath.",
        ],
    },
    "bond": {
        "display_name": "Bond / shadow dog",
        "preferred_pillar": "community",
        "match_terms": ["bond", "shadow-dog", "following", "laying on me", "me and benji", "owner-in-frame"],
        "caption_angle": "Keep it affectionate but dry, like you are documenting a small auditor rather than begging for sentiment.",
        "shot_list": [
            "One wide shot that proves the closeness is constant.",
            "One detail shot of the contact point: lap, leg, chair edge, couch corner, or shoulder.",
            "One image with both of you in frame if it happens naturally.",
        ],
        "filming_notes": [
            "Take one honest routine image instead of staging the bond post too hard.",
        ],
    },
    "shadow-dog": {
        "display_name": "Shadow dog",
        "preferred_pillar": "community",
        "match_terms": ["shadow-dog", "bond", "following", "laying on me", "me and benji", "bathroom"],
        "caption_angle": "Make him sound like a supervisor with no concept of personal space.",
        "shot_list": [
            "One image that proves he followed you somewhere unnecessary.",
            "One close shot of the stare, supervision, or physical attachment.",
            "One wider image that shows the absurdity of how little distance he permits.",
        ],
        "filming_notes": [
            "Capture one unplanned follow moment this week, even if it is just a bathroom or kitchen audit.",
        ],
    },
    "medicated-homebody": {
        "display_name": "Medicated homebody",
        "preferred_pillar": "community",
        "match_terms": ["medicated-homebody", "nap-architecture", "sleep", "sleeping", "cozy", "blanket", "couch", "bed"],
        "caption_angle": "Let the joke come from the intensity of his stillness and domestic authority.",
        "shot_list": [
            "One full-body nap pose.",
            "One texture/detail shot: beard on blanket, paws tucked in, head position, or couch takeover.",
            "One context shot that shows how much furniture or human space he believes he owns.",
        ],
        "filming_notes": [
            "Capture the same sleep habit from different distances so it reads as a character trait, not a one-off nap.",
        ],
    },
    "food-politics": {
        "display_name": "Food politics",
        "preferred_pillar": "engagement",
        "match_terms": ["food-politics", "snack", "treat", "eating", "kibble", "food"],
        "caption_angle": "Write this like a negotiation, committee review, or minor labor dispute.",
        "shot_list": [
            "One clean view of the offered snack or treat.",
            "One reaction shot before he accepts or refuses.",
            "One payoff shot with the final opinion on record.",
        ],
        "filming_notes": [
            "Film both approval and refusal when possible. The contrast is the joke.",
        ],
    },
    "chaos-play": {
        "display_name": "Toy chaos / play",
        "preferred_pillar": "viral_reach",
        "match_terms": ["chaos-play", "toy", "zoomies", "puzzle", "trick", "playing"],
        "caption_angle": "Make it sound like a very disorganized but deeply committed operation.",
        "shot_list": [
            "One wide action clip.",
            "One close detail of the toy, mouth, or paws.",
            "One aftermath still that shows the scene after the nonsense.",
        ],
        "filming_notes": [
            "Short clips work best here. Get movement first, then the recovery shot.",
        ],
    },
    "tiny-adventures": {
        "display_name": "Tiny adventure",
        "preferred_pillar": "engagement",
        "match_terms": ["tiny-adventures", "mountain", "outside", "car", "drive", "pond"],
        "caption_angle": "Keep the adventure scaled correctly. It should feel funny that the mission is so small but so serious.",
        "shot_list": [
            "One establishing shot of where you went.",
            "One Benji-specific reaction or supervision shot.",
            "One image that proves the effort exceeded the scale of the outing.",
        ],
        "filming_notes": [
            "Think errand, not expedition. The joke is in the seriousness he brings to small outings.",
        ],
    },
    "grooming-arc": {
        "display_name": "Grooming arc",
        "preferred_pillar": "engagement",
        "match_terms": ["grooming-arc", "haircut", "shaggy", "groom"],
        "caption_angle": "Treat the grooming change like an image management issue, not just a before/after.",
        "shot_list": [
            "One before image.",
            "One after image.",
            "One close detail that sells how changed or offended he looks.",
        ],
        "filming_notes": [
            "If a haircut is not happening this week, get one 'too shaggy' backup image anyway for future use.",
        ],
    },
    "anxiety-journey": {
        "display_name": "Anxiety journey / honest care",
        "preferred_pillar": "community",
        "match_terms": ["anxiety-journey", "health", "vet", "meds", "anxiety", "prozac", "shaking"],
        "caption_angle": "Be specific, respectful, and calm. No fake positivity, no flattening the reality of anxiety.",
        "shot_list": [
            "One quiet recovery or regulation moment.",
            "One routine shot that makes the care visible: meds, couch rest, or closeness.",
            "One image that feels real rather than inspirational.",
        ],
        "filming_notes": [
            "Only use this theme when the moment is genuine. Do not force it because the slot exists.",
        ],
    },
    "special-event": {
        "display_name": "Special event or holiday",
        "preferred_pillar": "engagement",
        "match_terms": [],
        "caption_angle": "Keep the event visible, but still write like Benji is unimpressed by the proceedings.",
        "shot_list": [
            "One image that clearly places the moment in the event or holiday.",
            "One Benji reaction shot.",
            "One backup frame that still works if the event-specific image is weak.",
        ],
        "filming_notes": [
            "Do not over-theme the holiday. One clear detail is enough.",
        ],
    },
}


ROLE_ROTATIONS = {
    "current-arc": ["dutch-bros-arc", "tiny-adventures", "food-politics", "car-ride-ritual"],
    "weekend-arc": ["dutch-bros-arc", "shadow-dog", "tiny-adventures", "medicated-homebody", "car-ride-ritual"],
    "reach": ["superman", "walk-refusal", "chaos-play", "food-politics"],
    "anchor": ["bond", "superman", "medicated-homebody", "grooming-arc", "anxiety-journey"],
    "community": ["medicated-homebody", "bond", "food-politics", "grooming-arc", "anxiety-journey"],
}


def load_cadence(ctx: RepositoryContext) -> list[SlotDefinition]:
    payload = json.loads((ctx.repo_root / "config" / "posting_cadence.json").read_text(encoding="utf-8"))
    return [SlotDefinition(**row) for row in payload["slots"]]


def extract_special_label(folder_name: str) -> str:
    match = folder_name.split("_", 2)
    if len(match) < 3:
        return ""
    return match[2].strip()


def find_existing_post_folder(week_path: Path, target_date: date) -> Path | None:
    prefix = f"Post_{target_date.isoformat()}"
    candidates = sorted(path for path in week_path.iterdir() if path.is_dir() and path.name.startswith(prefix))
    return candidates[0] if candidates else None


def ensure_post_folder(week_path: Path, target_date: date, slot: SlotDefinition) -> Path:
    existing = find_existing_post_folder(week_path, target_date)
    if existing:
        return existing
    folder_name = f"Post_{target_date.isoformat()}__{slot.day_name[:3]}__{slot.time.replace(':', '')}__{slugify(slot.label)}"
    folder = week_path / folder_name
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def asset_matches_theme(asset: dict[str, Any], theme_key: str) -> int:
    spec = THEME_LIBRARY[theme_key]
    haystack = " ".join(
        [
            asset["normalized_name"],
            asset["source_folder"].lower(),
            " ".join(asset["canonical_tags"]),
        ]
    )
    score = asset["hero_score"]
    for term in spec["match_terms"]:
        if term in haystack:
            score += 35
    if asset["pillar"] == spec["preferred_pillar"]:
        score += 10
    if asset["source_bucket"] == "weekly_campaign":
        score += 5
    return score


def choose_candidate_assets(theme_key: str, assets: list[dict[str, Any]], limit: int = 4) -> list[dict[str, Any]]:
    ranked = []
    for asset in assets:
        score = asset_matches_theme(asset, theme_key)
        if score > asset["hero_score"]:
            ranked.append((score, asset))
    ranked.sort(key=lambda item: (-item[0], item[1]["asset_id"]))
    return [asset for _, asset in ranked[:limit]]


def choose_theme(slot: SlotDefinition, week_index: int, special_label: str) -> str:
    if special_label and slot.slot_role in {"current-arc", "anchor"}:
        return "special-event"
    rotation = ROLE_ROTATIONS[slot.slot_role]
    return rotation[week_index % len(rotation)]


def format_asset_line(asset: dict[str, Any]) -> str:
    return f"- `{asset['asset_id']}` - {asset['canonical_name']} ({asset['primary_local_path']})"


def existing_media_files(folder: Path) -> list[str]:
    return sorted(
        file.name
        for file in folder.iterdir()
        if file.is_file() and file.suffix.lower() in MEDIA_EXTENSIONS
    )


def infer_theme_from_files(file_names: list[str], slot_role: str) -> str | None:
    haystack = " ".join(name.lower() for name in file_names)
    candidates = ROLE_ROTATIONS.get(slot_role, [])
    scored: list[tuple[int, str]] = []
    for theme_key in candidates:
        spec = THEME_LIBRARY[theme_key]
        score = sum(1 for term in spec["match_terms"] if term in haystack)
        if score:
            scored.append((score, theme_key))
    if not scored:
        return None
    scored.sort(key=lambda item: (-item[0], item[1]))
    return scored[0][1]


def render_post_plan(
    week_name: str,
    slot: SlotDefinition,
    post_date: date,
    folder: Path,
    theme_key: str,
    special_label: str,
    candidates: list[dict[str, Any]],
    slot_status: str,
) -> str:
    spec = THEME_LIBRARY[theme_key]
    media_files = existing_media_files(folder)
    lines = [
        f"# Post Plan - {post_date.isoformat()}",
        "",
        f"- Week folder: `{week_name}`",
        f"- Manual post time: `{slot.time}` America/Denver",
        f"- Slot role: `{slot.label}`",
        f"- Required slot: `{'yes' if slot.required else 'optional'}`",
        f"- Slot status: `{slot_status}`",
        f"- Recommended format: `{slot.format_hint}`",
        f"- Planned theme: `{spec['display_name']}`",
    ]
    if special_label:
        lines.append(f"- Week note: `{special_label}`")
    lines.extend(
        [
            "",
            "## Planning note",
            "",
        ]
    )
    if slot_status == "completed":
        lines.append("- This slot already sits in the past and has files in place. Treat this folder as the record of what was prepared, not a to-do.")
    else:
        lines.append("- This slot is still active. Keep only the approved assets in this folder by posting time.")

    lines.extend(
        [
            "",
            "## Existing files already in this folder",
            "",
        ]
    )
    if media_files:
        lines.extend(f"- {name}" for name in media_files)
    else:
        lines.append("- None yet. Use this folder to collect the final assets for this date.")

    lines.extend(
        [
            "",
            "## Archive pull candidates",
            "",
        ]
    )
    if candidates:
        lines.extend(format_asset_line(asset) for asset in candidates)
    else:
        lines.append("- No strong archive matches found. Film fresh material for this slot.")

    lines.extend(
        [
            "",
            "## What to capture this week",
            "",
        ]
    )
    lines.extend(f"- {note}" for note in spec["filming_notes"])

    lines.extend(
        [
            "",
            "## Shot list",
            "",
        ]
    )
    lines.extend(f"- {shot}" for shot in spec["shot_list"])

    lines.extend(
        [
            "",
            "## Caption direction",
            "",
            f"- {spec['caption_angle']}",
            "",
            "## Manual post checklist",
            "",
            "- Confirm the final image/video is inside this folder.",
            "- Confirm the caption still sounds dry, specific, and not influencer-generic.",
            "- If this is a reel, verify audio live in Instagram before posting.",
            "- Check cover image, alt text, and first-line hook before posting.",
            "- Move anything rejected out of the final post selection before the scheduled time.",
            "",
        ]
    )
    return "\n".join(lines)


def render_week_plan(
    week_name: str,
    week_date: date,
    special_label: str,
    slots: list[dict[str, Any]],
) -> str:
    lines = [
        f"# Weekly Plan - {week_name}",
        "",
        f"- Planning date: `{week_date.isoformat()}`",
        "- Use Saturday to review the whole week, top off any missing footage, and clean the folders before the first required post goes live.",
        "",
        "## Posting schedule",
        "",
    ]
    for slot in slots:
        required_text = "required" if slot["slot"].required else "optional"
        if slot["slot_status"] == "completed":
            required_text = f"{required_text}, completed"
        lines.append(
            f"- {slot['date'].strftime('%A %Y-%m-%d')} at `{slot['slot'].time}`: `{slot['theme_display']}` [{required_text}] -> `{slot['folder_name']}`"
        )
    if special_label:
        lines.extend(
            [
                "",
                "## Special week note",
                "",
                f"- `{special_label}` should influence the Saturday optional slot or the Wednesday anchor if the event is strong enough.",
            ]
        )

    lines.extend(
        [
            "",
            "## Weekly filming priorities",
            "",
        ]
    )
    for slot in slots:
        lines.append(f"### {slot['date'].strftime('%A')} - {slot['theme_display']}")
        lines.extend(f"- {note}" for note in slot["theme_spec"]["filming_notes"])
        lines.append("")

    lines.extend(
        [
            "## Stress-reduction rule",
            "",
            "- Saturday is for deciding and topping off, not inventing the whole week from scratch.",
            "- If one slot is weak, swap in a stronger archive pull instead of forcing a brand-new idea.",
            "- Keep the Dutch Bros arc alive whenever the week feels thin. It is repeatable on purpose.",
            "",
        ]
    )
    return "\n".join(lines).rstrip() + "\n"


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def scaffold_weekly_posts() -> dict[str, Any]:
    state = run_build()
    ctx: RepositoryContext = state["context"]
    cadence = load_cadence(ctx)
    weekly_root = (ctx.workspace_root / "All_Instagram Posts_Weekly").resolve()

    campaigns_by_name = {campaign["folder_name"]: campaign for campaign in state["weekly_campaigns"]}
    def week_sort_key(path: Path) -> tuple[str, str]:
        _, week_date_str = parse_week_folder(path.name)
        return week_date_str or "9999-99-99", path.name

    week_dirs = sorted((path for path in weekly_root.iterdir() if path.is_dir()), key=week_sort_key)
    assets = state["assets"]
    slot_rows: list[dict[str, Any]] = []

    for week_index, week_path in enumerate(week_dirs):
        _, week_date_str = parse_week_folder(week_path.name)
        if not week_date_str:
            continue
        planning_date = date.fromisoformat(week_date_str)
        special_label = extract_special_label(week_path.name)
        week_slots: list[dict[str, Any]] = []
        for slot in cadence:
            post_date = planning_date + timedelta(days=slot.offset_days)
            folder = ensure_post_folder(week_path, post_date, slot)
            existing_files = existing_media_files(folder)
            theme_key = infer_theme_from_files(existing_files, slot.slot_role) or choose_theme(slot, week_index, special_label)
            candidates = choose_candidate_assets(theme_key, assets)
            plan_markdown = render_post_plan(
                week_name=week_path.name,
                slot=slot,
                post_date=post_date,
                folder=folder,
                theme_key=theme_key,
                special_label=special_label,
                candidates=candidates,
                slot_status="completed" if existing_files and post_date < date.today() else "active",
            )
            write_text(folder / "post_plan.md", plan_markdown)

            slot_status = "completed" if existing_files and post_date < date.today() else "active"
            theme_display = THEME_LIBRARY[theme_key]["display_name"] if theme_key != "special-event" else f"Special event: {special_label}"
            if slot_status == "completed":
                theme_display = "Existing post already completed"
            week_slots.append(
                {
                    "slot": slot,
                    "date": post_date,
                    "theme_key": theme_key,
                    "theme_display": theme_display,
                    "theme_spec": THEME_LIBRARY[theme_key],
                    "folder_name": folder.name,
                    "slot_status": slot_status,
                }
            )
            slot_rows.append(
                {
                    "week_folder": week_path.name,
                    "planning_date": planning_date.isoformat(),
                    "post_date": post_date.isoformat(),
                    "post_time": slot.time,
                    "day_name": slot.day_name,
                    "required": slot.required,
                    "slot_role": slot.slot_role,
                    "slot_label": slot.label,
                    "theme_key": theme_key,
                    "theme_display": week_slots[-1]["theme_display"],
                    "local_folder_path": str(folder.relative_to(ctx.workspace_root)).replace("\\", "/"),
                    "campaign_id": campaigns_by_name.get(week_path.name, {}).get("campaign_id", ""),
                    "slot_status": slot_status,
                }
            )

        week_plan = render_week_plan(
            week_name=week_path.name,
            week_date=planning_date,
            special_label=special_label,
            slots=week_slots,
        )
        write_text(week_path / "00_week_plan.md", week_plan)
        write_text(ctx.repo_root / "content" / "weekly-plans" / f"{slugify(week_path.name)}.md", week_plan)

    manifest_rows = sorted(
        slot_rows,
        key=lambda row: (row["planning_date"], row["week_folder"], row["post_date"], row["post_time"]),
    )
    write_json(ctx.repo_root / "data" / "manifests" / "post_slots.json", manifest_rows)
    write_csv(ctx.repo_root / "content" / "weekly-plans" / "master_schedule.csv", manifest_rows)

    overview_lines = [
        "# Benji Weekly Master Schedule",
        "",
        "This file mirrors the local weekly posting folders and should stay aligned with the Saturday planning workflow.",
        "",
    ]
    current_week = ""
    for row in manifest_rows:
        if row["week_folder"] != current_week:
            current_week = row["week_folder"]
            overview_lines.extend(["", f"## {current_week}", ""])
        required_text = "required" if row["required"] else "optional"
        overview_lines.append(
            f"- {row['post_date']} at `{row['post_time']}` - {row['theme_display']} [{required_text}]"
        )
    write_text(ctx.repo_root / "content" / "weekly-plans" / "master_schedule.md", "\n".join(overview_lines).strip() + "\n")

    return {
        "week_count": len({row["week_folder"] for row in manifest_rows}),
        "slot_count": len(manifest_rows),
        "required_slot_count": sum(1 for row in manifest_rows if row["required"]),
        "optional_slot_count": sum(1 for row in manifest_rows if not row["required"]),
    }


if __name__ == "__main__":
    print(json.dumps(scaffold_weekly_posts(), indent=2))
