#!/usr/bin/env python3
"""Draw the mesh edges that become metal, with normal and with seamless metal.

Writes the seamless_*.svg figures next to this script for
concepts/seamless_metal.rst. The edges are those of openEMS (its PEC dump), no
simulation is run; the errors in seamless_error.svg were measured before. Needs
openEMS and vtk: python3 seamless.py
"""
import os
import tempfile
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon
from vtk import vtkXMLPolyDataReader
from vtk.util.numpy_support import vtk_to_numpy
from CSXCAD import ContinuousStructure
from openEMS import openEMS

HERE = os.path.dirname(os.path.abspath(__file__))
INK, STRAY, METAL, GRID, FACE, HELP = '#1c1c1c', '#d62f2f', '#f3c795', '#d4d4d4', '#b5b5b5', '#257de0'
plt.rcParams.update({'font.size': 11.5, 'svg.fonttype': 'path', 'svg.hashsalt': 'openEMS'})


def pec(lines, build, seamless, cyl=False):
    """the metal edges as E[direction, i, j, k], from the PEC dump of openEMS"""
    kw = {'CoordSystem': int(cyl)}
    FDTD = openEMS(SeamlessMetal=seamless, **kw)
    FDTD.SetGaussExcite(1e9, 1e9)
    FDTD.SetBoundaryCond([0]*6)
    CSX = ContinuousStructure(**kw)
    FDTD.SetCSX(CSX)
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(1e-3)
    for n, l in zip('xyz', lines):
        mesh.SetLines(n, l)
    build(CSX)
    src = CSX.AddExcitation('src', exc_type=0, exc_val=[0, 0, 1])      # openEMS asks for one, it is far away
    src.AddBox([l[1] for l in lines[:2]] + [lines[2][-2]], [l[1] for l in lines[:2]] + [lines[2][-1]])
    path = os.path.join(tempfile.mkdtemp(), 'sim')
    FDTD.Run(path, setup_only=True, debug_pec=True, verbose=0)
    reader = vtkXMLPolyDataReader()
    reader.SetFileName(os.path.join(path, 'PEC_dump.vtp'))
    reader.Update()
    poly = reader.GetOutput()
    E = np.zeros([3] + [len(l) for l in lines], bool)
    if poly.GetNumberOfPoints() == 0:
        return E
    p = vtk_to_numpy(poly.GetPoints().GetData()).astype(float)*1e3
    if cyl:
        p = np.c_[np.hypot(p[:, 0], p[:, 1]), np.arctan2(p[:, 1], p[:, 0]), p[:, 2]]
    node = np.stack([abs(p[:, [n]] - lines[n]).argmin(1) for n in range(3)], 1)
    a, b = node[vtk_to_numpy(poly.GetLines().GetData()).reshape(-1, 3)[:, 1:]].transpose(1, 0, 2)
    E[(np.argmax(a != b, axis=1), *np.minimum(a, b).T)] = True
    return E


def closed(E):
    """the faces with four metal edges F[normal, i, j, k], and the edges that belong to one"""
    F, used = np.zeros_like(E), np.zeros_like(E)
    for n in range(3):
        a, b = (n+1) % 3, (n+2) % 3
        F[n] = E[a] & np.roll(E[a], -1, b) & E[b] & np.roll(E[b], -1, a)
        used[a] |= F[n] | np.roll(F[n], 1, b)
        used[b] |= F[n] | np.roll(F[n], 1, a)
    return F, used


def xy(lines, i, j, cyl):
    u, v = lines[0][i], lines[1][j]
    return np.stack([u*np.cos(v), u*np.sin(v)] if cyl else [u, v], -1)


