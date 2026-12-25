#!/usr/bin/env python3
"""Simulate a horn antenna with thin walls, with normal and with seamless metal.

Writes the seamless_horn*.png/.svg figures next to this script for
concepts/seamless_metal.rst. The model is the one of the tutorial Horn_Antenna.py,
and with walls of 2 mm for comparison. Needs openEMS, h5py and
vtk (without a display: VTK_DEFAULT_OPENGL_WINDOW=vtkEGLRenderWindow). A few
minutes on a CPU, seconds on a GPU: python3 seamless_horn.py [gpu]
"""
import os
import sys
import tempfile
import h5py
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.physical_constants import C0

HERE = os.path.dirname(os.path.abspath(__file__))
UNIT = 1e-3
A, B, FEED, HORN, ANGLE = 15.8, 7.9, 30., 50., 20.     # waveguide (WR-62), its length, length and half angle of the horn
PIN, SHORT, R = 4., 4.5, .6      # feed: length of the pin, distance to the back wall, half width
FLARE, DEPTH = np.sin(np.deg2rad(ANGLE))*HORN, np.cos(np.deg2rad(ANGLE))*HORN
F0, F1, F2 = 15e9, 12e9, 18e9
FREQ = np.arange(12, 19)*1e9
THETA = np.arange(-180., 180.5, 1.)
CASES = [('thin', 'normal metal, 0.15 mm', .15, False, '#f47230', '-'),
         ('seamless', 'seamless metal, 0.15 mm', .15, True, '#257de0', '-'),
         ('thick', 'normal metal, 2 mm', 2., False, '#444444', '--')]
plt.rcParams.update({'font.size': 10, 'svg.hashsalt': 'openEMS'})


def horn(path, t, seamless, lines=None):
    """run it, return the mesh lines and the results"""
    back, pin = -FEED, -FEED + SHORT
    res, lam = C0/F2/UNIT/20, C0/F0/UNIT
    mx, my, m0 = A/2 + FLARE + lam/2 + 9*res, B/2 + FLARE + lam/2 + 9*res, lam/4 + 9*res
    front = DEPTH + lam/2 + 9*res
    FDTD = openEMS(EndCriteria=1e-4)
    FDTD.SetGaussExcite(F0, .75*(F2-F1))      # beyond the band: at the end of the excited one the far field is not exact
    FDTD.SetBoundaryCond(['PML_8']*6)
    CSX = ContinuousStructure()
    FDTD.SetCSX(CSX)
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(UNIT)
    mesh.AddLine('x', [s*v for v in (R, A/2, A/2 + FLARE, mx) for s in (-1, 1)])
    mesh.AddLine('y', [s*v for v in (B/2, B/2 + FLARE, my) for s in (-1, 1)] + [1 - B/2, PIN - B/2])
    mesh.AddLine('z', [back - m0, back, pin - R, pin + R, 0, DEPTH, front])
    if t > res if lines is None else lines:     # thick walls need a mesh line on both sides
        mesh.AddLine('x', [-A/2 - t, A/2 + t])
        mesh.AddLine('y', [-B/2 - t, B/2 + t])
        mesh.AddLine('z', back - t)
    metal = CSX.AddMetal('horn', seamless=seamless)
    a, b = A/2 + t, B/2 + t
    for s in (-1, 1):
        metal.AddBox([s*A/2, -b, back], [s*a, b, 0], priority=10)
        metal.AddBox([-a, s*B/2, back], [a, s*b, 0], priority=10)
    metal.AddBox([-a, -b, back - t], [a, b, back], priority=10)
    z = np.array([0, HORN, HORN, 0])
    for s in (-1, 1):   # the plates of the horn
        w = np.array([A/2, A/2 + FLARE, -A/2 - FLARE, -A/2])
        p = metal.AddLinPoly([z, w], 'y', -t/2, t, priority=10)
        p.AddTransform('RotateAxis', 'x', -s*ANGLE)
        p.AddTransform('Translate', [0, s*(B + t)/2, 0])
        w = np.array([b, b + FLARE, -b - FLARE, -b])
        p = metal.AddLinPoly([w, z], 'x', -t/2, t, priority=10)
        p.AddTransform('RotateAxis', 'y', s*ANGLE)
        p.AddTransform('Translate', [s*(A + t)/2, 0, 0])
    port = FDTD.AddLumpedPort(1, 50, [-R, -B/2, pin - R], [R, 1 - B/2, pin + R], 'y', 1., priority=5)
    CSX.AddMetal('pin').AddBox([-R, 1 - B/2, pin - R], [R, PIN - B/2, pin + R], priority=10)
    mesh.SmoothMeshLines('all', res, 1.4)
    nf2ff = FDTD.CreateNF2FFBox(frequency=FREQ)
    CSX.AddDump('Et', dump_type=10, dump_mode=1, file_type=1, frequency=[F0]).AddBox([0, -my, back - m0], [0, my, front])
    FDTD.Run(path, cleanup=True, debug_pec=True, engine=(sys.argv[1:] or ['fastest'])[0])

    f = np.linspace(F1, FREQ[-1], 401)
    port.CalcPort(path, f)
    ff = nf2ff.CalcNF2FF(path, FREQ, THETA, [0, 90])
    D = [20*np.log10(E/E.max() + 1e-9) + 10*np.log10(d) for E, d in zip(ff.E_norm, ff.Dmax)]
    return dict(lines=[np.array(mesh.GetLines(n)) for n in 'xyz'], f=f, s11=20*np.log10(abs(port.uf_ref/port.uf_inc)),
                Dmax=10*np.log10(ff.Dmax), cut=D[int(np.argmin(abs(FREQ - F0)))])


