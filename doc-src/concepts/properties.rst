.. _concept_properties:

Properties
============

*Properties* define the material or simulation behaviors of geometrical
shapes (known as *primitives*). A *property* can be a metal, a
conducting sheet, a dielectric material, a magnetic material, or a lumped
element (resistor, capacitor, inductor).

Non-physical simulation entities such as excitation sources, probes, and
field dump boxes are also *properties*, they're used to enable a specific
function at a location or a shape. Hence, one can consider simulation
entities to be geometrical objects made of special materials.

Relationship to Primitives
---------------------------

A *property* always has one or more geometrical shapes assigned to it,
known as *primitives*. Together, they form physical and non-physical
objects in the CSXCAD model.
In principle, any primitive can be assigned to any property. For example,
an excitation source is added to the model by creating a property
via :func:`AddExcitation`, and assigning a Box primitive to it via
:func:`AddBox`.

.. important::

   To create a meaningful object, remember to always assign at least one
   :ref:`concept_primitives` (such as a Box) to every property.

Metal
------

A metal is modeled as a Perfect Electric Conductor (PEC) with infinite
conductivity.

Internally, the PEC is implemented by forcing the tangential
electric field in this region to be zero, which is characteristic of an
ideal conductor that can’t be penetrated by electric field lines.
If resistive losses are unimportant, one can use PEC rather than a realistic
material model for simplicity and efficiency.

Thin, curved or tilted metal can get gaps on a coarse mesh. How to avoid them is
described in :ref:`concept_seamless_metal`.

Example
"""""""

It's added by the :func:`AddMetal` method in Matlab/Octave, or by the
:meth:`~CSXCAD.ContinuousStructure.AddMetal` method in Python.

Create a Perfect Electric Conductor named ``plate``:

.. tabs::

   .. code-tab:: octave

      csx = InitCSX();
      csx = AddMetal(csx, 'plate');
      % assign primitives via AddBox(), AddCylinder(), etc.

   .. code-tab:: python

      import CSXCAD
      csx = CSXCAD.ContinuousStructure()
      metal = csx.AddMetal('plate')
      # assign primitives via metal.AddBox(), metal.AddCylinder(), etc.

Conducting Sheet
----------------

A conducting sheet is a metal with losses, e.g. copper. It is the standard choice
for traces, plates and walls whose loss counts. Despite its name it can have any
shape: a flat sheet, a solid body, or a tilted or curved plate.

A mesh that resolves the skin effect is too fine for most models. Therefore the
fields inside of the metal are not simulated. Its surface gets the resistance and
the inductance of the skin effect instead.

* **Conductivity** in S/m, e.g. 56e6 for copper.
* **Thickness** in m, whatever the drawing unit is. It is for flat shapes, which have
  none of their own, and for other metal that covers no *centre* of a mesh cell. So a
  trace of 35 µm can be flat, or drawn up to half a cell above its mesh line. Metal
  that covers the centre of a cell is solid: there the thickness as drawn counts.
* **Roughness** in m, optional: the rms height of the surface (Rq), about 1.25 times Ra,
  below 0.1 mm. It raises the loss at high frequencies, with the gradient model of
  G. Gold and K. Helmreich (IEEE Trans. MTT, 2017). A flat trace can be rough as well.
  Draw a rough *body* up to the top of its roughness, four times Rq above the mean
  surface.

Solid, tilted, curved and rough shapes are meshed like :ref:`seamless metal
<concept_seamless_metal>`: each side goes to the nearest mesh plane. A smooth flat shape
has to lie on a mesh line, and has a simpler model.

.. important::

   * **Narrow solid conductors:** the loss is that of the surface, so it is accurate
     where the skin depth is small against the conductor. Otherwise a narrow
     conductor has too little resistance: about 15 % for a skin depth of a tenth of
     its thickness, a third for half of it. Use a `General Material`_ with
     ``kappa`` and a few cells across there. Wide traces are hardly affected.

   * **Thin walls:** metal that covers no centre of a mesh cell has the same field on
     both sides. If there is a field on one side only, e.g. at the wall of a waveguide,
     draw it at least one cell thick, or its loss is half of what it should be.

   * **Smooth flat sheets at low frequency** can have too much resistance, below about
     1/50 of the highest frequency of the excitation. For copper of 35 µm and an
     excitation up to 10 GHz it is 1.6 times too high at 100 MHz. Set the sheet to
     *seamless* if you need such a wide band, it then has the same model as a solid
     conductor.

   * **No loss at all**, like a perfect conductor: without a conductivity, as a flat
     shape without a thickness, as a line or a curve, inside of an absorbing boundary,
     on the axis of a cylindrical mesh, or if the excitation has no highest frequency.