def draw(ax, lines, shapes, E, view, cyl=False, fill=False, wire=False):
    """the mesh, the metal as drawn, and the metal edges of the middle plane"""
    k = len(lines[2])//2
    ni, nj = len(lines[0]), len(lines[1])
    if cyl:
        fine = np.linspace(lines[1][0], lines[1][-1], 200)
        grid = [np.c_[r*np.cos(fine), r*np.sin(fine)] for r in lines[0]]
        grid += [np.outer(lines[0][[0, -1]], [np.cos(a), np.sin(a)]) for a in lines[1]]
    else:
        grid = [np.array([[x, lines[1][0]], [x, lines[1][-1]]]) for x in lines[0]]
        grid += [np.array([[lines[0][0], y], [lines[0][-1], y]]) for y in lines[1]]
    ax.add_collection(LineCollection(grid, colors=GRID, linewidths=.8, zorder=1))
    for s in shapes:
        ax.add_patch(s)
    F, used = closed(E)
    used |= wire            # a line of edges is all a thin wire needs
    if fill:        # faces in the plane
        i, j = np.nonzero(F[2][:, :, k])
        q = np.stack([xy(lines, i+a, j+b, cyl) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], 1)
        ax.add_collection(PolyCollection(q, facecolors=FACE, edgecolors='none', zorder=2.5))
    for part, color, z in ((used, INK, 3), (~used, STRAY, 4)):
        seg = []
        for n in range(2):
            i, j = np.nonzero((E & part)[n][:, :, k])
            seg.append(np.stack([xy(lines, i, j, cyl), xy(lines, i+(n == 0), j+(n == 1), cyl)], 1))
        ax.add_collection(LineCollection(np.concatenate(seg), colors=color, linewidths=2.6, zorder=z, capstyle='round'))
        if not fill:
            i, j = np.nonzero((E & part)[2][:, :, k])
            c = xy(lines, i, j, cyl)
            ax.plot(c[:, 0], c[:, 1], 'o', color=color, ms=4.6, zorder=z)
    ax.set_xlim(view[:2])
    ax.set_ylim(view[2:])
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def corners(size, center, angle):
    c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
    return np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])*np.array(size)/2 @ np.array([[c, s], [-s, c]]) + center


def box(size, center=(0, 0), angle=0, z=100):
    """a box along z: what to build in CSXCAD, and what to draw"""
    def build(CSX):
        b = CSX.AddMetal('metal').AddBox([-size[0]/2, -size[1]/2, -z], [size[0]/2, size[1]/2, z])
        b.SetCoordinateSystem(0)
        b.AddTransform('RotateAxis', 'z', angle)
        b.AddTransform('Translate', list(center) + [0])
    return build, lambda: [Polygon(corners(size, center, angle), closed=True, fc=METAL, ec=METAL, lw=1.2, zorder=2)]


def ring(r0, r1, center):
    """a rod (r0=0) or a tube along z"""
    def build(CSX):
        m = CSX.AddMetal('metal')
        a, b = [*center, -100], [*center, 100]
        m.AddCylindricalShell(a, b, (r0+r1)/2, r1-r0) if r0 else m.AddCylinder(a, b, r1)
    t = np.linspace(0, 2*np.pi, 121)
    p = np.c_[np.cos(t), np.sin(t)]
    q = np.concatenate([r1*p, r0*p[::-1]]) if r0 else r1*p
    return build, lambda: [Polygon(q + center, closed=True, fc=METAL, ec='none', zorder=2)]


LEGEND = [Patch(fc=METAL, label='metal as drawn'),
          Line2D([], [], color=INK, lw=2.6, marker='o', ms=4.6, label='closed metal wall, seen edge-on'),
          Line2D([], [], color=STRAY, lw=2.6, marker='o', ms=4.6, label='stray metal edge')]


def save(fig, name, handles=LEGEND, ncol=None, bottom=.09, **kw):
    fig.legend(handles=handles, loc='lower center', ncol=ncol or len(handles), frameon=False)
    fig.subplots_adjust(**{**dict(left=.03, right=.995, top=.93, bottom=bottom, wspace=.05, hspace=.05), **kw})
    fig.savefig(os.path.join(HERE, name), metadata={'Date': None})
    plt.close(fig)


def table(name, cases, fill=False, **kw):
    """one column per case, normal metal above, seamless metal below"""
    fig, axes = plt.subplots(2, len(cases), figsize=(11, 6.1), squeeze=False)
    for col, (title, (build, shapes), lines, view, cyl) in enumerate(cases):
        for row, seamless in enumerate((False, True)):
            ax = axes[row][col]
            draw(ax, lines, shapes(), pec(lines, build, seamless, cyl), view, cyl, fill, wire='rod thin' in title)
            if row == 0:
                ax.set_title(title, loc='left', fontsize=11.5)
            if col == 0:
                ax.set_ylabel('seamless' if seamless else 'normal', fontsize=13)
    save(fig, name, **kw)


