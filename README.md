## ✨ Snippetify

Turn boring files into cute, shareable images. Pick a folder, choose a vibe, click “Make Images ✨”. Done.

### Install

```bash
pip install -r requirements.txt
```

### Use it your way

- GUI: `python snippetify.py --gui` then pick your folder and theme
- CLI: `python snippetify.py <root> [--out snippets] [--theme monokai] [--no-lines] [--font-name NAME] [--font-size N] [--line-fg #888888] [--line-bg #111111] [--image-pad 20]`

### Cute examples (different vibes)

1) Dark neon (monokai)
```bash
python snippetify.py . --out snippets-neon --theme monokai
```

2) Sweet pastel (pastie)
```bash
python snippetify.py . --out snippets-pastel --theme pastie --font-size 16 --image-pad 24
```

3) Ice blue minimal (friendly-contrast)
```bash
python snippetify.py . --out snippets-ice --theme friendly --line-fg "#66e3ff" --line-bg "#0b0b12"
```

Bundled example files:

- `examples/sample.py`
- `examples/hello.txt`

Render the bundled examples with the same three vibes:

```bash
python snippetify.py examples --out examples/snippets-neon --theme monokai
python snippetify.py examples --out examples/snippets-pastel --theme pastie --font-size 16 --image-pad 24
python snippetify.py examples --out examples/snippets-ice --theme friendly --line-fg "#66e3ff" --line-bg "#0b0b12"
```

### What it does

- Walks a folder, skips obvious binaries, and renders text/code to PNG using Pygments
- Optional line numbers, font tweaks, and padding
- Works on Windows/macOS/Linux (GUI requires Tk)

### Tips

- Theme aliases: `abyss`/`abbys` map to `monokai`
- If a font fails, Snippetify tries common monospaced fonts automatically

