# Engineering Managers Handbook - Assistant Guide

## Build Commands
- `./build.sh` or `mdbook serve --open` - Build and serve the mdBook site locally
- `mdbook build` - Build static HTML output into `./book`
- Site is available at http://localhost:3000

## Project Structure
- `book.toml` - mdBook configuration
- `src/SUMMARY.md` - Book table of contents and chapter order
- `src/` - Markdown chapters and assets (`foundations/`, `people/`, `delivery/`, `references.md`, `image.webp`)
- `theme/` - Custom CSS (`custom.css`) and Mermaid renderer (`mermaid-init.js`)

## Content Guidelines
- Use standard CommonMark Markdown syntax (no Jekyll front matter or Liquid tags)
- Use `<div class="callout callout-note|warning|important|highlight">` for callouts and chapter highlights
- Include ` ```mermaid ` code blocks when diagrams are helpful

## Workflow
- Edit `.md` files under `src/` directly
- Preview changes locally using `mdbook serve --open`
- Deployed via GitHub Pages (`.github/workflows/mdbook-gh-pages.yml`)
