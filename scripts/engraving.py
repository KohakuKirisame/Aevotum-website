"""Draw the protocol's two interlocked signing rings as a static SVG engraving."""
import math
import random

TAU = math.tau


def rotate(p):
    x, y, z = p
    a, b = -.48, -.35
    y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
    return (x * math.cos(b) - y * math.sin(b), x * math.sin(b) + y * math.cos(b), z)


def center(t):
    r = 1.64 + .71 * math.cos(3 * t)
    return (r * math.cos(2 * t), r * math.sin(2 * t), 1.12 * math.sin(3 * t))


def unit(v):
    magnitude = math.sqrt(sum(x * x for x in v))
    return tuple(x / magnitude for x in v)


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def point(t, u):
    c = center(t)
    tangent = unit(tuple(b-a for a,b in zip(center(t-.001), center(t+.001))))
    side = unit(cross(tangent, (0,0,1)))
    up = cross(tangent,side)
    n = tuple(math.cos(u)*a+math.sin(u)*b for a,b in zip(side,up))
    x,y,z = rotate(tuple(a+.34*b for a,b in zip(c,n)))
    return (382+x*111, 300-y*105, z), rotate(n)


def path(points, close=False):
    return "M" + " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in points) + ("Z" if close else "")


def traces():
    """Two highlights follow curved surface lines on the front of the engraving."""
    tracks = []
    for start, stop, angle in ((.22, 1.10, 1.45), (3.77, 4.65, 1.87)):
        points = [point(start + (stop-start)*i/70, angle)[0] for i in range(71)]
        tracks.append(f'<path d="{path(points)}" pathLength="1"/>')
    return '<svg class="engraving-traces" viewBox="0 0 760 600" aria-hidden="true">' + ''.join(tracks) + '</svg>'


def colour(t, normal, z):
    # Rose-gold on one turn, pale brass on the other. Light the convex surface.
    mix = .5+.5*math.sin(1.0*t+.7)
    base = (225+24*mix, 115+87*mix, 160-25*mix)
    light = max(0, -.28*normal[0]+.68*normal[1]+.67*normal[2])
    intensity = .19+.72*light+.07*z
    return tuple(max(0,min(255,round(v*intensity))) for v in base)


def render():
    around, across = 190, 25
    vertices = [[point(TAU*i/around, TAU*j/across) for j in range(across)] for i in range(around)]
    facets = []
    for i in range(around):
        for j in range(across):
            corners = [vertices[a%around][b%across] for a,b in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]]
            p = [a for a,_ in corners]
            n = unit(tuple(sum(v[1][k] for v in corners) for k in range(3)))
            if n[2] < -.08:
                continue
            z = sum(v[2] for v in p)/4
            rgb = colour(TAU*(i+.5)/around,n,z)
            ink = '#%02x%02x%02x' % tuple(round(c*.57) for c in rgb)
            bright = '#%02x%02x%02x' % tuple(min(255,round(x*1.22+33)) for x in rgb)
            face = f'<path d="{path(p,True)}" fill="{ink}" stroke="{ink}" stroke-width=".58"/>'
            ribs = f'<path d="{path([p[0],p[3]])}" fill="none" stroke="{bright}" stroke-width="1.08"/>'
            seam = f'<path d="{path([p[0],p[1]])}" fill="none" stroke="#291d22" opacity=".58" stroke-width=".65"/>'
            facets.append((z,face+ribs+seam))
    rng = random.Random(729)
    stars=[]
    for _ in range(115):
        x,y=rng.uniform(14,746),rng.uniform(14,582)
        stars.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rng.uniform(.4,1.15):.2f}" fill="#f1d5aa" opacity="{rng.uniform(.13,.5):.2f}"/>')
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 600"><defs><radialGradient id="halo"><stop stop-color="#bf825b" stop-opacity=".12"/><stop offset="1" stop-color="#bb7987" stop-opacity="0"/></radialGradient></defs><ellipse cx="382" cy="301" rx="335" ry="265" fill="url(#halo)"/>'+''.join(stars)+''.join(s for _,s in sorted(facets, key=lambda a:a[0]))+'</svg>'
