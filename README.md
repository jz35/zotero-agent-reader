<p align="center">
  <img src="assets/banner.svg" alt="Zotero Agent Reader" width="100%" />
</p>

<p align="center">
  <a href="https://jz35.github.io/zotero-agent-reader/">
    <img src="https://img.shields.io/badge/Live_Demo-GitHub_Pages-2563EB?logo=githubpages&logoColor=white" alt="Live Demo" />
  </a>
  <a href="https://github.com/jz35/zotero-agent-reader/actions/workflows/ci.yml">
    <img src="https://github.com/jz35/zotero-agent-reader/actions/workflows/ci.yml/badge.svg" alt="CI" />
  </a>
  <a href="https://github.com/jz35/zotero-agent-reader/releases/latest">
    <img src="https://img.shields.io/github/v/release/jz35/zotero-agent-reader?color=e5433e&label=release" alt="Release" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License" />
  </a>
  <img src="https://img.shields.io/badge/hosts-Antigravity%20%7C%20Codex-10B981" alt="Antigravity and Codex" />
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/MCP-Stdio%20JSON--RPC-111827" alt="MCP Stdio" />
</p>

<p align="center">
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a>
</p>

---

**Zotero Agent Reader** (`zotero-agent-reader`) connects **Google Antigravity** and **OpenAI Codex Desktop / CLI** directly to your local **Zotero Desktop** library for a unified research-to-experiment workflow: read original PDFs in the interactive side-pane reader, select text or crop equations/figures to ask the Agent alongside your codebase, replay multi-thread annotation discussions, and archive distilled Q&As and experiment findings into your project's `papers/` knowledge base.

## 🎬 Demo & Screenshots

