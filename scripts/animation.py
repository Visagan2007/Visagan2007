"""Self-contained CSS and SVG components for the profile builder."""
from html import escape
from math import cos, sin, tau
import re

INK, SNOW, ICE = "#101822", "#f7fbff", "#91ceff"


def still_image(svg, reduce_rule):
    """Strip only CSS motion, keeping the static shapes and snake cell colors."""
    def strip_motion(match):
        css = match[0].replace(reduce_rule, "")
        css = css.replace("@media (prefers-reduced-motion: reduce){.s,.u{display:none}}",
                          ".s,.u{display:none}")
        css = re.sub(r"@keyframes [\w-]+\s*\{(?:[^{}]|\{[^{}]*\})*\}", "", css)
        css = re.sub(r'animation(?:-[\w-]+)?:[^;}"]*;?', "", css)
        css = re.sub(r'\.[\w-]+\{\}|--(?:delay|phase|distance|shift|count):[^;"]+;?', "", css)
        return re.sub(r"\n+", "\n", css) if css != ' style=""' else ""

    return re.sub(r'<style>.*?</style>| style="[^"]*"', strip_motion, svg, flags=re.S)


def path_loop(name, frames, seconds, attributes=""):
    """Use identical SVG commands at each sample so the browser can interpolate."""
    keys = "".join(f'{100*i/len(frames):g}%{{d:path("{d}")}}' for i, d in enumerate(frames))
    css = f"@keyframes {name}{{{keys}}}\n"
    svg = (f'<path d="{frames[0]}" {attributes} '
           f'style="animation:{name} {seconds}s linear infinite"/>\n')
    return svg, css


def crystal(accent):
    """Project a faceted V with a raised bevel and a recessed back plate."""
    outline = [(-119, -85), (-44, -85), (0, 10), (44, -85), (119, -85),
               (16, 98), (-16, 98)]
    vertices = ([(x, y, 6) for x, y in outline] +
                [(-65, -62, 37), (65, -62, 37), (0, 75, 34)] +
                [(x, y, -24) for x, y in outline])

    def project(t):
        yaw = .54 * sin(t)
        pitch = .20 * cos(t)
        points = []
        for x, y, z in vertices:
            x, z = x*cos(yaw) + z*sin(yaw), z*cos(yaw) - x*sin(yaw)
            y, z = y*cos(pitch) - z*sin(pitch), z*cos(pitch) + y*sin(pitch)
            scale = 670 / (670 - z)
            points.append(f"{x*scale:.1f} {y*scale:.1f}")
        return points

    frames = [project(tau*i/16) for i in range(16)]
    faces = []
    for i in range(7):
        j = (i+1) % 7
        faces.append(((i, j, j+10, i+10), "url(#depth)", .96))
    faces += [
        ((0, 1, 2, 3, 4, 5, 6), INK, .87),
        ((0, 1, 7), SNOW, .98),
        ((0, 7, 6), "url(#facet)", 1),
        ((1, 2, 7), accent, .64),
        ((7, 2, 9, 6), "url(#depth)", .92),
        ((2, 3, 8), "url(#facet)", 1),
        ((3, 4, 8), SNOW, .91),
        ((4, 5, 8), "url(#depth)", 1),
        ((2, 8, 9), ICE, .91),
        ((8, 5, 9), "url(#facet)", .96),
        ((6, 9, 5), SNOW, .88),
    ]
    # The shared ridge runs from the centre notch to the bottom bevel.
    body = f'<g class="crystal" stroke="{SNOW}" stroke-width="1.3" stroke-linejoin="round">'
    css = ""
    for i, (face, fill, alpha) in enumerate(faces):
        paths = ["M" + "L".join(points[v] for v in face) + "Z" for points in frames]
        part, keys = path_loop(f"face{i}", paths, 8,
                               f'fill="{fill}" fill-opacity="{alpha}" stroke-opacity=".77"')
        body += part
        css += keys
    return body + "</g>", css


def ribbon():
    lines = '<g fill="none" stroke="url(#silk)" stroke-width="1.4" opacity=".56">'
    css = ""
    for i in range(26):
        paths = []
        f = i / 25
        for j in range(8):
            t = tau*j/8 + f*2.2
            paths.append(f"M452 {340+i}C670 {295+68*cos(t):.0f} 723 {20+285*f+87*sin(t):.0f} "
                         f"921 {161+80*f+40*cos(t):.0f}S1150 {280-250*f+92*sin(t):.0f} "
                         f"1300 {50+127*f+95*cos(t):.0f}")
        part, keys = path_loop(f"wave{i}", paths, 8)
        lines += part
        css += keys
    return lines + "</g>", css


