# Engineering Management: The First Dirty Dozen

A practical handbook for first-line engineering managers at early-stage startups (0–50 engineers), by **Marco Sanvido**.

- **Read online**: https://msanvido.github.io/eng-managers-handbook/
- **Source chapters**: [`src/`](src/SUMMARY.md)
- **LLM index (`llms.txt`)**: https://msanvido.github.io/eng-managers-handbook/llms.txt

## Use it with your AI agent

The handbook ships as an open-standard [Agent Skill](https://agentskills.io) with progressive section loading: your agent reads a minimal chapter index, looks up the matching section pointer, and loads **only** the chapter/section needed instead of the entire book.

### Coding agents (Antigravity, Claude Code, Codex, Cursor, Windsurf, Grok Build)

Install globally across all your projects:

```bash
npx skills add msanvido/eng-managers-handbook -g
```

*(Omit `-g` to install only in the current project.)*

### Claude Cowork, Claude Desktop & Claude.ai

- **Marketplace install (recommended — always up to date):**
  - In **Claude Desktop / Cowork**: open **Customize → Plugins / Skills → Add Marketplace** and paste `https://github.com/msanvido/eng-managers-handbook`.
  - In **Claude Code**:
    ```text
    /plugin marketplace add msanvido/eng-managers-handbook
    /plugin install eng-managers-handbook@eng-managers-handbook
    ```
- **Direct `.zip` upload (Claude.ai / offline Cowork sandboxes):**
  1. Download [`eng-managers-handbook-skill.zip`](https://msanvido.github.io/eng-managers-handbook/skill/eng-managers-handbook-skill.zip).
  2. Upload it in **Settings → Capabilities → Skills**.

### ChatGPT (Custom GPT)

Create a live-synced Custom GPT at [chatgpt.com/gpts/editor](https://chatgpt.com/gpts/editor) (no manual re-uploads when the book updates):

1. Under **Actions → Create new action**, click **Import from URL** and paste:
   ```text
   https://msanvido.github.io/eng-managers-handbook/skill/openapi.json
   ```
   Leave Authentication set to **None**.
2. Paste these instructions into the Custom GPT's **Instructions** field:

<details>
<summary>ChatGPT Custom GPT instructions (click to expand)</summary>

```text
You are an engineering management advisor grounded in "Engineering Management: The First Dirty Dozen" by Marco Sanvido (https://msanvido.github.io/eng-managers-handbook/).

Always load only what is needed to answer the question:
1. Call getSkillIndex to find the relevant chapter(s).
2. Call getChapterSections for ONLY the matching chapter(s) to see exact sections and anchors.
3. Call getPartChapter (or getRootChapter) for ONLY the needed chapter(s).
4. Ground your answer in the handbook's advice, cite the chapter and section, and include the web link when helpful. If a topic is outside the handbook, say so clearly.
```

</details>

### Grok Bots

Create a new Grok Bot and paste this brief into its instructions/profile so it reads the live handbook on demand:

<details>
<summary>Grok Bot instructions (click to expand)</summary>

```text
You are an engineering management advisor grounded in "Engineering Management: The First Dirty Dozen" by Marco Sanvido (https://msanvido.github.io/eng-managers-handbook/).

When asked a management question, load only what is needed:
1. Fetch the minimal index at https://msanvido.github.io/eng-managers-handbook/skill/SKILL.md.
2. Fetch ONLY the matching chapter pointer file under https://msanvido.github.io/eng-managers-handbook/skill/references/<chapter>.md.
3. Fetch the chapter's Raw source URL listed in that pointer file and read ONLY the relevant section.
4. Ground your answer in the handbook, cite the chapter and section, and link to the Web page URL. If a topic is outside the handbook, say so clearly.
```

</details>

### Any web-enabled AI (`llms.txt`)

Point any assistant or research tool to the auto-generated index:

```text
https://msanvido.github.io/eng-managers-handbook/llms.txt
```

### Example prompts

- *"Using the eng-managers-handbook skill, how should I structure my first 90 days inheriting an existing team?"*
- *"What does the handbook say about handling compensation inversion?"*
- *"Review my draft PIP plan against the handbook's PIP principles."*

### How the skill stays up to date

The skill contains **zero duplicated book prose** in Git. Every `mdbook build` (and GitHub Pages deploy) runs [`scripts/build_skill.py`](scripts/build_skill.py) to regenerate [`skills/eng-managers-handbook/SKILL.md`](skills/eng-managers-handbook/SKILL.md), the per-chapter pointer files under [`skills/eng-managers-handbook/references/`](skills/eng-managers-handbook/references/), `llms.txt`, `openapi.json`, and the downloadable `.zip` bundle directly from `src/SUMMARY.md` and `src/**/*.md`.

## Building locally

Requires [mdBook](https://rust-lang.github.io/mdBook/) (`brew install mdbook`) and Python 3:

```bash
./build.sh          # Update the Agent Skill and serve locally at http://localhost:3000
mdbook build        # Build static site into ./book (also refreshes the Agent Skill)
```

## License

[CC0 1.0 Universal](LICENSE) — fork it, adapt it, and make it your own.