def metal(path, lines):
    """the closed metal faces (quads) and the edges that belong to none, from the PEC dump"""
    reader = vtk.vtkXMLPolyDataReader()
    reader.SetFileName(os.path.join(path, 'PEC_dump.vtp'))
    reader.Update()
    poly = reader.GetOutput()
    p = vtk_to_numpy(poly.GetPoints().GetData()).astype(float)/UNIT
    node = np.stack([abs(p[:, [n]] - lines[n]).argmin(1) for n in range(3)], 1)
    a, b = node[vtk_to_numpy(poly.GetLines().GetData()).reshape(-1, 3)[:, 1:]].transpose(1, 0, 2)
    E = np.zeros([3] + [len(l) for l in lines], bool)
    E[(np.argmax(a != b, axis=1), *np.minimum(a, b).T)] = True
    pos = lambda k: np.stack([lines[n][k[:, n]] for n in range(3)], 1)
    used, quads, d = np.zeros_like(E), [], np.eye(3, dtype=int)
    for n in range(3):
        u, v = (n+1) % 3, (n+2) % 3
        F = E[u] & np.roll(E[u], -1, v) & E[v] & np.roll(E[v], -1, u)
        used[u] |= F | np.roll(F, 1, v)
        used[v] |= F | np.roll(F, 1, u)
        k = np.argwhere(F)
        quads.append(np.stack([pos(k), pos(k + d[u]), pos(k + d[u] + d[v]), pos(k + d[v])], 1))
    k = np.argwhere(E & ~used)
    return np.concatenate(quads), np.stack([pos(k[:, 1:]), pos(k[:, 1:] + d[k[:, 0]])], 1)


def drawn():
    """the inner surface of the horn as quads"""
    a, b, c, s = A/2, B/2, DEPTH, FLARE
    ring = lambda x, y, z: np.array([[-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]])
    r = [ring(a, b, -FEED), ring(a, b, 0), ring(a + s, b + s, c)]
    return np.array([[p[i], p[i-1], q[i-1], q[i]] for p, q in zip(r, r[1:]) for i in range(4)] + [r[0]])


def view(quads, edges, size=(1000, 760)):
    """a picture of faces and stray edges"""
    ren = vtk.vtkRenderer()
    ren.SetBackground(1, 1, 1)
    for pts, color, width in ((quads, (.95, .72, .45), 1), (edges, (.84, .18, .18), 2)):
        if not len(pts):
            continue
        n, k = pts.shape[:2]
        data, points, cells = vtk.vtkPolyData(), vtk.vtkPoints(), vtk.vtkCellArray()
        points.SetData(numpy_to_vtk(pts.reshape(-1, 3), deep=True))
        cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0, n*k+1, k, dtype=np.int64), deep=True),
                      numpy_to_vtkIdTypeArray(np.arange(n*k, dtype=np.int64), deep=True))
        data.SetPoints(points)
        (data.SetPolys if k == 4 else data.SetLines)(cells)
        mapper, actor = vtk.vtkPolyDataMapper(), vtk.vtkActor()
        mapper.SetInputData(data)
        actor.SetMapper(mapper)
        prop = actor.GetProperty()
        prop.SetColor(*color)
        prop.SetLineWidth(width)
        if k == 4:
            prop.SetAmbient(.5)
            prop.SetDiffuse(.6)
            prop.EdgeVisibilityOn()
            prop.SetEdgeColor(.5, .33, .16)
        else:
            prop.LightingOff()
        ren.AddActor(actor)
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetMultiSamples(8)
    win.SetSize(*size)
    win.AddRenderer(ren)
    cam = ren.GetActiveCamera()
    cam.SetFocalPoint(1, -5, 3)
    cam.SetPosition(76, 47, 123)
    cam.SetViewUp(0, 1, 0)
    cam.ParallelProjectionOn()
    cam.SetParallelScale(37)
    ren.ResetCameraClippingRange()
    win.Render()
    grab = vtk.vtkWindowToImageFilter()
    grab.SetInput(win)
    grab.ReadFrontBufferOff()
    grab.Update()
    img = grab.GetOutput()
    return vtk_to_numpy(img.GetPointData().GetScalars()).reshape(size[1], size[0], -1)[::-1]


