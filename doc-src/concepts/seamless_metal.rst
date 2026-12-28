.. _concept_seamless_metal:

Normal and Seamless Metal
=========================

A simulation does not see the shapes of a model, it sees the edges of the mesh.
Metal is a set of mesh edges on which the electric field is zero. openEMS has two
rules to find these edges:

* **Normal metal**, the default: an edge is metal if its *middle* lies in the
  metal.
* **Seamless metal**, an option: the surface of the metal moves to the nearest
  *faces* of the mesh, and stays closed.

For metal drawn on the mesh lines both give the same. The difference is in metal
that is tilted, curved or thin:

.. figure:: images/seamless_horn.png
   :width: 100%

   A horn antenna made of plates 0.15 mm thick, on a mesh of 0.8 mm. Brown: closed
   metal faces. Red: stray metal edges, which do not form a face. The feeding
   waveguide lies on mesh lines and is closed with both rules. The horn itself has
   no wall at all with normal metal.

Which One to Use
----------------

.. list-table::
   :header-rows: 1
   :widths: 65 35

   * - Metal
     - Use
   * - on mesh lines: straight waveguides, patches, traces
     - normal, seamless gives the same
   * - thin walls and plates that are tilted or curved
     - **seamless**
   * - imported from a CAD program (STL, PLY)
     - **seamless**
   * - housings, shields and cavities, which must not leak
     - **seamless**
   * - round wires and rods, a few cells thick
     - **seamless**
   * - cut out by air, e.g. a cavity in a solid block
     - **seamless**
   * - round lines, many cells thick, where the impedance counts
     - normal, or a :ref:`cylindrical mesh <concept_cylindrical_fdtd>`
   * - parts with a gap of less than 1.5 cells between them
     - a finer mesh, see `Narrow Gaps`_

Switch it on for all metal of a simulation, or for a single property. What the
property says wins:

.. tabs::

   .. code-tab:: octave

      FDTD = InitFDTD('SeamlessMetal', 1);         % all metal ...
      CSX = AddMetal(CSX, 'coax', 'Seamless', 0);  % ... but this one

      CSX = AddMetal(CSX, 'horn', 'Seamless', 1);  % or only this one

   .. code-tab:: python

      FDTD = openEMS(SeamlessMetal=True)           # all metal ...
      coax = CSX.AddMetal('coax', seamless=False)  # ... but this one

      horn = CSX.AddMetal('horn', seamless=True)   # or only this one

The Two Rules
-------------

.. figure:: images/seamless_rule.svg
   :width: 100%

   The same tilted wall, 0.3 cells thick, with both rules.

**Normal metal** tests one point per edge. A wall thinner than a cell is hit by
chance only: some edges are metal, their neighbours are not, and the field passes
between them.

**Seamless metal** takes the straight line between the centres of two neighbouring
cells. If there is metal anywhere on it, the mesh face between the two cells is
metal, with all of its four edges. That leaves no gap: every way through the metal,
from cell to cell, crosses such a line, and there the face is closed.

From this follows what becomes of a shape:

* Each side of the metal goes to the nearest mesh plane, it moves by half a cell at
  most.
* Metal thinner than a cell becomes a single layer of faces, or is one cell thick
  where it covers the centre of a cell.
* A plate without thickness does not need a mesh line, it goes to the nearest one.

Shapes Side by Side
-------------------

All pictures show the edges openEMS really uses, in a cut through the mesh.

.. figure:: images/seamless_thin.svg
   :width: 100%

   Thin metal. Normal metal loses the plate between two mesh lines (see
   :ref:`unused_plate`) and turns a wall into stray edges. Seamless metal is closed,
   on a cylindrical mesh as well.

.. figure:: images/seamless_solid.svg
   :width: 100%

   Solid metal. On mesh lines both rules agree. A tilted or round body gets stray
   edges with normal metal, which stick out like small fins.

