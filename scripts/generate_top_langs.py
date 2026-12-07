import json
import os
import urllib.request
import xml.etree.ElementTree as ET

USERNAME = os.environ.get("GITHUB_USERNAME", "aamandaps")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT_PATH = os.environ.get("OUTPUT_PATH", "img/top-langs.svg")

COLORS = {
    "Java": "#b07219",
    "Python": "#3572A5",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Shell": "#89e051",
    "C": "#555555",
    "C++": "#f34b7d",
    "C#": "#178600",
    "SQL": "#e38c00",
    "Dockerfile": "#384d54",
}


def api_get(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-top-langs-action",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def collect_languages(username: str):
    totals = {}
    page = 1
    while True:
        repos = api_get(
            f"https://api.github.com/users/{username}/repos?per_page=100&page={page}&type=owner"
        )
        if not repos:
            break
        for repo in repos:
            if repo.get("fork"):
                continue
            langs_url = repo.get("languages_url")
            if not langs_url:
                continue
            langs = api_get(langs_url)
            for lang, byte_count in langs.items():
                totals[lang] = totals.get(lang, 0) + byte_count
        if len(repos) < 100:
            break
        page += 1

    sorted_langs = sorted(totals.items(), key=lambda x: x[1], reverse=True)[:6]
    total_bytes = sum(v for _, v in sorted_langs) or 1
    return [(lang, (val / total_bytes) * 100.0) for lang, val in sorted_langs]


def build_svg(items):
    width = 360
    height = 165
    svg = ET.Element(
        "svg",
        attrib={
            "xmlns": "http://www.w3.org/2000/svg",
            "width": str(width),
            "height": str(height),
            "viewBox": f"0 0 {width} {height}",
            "role": "img",
            "aria-label": "Linguagens mais usadas",
        },
    )

    ET.SubElement(
        svg,
        "rect",
        attrib={
            "x": "0",
            "y": "0",
            "width": str(width),
            "height": str(height),
            "rx": "8",
            "fill": "#14131c",
            "stroke": "#2a2738",
            "stroke-width": "1",
        },
    )

    title_el = ET.SubElement(
        svg,
        "text",
        attrib={
            "x": "18",
            "y": "28",
            "fill": "#D8BFD8",
            "font-family": "Segoe UI, Ubuntu, Cantarell, sans-serif",
            "font-size": "14",
            "font-weight": "600",
        },
    )
    title_el.text = "Linguagens mais usadas"

    bar_x = 18
    bar_y = 42
    bar_w = width - 36
    bar_h = 8

    # Barra empilhada proporcional
    ET.SubElement(
        svg,
        "rect",
        attrib={
            "x": str(bar_x),
            "y": str(bar_y),
            "width": str(bar_w),
            "height": str(bar_h),
            "rx": "4",
            "fill": "#262335",
        },
    )

    cursor_x = float(bar_x)
    for idx, (lang, pct) in enumerate(items):
        seg_w = (pct / 100.0) * bar_w
        if seg_w <= 0:
            continue
        color = COLORS.get(lang, "#b497d6")
        ET.SubElement(
            svg,
            "rect",
            attrib={
                "x": f"{cursor_x:.2f}",
                "y": str(bar_y),
                "width": f"{seg_w:.2f}",
                "height": str(bar_h),
                "fill": color,
            },
        )
        cursor_x += seg_w

    if not items:
        empty_el = ET.SubElement(
            svg,
            "text",
            attrib={
                "x": "18",
                "y": "82",
                "fill": "#9e99b8",
                "font-family": "Segoe UI, Ubuntu, Cantarell, sans-serif",
                "font-size": "12",
            },
        )
        empty_el.text = "Sem dados públicos de linguagens no momento."
    else:
        # Legenda em duas colunas para caber com folga em 165px de altura
        col_xs = [18, 188]
        start_y = 74
        row_gap = 26
        for idx, (lang, pct) in enumerate(items):
            col = idx % 2
            row = idx // 2
            cx = col_xs[col]
            cy = start_y + row * row_gap
            color = COLORS.get(lang, "#b497d6")

            ET.SubElement(
                svg,
                "circle",
                attrib={
                    "cx": str(cx + 5),
                    "cy": str(cy - 4),
                    "r": "4.5",
                    "fill": color,
                },
            )
            label_el = ET.SubElement(
                svg,
                "text",
                attrib={
                    "x": str(cx + 16),
                    "y": str(cy),
                    "fill": "#e6e2f5",
                    "font-family": "Segoe UI, Ubuntu, Cantarell, sans-serif",
                    "font-size": "11.5",
                },
            )
            label_el.text = f"{lang} {pct:.1f}%"

    return ET.tostring(svg, encoding="unicode")


def main():
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    items = collect_languages(USERNAME)
    svg_content = build_svg(items)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg_content)


if __name__ == "__main__":
    main()