"""Simple mutable dictionary used to share data across the separate phase files.

The test suite runs each phase in its own module, but they all need to know
the name of the VM that was started in Phase B as well as the ``CliRunner``
instance and the temporary configuration path.  Importing this module gives
them access to a common ``state`` dict that survives for the duration of the
pytest process.
"""

state = {}
