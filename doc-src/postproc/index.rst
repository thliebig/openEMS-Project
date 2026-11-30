.. _postproc_src:

================
Post-Processing
================

Turning the raw output of a simulation into results: S-parameters,
impedances, time-domain waveforms and field visualization. The first page
covers openEMS's own post-processing routines; the rest describe how to hand
the results to established third-party tools.

In Python, ``openEMS.results.Results`` (:ref:`python_results`) computes the
usual quantities and draws their figures, and the CSXCAD viewer shows those
figures, the field dumps and far fields next to the structure, also for a
finished simulation with ``openems-view`` (:ref:`concept_viewer`).

.. toctree::
   :maxdepth: 1

   sparams
   skrf
   signalintegrity
   paraview
   qucs