def rule():
    """what each of the two rules looks at"""
    L = [np.arange(-1, 9.), np.arange(-1, 8.), np.arange(-3, 4.)]
    size, center, angle = (5.6, .3), (3.45, 3.0), 28
    build, shapes = box(size, center, angle)
    c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))

    def inside(p, grow=0):
        d = p - np.array(center)
        return (abs(d @ [c, s]) <= size[0]/2 + grow) & (abs(d @ [-s, c]) <= size[1]/2 + grow)
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.3))
    for ax, seamless in zip(axes, (False, True)):
        draw(ax, L, shapes(), pec(L, build, seamless), (.35, 6.65, .55, 5.45))
        ax.set_title('Seamless: is there metal between two cell centres?' if seamless else
                     'Normal: is the middle of the edge in the metal?', loc='left', fontsize=13)
        if seamless:
            i, j = np.meshgrid(np.arange(0, 7) + .5, np.arange(0, 6) + .5, indexing='ij')
            ax.plot(i, j, 'o', color=HELP, ms=4, zorder=6)
            for d in np.eye(2):
                a = np.stack([i, j], -1).reshape(-1, 2)
                hit = inside(a[:, None] + np.linspace(0, 1, 2001)[:, None]*d).any(1)
                ax.add_collection(LineCollection(np.stack([a[hit], a[hit]+d], 1), colors=HELP, linewidths=1.6, linestyles='--', zorder=5))
        else:
            for dx, dy in ((.5, 0), (0, .5)):
                p = np.stack(np.meshgrid(np.arange(0, 8) + dx, np.arange(0, 7) + dy, indexing='ij'), -1).reshape(-1, 2)
                hit = inside(p)
                ax.plot(*p[~hit].T, 'o', mfc='white', mec='#8c8c8c', ms=4.5, mew=.9, zorder=2.2)
                ax.plot(*p[hit].T, 'o', mfc=HELP, mec='white', ms=7, mew=.9, zorder=6)
    more = [Line2D([], [], color='#8c8c8c', marker='o', mfc='white', lw=0, ms=4.5, label='middle of an edge'),
            Line2D([], [], color=HELP, marker='o', lw=0, ms=7, label='in the metal'),
            Line2D([], [], color=HELP, marker='o', ms=4, lw=1.6, ls='--', label='cell centres, metal between')]
    save(fig, 'seamless_rule.svg', [h for p in zip(LEGEND, more) for h in p], ncol=3, bottom=.13, left=.005, top=.95)


def shapes():
    L = [np.arange(-1, 10.), np.arange(-1, 10.), np.arange(-3, 4.)]
    v = (.5, 7.9, .5, 7.9)
    P = [np.arange(4, 18.), np.deg2rad(np.arange(50, 131, 5.)), np.arange(-3, 4.)]
    table('seamless_thin.svg', [
        ('plate between mesh lines', box((5.4, 0), (4.2, 4.35)), L, v, False),
        ('tilted wall', box((6.6, .3), (4.2, 4.2), 25), L, v, False),
        ('tube with a thin wall', ring(2.65, 2.9, (4.2, 4.1)), L, v, False),
        ('tilted wall, cylindrical mesh', box((6.6, .3), (.1, 11.1), 25), P, (-3.6, 3.8, 7.4, 14.8), True)])
    table('seamless_solid.svg', [
        ('block on mesh lines', box((4, 3), (4, 4.5)), L, v, False),
        ('tilted block', box((4.4, 3.2), (4.2, 4.3), 25), L, v, False),
        ('round rod', ring(0, 1.5, (4.15, 4.3)), L, v, False),
        ('rod thinner than a cell', ring(0, .2, (4.3, 4.3)), L, v, False)])


def holes():
    """a sheet in the plane z=0, seen from above, cut by a material of higher priority"""
    L = [np.arange(0, 11.), np.arange(0, 11.), np.arange(-4, 5.)]

    def cut(lo, hi):
        def build(CSX):
            CSX.AddMetal('sheet').AddBox([1, 1, 0], [8, 8, 0], priority=1)
            CSX.AddMaterial('air', epsilon=1).AddBox(lo, hi, priority=5)

        def patches():
            sheet = Polygon([[1, 1], [8, 1], [8, 8], [1, 8]], closed=True, fc=METAL, ec='none', zorder=2)
            p = np.array([[lo[0], lo[1]], [hi[0], lo[1]], [hi[0], hi[1]], [lo[0], hi[1]]])
            return [sheet, Polygon(p, closed=True, fc='white', ec='none', zorder=2.1), Polygon(p, closed=True, fc='none', ec=HELP, lw=1.8, zorder=6)]
        return build, patches
    v = (.6, 8.4, .6, 8.4)
    table('seamless_holes.svg', [
        ('hole, air through the sheet', cut([3, 3, -1], [6, 6, 1]), L, v, False),
        ('hole, air only on one side', cut([3, 3, 0], [6, 6, 1]), L, v, False),
        ('slot at a cell centre', cut([4.35, -1, -1], [4.65, 9.5, 1]), L, v, False),
        ('slot at a mesh line', cut([3.85, -1, -1], [4.15, 9.5, 1]), L, v, False)], fill=True,
        handles=[LEGEND[0], Patch(fc=FACE, ec=INK, lw=2, label='closed metal faces'),
                 Line2D([], [], color=STRAY, lw=2.6, label='stray metal edge'), Patch(fc='white', ec=HELP, lw=1.8, label='air of higher priority')])


