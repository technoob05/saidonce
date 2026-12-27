import html
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1])
INK, SKY, SAND, PAPER = "#17324d", "#bfe6ea", "#f6d9a6", "#fffaf0"
RED, YELLOW, GREEN, BLUE, STEEL, DARK = "#e8453c", "#ffc93c", "#2fa66a", "#3d7edb", "#8fa9bd", "#5d7a91"
LINE = f'stroke="{INK}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"'


def t(x, y, size, words, fill=INK, font="Txt", weight=700, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-family="{font}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}" {extra}>{html.escape(words)}</text>')


def at(x, y, body, scale=1, turn=0):
    return f'<g transform="translate({x} {y}) rotate({turn}) scale({scale})">{body}</g>'


def slip(words, width=300, fill=PAPER, size=30):
    return (f'<g {LINE}><rect x="{-width / 2}" y="-32" width="{width}" height="64" rx="10" fill="{fill}"/></g>'
            + t(0, size * .34, size, words, anchor="middle"))


def parrot(wing=0, open_beak=True):
    return (f'<g {LINE}>'
            f'<path d="M-34 96Q-60 190 -92 236L-58 232L-44 256L-18 226Q0 170 6 110Z" fill="{BLUE}"/>'
            f'<path d="M-62 10Q-74 -92 14 -98Q84 -96 84 -26Q82 74 20 128Q-46 116 -62 10Z" fill="{RED}"/>'
            f'<g transform="rotate({wing} -20 10)"><path d="M-48 8Q0 -14 22 30Q22 92 -34 150Q-78 90 -48 8Z" fill="{YELLOW}"/>'
            f'<path d="M-62 84Q-30 96 4 84Q-8 124 -34 150Q-58 118 -62 84Z" fill="{GREEN}"/></g>'
            f'<path d="M24 -72Q82 -84 84 -26Q62 -8 34 -20Q12 -44 24 -72Z" fill="{PAPER}"/>'
            f'<path d="M72 -58Q130 -62 122 -2Q104 -22 78 -20Z" fill="{INK}"/>'
            + (f'<path d="M80 -14Q100 -10 104 8Q84 10 76 -4Z" fill="{INK}"/>' if open_beak else "")
            + f'<circle cx="50" cy="-48" r="8" fill="{INK}" stroke="none"/>'
            f'<path d="M-10 -96Q-22 -126 -44 -128M6 -100Q2 -132 -12 -142" fill="none"/></g>')


def robot(mood="lost"):
    eyes = ('<circle cx="-34" cy="-8" r="11"/><circle cx="34" cy="-8" r="11"/>' if mood == "lost"
            else '<path d="M-48 -4q14 -20 28 0M20 -4q14 -20 28 0" fill="none" stroke-width="9"/>')
    mouth = '<path d="M-16 28q16 -12 32 0" fill="none"/>' if mood == "lost" else '<path d="M-20 20q20 22 40 0" fill="none"/>'
    return (f'<g {LINE}><rect x="-70" y="78" width="140" height="120" rx="28" fill="{STEEL}"/>'
            f'<path d="M-70 110Q-112 124 -104 176M70 110Q112 124 104 176" fill="none" stroke-width="22"/>'
            f'<rect x="-104" y="-78" width="208" height="156" rx="46" fill="{STEEL}"/><rect x="-78" y="-50" width="156" height="100" rx="30" fill="{INK}"/>'
            f'<g stroke="{YELLOW}" fill="{YELLOW}" stroke-width="7">{eyes}{mouth}</g></g>')


def press(down=0):
    return (f'<g {LINE}><rect x="-130" y="150" width="260" height="46" rx="12" fill="{DARK}"/>'
            f'<path d="M-112 150V-130M112 150V-130" stroke-width="22"/><rect x="-140" y="-170" width="280" height="48" rx="14" fill="{DARK}"/>'
            f'<rect x="-18" y="-124" width="36" height="{70 + down}" fill="{STEEL}"/><rect x="-98" y="{-56 + down}" width="196" height="44" rx="10" fill="{RED}"/></g>'
            + t(0, -136, 30, "summary", PAPER, anchor="middle"))


def ground(width, height, line):
    return f'<rect width="{width}" height="{height}" fill="{SKY}"/><path d="M0 {line}H{width}V{height}H0Z" fill="{SAND}"/>'


def svg(width, height, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(label)}">{body}</svg>')


def banner():
    pile = "".join(at(200 + dx, 372 + 26 * i, f'<rect x="-84" y="-12" width="168" height="24" rx="6" fill="{PAPER}" {LINE}/>') for i, dx in enumerate((4, -6)))
    body = (ground(1280, 460, 390) + at(200, 246, press(118)) + pile
            + at(486, 226, robot("glad")) + at(660, 176, parrot(-8), 1.0)
            + f'<path d="M560 330Q640 300 690 322" fill="none" {LINE}/>'
            + at(968, 122, slip("never push to main", 380, size=38), turn=-3)
            + t(784, 292, 112, "saidonce", weight=800) + t(790, 346, 36, "What the summary drops,", weight=600)
            + t(790, 380, 36, "the parrot says again.", weight=600))
    return svg(1280, 460, "A press squeezes a chat into a summary. A parrot gives the robot back the words that were lost: never push to main", body)


def steps():
    w = 1280
    card = lambda x: f'<rect x="{x}" y="20" width="392" height="380" rx="26" fill="{PAPER}" {LINE}/>'
    body = (f'<rect width="{w}" height="420" fill="{SKY}"/>' + card(24) + card(444) + card(864)
            + at(220, 190, slip("never push to main", 320, YELLOW, 32), turn=-4) + at(220, 120, slip("fix the login page", 300, "#fff", 30), turn=2)
            + t(220, 320, 34, "1. You say it once", anchor="middle", weight=800) + t(220, 362, 26, "in the middle of a long chat", anchor="middle", weight=600)
            + at(640, 156, press(118), .58) + at(800, 236, slip("", 60, YELLOW), .7, 24) + t(640, 320, 32, "2. The chat is compacted", anchor="middle", weight=800)
            + t(640, 362, 26, "the task stays, the rule is gone", anchor="middle", weight=600)
            + at(980, 146, parrot(-8), .55) + at(1130, 106, slip("never push…", 190, YELLOW, 27), turn=-4)
            + t(1060, 320, 34, "3. The parrot repeats it", anchor="middle", weight=800) + t(1060, 362, 26, "only what the summary lost", anchor="middle", weight=600))
    return svg(w, 420, "Three steps: you say it once, the chat is compacted and the rule is lost, the hook repeats it", body)


def report():
    text = subprocess.run([sys.executable, str(HERE.parent / "saidonce.py"), "--demo"], capture_output=True, text=True, check=True).stdout
    rows = [r for r in text.strip().splitlines() if not r.startswith("Missing means")]
    y, out = 76, []
    for r in rows:
        fill = YELLOW if r.strip().startswith('"') else "#f3f7fa"
        out.append(f'<text x="28" y="{y}" font-family="Code" font-size="20" fill="{fill}">{html.escape(r).replace("  ", "&#160;&#160;")}</text>' if r.strip() else "")
        y += 30
    dots = "".join(f'<circle cx="{32 + 26 * i}" cy="28" r="8" fill="{c}"/>' for i, c in enumerate((RED, YELLOW, GREEN)))
    return svg(1080, y, "Example report with made-up data", f'<rect width="1080" height="{y}" rx="18" fill="{INK}"/>{dots}{"".join(out)}')


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, make in (("banner", banner), ("steps", steps), ("report", report)):
        (OUT / f"{name}.svg").write_text(make(), encoding="utf-8")
