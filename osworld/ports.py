"""Worker transports and local site scopes for the OSWorld census."""

ADAPTERS = {
    "012": "file_control.py",
    "013": "site_control.py",
    "038": "site_control.py",
    "040": "file_control.py",
    "042": "media_control.py",
    "043": "site_control.py",
    "044": "media_control.py",
    "051": "media_control.py",
    "067": "media_control.py",
    "073": "site_control.py",
    "084": "audio_control.py",
    "103": "cad_control.py",
    "104": "cad_control.py",
    "107": "pcb_control.py",
    "108": "pcb_control.py",
}

SITES = {
    "013": ("formcraft.localhost",),
    "038": ("cloudcrm.localhost", "teamchat.localhost", "mailhub.localhost"),
    "043": ("calendar.localhost", "teamchat.localhost"),
    "073": ("teamchat.localhost", "mailhub.localhost", "reviewsphere.localhost"),
}

# These scorers read only website state, and two retain the original browser focus operation.
WEBSITE_ONLY = {"013", "038", "073"}