A box, cylinder or wire thinner than the cells in both directions across becomes a
connected line of edges along its centre (the last column, seen from its end). Any
other shape too small for a face is treated like normal metal.

How Much Does It Matter
-----------------------

A stray edge does not only make the shape less exact. It is connected to the metal, so
it adds capacitance, but no current can flow along it. A wave on such a surface is
too slow, and an antenna or a resonator is tuned too low. With seamless metal the
wave has the right speed.

.. figure:: images/seamless_error.svg
   :width: 100%

   Errors on a Cartesian mesh, for round shapes that do not lie on mesh lines. The
   reference is the exact solution, for the antenna a cylindrical mesh.

Both rules go to the same result on a finer mesh. Seamless metal is closer in most
cases, but not in all. Its steps make the inner conductor of the coaxial line a little
too thick and the outer one a little too narrow, so the impedance is too low. With
normal metal the capacitance is too large
because of the stray edges, and the inductance too, because the closed part is
too thin. In the impedance the two cancel for the most part, in the wave speed they
add up.

Where metal is thin or cut out by air, the difference is larger. Two cubic cavities of
20 mm, on a mesh of 0.5 mm:

* a cavity cut into a solid block by a box of air, with all sides *on mesh lines*,
* a housing with walls of 0.3 mm, tilted against the mesh.

.. list-table::
   :header-rows: 1
   :widths: 60 20 20

   * - Result
     - Normal
     - Seamless
   * - cut by air: error of the resonance
     - -7.0 %
     - -0.01 %
   * - housing: error of the resonance
     - no clear resonance
     - -0.2 %
   * - housing: field at a point outside / inside
     - 0.92
     - 0

With normal metal the cavity cut by air is too large by one cell on each side, see
`Holes and Slots`_.

Example: a Horn Antenna with Thin Walls
---------------------------------------

The antenna is the one of the tutorial :ref:`tutorial_horn_antenna`, with walls of
0.15 mm. For comparison the same antenna with walls of 2 mm: for the field that should
make no difference.

.. figure:: images/seamless_horn_field.png
   :width: 100%

   Electric field at 15 GHz in the E-plane. With normal metal the wave leaves the
   waveguide and passes through the plates, as if they were not there.

.. figure:: images/seamless_horn_result.svg
   :width: 100%

   The horn with seamless plates of 0.15 mm behaves like the one with plates of 2 mm.

The directivity at 15 GHz, and what it takes:

.. list-table::
   :header-rows: 1
   :widths: 46 18 18 18

   * - Walls
     - Smallest cell
     - Timesteps
     - Directivity
   * - 2 mm, normal
     - 0.5 mm
     - 1242
     - 16.7 dBi
   * - 0.15 mm, normal
     - 0.5 mm
     - 3151
     - **8.6 dBi**
   * - 0.15 mm, normal, extra mesh lines
     - 0.14 mm
     - 150110
     - **8.3 dBi**
   * - 0.15 mm, seamless
     - 0.5 mm
     - 1288
     - 16.7 dBi
   * - 0.15 mm, seamless, extra mesh lines
     - 0.14 mm
     - 4590
     - 16.7 dBi

*Extra mesh lines*: one on each side of every straight wall, as for the walls of 2 mm.
Otherwise there is one on the inner side only.

Two things to take from it:

* Nothing warns of the open horn. The simulation runs, and a reflection of -8 dB
  instead of -15 dB looks like a feed that needs some tuning. Look at the metal
  *on the mesh*, see `Check the Result`_.
* Seamless metal does not need mesh lines for the thickness of a wall. One line, on
  the side that matters, is enough. Without the thin cells the timestep is three
  times larger.

A curved wall gains even when it is thick. The tutorial :ref:`tutorial_conical_horn`
has the same thin seamless walls, on a mesh of 1.1 mm. From 13 to 17 GHz its directivity
is within about 0.1 dB of a reference on a cylindrical mesh. With *normal* metal and walls of
2 mm it is up to 0.5 dB off, and with normal walls of 0.15 mm 9 dB too low at 15 GHz.