Example
"""""""

It's added by the :func:`AddConductingSheet` method in Matlab/Octave, or by the
:meth:`~CSXCAD.ContinuousStructure.AddConductingSheet` method in Python.

The following example creates a conducting sheet named ``copper_foil``, with a
conductivity of 59.6e6 S/m and a thickness of 35 µm. This is typical for a 1-oz
circuit board:

.. tabs::

   .. code-tab:: octave

      csx = InitCSX();
      csx = AddConductingSheet(csx, 'copper_foil', 59.6e6, 35e-6);
      % the same with a rough surface, 1 µm rms
      csx = AddConductingSheet(csx, 'rough_foil', 59.6e6, 35e-6, 'Roughness', 1e-6);
      % assign primitives via AddBox(), AddCylinder(), etc.

   .. code-tab:: python

      import CSXCAD
      csx = CSXCAD.ContinuousStructure()
      sheet = csx.AddConductingSheet('copper_foil', conductivity=59.6e6, thickness=35e-6)
      # the same with a rough surface, 1 µm rms
      rough = csx.AddConductingSheet('rough_foil', conductivity=59.6e6, thickness=35e-6, roughness=1e-6)
      # assign primitives via sheet.AddBox(), sheet.AddCylinder(), etc.

General Material
-----------------

A general material is defined by a relative permittivity :math:`\epsilon_r`,
a relative permeability :math:`\mu_r`, an electric conductivity :math:`\kappa`,
and a hypothetical magnetic conductivity :math:`\sigma`.

.. warning::
   ``Kappa`` (:math:`\kappa`) always stands for electric conductivity in openEMS.
   It's not to be confused with electric permittivity :math:`\epsilon`, which is
   sometimes also denoted as :math:`\kappa` in the literature (e.g. high-κ
   dielectric). This convention is never used in openEMS, its use in simulation
   code is strongly discouraged.

All parameters are constants that don't vary with frequency.
It can model dielectric materials (such as circuit board substrate), magnetic
materials (such as magnetic cores), resistive materials, and 3D metals.
Due to the constant-property assumption, this model is not realistic. But
it produces acceptable results in simpler applications, and has no simulation
overhead.

.. seealso::

   :ref:`dispersive_materials` — frequency-dependent material models

   :ref:`concept_disc_material` — spatially varying material from a voxel
   (HDF5) file, for heterogeneous tissue, body models, and CT/MRI data

Example
""""""""

It's added by the :func:`AddMaterial` method in Matlab/Octave, or by the
:meth:`~CSXCAD.ContinuousStructure.AddMaterial` method in Python.

Create a plexiglass material:

.. tabs::

   .. code-tab:: octave

      csx = InitCSX();
      csx = AddMaterial(csx, 'plexiglass');
      csx = SetMaterialProperty(csx, 'plexiglass', 'Epsilon', 2.22);
      % assign primitives via AddBox(), AddCylinder(), etc.

   .. code-tab:: python

      import CSXCAD
      csx = CSXCAD.ContinuousStructure()
      plexiglass = csx.AddMaterial('plexiglass', epsilon=2.22)
      # assign primitives via plexiglass.AddBox(), plexiglass.AddCylinder(), etc.