def light_trail(shape, color, seconds, delay, strength=1):
    """Draw a tapered tail on a closed path. All segments share the same head."""
    result = f'<g fill="none" stroke-linecap="round" opacity="{strength}">'
    for length, width, alpha in [(153, 1.5, .22), (92, 2, .35), (45, 2.5, .57),
                                 (20, 3, .8), (2, 4.5, 1)]:
        result += (f'<{shape} pathLength="1000" stroke="{color}" stroke-opacity="{alpha}" '
                   f'stroke-width="{width}" stroke-dasharray="{length} {1000-length}" '
                   f'style="animation:trace {seconds}s linear {delay}s infinite"/>')
    return result + "</g>"


TRACE = "@keyframes trace{to{stroke-dashoffset:1000}}"


def orbit(accent, ink, front):
    # Separate semicircles let the satellite disappear behind the glass.
    half = "near" if front else "far"
    clip = f'<clipPath id="{half}"><rect x="-250" y="{0 if front else -150}" width="500" height="150"/></clipPath>'
    path = 'ellipse rx="219" ry="74"'
    tail = light_trail(path, accent, 8, -3.25)
    return f"""<g transform="rotate(-17)">{clip}<g clip-path="url(#{half})">
<{path} fill="none" stroke="{ink}" stroke-width="1.5" opacity="{.48 if front else .24}"/>
{tail}
<g fill="none" stroke-linecap="round" stroke-dasharray=".1 999.9">
<{path} pathLength="1000" class="head" stroke="{ICE}" stroke-width="34" opacity=".17"/>
<{path} pathLength="1000" class="head" stroke="{ICE}" stroke-width="20" opacity=".6"/>
<{path} pathLength="1000" class="head" stroke="{accent}" stroke-width="14"/>
<{path} pathLength="1000" class="head" stroke="{SNOW}" stroke-width="10"/>
</g></g></g>"""


def sky(accent, ink):
    waves, wave_css = ribbon()
    jewel, jewel_css = crystal(accent)
    art = f"""{waves}<g transform="translate(938 148)">
<ellipse rx="185" ry="96" transform="rotate(14)" fill="none" stroke="{ink}" opacity=".23"/>
{orbit(accent, ink, False)}{jewel}{orbit(accent, ink, True)}</g>"""
    for i, (x, y, r) in enumerate([(749, 72, 11), (1110, 197, 14), (692, 198, 6),
                                   (1081, 49, 6), (842, 247, 8), (1161, 125, 6)]):
        art += (f'<g transform="translate({x} {y}) scale({r/10})">'
                f'<path fill="{ink}" style="animation:glint 8s ease-in-out -{1.3*i:.1f}s infinite" '
                'd="M0-12Q1-1 10 0Q1 1 0 12Q-1 1-10 0Q-1-1 0-12Z"/></g>')
    css = TRACE + wave_css + jewel_css + """
.crystal{animation:lift 8s ease-in-out infinite}
.head{animation:trace 8s linear -3.25s infinite}
@keyframes lift{0%,100%{transform:translateY(5px)}50%{transform:translateY(-10px)}}
@keyframes glint{0%,100%{opacity:.55;transform:scale(.72)}
  22%{opacity:1;transform:rotate(30deg) scale(1.2)}
  53%{opacity:.28;transform:rotate(75deg) scale(.52)}}"""
    return art, css


def rotating_cube():
    """The cube has fourfold symmetry, so one quarter turn closes the loop."""
    frames = []
    for j in range(13):
        angle = tau * j / 48
        ring = [(7.6*cos(angle+k*tau/4) - 7.6*sin(angle+k*tau/4),
                 3.7*sin(angle+k*tau/4) + 3.7*cos(angle+k*tau/4)) for k in range(4)]
        # Start with the front corner at the bottom of the top face.
        def vertex(k, height):
            x, y = ring[k]
            return f"{12+x:.2f} {height+y:.2f}"

        frames.append("M" + "L".join(vertex(k, 7) for k in range(4)) +
                      "ZM" + "L".join([vertex(1, 7), vertex(1, 17), vertex(0, 17),
                                       vertex(3, 17), vertex(3, 7)]) +
                      "M" + vertex(0, 7) + "L" + vertex(0, 17))
    keys = "".join(f'{100*i/12:g}%{{d:path("{d}")}}' for i, d in enumerate(frames))
    return f'<path d="{frames[6]}" class="cube"/>', (
        '.cube{animation:turn 5s linear -2.5s infinite}@keyframes turn{' + keys + '}')