Holes and Slots
---------------

A material of higher :ref:`priority <concept_priority>` cuts holes into metal.
For seamless metal the priorities are settled first, at the real positions, and
only then what is left goes to the mesh.

.. figure:: images/seamless_holes.svg
   :width: 100%

   A metal sheet seen from above, cut by a box of air. The slots are 0.3 cells wide.

* **A hole on mesh lines** has the right size with seamless metal. With normal metal the
  rim belongs to the air, and the hole is larger by one cell on each side.
* **The air has to reach through a sheet.** If it only touches the sheet, or lies flat
  in its plane, seamless metal is not cut (and openEMS may report the air as unused). So a
  sheet on a substrate stays, whatever the priority of the substrate. It takes
  winning material on both sides to remove it.
* **A slot narrower than a cell** gets one cell wide, or closes, depending on
  where it lies. That holds for both rules: with normal metal the stray edges bridge
  it. Put a mesh line on each side of a slot.

Narrow Gaps
-----------

Two metal parts can touch on the mesh even if there is a gap between them in the
model. **There is no warning.**

.. figure:: images/seamless_gaps.svg
   :width: 100%

   A rod in a tube. Seamless parts touch where their cells share a corner.

* A straight gap along the mesh needs a single cell, with a mesh line on each side.
* For a tilted or curved gap with seamless metal, keep the cells at least
  **1.5 times smaller than the gap**, or 1.8 times if it is curved or tilted in all three
  directions, like the gap between two spheres.
* With normal metal a gap of a little more than one cell stays open.

Sources next to Metal
---------------------

A soft E-field source on a metal edge acts as a hard source. Seamless metal may take
edges up to half a cell outside of the metal as drawn, so it could do that to a source
right next to it. Therefore it takes these edges away from the source. In the output
that reads:

.. code-block:: text

    Seamless metal: takes 12 edges of a source next to it

Give the source a higher priority than the metal to keep them. A source drawn *on*
the metal always stays.

The same holds for a :ref:`conducting sheet <concept_properties>`, with a message of
its own:

.. code-block:: text

    Operator_Ext_SurfaceImpedance: the conductors take 12 edges of a source next to them

The edges that the source keeps have no loss, there it gives its full voltage. A smooth
flat sheet in a mesh plane is an exception: a source on it works against the resistance
of the sheet, and is much weaker on a good conductor like copper. Use metal there, or
set the sheet to seamless.

An H-field source keeps all of its edges whatever the priorities are, without a message.
But the part of it that is inside of the metal has no effect, also where seamless metal
reaches further than drawn.

Other Metal and Meshes
----------------------

* A :ref:`conducting sheet <concept_properties>` needs closed faces for its loss, so
  it is always meshed like seamless metal. The exception is a smooth flat sheet in a
  mesh plane, unless it or the whole simulation is set to seamless.
* On a :ref:`cylindrical mesh <concept_cylindrical_fdtd>` a round wall around the axis
  lies on mesh lines, and both rules are exact. Everything flat or straight is
  curved as seen from this mesh, there seamless metal closes the walls.
* With subgridding, a metal wall across the radius of a subgrid lets a small part of the field
  through, up to about a percent. That comes from the interpolation between the grids,
  with any metal.

Check the Result
----------------

The option ``--debug-PEC``, or ``debug_PEC=True`` in Python, writes the metal edges
to the file ``PEC_dump.vtp`` in the simulation folder. Open it in ParaView:

.. tabs::

   .. code-tab:: octave

      RunOpenEMS(Sim_Path, 'simulation.xml', '--debug-PEC --no-simulation');

   .. code-tab:: python

      FDTD.Run(Sim_Path, setup_only=True, debug_PEC=True)

A wall must show as a closed grid. If only loose edges are left, use seamless
metal, or a finer mesh.
