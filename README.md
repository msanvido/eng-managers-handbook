# Engineering Management: The First Dirty Dozen

A practical handbook for first-line engineering managers at early-stage startups (0–50 engineers), by **Marco Sanvido**.

- **Read online**: https://msanvido.github.io/eng-managers-handbook/
- **Source chapters**: [`src/`](src/SUMMARY.md)

## Use it with your AI agent

You can connect this handbook to your AI coding agent (Claude Code, Antigravity, Codex, Cursor, or any tool that supports the [Agent Skills](https://agentskills.io) standard):

```bash
npx skills add msanvido/eng-managers-handbook
```

Once installed, ask your agent engineering management questions grounded in the handbook — for example:

- *"Using the eng-managers-handbook skill, how should I structure my first 90 days inheriting an existing team?"*
- *"What does the handbook say about handling compensation inversion?"*
- *"Review my draft PIP plan against the handbook's PIP principles."*

### How the skill works

The skill is built for progressive loading so only the chapter and section you need enter your agent's context window:

1. Your agent reads the minimal chapter index in [`skills/eng-managers-handbook/SKILL.md`](skills/eng-managers-handbook/SKILL.md) (also published at [`/skill/SKILL.md`](https://msanvido.github.io/eng-managers-handbook/skill/SKILL.md)).
2. It opens only the matching chapter pointer file under [`skills/eng-managers-handbook/references/`](skills/eng-managers-handbook/references/) — which contains no duplicated prose, only section titles, line ranges, and source pointers.
3. It loads only the relevant section directly from `src/` (in a local clone) or from the chapter's raw GitHub Markdown URL (in a standalone skill install).

The skill files are generated automatically from `src/SUMMARY.md` and `src/**/*.md` whenever the book is built (`scripts/build_skill.py`).

## Building locally

Requires [mdBook](https://rust-lang.github.io/mdBook/) (`brew install mdbook`) and Python 3:

```bash
./build.sh          # Update the Agent Skill and serve locally at http://localhost:3000
mdbook build        # Build static site into ./book (also refreshes the Agent Skill)
```

## License

[CC0 1.0 Universal](LICENSE) — fork it, adapt it, and make it your own.