def pictures(paths, res):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.2))
    views = [('as drawn, plates of 0.15 mm', drawn(), [])]
    views += [(('normal', 'seamless')[i] + ' metal on the mesh', *metal(paths[i], res[i]['lines'])) for i in (0, 1)]
    imgs = [view(quads, edges) for _, quads, edges in views]
    row, col = (np.flatnonzero((np.min(imgs, axis=(0, 3)) < 250).any(n)) for n in (1, 0))      # cut off the white border
    for ax, img, (title, quads, edges) in zip(axes, imgs, views):
        print(title, len(quads), 'faces', len(edges), 'stray edges')
        ax.imshow(img[row[0]-8:row[-1]+8, col[0]-8:col[-1]+8])
        ax.set_title(title, fontsize=12)
        ax.axis('off')
    fig.subplots_adjust(left=0, right=1, top=.92, bottom=0, wspace=.01)
    fig.savefig(os.path.join(HERE, 'seamless_horn.png'), dpi=150, pil_kwargs={'optimize': True})


def fields(paths):
    fig, axes = plt.subplots(1, 3, figsize=(10, 2.75), sharey=True)
    for ax, path, case in zip(axes, paths, CASES):
        with h5py.File(os.path.join(path, 'Et.h5')) as f:
            y, z = f['Mesh/y'][()]/UNIT, f['Mesh/z'][()]/UNIT
            E = np.squeeze(f['FieldData/FD/f0'][()])[1].real
        # the feed is the same for all: scale by the field in the waveguide
        E = E/abs(E[np.ix_(abs(y) < 3, (z > -20) & (z < -5))]).max()
        m = ax.pcolormesh(z, y, E, vmin=-.5, vmax=.5, cmap='RdBu_r', shading='gouraud', rasterized=True)
        ax.set_aspect('equal')
        ax.set_xlim(z[9], z[-10])
        ax.set_ylim(y[9], y[-10])
        ax.set_title(case[1], fontsize=12)
        ax.set_xlabel('z (mm)')
    axes[0].set_ylabel('y (mm)')
    fig.subplots_adjust(left=.06, right=.905, top=.95, bottom=.12, wspace=.05)
    fig.colorbar(m, cax=fig.add_axes([.918, .2, .012, .66]), label='$E_y$, normalized')
    fig.savefig(os.path.join(HERE, 'seamless_horn_field.png'), dpi=140, pil_kwargs={'optimize': True})


def curves(res):
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.7))
    for (_, label, _, _, color, ls), r in zip(CASES, res):
        kw = dict(color=color, ls=ls, lw=2, label=label)
        axes[0].plot(r['f']/1e9, r['s11'], **kw)
        axes[1].plot(FREQ/1e9, r['Dmax'], marker='o', ms=4, **kw)
        axes[2].plot(THETA, r['cut'][:, 1], **kw)
    for ax, title, xl, yl in zip(axes, ('reflection at the feed', 'directivity', 'E-plane pattern at 15 GHz'), ('frequency (GHz)', 'frequency (GHz)', 'theta (deg)'), ('S11 (dB)', 'Dmax (dBi)', 'directivity (dBi)')):
        ax.set_title(title, loc='left', fontsize=11)
        ax.set_xlabel(xl)
        ax.set_ylabel(yl)
        ax.grid(color='#e6e6e6')
        ax.set_axisbelow(True)
        ax.set_xmargin(0)
        for s in ('top', 'right'):
            ax.spines[s].set_visible(False)
    axes[0].set_ylim(-35, 0)
    axes[1].set_ylim(0, 20)
    axes[2].set_ylim(-25, 20)
    axes[2].set_xticks(np.arange(-180, 181, 90))
    fig.legend(*axes[0].get_legend_handles_labels(), loc='lower center', ncol=3, frameon=False)
    fig.subplots_adjust(left=.065, right=.98, top=.92, bottom=.23, wspace=.3)
    fig.savefig(os.path.join(HERE, 'seamless_horn_result.svg'), metadata={'Date': None})


if __name__ == '__main__':
    tmp = tempfile.mkdtemp()
    paths = [os.path.join(tmp, c[0]) for c in CASES]
    res = [horn(p, c[2], c[3]) for p, c in zip(paths, CASES)]
    for c, r in zip(CASES, res):
        print(c[1], ': directivity at 15 GHz %.1f dBi, max. S11 %.1f dB' % (r['Dmax'][list(FREQ).index(F0)], r['s11'].max()))
    pictures(paths, res)
    fields(paths)
    curves(res)