def gaps():
    """a rod in a tube, with a gap of g cells"""
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.3))
    L = [np.arange(-9, 10.)]*2 + [np.arange(-3, 4.)]
    c, r = (.13, .11), 3.3
    for ax, (g, seamless) in zip(axes, ((1.1, False), (1.1, True), (1.6, True))):
        parts = ring(0, r, c), ring(r+g, r+g+.8, c)
        E = [pec(L, build, seamless) for build, shapes in parts]
        draw(ax, L, parts[0][1]() + parts[1][1](), E[0] | E[1], (-6.4, 6.6, -6.4, 6.6))
        # the nodes that belong to both
        node = [np.any([e[n] | np.roll(e[n], 1, n) for n in range(3)], axis=0)[:, :, len(L[2])//2] for e in E]
        i, j = np.nonzero(node[0] & node[1])
        ax.plot(L[0][i], L[1][j], 'o', mfc='none', mec=HELP, ms=15, mew=2.4, zorder=7)
        ax.set_title(f"{'seamless' if seamless else 'normal'}, gap of {g} cells: {'connected' if len(i) else 'separate'}", loc='left', fontsize=11.5)
    save(fig, 'seamless_gaps.svg', LEGEND + [Line2D([], [], color=HELP, marker='o', mfc='none', ms=11, mew=2.4, lw=0, label='the two parts touch')], bottom=.09, left=.005)


def errors():
    """measured errors in percent over the cells per radius: normal, seamless"""
    data = [
        # ring down of a sphere of 10 mm cut into metal, against the exact 13.09 GHz (python/Tests/Seamless_Metal.py)
        ('spherical cavity, resonance', [5, 8, 10, 15, 20, 30],
         [-11.35, -6.59, -5.37, -3.59, -2.67, -1.77], [3.87, 2.47, 2.23, 1.17, .89, .64]),
        # monopole of 24 mm, wire radius 0.5 mm, against 2.702 GHz on a cylindrical mesh with the wire on the axis
        ('wire antenna, resonance', [1.5, 2, 2.5, 4], [-4.6, -3.3, -3.0, -1.5], [-1.2, -.5, -.8, -.35]),
        # shorted section of a coax line, radii 5 and 11.5 mm
        ('coax line, wave speed', [10, 15, 20, 30], [-3.47, -2.35, -1.73, -1.25], [-.01, -.02, -.02, -.02]),
        # the same line, from L' and C' of its cross-section on the mesh, exact 49.94 Ohm
        ('coax line, impedance', [10, 15, 20, 30], [1.28, 1.47, 1.02, .87], [-4.77, -3.51, -2.09, -1.57])]
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.7), sharey=True)
    for ax, (title, n, normal, seamless) in zip(axes, data):
        ax.axhline(0, color='#8c8c8c', lw=1)
        ax.plot(n, normal, 's-', color='#f47230', lw=2, ms=5.5, label='normal metal')
        ax.plot(n, seamless, 'o-', color='#257de0', lw=2, ms=5.5, label='seamless metal')
        ax.set_title(title, loc='left', fontsize=11.5)
        ax.set_xlabel('cells per radius')
        ax.set_xlim(0, n[-1]*1.07)
        ax.set_ylim(-12, 6)
        ax.grid(axis='y', color='#e6e6e6')
        ax.set_axisbelow(True)
        for e in ('top', 'right'):
            ax.spines[e].set_visible(False)
    axes[0].set_ylabel('error (%)')
    save(fig, 'seamless_error.svg', axes[0].get_legend_handles_labels()[0], bottom=.25, left=.075, wspace=.1, top=.91)


if __name__ == '__main__':
    rule()
    shapes()
    holes()
    gaps()
    errors()
