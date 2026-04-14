"""Build gallery HTML from vault contents."""

import os
import json
from pathlib import Path

VAULT = Path(r"F:\dump\Pictures\vault")

def main():
    images = []
    for root, dirs, files in os.walk(str(VAULT)):
        if any(skip in root for skip in ["index", "fonts", "__pycache__"]):
            continue
        for f in sorted(files):
            lower = f.lower()
            if not any(lower.endswith(ext) for ext in [".jpg", ".jpeg", ".png", ".webp", ".gif"]):
                continue
            full = os.path.join(root, f)
            rel = os.path.relpath(full, str(VAULT)).replace(os.sep, "/")
            size = os.path.getsize(full)
            parts = rel.split("/")
            cat = parts[0] if len(parts) > 1 else ""
            sub = "/".join(parts[1:-1]) if len(parts) > 2 else ""
            if size > 1048576:
                size_str = f"{size/1048576:.1f} MB"
            else:
                size_str = f"{size//1024} KB"
            images.append({"path": rel, "size": size_str, "cat": cat, "sub": sub})

    # Build filter labels from sub paths
    subs = sorted(set(f"{i['cat']}/{i['sub']}" if i['sub'] else i['cat'] for i in images))

    js_images = json.dumps(images, indent=0)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Zettel Vault Gallery</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ background: #1a1a2e; color: #e0e0e0; font-family: 'Courier New', monospace; padding: 20px; }}
h1 {{ text-align: center; margin-bottom: 10px; font-size: 1.4em; color: #c4c4c4; }}
.stats {{ text-align: center; margin-bottom: 20px; color: #888; font-size: 0.85em; }}
.filters {{ display: flex; flex-wrap: wrap; justify-content: center; gap: 6px; margin-bottom: 24px; }}
.filters button {{
  background: #16213e; border: 1px solid #444; color: #ccc; padding: 5px 12px;
  cursor: pointer; font-family: inherit; font-size: 0.78em; border-radius: 3px;
}}
.filters button.active {{ background: #0f3460; border-color: #888; color: #fff; }}
.filters button:hover {{ border-color: #aaa; }}
.grid {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 14px;
}}
.card {{
  background: #f5f5f0;
  border-radius: 4px;
  overflow: hidden;
  cursor: pointer;
  transition: transform 0.15s;
}}
.card:hover {{ transform: scale(1.02); }}
.card img {{
  width: 100%;
  height: 240px;
  object-fit: contain;
  background: #fff;
  display: block;
}}
.card .info {{
  padding: 6px 8px;
  background: #222;
  color: #aaa;
  font-size: 0.72em;
  display: flex;
  justify-content: space-between;
}}
.card .info .path {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 72%; }}
.card .info .size {{ color: #666; }}
.overlay {{
  display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%;
  background: rgba(0,0,0,0.92); z-index: 100; justify-content: center; align-items: center;
  cursor: zoom-out;
}}
.overlay.active {{ display: flex; }}
.overlay img {{ max-width: 95vw; max-height: 95vh; object-fit: contain; }}
.overlay .caption {{
  position: fixed; bottom: 16px; left: 0; right: 0; text-align: center;
  color: #999; font-size: 0.8em;
}}
</style>
</head>
<body>
<h1>Zettel Vault Gallery</h1>
<div class="stats" id="stats"></div>
<div class="filters" id="filters"></div>
<div class="grid" id="grid"></div>
<div class="overlay" id="overlay" onclick="closeOverlay()">
  <img id="overlayImg" src="">
  <div class="caption" id="overlayCaption"></div>
</div>

<script>
const images = {js_images};

const getLabel = i => i.sub ? i.cat + '/' + i.sub : i.cat;
const labels = [...new Set(images.map(getLabel))].sort();

const filtersEl = document.getElementById('filters');
const allBtn = document.createElement('button');
allBtn.textContent = 'All (' + images.length + ')';
allBtn.className = 'active';
allBtn.onclick = () => filterBy(null);
filtersEl.appendChild(allBtn);

labels.forEach(label => {{
  const count = images.filter(i => getLabel(i) === label).length;
  const btn = document.createElement('button');
  btn.textContent = label.split('/').pop() + ' (' + count + ')';
  btn.title = label;
  btn.onclick = () => filterBy(label);
  btn.dataset.label = label;
  filtersEl.appendChild(btn);
}});

document.getElementById('stats').textContent =
  images.length + ' references across ' + labels.length + ' categories';

function filterBy(label) {{
  document.querySelectorAll('.filters button').forEach(b => b.classList.remove('active'));
  if (!label) {{
    filtersEl.children[0].classList.add('active');
    renderGrid(images);
  }} else {{
    document.querySelector('[data-label="' + label + '"]').classList.add('active');
    renderGrid(images.filter(i => getLabel(i) === label));
  }}
}}

function renderGrid(items) {{
  const grid = document.getElementById('grid');
  grid.innerHTML = '';
  items.forEach(img => {{
    const card = document.createElement('div');
    card.className = 'card';
    card.onclick = () => openOverlay(img);
    const name = img.path.split('/').pop();
    const label = img.sub ? img.sub : img.cat;
    card.innerHTML =
      '<img loading="lazy" src="' + img.path + '" alt="' + name + '">' +
      '<div class="info">' +
      '<span class="path" title="' + img.path + '">' + label + '/' + name + '</span>' +
      '<span class="size">' + img.size + '</span></div>';
    grid.appendChild(card);
  }});
}}

function openOverlay(img) {{
  document.getElementById('overlayImg').src = img.path;
  document.getElementById('overlayCaption').textContent = img.path + ' — ' + img.size;
  document.getElementById('overlay').classList.add('active');
}}
function closeOverlay() {{
  document.getElementById('overlay').classList.remove('active');
}}
document.addEventListener('keydown', e => {{ if (e.key === 'Escape') closeOverlay(); }});

renderGrid(images);
</script>
</body>
</html>"""

    out = VAULT / "_gallery.html"
    out.write_text(html, encoding="utf-8")
    print(f"Gallery written: {out} ({len(images)} images, {len(subs)} categories)")


if __name__ == "__main__":
    main()
