"""A small, self-hosted set of stroke-style UI icons (Feather/Lucide-style:
24x24, round caps/joins, currentColor stroke) so the app never needs emoji
and never depends on an external icon CDN being reachable. Each entry is the
inner markup of a 24x24 icon; icon() wraps it in an <svg>."""
from markupsafe import Markup

PATHS = {
    "shield": '<path d="M12 3 4 6v6c0 4.6 3.2 8.5 8 9.6 4.8-1.1 8-5 8-9.6V6z"/><path d="m9 12 2 2 4-4"/>',
    "radio-tower": '<path d="M12 9a3 3 0 1 0 0-6 3 3 0 0 0 0 6z"/><path d="M12 9v13"/><path d="M8 7a6 6 0 0 0 0 10"/><path d="M16 7a6 6 0 0 1 0 10"/><path d="M5 4a10 10 0 0 0 0 16"/><path d="M19 4a10 10 0 0 1 0 16"/>',
    "smartphone": '<rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M11 18h2"/>',
    "tablet": '<rect x="4" y="3" width="16" height="18" rx="2.5"/><path d="M11 18h2"/>',
    "laptop": '<rect x="4" y="4" width="16" height="11" rx="1.5"/><path d="M2 18.5h20l-1.5 2.5h-17z"/>',
    "server": '<rect x="3" y="4" width="18" height="6" rx="1.5"/><rect x="3" y="14" width="18" height="6" rx="1.5"/><path d="M7 7h.01"/><path d="M7 17h.01"/>',
    "tv": '<rect x="3" y="6" width="18" height="12" rx="1.5"/><path d="m8 3 4 3 4-3"/>',
    "speaker": '<rect x="5" y="2" width="14" height="20" rx="2.5"/><circle cx="12" cy="15" r="3.5"/><path d="M12 6h.01"/>',
    "printer": '<path d="M6 8V3h12v5"/><rect x="4" y="8" width="16" height="8" rx="1.5"/><path d="M6 16h12v6H6z"/>',
    "camera": '<path d="M4 8h3l2-2.5h6L17 8h3a1.5 1.5 0 0 1 1.5 1.5V18a1.5 1.5 0 0 1-1.5 1.5H4A1.5 1.5 0 0 1 2.5 18V9.5A1.5 1.5 0 0 1 4 8z"/><circle cx="12" cy="13" r="3.5"/>',
    "gamepad": '<path d="M7 7h10l2.5 8.5a2.5 2.5 0 0 1-4.6 1.9L13 15h-2l-1.9 2.4a2.5 2.5 0 0 1-4.6-1.9z"/><path d="M8.5 10.5v3"/><path d="M7 12h3"/><path d="M16.2 10.8h.01"/><path d="M18 12.8h.01"/>',
    "watch": '<circle cx="12" cy="13" r="6.5"/><path d="M12 10v3.2l2 1.3"/><path d="M9 4h6l-.6 3.2H9.6z"/>',
    "fridge": '<rect x="5" y="2" width="14" height="20" rx="2"/><path d="M5 9h14"/><path d="M8 5v2"/><path d="M8 12v3"/>',
    "washer": '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 7h18"/><circle cx="12" cy="14" r="5"/><path d="M12 11.5a2.5 2.5 0 0 1 2.5 2.5"/><circle cx="7" cy="5" r="0.6" fill="currentColor" stroke="none"/><circle cx="9.5" cy="5" r="0.6" fill="currentColor" stroke="none"/>',
    "bot": '<rect x="5" y="9" width="14" height="10" rx="2.5"/><path d="M12 9V5"/><circle cx="12" cy="4" r="1.3"/><path d="M9 13.5h.01"/><path d="M15 13.5h.01"/><path d="M9 17h6"/>',
    "plug": '<path d="M9 2v5"/><path d="M15 2v5"/><path d="M6 8h12l-1 5a5 5 0 0 1-10 0z"/><path d="M12 15v6"/>',
    "bulb": '<path d="M9 18h6"/><path d="M10 21h4"/><path d="M12 3a6 6 0 0 0-3.6 10.8c.6.5 1.1 1.3 1.2 2.2h4.8c.1-.9.6-1.7 1.2-2.2A6 6 0 0 0 12 3z"/>',
    "help": '<circle cx="12" cy="12" r="9"/><path d="M9.2 9a2.8 2.8 0 1 1 3.9 2.6c-.9.4-1.5 1-1.5 2v.4"/><path d="M12 17h.01"/>',
    "users": '<path d="M2 20a6 6 0 0 1 12 0"/><circle cx="8" cy="9" r="4"/><path d="M16 4.2a4 4 0 0 1 0 7.6"/><path d="M15 20a6 6 0 0 0-4.5-7.8"/>',
    "user-plus": '<path d="M2 20a6 6 0 0 1 11-3.4"/><circle cx="9" cy="9" r="4"/><path d="M19 8v6"/><path d="M16 11h6"/>',
    "plus": '<path d="M12 5v14"/><path d="M5 12h14"/>',
    "sun": '<circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.2"/><path d="M12 19.3v2.2"/><path d="M4.4 4.4l1.6 1.6"/><path d="M18 18l1.6 1.6"/><path d="M2.5 12h2.2"/><path d="M19.3 12h2.2"/><path d="M4.4 19.6 6 18"/><path d="M18 6l1.6-1.6"/>',
    "moon": '<path d="M20 13.6A8.5 8.5 0 1 1 10.4 4a7 7 0 0 0 9.6 9.6z"/>',
    "radar": '<path d="M12 12 20 8"/><path d="M12 12V3"/><path d="M12 12a9 9 0 1 0 9-9"/><path d="M12 12a5 5 0 1 0 5-5"/><circle cx="19" cy="5" r="1.3" fill="currentColor" stroke="none"/>',
    "wifi": '<path d="M2 8.8a16 16 0 0 1 20 0"/><path d="M5.3 12.6a11.3 11.3 0 0 1 13.4 0"/><path d="M8.6 16.3a6.6 6.6 0 0 1 6.8 0"/><path d="M12 20h.01"/>',
    "search": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m20 20-4.3-4.3"/>',
    "route": '<circle cx="6" cy="18" r="2.2"/><circle cx="18" cy="6" r="2.2"/><path d="M8 18h7a3 3 0 0 0 3-3v-1a3 3 0 0 0-3-3H9a3 3 0 0 1-3-3V7"/>',
    "alarm": '<circle cx="12" cy="13.5" r="7.2"/><path d="M12 9.5V13l2.4 1.4"/><path d="m5 4 2.5 2"/><path d="m19 4-2.5 2"/><path d="M8 2.2h8"/>',
    "sparkles": '<path d="M12 3v3.2"/><path d="M12 17.8V21"/><path d="M3 12h3.2"/><path d="M17.8 12H21"/><path d="m5.6 5.6 2.3 2.3"/><path d="m16.1 16.1 2.3 2.3"/><path d="m18.4 5.6-2.3 2.3"/><path d="m7.9 16.1-2.3 2.3"/><circle cx="12" cy="12" r="2.3"/>',
    "circle": '<circle cx="12" cy="12" r="7.5"/>',
    "shield-off": '<path d="M12 3 4 6v6c0 4.6 3.2 8.5 8 9.6 1.7-.4 3.2-1.2 4.4-2.3"/><path d="M19.7 14.4A10.6 10.6 0 0 0 20 12V6l-6.4-2.4"/><path d="M3 3l18 18"/>',
    "unlock": '<rect x="4" y="11" width="16" height="9" rx="2"/><path d="M8 11V7a4 4 0 0 1 7.6-1.8"/>',
    "alert": '<path d="M10.3 3.9 2.6 17a1.6 1.6 0 0 0 1.4 2.4h16a1.6 1.6 0 0 0 1.4-2.4L13.7 3.9a1.6 1.6 0 0 0-2.8 0z"/><path d="M12 9.5v3.5"/><path d="M12 16.5h.01"/>',
    "check": '<path d="M5 12.5 10 17 19 7"/>',
    "arrow-left": '<path d="M19 12H5"/><path d="m11 18-6-6 6-6"/>',
    "chevron-right": '<path d="m9 6 6 6-6 6"/>',
    "chevron-left": '<path d="m15 6-6 6 6 6"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7.5V12l3 2"/>',
    "x": '<path d="M18 6 6 18"/><path d="M6 6l12 12"/>',
    "grid": '<rect x="3" y="3" width="7.5" height="7.5" rx="1.5"/><rect x="13.5" y="3" width="7.5" height="7.5" rx="1.5"/><rect x="3" y="13.5" width="7.5" height="7.5" rx="1.5"/><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.5"/>',
    "history": '<path d="M3 12a9 9 0 1 0 2.6-6.3"/><path d="M3 4v4.5h4.5"/><path d="M12 7.5V12l3 2"/>',
    "satellite": '<path d="m14.5 2.5-3.8 3.8 7 7 3.8-3.8z"/><path d="m7.2 9.8-3.4 3.4 7 7 3.4-3.4"/><path d="M2 22l4-1.3-2.7-2.7z"/><path d="m10 7 7 7"/>',
}


def svg(name, size=18, stroke_width=2):
    body = PATHS.get(name, PATHS["help"])
    return Markup(
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="{stroke_width}" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{body}</svg>'
    )
