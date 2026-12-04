.. _concept_viewer:

Viewing Structures and Results
==============================

Before spending hours on a simulation, look at the structure: a misplaced
port, a wrong unit or a missing mesh line is obvious in a picture. After the
simulation, the same window shows the fields and the result plots next to
the structure. The Python interface of CSXCAD has a viewer for that,
``CSXCAD.Viewer``, and openEMS adds its field results to it.

The viewer needs VTK; with PySide6 as well it opens a window with toolbars,
a structure tree and settings, otherwise a plain VTK window. The Python
tutorials, ``openems-view`` and ``Results.Show()`` use it.
``update_openEMS.sh --python`` installs both into its ``venv`` (see
:ref:`pyinstall`); only a simulation runs without them, e.g. on a cluster.
Where the install script could not (no network, no wheels for the
platform), install them into the Python environment of CSXCAD and openEMS:

.. code-block:: console

    $ source ~/opt/openEMS/venv/bin/activate
    $ pip3 install vtk PySide6

``pip install ./openEMS/python[gui]`` does the same for an install from the
sources (``[viewer]``: vtk only).

.. figure:: images/viewer_patch.png
    :width: 60%

    The patch antenna of :ref:`the first tutorial <simple_patch_antenna>`,
    rendered by its own ``Show()`` call.

:program:`AppCSXCAD`, the C++ viewer and editor, is still built by
``update_openEMS.sh`` and opens the same XML files. ``CSXGeomPlot`` in
Octave/Matlab uses ``csxcad-view`` when it is installed, and AppCSXCAD
otherwise.

Showing a structure
-------------------

Call ``Show()`` with the structure, after the mesh is defined and before
running the simulation:

.. code-block:: python

    from CSXCAD.Viewer import Show
    Show(CSX)

It blocks until the window is closed. The Python tutorials do exactly this
when their ``show_structure`` flag is set, or when they run with the
environment variable ``SHOW_STRUCTURE=1``:

.. code-block:: console

    $ SHOW_STRUCTURE=1 python3 Simple_Patch_Antenna.py

In the window, the toolbar buttons switch views, render modes, the mesh grid
and a section plane; the key bindings are listed under *Help*. The tree on the
left shows and hides properties, and its context menu changes their colour,
opacity and render mode. These changes are made to the properties themselves,
so *File → Save XML* keeps them. Clicking on the structure selects a
property and shows its parameters in the *Info* dock; with *Select
primitives* switched on, it selects single primitives, which the tree then
lists too. The *Grid & Section* dock moves the mesh-grid planes and the
section plane, and marks the mesh lines where neighbouring cells differ too
much in size.

The view as code
----------------

Everything the window shows is a dict of keyword arguments, so a script can
bake in a view that every user gets:

.. code-block:: python

    view = dict(
        size=(0.5, 1.5),             # half the screen diagonal, width/height 1.5
        view='iso',                  # or '+x' ... '-z', 'xy', 'iso_x', ...
        render_mode='solid+edges',   # 'solid', 'edges' or 'solid+edges'
        grid=dict(planes={'z': dict(position=1.5)}, opacity=0.5),
    )
    Show(CSX, **view)

The size is relative to the screen, so the view takes the same share of a
laptop and of a 4K display; ``size=(1200, 800)`` in pixels works too, e.g.
for an exact image size. ``azimuth`` and ``elevation`` turn the camera from
the named direction, and ``focus`` fits it on a property, a primitive or a
box instead of the whole structure. Set the view interactively, then use
*File → Copy view as Python* to paste the exact view, camera and window
position included, into the script. The look of single properties is set
on the properties before showing:

.. code-block:: python

    substrate.SetColor('#2e8b57', 96)   # alpha 96: see-through
    substrate.SetRenderMode('edges')
    air.SetVisibility(False)

Images without a window
-----------------------

The viewer also renders without any display, e.g. on a server or in a
script that checks a structure:

.. code-block:: python

    from CSXCAD.Viewer import Viewer
    v = Viewer(CSX, offscreen=True, render_mode='solid+edges')
    v.Screenshot('structure.png', size=(1600, 1000))
    v.RenderViews('all_sides.png')      # all six sides and an iso view
    print(v.Describe('text'))           # properties, sizes and mesh statistics

With ``CSXCAD_VIEWER_OUTPUT=<dir>`` set, every ``Show()`` writes these images
into ``<dir>`` instead of opening a window, with the summary as JSON and each
figure as PNG and its values as JSON, so a script can be checked headless
without changing it.

From the command line, ``csxcad-view`` opens an XML file written by
``Write2XML()``, or by an openEMS simulation, which contains the structure:

.. code-block:: console

    $ csxcad-view simp_patch.xml
    $ csxcad-view simp_patch.xml --png patch.png --describe
    $ csxcad-view simp_patch.xml --png feed.png --set view=iso --set focus=port
    $ csxcad-view simp_patch.xml --export stl stl_dir

The view comes from single keys (``--set``) or a file (``--view``);
``csxcad-view --list-view-keys`` lists them, ``--print-view`` prints the
resulting view, and a wrong key, value or name is reported with the valid
ones. ``--describe`` names every tree path and setting a ``--set`` can use,
so a script, or an AI agent, can find its way through a structure without
looking at it.

VTK files, e.g. a mesh or a field exported by another program, are shown next
to the structure with ``csxcad-view --file``, ``Viewer.AddFile()`` or *File →
Add VTK file*, scaled into the drawing unit of the structure and cut by its
section plane.