def badge(symbol, accent, fallback):
    """Keep the action in the icon tile so headings and summaries stay still."""
    if symbol == "cube":
        graphic, css = rotating_cube()
    elif symbol == "hostel":
        graphic = '<path d="M2 21h20M5 21V4q0-2 2-2h10q2 0 2 2v17M10 21v-6h4v6"/>'
        for i, (x, y) in enumerate([(8, 6), (13, 10), (8, 10), (13, 6)]):
            graphic += (f'<rect x="{x}" y="{y}" width="3" height="3" rx=".55" '
                        f'stroke="none" fill="{accent}" style="animation:window 7s '
                        f'ease-in-out -{i*1.75}s infinite"/>')
        css = "@keyframes window{0%,100%{opacity:.18}25%,62%{opacity:1}}"
    elif symbol == "scan":
        graphic = (f'<path d="{fallback}"/><g class="reader">'
                   f'<path d="M1 3H22" stroke="{accent}" stroke-width="4.5" opacity=".26"/>'
                   f'<path d="M1 3H22" stroke="{accent}" stroke-width="1.4"/></g>')
        css = """.reader{animation:read 6s ease-in-out infinite;opacity:0}
@keyframes read{0%,72%,100%{opacity:0}10%,54%{opacity:1}64%,72%{transform:translateY(18px)}}"""
    elif symbol == "mountain":
        graphic = ('<path d="M2 20 10 5l5 9 3-5 5 11ZM7 11l3 2 3-2"/>'
                   '<circle class="sun" cx="18" cy="4" r="2.1"/>')
        css = """.sun{animation:rise 8s ease-in-out infinite}
@keyframes rise{0%,100%{transform:translate(-5px,4px);opacity:0}
25%,70%{opacity:1}45%{transform:translate(-1px,-1px)}85%{transform:translate(3px,5px);opacity:0}}"""
    elif symbol == "lock":
        graphic = ('<path class="shackle" d="M7 10V7a5 5 0 0 1 10 0v3"/>'
                   '<path d="M6 10h12q2 0 2 2v7q0 2-2 2H6q-2 0-2-2v-7q0-2 2-2M12 14v3"/>')
        css = """.shackle{transform-origin:7px 10px;animation:open 7s ease-in-out infinite}
@keyframes open{10%,68%{transform:none}27%,50%{transform:rotate(-22deg)}}"""
    else:
        graphic, css = f'<path d="{fallback}"/>', ""
    return (f'<g transform="translate(31 30)" stroke="{accent}" stroke-width="1.8" '
            f'fill="none" stroke-linecap="round" stroke-linejoin="round">{graphic}</g>', css)


def typewriter(lines, color, accent):
    """Reveal one fixed-width character per step. Keep a static first line without CSS."""
    body = ""
    for i, line in enumerate(lines):
        length = len(line)
        width = length * 10
        x = (324 - width) // 2 + 11
        body += f"""<g transform="translate({x} 0)">
<g class="phrase" opacity="{1 if i == 0 else 0}" style="--delay:{-1.15-((3-i)%3)*3.3:.2f}s;--count:{length};--shift:-{width}px">
<path d="M-26 15l7 7-7 7m10 0h8" stroke="{accent}" fill="none" stroke-width="2" stroke-linecap="round"/>
<clipPath id="reveal{i}"><rect class="typing" x="0" y="6" width="{width}" height="32"/></clipPath>
<text x="0" y="28" fill="{color}" font-size="17" font-weight="600" textLength="{width}"
 lengthAdjust="spacingAndGlyphs" clip-path="url(#reveal{i})"
 style="font-family:Consolas,'Liberation Mono',monospace">{escape(line)}</text>
<rect x="{width+2}" y="13" width="2" height="19" class="typing" fill="{accent}"/>
</g></g>"""
    css = """
.phrase{animation:phrase 9.9s ease-in-out var(--delay) infinite}
.typing{animation:type 9.9s steps(var(--count),end) var(--delay) infinite}
@keyframes type{0%{transform:translateX(var(--shift))}11%,100%{transform:translateX(0)}}
@keyframes phrase{0%,29%{opacity:1;transform:none}33.33%{opacity:0;transform:translateY(-6px)}
34%,100%{opacity:0;transform:none}}"""
    return body, css


def reflection(index):
    return (f'<path d="M-86 0h60l-24 60h-60Z" fill="url(#gleam)" '
            f'style="animation:glide 8s ease-in-out -{(8-index*.46)%8:.2f}s infinite"/>')


GLIDE = """@keyframes glide{0%{transform:none}25%,100%{transform:translateX(290px)}}"""

