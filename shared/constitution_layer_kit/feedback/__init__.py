"""The kit's feedback tools: a procedure of the kit as a whole, which no module calls.

A developer of a project that uses the kit pastes the instruction text these tools ship into a fresh
session. The session then runs the tools, one at a time, through the one entry
``python3 -m constitution_layer_kit.feedback <tool>``, and writes one feedback file with the developer. The
developer reads the file and decides alone whether to send it.

The tools, by their modules: ``show`` (the tool ``text``, which prints the instruction text, ``text.md``,
shipped as package data), ``counts``, ``gates``, ``tasks``, ``write`` and ``check``; ``texts`` holds every
text any of them prints, and ``__main__`` the dispatcher. No tool changes a tracked file, a branch, a
setting or the index, and the tools' own code opens no connection: the one file a tool leaves in the
project is the feedback file, by ``write``. What a program that a tool starts does is that program's own
matter.
``write`` and ``check`` are gates, whose refusals are deterministic and teach their fix; the other four
report and block nothing.
"""
