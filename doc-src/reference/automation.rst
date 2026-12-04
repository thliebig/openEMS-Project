.. _reference_automation:

==================
Scripts and Agents
==================

The interfaces for a program, or an AI agent, that runs openEMS and reads
what it did without looking at a window. All of them work without a display,
take and give plain text or JSON, and report a wrong option, key, value or
path together with the valid ones.

Running a simulation
--------------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Interface
     - What it does
   * - ``FDTD.Run(sim_path, control='process')``, or
       ``OPENEMS_RUN_CONTROL=process`` for a whole script
     - Runs in a child process: a killed run or a crash leaves the script
       alive, and the run can be followed and controlled from outside, as
       below.
   * - ``openems-run --detach FILE.xml [openEMS options]``
     - Starts a run in the background and returns once it has started
       (``--json``: the ``runner`` record).
   * - ``openems-run --status SIM [--json]``
     - The state of the run in the simulation path ``SIM``: phase, timestep,
       speed, energy decay against the end criteria, the estimated time
       left or how it ended; with ``--json`` also the runner and the last
       lines of the output.
   * - ``openems-run --send COMMAND SIM``
     - A command: ``stop`` (the results are written), ``kill``, ``dump-fd``,
       ``end-criteria <dB>|none``, ``max-timesteps <n>``, ``status``; for the
       two limits it waits for openEMS's answer.
   * - ``openems-run --attach SIM [--no-gui] [--json] [--timeout S]``
     - Follows the run to its end and exits with its exit status, or with 4
       if it still runs after ``S`` seconds.
   * - ``openems-run --json FILE.xml``
     - Runs in the foreground: the status records on stdout, one JSON object
       per line; the lines of stdin are commands.

The exit status of ``openems-run``: 0 the results are written (also after
``stop``), 1 openEMS failed, 2 wrong arguments (also: no run in that path),
3 killed, 4 still running.

A run with run control writes ``openEMS_run.jsonl`` (its status records),
``openEMS_run.log`` (its output) into the simulation path, and takes the
lines appended to ``openEMS_run.cmd`` as commands. The records, the commands
and these files are described in :ref:`python_run`; the protocol has a
version number in its ``hello`` record. While a run goes on, a second one in
the same path is refused, and so are ``Run()`` and its cleanup there.

Looking at a structure or a result
----------------------------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Interface
     - What it does
   * - ``csxcad-view FILE.xml``, ``openems-view SIM``, with
       ``--describe json``
     - Every property, tree path, item and setting, as JSON: the names that
       ``--set`` and the Python API take.
   * - ``--list-view-keys``, ``--set KEY=VALUE``, ``--view FILE.json``,
       ``--print-view``
     - The view as data: what is shown, from where, cut how, with which
       item settings. In Python ``Viewer.GetState()`` and ``SetState()``;
       ``GetState(changed=True)`` gives only what differs from the defaults.
   * - ``--png``, ``--views``, ``--export``
     - A screenshot, all sides on one sheet, and geometry files (STL, PLY,
       VTP, glTF) or vector images.
   * - ``openems-view SIM --figures DIR``
     - Each figure as PNG, and its values as JSON next to it: the curves,
       lines and maps as plotted, with axis labels and scales
       (``ViewFigure.GetData()``).
   * - ``CSXCAD_VIEWER_OUTPUT=DIR``
     - Every ``Show()`` of a script writes files instead of opening a
       window: ``<name>_view.png``, ``<name>_views.png``,
       ``<name>_describe.json``, and ``<name>_<figure>.png`` with its
       ``.json``.

See :ref:`concept_viewer`.

What a simulation path holds
----------------------------

``Run()`` writes the setup it ran into the simulation path:
``openEMS_setup.xml`` (the structure and the solver settings, as
``Write2XML()``) and ``openEMS_setup.json`` (the ports and NF2FF boxes, and
what ``Results`` showed: its figures, the 3D items with their settings and
the view; ``"format": "openEMS-setup"`` with a ``version``).
``openems-view SIM`` and ``Results.Load()`` read them. The field dumps are
HDF5 files, see :ref:`concept_dump_hdf5`.

Environment variables
---------------------

.. list-table::
   :header-rows: 1
   :widths: 32 68

   * - Variable
     - Effect
   * - ``OPENEMS_RUN_CONTROL``
     - ``viewer``, ``window``, ``process`` or ``none``: the run control of
       every ``Run()`` that does not pass ``control``.
   * - ``OPENEMS_ENGINE``
     - The engine of every ``Run()`` that does not pass ``engine``.
   * - ``CSXCAD_VIEWER_OUTPUT``
     - A directory: ``Show()`` writes images and JSON there instead of
       opening a window.
   * - ``CSXCAD_VIEWER_BACKEND``
     - ``egl``, ``osmesa`` or ``native``: how the viewer renders without a
       window (by default the first that works).