Anisotropic Material
"""""""""""""""""""""

A material property such as permittivity may differ along the X, Y, and Z axes,
This is known as an *anisotropic* material. If only one axis has a different
value from the conventional value (two values in total), it's known as *uniaxial
anisotropy*. If two axes have different values (three values in total), it's known
as *biaxial anisotropy*.

In optics, many crystals exhibit a phenomenon known as *birefringence* due
to the anisotropic refractive indexes. In high-speed electronics, the propagation
delays of signals on an FR-4 circuit board have measurable differences depending
on the excitation mode (single-ended vs. differential) due to anisotropic
permittivity of the fiberglass-epoxy mixture.

To model anisotropic effects, set the respective material property as
an array ``[x, y, z]``.

.. important::

   A material can be anisotropic and dispersive (described later)
   at the same time, but the simultaneous use of both material models
   is currently untested.

Example
'''''''

The Y2SiO5 (YSO) crystal is a dielectric material with biaxial anisotropy
at both microwave and optical frequencies [1]_.

.. tabs::

   .. code-tab:: octave

      csx = InitCSX();
      csx = AddMaterial(csx, 'yso');

      % YSO (Y2SiO5) crystal, 8 - 22.3 GHz, room temperature.
      % source: https://arxiv.org/abs/1503.04089
      csx = SetMaterialProperty(csx, 'yso', 'Epsilon', [9.60, 11.22, 10.39]);
      % assign primitives via AddBox(), AddCylinder(), etc.

   .. code-tab:: python

      import CSXCAD
      csx = CSXCAD.ContinuousStructure()

      # YSO (Y2SiO5) crystal, 8 - 22.3 GHz, room temperature.
      # source: https://arxiv.org/abs/1503.04089
      yso = csx.AddMaterial("YSO", epsilon=[9.60, 11.22, 10.39])
      # assign primitives via yso.AddBox(), yso.AddCylinder(), etc.

Weighting Function
""""""""""""""""""""

A material property can be a function of position (spatial coordinates)
by modulating its constant value by a weighting function via
:func:`SetMaterialWeight` (Octave) or
:meth:`~CSXCAD.CSProperties.CSPropMaterial.SetMaterialWeight` (Python).
The weighting function is a string, which contains the expression parsed
by the ``fparser`` library, so the string should be a legal ``fparser``
expression with proper syntax.

In the following example, a material with a permittivity that alternates
between 1 and 2 in space is defined:

.. tabs::

   .. code-tab:: octave

      csx = InitCSX();
      csx = AddMaterial(csx, 'material');
      csx = SetMaterialProperty(csx, 'material', 'Epsilon', 1);

      % '(x > 0)' is a fparser expression, evaluates to 0 or 1
      csx = SetMaterialWeight(csx, 'material', 'Epsilon', ['(sin(4 * z / 1000 * 2 * pi) > 0) + 1']);

   .. code-tab:: python

      import CSXCAD
      csx = CSXCAD.ContinuousStructure()
      material = csx.AddMaterial("material", epsilon=1)

      # '(x > 0)' is a fparser expression, evaluates to 0 or 1
      material.SetMaterialWeight(epsilon='(sin(4 * z / 1000 * 2 * pi) > 0) + 1')

.. seealso::

   See :ref:`concept_fparser` for weighting function syntax.

.. _concept_magnetic_conductivity:

Magnetic Conductivity
"""""""""""""""""""""""

*Magnetic Conductivity* is a hypothetical material property in computational
electromagnetics by assuming the existence of magnetic charges (magnetic
monopoles) and magnetic conduction currents.

Faraday's law in Maxwell's curl equations is modified to the following form
[2]_.  :math:`\kappa` and :math:`\sigma` are the electric and magnetic
conductivity terms, respectively.

.. math::
   \begin{aligned}
   \begin{cases}
   \nabla \times \mathbf{H} =
     \space\space\space
     \kappa \mathbf{E}+ \epsilon \dfrac{\partial \mathbf{E}}{\partial t} \\
   \nabla \times \mathbf{E} =
     -\sigma \mathbf{H} - \mu \dfrac{\partial \mathbf{H}}{\partial t}
   \end{cases}
   \end{aligned}

The modified Faraday's law allows one to introduce both electric and
magnetic conduction losses, which simplifies certain aspects of a
simulation. For example, the Perfect Magnetic Conductor (PMC)
:ref:`boundary condition <concept_bc>` is a wall with
:math:`\sigma \to \infty`, which allows cutting a symmetrical
simulation domain by half by implicitly enforcing field symmetry.
The Perfectly Matched Layer's internal implementation makes use
of magnetic conductivity to enable EM wave absorption.

.. tip::
   In the physical universe, magnetic monopoles don't exist according
   to our best knowledge, the modified Faraday's law degenerates to the
   standard form by setting :math:`\sigma = 0`.

User simulations can also take advantage of this advanced feature,
an example of a custom localized EM wave absorber for transmission
line simulations can be found in ``matlab/examples/transmission_lines/MSL.m``,
which combines electric conductivity, magnetic conductivity, and two
custom weighting functions, creating a hypothetical "tapered conductivity"
and achieving low reflections. It demonstrates a non-standard and advanced
simulation by a clever combination of different features:

.. tabs::

   .. code-tab:: octave

      % this "pml" is a normal material with graded losses
      % electric and magnetic losses are related to give low reflection
      % for normally incident TEM waves
      finalKappa = 1 / abs_length ^ 2;
      finalSigma = finalKappa * MUE0 / EPS0;
      csx = AddMaterial(csx, 'fakepml');
      csx = SetMaterialProperty(csx, 'fakepml', 'Kappa', finalKappa);
      csx = SetMaterialProperty(csx, 'fakepml', 'Sigma', finalSigma);
      csx = SetMaterialWeight(csx, 'fakepml', 'Kappa', ['pow(z-' num2str(length - abs_length) ',2)']);
      csx = SetMaterialWeight(csx, 'fakepml', 'Sigma', ['pow(z-' num2str(length - abs_length) ',2)']);

