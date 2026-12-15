#!/usr/bin/env python3
"""Generate the Agent Skill for Engineering Management: The First Dirty Dozen.

Reads book.toml, src/SUMMARY.md, and every chapter Markdown file under src/ to
generate:
  - skills/eng-managers-handbook/SKILL.md (minimal index + instructions)
  - skills/eng-managers-handbook/references/<chapter>.md (section pointer maps)

Zero book prose is duplicated into the skill: reference files contain only
structural pointers (relative local src/ paths with exact line ranges, raw
GitHub URLs, and GitHub Pages anchors).

Modes:
  python3 scripts/build_skill.py                       # Update skill in place
  python3 scripts/build_skill.py --check               # Exit 1 if out of sync
  python3 scripts/build_skill.py --publish-dir DIR     # Copy skill to DIR
  python3 scripts/build_skill.py --mdbook-preprocessor # Run as mdBook hook
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SKILL_NAME = "eng-managers-handbook"
SKILL_REL_DIR = Path("skills") / SKILL_NAME
REPO_SLUG = "msanvido/eng-managers-handbook"
REPO_BRANCH = "main"
GITHUB_PAGES_ORIGIN = "https://msanvido.github.io"

# Generic H2 titles omitted from the compact one-line chapter index in SKILL.md
# when a chapter has more specific H2 sections (they still appear in the
# chapter's pointer file).
BOILERPLATE_INDEX_HEADINGS = {
    "overview",
    "highlights",
    "why this chapter exists",
    "why this matters",
    "recommended resources",
}


@dataclass
class Section:
    level: int
    title: str
    anchor: Optional[str]
    start_line: int
    end_line: int


@dataclass
class Chapter:
    part: str
    summary_title: str
    rel_path: str  # posix path relative to src/, e.g. "people/fundamentals.md"
    ref_filename: str  # filename inside references/, e.g. "people-fundamentals.md"
    total_lines: int
    sections: List[Section]


def read_book_config(root: Path) -> Tuple[str, str, str]:
    """Read book title, src dir, and site-url from book.toml (stdlib only)."""
    toml_path = root / "book.toml"
    text = toml_path.read_text(encoding="utf-8")

    def extract(key: str, default: str) -> str:
        m = re.search(rf'^\s*{re.escape(key)}\s*=\s*"([^"]*)"', text, re.MULTILINE)
        return m.group(1) if m else default

    title = extract("title", "Engineering Management: The First Dirty Dozen")
    src_dir = extract("src", "src")
    site_url = extract("site-url", "/eng-managers-handbook/")
    if not site_url.startswith("/"):
        site_url = "/" + site_url
    if not site_url.endswith("/"):
        site_url += "/"
    return title, src_dir, site_url


def slugify_heading(title: str, seen: Dict[str, int]) -> str:
    """Match mdBook / GitHub Markdown heading anchor generation."""
    # Strip basic inline markdown wrappers (code spans, links, emphasis)
    clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", title)
    clean = clean.replace("`", "")

    chars: List[str] = []
    for ch in clean.lower():
        if ch.isalnum() or ch in ("-", "_"):
            chars.append(ch)
        elif ch.isspace():
            chars.append("-")
    base = "".join(chars)

    count = seen.get(base, 0)
    seen[base] = count + 1
    return base if count == 0 else f"{base}-{count}"


def make_ref_filename(rel_path: str) -> str:
    """Map a src-relative path to a collision-free filename in references/."""
    p = Path(rel_path)
    parts = [part.lower() for part in p.with_suffix("").parts]
    if parts[-1] == "readme":
        parts[-1] = "overview"
    elif len(parts) >= 2 and parts[-1] == parts[-2]:
        parts = parts[:-1]
    return "-".join(parts) + ".md"


def parse_summary(summary_path: Path) -> List[Tuple[str, str, str]]:
    """Return ordered list of (part, title, rel_path) from src/SUMMARY.md."""
    entries: List[Tuple[str, str, str]] = []
    current_part = "Overview"
    link_re = re.compile(r"^\s*(?:[-*]\s+)?\[([^\]]+)\]\(([^)]+\.md)\)\s*$")

    for raw_line in summary_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# "):
            heading = line[2:].strip()
            if heading.lower() != "summary":
                current_part = heading
            continue
        if re.match(r"^-{3,}$", line):
            current_part = "Appendix"
            continue
        m = link_re.match(raw_line)
        if m:
            title = m.group(1).strip()
            rel_path = m.group(2).strip().lstrip("./")
            entries.append((current_part, title, rel_path))
    return entries


def trim_trailing_blank_lines(lines: List[str], start: int, end: int) -> int:
    """Trim trailing empty lines from a 1-indexed [start, end] span."""
    while end > start and not lines[end - 1].strip():
        end -= 1
    return end


def parse_chapter_sections(md_path: Path) -> Tuple[int, List[Section]]:
    """Parse real Markdown headings (ignoring fenced code blocks) and line spans."""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    total_lines = len(lines)

    raw_headings: List[Tuple[int, int, str]] = []  # (line_no, level, title)
    in_fence = False
    fence_char = ""
    fence_len = 0

    for idx, line in enumerate(lines, 1):
        m_fence = re.match(r"^\s*(`{3,}|~{3,})", line)
        if m_fence:
            token = m_fence.group(1)
            if not in_fence:
                in_fence = True
                fence_char = token[0]
                fence_len = len(token)
            elif token[0] == fence_char and len(token) >= fence_len:
                in_fence = False
                fence_char = ""
                fence_len = 0
            continue
        if in_fence:
            continue

        m_head = re.match(r"^(#{1,4})\s+(.+?)\s*#*\s*$", line)
        if m_head:
            raw_headings.append((idx, len(m_head.group(1)), m_head.group(2).strip()))

    seen_slugs: Dict[str, int] = {}
    sections: List[Section] = []

    sub_headings = [h for h in raw_headings if h[1] >= 2]
    h1_lines = {h[0] for h in raw_headings if h[1] == 1}

    # Include preamble lines if there is meaningful content before the first H2
    # (or if the file has no H2 headings at all, such as a short part overview).
    if sub_headings:
        first_sub_line = sub_headings[0][0]
        preamble_nonempty = [
            i
            for i in range(1, first_sub_line)
            if lines[i - 1].strip() and i not in h1_lines
        ]
        if preamble_nonempty:
            end_pre = trim_trailing_blank_lines(lines, 1, first_sub_line - 1)
            sections.append(
                Section(
                    level=2,
                    title="Introduction",
                    anchor=None,
                    start_line=1,
                    end_line=end_pre,
                )
            )
    elif total_lines > 0:
        end_all = trim_trailing_blank_lines(lines, 1, total_lines)
        title = raw_headings[0][2] if raw_headings else "Overview"
        sections.append(
            Section(
                level=2,
                title=title,
                anchor=None,
                start_line=1,
                end_line=end_all,
            )
        )

    for i, (line_no, level, title) in enumerate(sub_headings):
        end_line = total_lines
        for next_line, next_level, _ in sub_headings[i + 1 :]:
            if next_level <= level:
                end_line = next_line - 1
                break
        end_line = trim_trailing_blank_lines(lines, line_no, end_line)
        anchor = slugify_heading(title, seen_slugs)
        sections.append(
            Section(
                level=level,
                title=title,
                anchor=anchor,
                start_line=line_no,
                end_line=end_line,
            )
        )

    return total_lines, sections


def build_web_url(site_url: str, rel_path: str) -> str:
    """Map a src-relative markdown path to its published mdBook HTML URL."""
    p = Path(rel_path)
    if p.name.lower() == "readme.md":
        if str(p.parent) == ".":
            html_rel = ""
        else:
            html_rel = p.parent.as_posix() + "/"
    else:
        html_rel = p.with_suffix(".html").as_posix()
    return f"{GITHUB_PAGES_ORIGIN}{site_url}{html_rel}"


def build_raw_url(src_dir: str, rel_path: str) -> str:
    """Map a src-relative markdown path to its raw GitHub URL."""
    return (
        f"https://raw.githubusercontent.com/{REPO_SLUG}/"
        f"{REPO_BRANCH}/{src_dir}/{rel_path}"
    )


def render_reference_file(
    chapter: Chapter,
    src_dir: str,
    site_url: str,
) -> str:
    """Render a minimal, content-free section pointer file for one chapter."""
    repo_src_path = f"{src_dir}/{chapter.rel_path}"
    # Relative path from skills/<name>/references/<file>.md to repo root src/
    rel_to_src = f"../../../{repo_src_path}"
    raw_url = build_raw_url(src_dir, chapter.rel_path)
    web_url = build_web_url(site_url, chapter.rel_path)

    out: List[str] = [
        f"# {chapter.summary_title}",
        "",
        "<!-- Auto-generated by scripts/build_skill.py. Do not edit manually. -->",
        "",
        f"- **Part**: {chapter.part}",
        f"- **Local source**: [{repo_src_path}]({rel_to_src}) ({chapter.total_lines} lines)",
        f"- **Raw source**: {raw_url}",
        f"- **Web page**: {web_url}",
        "",
        "## Sections",
        "",
    ]

    for sec in chapter.sections:
        indent = "  " * max(0, sec.level - 2)
        span = f"L{sec.start_line}-L{sec.end_line}"
        meta = f"`{span}`, `#{sec.anchor}`" if sec.anchor else f"`{span}`"
        out.append(f"{indent}- [{sec.title}]({rel_to_src}#{span}) ({meta})")

    out.append("")
    return "\n".join(out)


def chapter_topic_cue(chapter: Chapter) -> str:
    """Build a concise one-line H2 topic list for routing in SKILL.md."""
    h2s = [s.title for s in chapter.sections if s.level == 2 and s.anchor is not None]
    filtered = [t for t in h2s if t.lower() not in BOILERPLATE_INDEX_HEADINGS]
    topics = filtered if filtered else h2s
    if not topics or topics == ["What this part covers"]:
        return "Part overview"
    return "; ".join(topics)


def render_skill_md(book_title: str, site_url: str, chapters: List[Chapter]) -> str:
    """Render the minimal top-level SKILL.md file."""
    homepage = f"{GITHUB_PAGES_ORIGIN}{site_url}"
    repo_url = f"https://github.com/{REPO_SLUG}"
    lines: List[str] = [
        "---",
        f"name: {SKILL_NAME}",
        "description: >-",
        f'  Answer engineering management questions grounded in "{book_title}" by',
        "  Marco Sanvido (a practical handbook for first-line engineering managers",
        "  at 0-50 engineer startups). Use when the user asks about engineering",
        "  management, leading teams, first 90 days, hiring, onboarding, 1:1s,",
        "  performance reviews, OKRs, leveling, compensation, PIPs, team structure,",
        "  roadmaps, project execution, engineering operations, delegation, or",
        "  managing in the AI era.",
        "license: CC0-1.0",
        "metadata:",
        "  author: Marco Sanvido",
        f"  homepage: {homepage}",
        f"  repository: {repo_url}",
        "---",
        "",
        f"# {book_title}",
        "",
        "<!-- Auto-generated by scripts/build_skill.py from src/SUMMARY.md. Do not edit manually. -->",
        "",
        "## How to use this skill",
        "",
        "Load **only** the chapter and section needed to answer the user's question:",
        "",
        "1. Pick the relevant chapter(s) from the index below and read **only** the matching pointer file under `references/`.",
        "2. Each pointer file contains no book prose — only section titles, line ranges, and source pointers.",
        "3. Load **only** the relevant section(s) from the book source:",
        "   - **Local repository**: read the exact `Lstart-Lend` line range from the `Local source` path (`src/...`).",
        "   - **Standalone skill install** (no local `src/`): fetch the chapter's `Raw source` URL and read the relevant `#anchor` section.",
        "4. Ground your answer in the handbook and cite the chapter and section (include the `Web page` URL when helpful). If a topic is outside the book, say so clearly.",
        "",
        "## Chapter Index",
        "",
    ]

    last_part: Optional[str] = None
    for ch in chapters:
        if ch.part != last_part:
            if last_part is not None:
                lines.append("")
            lines.append(f"### {ch.part}")
            last_part = ch.part
        cue = chapter_topic_cue(ch)
        lines.append(f"- [{ch.summary_title}](references/{ch.ref_filename}) — {cue}")

    lines.append("")
    return "\n".join(lines)


def build_expected_files(root: Path) -> Dict[Path, str]:
    """Compute the complete map of {relative_path_from_skill_dir: content}."""
    book_title, src_dir, site_url = read_book_config(root)
    src_root = root / src_dir
    summary_path = src_root / "SUMMARY.md"
    if not summary_path.is_file():
        raise FileNotFoundError(f"SUMMARY.md not found at {summary_path}")

    chapters: List[Chapter] = []
    for part, summary_title, rel_path in parse_summary(summary_path):
        md_path = src_root / rel_path
        if not md_path.is_file():
            raise FileNotFoundError(f"Chapter listed in SUMMARY.md not found: {md_path}")
        total_lines, sections = parse_chapter_sections(md_path)
        chapters.append(
            Chapter(
                part=part,
                summary_title=summary_title,
                rel_path=rel_path,
                ref_filename=make_ref_filename(rel_path),
                total_lines=total_lines,
                sections=sections,
            )
        )

    files: Dict[Path, str] = {
        Path("SKILL.md"): render_skill_md(book_title, site_url, chapters)
    }
    for ch in chapters:
        files[Path("references") / ch.ref_filename] = render_reference_file(
            ch, src_dir=src_dir, site_url=site_url
        )
    return files


def sync_directory(target_dir: Path, expected: Dict[Path, str], check_only: bool) -> Tuple[List[str], List[str]]:
    """Sync expected files into target_dir. Returns (changed_files, removed_files)."""
    changed: List[str] = []
    removed: List[str] = []

    for rel_path, content in sorted(expected.items()):
        dest = target_dir / rel_path
        current = dest.read_text(encoding="utf-8") if dest.is_file() else None
        if current != content:
            changed.append(rel_path.as_posix())
            if not check_only:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(content, encoding="utf-8")

    # Detect and prune stale .md files under references/
    refs_dir = target_dir / "references"
    if refs_dir.is_dir():
        expected_refs = {
            p.name for p in expected if p.parent == Path("references")
        }
        for existing in sorted(refs_dir.glob("*.md")):
            if existing.name not in expected_refs:
                removed.append(f"references/{existing.name}")
                if not check_only:
                    existing.unlink()

    return changed, removed


def run_mdbook_preprocessor(root: Path, extra_args: List[str]) -> int:
    """Act as an mdBook preprocessor that refreshes skills/ before returning book JSON."""
    if extra_args and extra_args[0] == "supports":
        return 0

    raw_input = sys.stdin.read()
    if not raw_input.strip():
        return 0
    _context, book = json.loads(raw_input)

    expected = build_expected_files(root)
    changed, removed = sync_directory(root / SKILL_REL_DIR, expected, check_only=False)
    if changed or removed:
        print(
            f"[skill] Updated {SKILL_REL_DIR}: {len(changed)} written, {len(removed)} removed",
            file=sys.stderr,
        )

    sys.stdout.write(json.dumps(book))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Build/verify the handbook Agent Skill.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root directory (default: parent of scripts/)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify committed skill files are up to date without modifying disk",
    )
    parser.add_argument(
        "--publish-dir",
        type=Path,
        default=None,
        help="Also copy the generated skill to this directory (e.g. book/skill)",
    )
    parser.add_argument(
        "--mdbook-preprocessor",
        action="store_true",
        help="Run in mdBook preprocessor mode",
    )
    args, extra = parser.parse_known_args(argv)
    root = args.root.resolve()

    if args.mdbook_preprocessor:
        return run_mdbook_preprocessor(root, extra)

    if extra:
        parser.error(f"unrecognized arguments: {' '.join(extra)}")

    expected = build_expected_files(root)
    skill_dir = root / SKILL_REL_DIR
    changed, removed = sync_directory(skill_dir, expected, check_only=args.check)

    if args.check:
        if changed or removed:
            print(f"Skill is out of date in {SKILL_REL_DIR}:", file=sys.stderr)
            for p in changed:
                print(f"  outdated: {p}", file=sys.stderr)
            for p in removed:
                print(f"  stale:    {p}", file=sys.stderr)
            print("Run `python3 scripts/build_skill.py` to update.", file=sys.stderr)
            return 1
        print(f"Skill is up to date ({len(expected)} files in {SKILL_REL_DIR}).")
        return 0

    if changed or removed:
        print(
            f"Updated {SKILL_REL_DIR}: {len(changed)} written, {len(removed)} removed "
            f"({len(expected)} total files)."
        )
    else:
        print(f"Skill already up to date ({len(expected)} files in {SKILL_REL_DIR}).")

    if args.publish_dir is not None:
        pub_dir = args.publish_dir if args.publish_dir.is_absolute() else (root / args.publish_dir)
        pub_changed, pub_removed = sync_directory(pub_dir, expected, check_only=False)
        print(
            f"Published skill to {args.publish_dir}: "
            f"{len(pub_changed)} written, {len(pub_removed)} removed."
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