> **🌐 [Try the Interactive Live Demo in Browser →](https://jz35.github.io/zotero-agent-reader/)** (pure frontend sandbox with **Antigravity / Codex Desktop** host switcher, sample PDFs, text selection & crop annotations, Markdown chat threads, and `papers/` project notes).

<p align="center">
  <img src="assets/screenshots/demo-workflow.gif" alt="Zotero Paper Reader Workflow Demo" width="100%" />
</p>

<details open>
<summary><strong>📸 High-DPI Feature Screenshots (Click to expand / collapse)</strong></summary>

| Collapsible Zotero Library Drawer + Multi-Tabs + Native Highlights | Persistent Text Selection + Context Mount & Quick Actions |
| :---: | :---: |
| <img src="assets/screenshots/reader-library-drawer.png" alt="Zotero Library Drawer and PDF Reader" width="100%" /> | <img src="assets/screenshots/reader-selection.png" alt="Persistent Text Selection and Quick Actions" width="100%" /> |

<p align="center">
  <strong>Zero-Typing Project Switcher + Right "Project Notes" Drawer (Click-to-Jump Page Anchors)</strong><br/>
  <img src="assets/screenshots/reader-project-notes.png" alt="Workspace Picker and Project Notes Drawer" width="92%" />
</p>

</details>

## ✨ Highlights

- 🤝 **Dual-Host Support: Google Antigravity & OpenAI Codex Desktop / CLI** — One shared codebase ships both Antigravity (`plugin.json` + `mcp_config.json`) and Codex (`.codex-plugin/plugin.json` + `.mcp.json` + one-command installer), rendering the same interactive PDF.js reader directly in the side pane of both hosts.
- 🔒 **100% Local & Read-Only** — Never uploads your library, never requires a Zotero Web API key, and never modifies `zotero.sqlite`.
- ⚡ **Works Whether Zotero Is Open or Closed** — Uses an `mtime`-cached, WAL-aware read-only snapshot (`zotero.sqlite` + `zotero.sqlite-wal`) so queries succeed even while Zotero Desktop holds an exclusive lock.
- 📖 **Interactive Side-Pane PDF Reader** — Renders original PDFs inside Antigravity's Auxiliary Pane or Codex Desktop's side pane via MCP Apps (`ui://`) and offline `PDF.js`, featuring a collapsible library drawer, multi-paper tabs, main/supplementary PDF switching, read-only Zotero highlight overlays, persistent text selection, and **rectangle cropping for multimodal equation/figure Q&A**.
- 💬 **Sidecar PDF Annotations & Multi-Thread Replay** — Create highlights or cropped equation anchors stored cleanly in `papers/annotations/<citekey>.json` (never touching Zotero SQLite), bind multiple Agent discussions to each highlight, and replay transcripts from both Antigravity (`transcript.jsonl`) and Codex (`~/.codex/sessions/*.jsonl`).
- 🗂️ **Project-Scoped `papers/` Knowledge Base** — Archive distilled Q&As, hyperparameters, cropped figures, and experiment reproduction records into `<workspace>/papers/<citekey>.md`, with automatic `papers/INDEX.md` and `papers/references.bib` sync and built-in click-to-jump note replay.
- 📚 **Personal + Group Libraries** — Supports **My Library**, synced **Group Libraries**, nested collections (`Parent / Child`), tags, and standalone PDF attachments.
- 🧩 **Zero Mandatory Runtime Dependencies** — Ships with a prebuilt single-file offline reader bundle; runs on Python 3.10+ standard library across Windows, macOS, and Linux with no Node.js or pip packages required at install time.

## 🏗️ Architecture & Project `papers/` Layout

```mermaid
flowchart LR
    Z["Zotero Desktop<br/>(zotero.sqlite + -wal + PDFs)"] -->|"Lock-safe RO snapshot"| M["zotero_mcp.py<br/>(MCP Server + ui:// App)"]
    M <-->|"App-Only chunked PDF stream"| R["Side-Pane Reader<br/>(Antigravity &amp; Codex Desktop)"]
    R -->|"Text Select / Formula Crop<br/>updateModelContext / sendMessage"| A["Coding Agent<br/>(Paper Q&amp;A + Code &amp; Experiments)"]
    A <-->|"Auto-link / Archive &amp; Reuse"| P["Active Project papers/<br/>INDEX.md / references.bib / &lt;citekey&gt;.md / annotations/"]
```

When you annotate a selection, click **Archive Last Q&A** in the reader, or ask the Agent to archive a discussion, the plugin maintains a clean, Git-friendly knowledge base inside your active experiment repository (unarchived temporary crops stay in plugin data storage so Git stays clean):

```text
<your-experiment-repo>/papers/
├── INDEX.md                      # Auto-maintained index of read papers, summaries & code links
├── references.bib                # Auto-synced BibTeX entries for archived papers
├── <citekey>.md                  # 3 sections: Summary & Hyperparams / Experiments / Archived Q&A
├── annotations/<citekey>.json    # Sidecar highlights, crop rects & linked Agent thread anchors
└── assets/<citekey>/*.png        # Cropped equation/figure PNGs promoted upon archiving
```

## 🚀 Quick Start

### For OpenAI Codex Desktop / CLI

Clone the repository and run the zero-dependency installer:

```bash
git clone https://github.com/jz35/zotero-agent-reader.git
cd zotero-agent-reader
python scripts/install_codex.py
```

The installer automatically backs up `~/.codex/config.toml`, registers `[mcp_servers.zotero-desktop]` (without colliding with any existing `[mcp_servers.zotero]`), installs `skills/zotero-desktop/SKILL.md`, and adds a delimited `papers/` workflow convention block to `~/.codex/AGENTS.md`. Restart or reload Codex Desktop, then ask Codex to open the reader.

To uninstall cleanly at any time:

```bash
python scripts/install_codex.py --uninstall
```

### For Google Antigravity

#### Option 1: Install via Antigravity CLI (Recommended)

```bash
agy plugin install https://github.com/jz35/zotero-agent-reader
```

#### Option 2: Manual Installation

Clone this repository directly into your global Antigravity plugins directory:

```bash
# macOS / Linux
git clone https://github.com/jz35/zotero-agent-reader.git ~/.gemini/config/plugins/zotero

# Windows (PowerShell)
git clone https://github.com/jz35/zotero-agent-reader.git "$env:USERPROFILE\.gemini\config\plugins\zotero"
```

Antigravity discovers the plugin automatically—no restart required.

### Optional: Better Per-Page PDF Extraction

The server works out of the box using Zotero's built-in `.zotero-ft-cache`, and automatically upgrades to accurate per-page PDF extraction if any of the following is available:

```bash
pip install pymupdf   # Recommended (fastest, cleanest page numbers)
# or: pip install pypdf
# or: install poppler (pdftotext)
```

> **macOS / Linux note:** If your system only provides `python3` (and not `python`), pass `--python python3` to `scripts/install_codex.py`, or change `"command": "python"` to `"command": "python3"` in [mcp_config.json](mcp_config.json).

## 🛠️ MCP Tools Reference

| Tool | Description |
| :--- | :--- |
| `zotero_open_reader` | Open the interactive **Zotero Reader** (`PDF.js` MCP App) in Antigravity or Codex Desktop's side pane, optionally jumping to `item_key`, `page`, and binding `workspace_dir`. |
| `zotero_archive_paper_note` | Archive a paper Q&A, hyperparameter takeaway, or experiment reproduction finding into `<workspace>/papers/<citekey>.md`, promoting crop PNGs to `papers/assets/`, binding annotation threads, and syncing `INDEX.md` + `references.bib`. |
| `zotero_get_project_notes` | Read archived project paper notes (`papers/INDEX.md` or a specific `<citekey>.md`) from the active workspace. |
| `zotero_status` | Verify connection, discovered data directory, Zotero version, active libraries, and item counts. |
| `zotero_list_libraries` | List **My Library**, **Group Libraries**, and RSS feeds with paper and collection counts. |
| `zotero_list_collections` | List folders and nested subcollections with full hierarchical `path` and item counts. |
| `zotero_list_items` | Browse papers filtered by library, collection (recursive by default), tag, or item type. |
| `zotero_search_items` | Ranked search across titles, authors, abstracts, venues, DOIs, arXiv IDs, tags, notes, annotations, and optional PDF full text (`search_fulltext: true`). |
| `zotero_get_item` | Retrieve complete bibliographic fields, ordered authors, notes, local attachment paths, and PDF highlights for an `item_key`. |
| `zotero_read_paper_fulltext` | Read attached PDF / HTML / text full content by `start_page`–`end_page` or filter matching pages with `search_term`. |
| `zotero_get_annotations` | Read or search PDF highlights, underlines, sticky notes, and comments across a paper, collection, or library (filterable by `query` and hex `color`). |
| `zotero_list_tags` | List tags across active items sorted by usage count. |
| `zotero_export_bibtex` | Export clean BibTeX entries for specific `item_keys` or an entire `collection`. |

## 💬 Example Prompts

Once enabled, just talk to Antigravity or Codex naturally:

- *"Open my Zotero PDF reader and bind it to this project."*
- *"List my Zotero libraries and collections, and summarize what papers I have in each folder."*
- *"Search my Zotero library (including PDF full text) for papers mentioning experience replay and compare their methods with our code."*
- *"Read pages 1–6 of paper `3TKANQM4` in Zotero and extract its main contributions and limitations."*
- *"Summarize all my yellow highlights and comments in the `Robot Memory` collection."*
- *"Export BibTeX citations for every paper in my `Weekly Papers` Zotero folder."*

## ⚙️ Configuration (Optional)

The server automatically discovers your Zotero data directory from `profiles.ini` → `prefs.js` (`extensions.zotero.dataDir`), falling back to `~/Zotero`.

If you keep `zotero.sqlite` in a non-standard folder:
- **Codex**: run `python scripts/install_codex.py --zotero-data-dir "/path/to/your/Zotero"`
- **Antigravity**: set `ZOTERO_DATA_DIR` in [mcp_config.json](mcp_config.json):

```json
{
  "mcpServers": {
    "zotero-desktop": {
      "command": "python",
      "args": ["-u", "server/zotero_mcp.py"],
      "env": {
        "ZOTERO_DATA_DIR": "/path/to/your/Zotero"
      }
    }
  }
}
```

## 🧪 Development & Testing

Run the self-contained test suite (uses synthetic SQLite and session fixtures, never touches your real Zotero or Codex data):

```bash
python -m unittest discover -s tests -v
```

Rebuild the interactive PDF reader bundle or live demo (optional, prebuilt bundle is committed):

```bash
cd ui
npm ci
npm run typecheck
npm run build        # rebuilds server/zotero_server/assets/reader.html
npm run build:demo   # rebuilds GitHub Pages demo in ui/dist-demo/
```

## 📄 License

Distributed under the [MIT License](LICENSE). Copyright © 2026 [jz35](https://github.com/jz35).