Field results
-------------

The same viewer shows simulation results of openEMS: cutting planes through
field and SAR dumps, iso-surfaces and 3D far-field patterns, added as items
next to the structure:

.. code-block:: python

    from CSXCAD.Viewer import Viewer
    from openEMS.Viewer import FieldSlices, FarField

    v = Viewer(CSX)
    v.AddItem(FieldSlices(os.path.join(Sim_Path, 'Ef.h5'), planes=[('z', 1.5)], quantity='E_z'))
    v.AddItem(FarField(nf2ff_res, scale='log'))
    v.Show()

The field dumps must be HDF5 files (``file_type=1``); a far field needs
``CalcNF2FF`` on a full theta/phi grid, e.g. ``theta=np.arange(0, 181, 3)``,
``phi=np.arange(0, 361, 5)``. Selecting an item in the tree shows its
settings in the *Settings* dock: quantity, frequency or time step, planes,
linear or dB scale, colour range and map, and the layers (warp, contour
lines, arrows); each plane of a cut is a tree row of its own, to show or
hide it. Play animates frequency-domain fields over the phase, time-domain
fields over the recorded steps and far fields over frequency; the status
bar shows the value under the mouse. The settings are part of the view, so
*Copy view as Python* records them too. See :ref:`python_viewer` for the
API.

Figures next to the structure
-----------------------------

The plots of a simulation go into the same window. ``Results``
(:ref:`python_results`) describes the curves and maps to draw, and
``AddToViewer()`` adds its figures as tabs next to the 3D view:

.. code-block:: python

    from openEMS.results import Results

    res = Results(FDTD, Sim_Path)
    fig = res.AddFigure('Feed', grid=(2, 1), sharex=True)
    fig.AddCurve(res.S(1, 1), fmt='dB', label='$S_{11}$')
    fig.AddCurve(res.Zin(1), fmt='real', axes=1)
    res.AddToViewer(v)
    v.Show()

Any matplotlib figure works too, with ``v.AddFigure(fig)``. The tree lists
the figures below *Figures*, with a row per curve to show or hide it;
selecting a row brings its figure to the front and draws the curve thicker,
and clicking a tab selects its row. *Window → Windows* places the 3D view
and the figures side by side instead of as tabs (``window_mode``). While a
figure tab is in front, the toolbars and docks of the 3D view step aside
and only the figure's own toolbar remains.

A figure has settings like an item: its title, per axes the labels, ranges,
scales, grid and legend, per curve its label, colour and line. The
*Settings* dock edits them, those of the figure for a figure row and those
of the curve for a curve row. They are part of the view as well, and for a
``Results`` figure they change its description, which ``Results.Write()``
stores.

Eleven Python tutorials show their fields this way after simulating, with
their figures as tabs (switch it off with ``SHOW_FIELDS=0``): the patch
antenna its far field and the field below the patch, the bent patch the
current on it and its far field, the helix its far field, the rectangular
waveguide an animated field, the circular waveguide the time-domain field as
arrows, the notch filter the pulse below its traces, the horn its wave
fronts and far field, the conical horn its far field (and the TE11 mode of
its feed, to tick in the tree), the dipole the SAR in the phantoms and its
far field, the MRI loop coil the SAR in the body, and the sphere the shape
of its scattered field. A far-field transformation or SAR averaging that
takes a while shows its progress in the status bar meanwhile.

A finished simulation
---------------------

``Run()`` leaves the setup in the simulation path, so ``openems-view`` shows
a finished simulation again without its script: the structure, the figures
and the 3D items the script showed with them (``Results.Show()`` stores both,
the items with their settings and the view of the window), and the other
field dumps as hidden items to switch on. An item whose file is gone, e.g.
the far field after a cleanup, is left out.

.. code-block:: console

    $ openems-view /tmp/Simp_Patch
    $ openems-view /tmp/Simp_Patch --describe          # items, figures, settings
    $ openems-view /tmp/Simp_Patch --figures figures/   # the figures as PNG, their values as JSON

It takes the view options of ``csxcad-view``, so images of fields are made
from the command line too. After a run with ``--debug-PEC``
(``debug_PEC=True``) it also has the mesh edges that became metal, the item
``results/debug/PEC_dump.vtp``. Shown over the metals alone, they make
visible how the mesh snapped them: a gap between the edges is a gap in the
simulation too.

.. code-block:: console

    $ openems-view /tmp/Simp_Patch --png pec.png --set isolate=type:Metal \
          --set 'visible={"results/debug/PEC_dump.vtp": true}'

Next to each PNG, ``--figures`` writes the values of the figure as JSON
(``ViewFigure.GetData()``): its curves, lines and maps as plotted, with the
axis labels and scales, for a script or an agent to read the numbers rather
than the image.

``openems-view /tmp/Simp_Patch --run`` runs the simulation first, in a dock
of the window, and shows its field dumps and figures when it ends. A run
going on in the simulation path, e.g. one started with ``openems-run
--detach``, shows in that dock the same way, and closing the window leaves it
running; see :ref:`python_run`.

Exports
-------

``Export()`` and ``csxcad-view --export`` write each property as STL, PLY or
VTP file (in metres), the whole scene as glTF/GLB for Blender, or the current
view as SVG/PDF. See :ref:`csxcad_viewer` for the full API.
