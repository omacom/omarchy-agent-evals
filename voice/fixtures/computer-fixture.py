#!/usr/bin/python3
"""The GUI and objective record for the voice-computer tasks."""

import json
from pathlib import Path
import sys

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

state_path = Path(sys.argv[1])
state = {"ready": False, "message": ""}


def save():
    temporary = state_path.with_suffix(".new")
    temporary.write_text(json.dumps(state))
    temporary.replace(state_path)


def changed(entry):
    state["message"] = entry.get_text()
    save()


def ready(button):
    state["ready"] = True
    button.set_sensitive(False)
    save()


window = Gtk.Window(title="Voice Computer Fixture")
window.set_default_size(500, 230)
window.connect("destroy", Gtk.main_quit)
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=24)
window.add(box)
entry = Gtk.Entry()
entry.get_accessible().set_name("Message")
entry.connect("changed", changed)
button = Gtk.Button(label="Mark ready")
button.connect("clicked", ready)
box.pack_start(entry, False, False, 0)
box.pack_start(button, False, False, 0)
window.show_all()
save()
Gtk.main()