Lumped Element
---------------

Lumped elements are ideal resistors, capacitors and inductors with sizes
assumed to be negligible. They're especially useful for modeling surface-mount
circuit components.

Example
""""""""

It's added by the :func:`AddLumpedElement` method in Matlab/Octave, or by the
:meth:`~CSXCAD.ContinuousStructure.AddLumpedElement` method in Python.
If argument ``caps`` is enabled, a small PEC plate is added to each end of the
lumped element to ensure electrical contact to the connected lines.

Create a lumped 1 pF capacitor in ``y`` direction:

.. tabs::

   .. code-tab:: octave

      csx = InitCSX();
      csx = AddLumpedElement(csx, 'capacitor', 'y', 'Caps', 1, 'C', 1e-12);
      % assign primitives via AddBox(), AddCylinder(), etc.

   .. code-tab:: python

      import CSXCAD
      csx = CSXCAD.ContinuousStructure()
      capacitor = csx.AddLumpedElement('capacitor', 'y', C=1e-12, caps=True)
      # assign primitives via capacitor.AddBox(), capacitor.AddCylinder(), etc.

.. important::
   **Axis Alignment.** Lumped elements must have an orientation aligned to
   the X, Y, or Z axis. If a misaligned resistor or capacitor must be used,
   rather than modeling it as a lumped element, constructing a distributed element
   based on a hypothetical material (via :func:`AddMaterial` with an artificial
   conductivity or permittivity) may be a workaround.

Before openEMS 0.37, a lumped element could only be a single resistor or
capacitor. Since 0.37 it can be a full RLC circuit, with resistance,
capacitance and inductance at once, selected by the ``LEtype`` parameter of
Python's :meth:`~CSXCAD.ContinuousStructure.AddLumpedElement`: ``0`` for a
parallel and ``1`` for a series RLC circuit. The Matlab/Octave binding does
not expose it yet.

Limitation: Parasitic Ambiguity
"""""""""""""""""""""""""""""""

A lumped element is ideal only inside the region its primitives occupy. The
connections between it and the rest of the circuit still add parasitics, which
the full-wave simulation captures through the fields in space — so whether a
given parasitic belongs in the lumped value or in the geometry is genuinely
ambiguous. See :ref:`concept_lumped` for how that plays out on a real SMD
component.

Dispersive Materials
----------------------

Debye, Drude, Lorentz materials are advanced models to model dispersive
materials. They're added by the functions :func:`AddDebyeMaterial` and
:func:`AddLorentzMaterial`.

Nearly all real-world materials exhibit a phenomenon known as dispersion. That
is, the speed of light in the medium depends on the EM wave's frequency. In
optics, it manifests as a frequency-dependent refractive index. In RF/microwave
engineering, it appears as a frequency-dependent permittivity and permeability.
In metamaterial research, one can even deliberately introduce dispersion to
control electromagnetic wave propagation in unusual ways.

As a result, while the basic material model with constant permittivity and
permeability is sufficient if dispersion is negligible, more demanding
simulations call for dispersion models for accurately calculating a material's
wideband response.

See :ref:`dispersive_materials` for detailed descriptions.

Probes and Dumps
-------------------

Technically, excitation sources, probes, and field dump boxes are also
*Properties*. The associated geometrical shape determines the locations
of these excitations, probes and dumps.

They're added by Matlab/Octave functions :func:`AddExcitation`,
:func:`AddPlaneWaveExcite`, :func:`AddProbe`, and :func:`AddDump`. In Python,
they're added by :meth:`~CSXCAD.ContinuousStructure.AddExcitation`,
:meth:`~CSXCAD.ContinuousStructure.AddProbe` and
:meth:`~CSXCAD.ContinuousStructure.AddDump`.

To learn more, see :ref:`concept_excitations` and :ref:`concept_fielddump`.

Bibliography
--------------

.. [1] N. C. Carvalho, J.-M. L. Floch, J. Krupka, and M. E. Tobar,
   “`Multi-mode technique for the determination of the biaxial Y2SiO5
   permittivity tensor from 300 to 6 Kelvin
   <https://doi.org/10.48550/ARXIV.1503.04089>`_,” arXiv, 2015.

.. [2] John B. Schneider. `Understanding the FDTD Method.
   <https://eecs.wsu.edu/~schneidj/ufdtd/index.php>`_,
   page 66, equation 3.53.
