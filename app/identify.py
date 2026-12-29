"""Best-effort guess of device category, brand, model and OS from what it announces
on the local network (hostname, DHCP vendor class, mDNS/SSDP service names)."""
import re

# Checked in order against "hostname vendor model services"; first match wins.
CATEGORY_RULES = [
    (r"fridge|refrigerat|family ?hub", "appliance_fridge"),
    (r"wash|dryer|laundry", "appliance_washer"),
    (r"sweep|vacuum|roomba|roborock|deebot|ecovacs|irobot", "appliance_vacuum"),
    (r"dishwash|oven|microwave|dehumid|air ?purifier|thermostat|ecobee", "appliance_other"),
    (r"iphone|galaxy[- ]?s\d|pixel[- ]?\d|oneplus|sm-s\d|sm-g\d|sm-a\d|android", "mobile"),
    (r"ipad|galaxy[- ]?tab|sm-t\d|sm-x\d|kindle", "tablet"),
    (r"\bwatch\b", "wearable"),
    (r"playstation|ps[45]\b|xbox|nintendo|steam ?deck", "console"),
    (r"printer|_ipp\.|_printer\.|laserjet|officejet|epson|brother", "printer"),
    (r"_rtsp|ipcam|security ?cam|video ?doorbell", "network_camera"),
    (r"sonos|homepod|echo|google-?home|nest-?(mini|audio)|_spotify-connect|speaker", "speaker"),
    (r"bravia|roku|chromecast|fire ?tv|apple ?tv|smart ?tv|\btv\b|_googlecast|vizio", "tv"),
    (r"macbook|imac|laptop|desktop|windows|-pc\b|thinkpad|surface|_smb\.", "computer"),
    (r"nas\b|synology|qnap|unraid|truenas|proxmox|server|raspberry", "server"),
    (r"espressif|tuya|shelly|tasmota|sonoff|esp[-_]|smart ?plug|\bbulb\b|hue|wemo|meross|kasa|philips ?lighting", "smart_home"),
    (r"eero|netgear|tp-link|ubiquiti|mikrotik|arris|linksys|router|gateway|access ?point", "router"),
]

KNOWN_BRANDS = [
    "Apple", "Samsung", "Google", "Amazon", "Sony", "LG", "Microsoft", "Nintendo",
    "HP", "Dell", "Lenovo", "Sonos", "Roku", "TP-Link", "Netgear", "Ubiquiti",
    "Espressif", "Raspberry Pi", "Intel", "Vizio", "Canon", "Epson", "Brother",
    "Xiaomi", "Belkin", "Nest", "Ring", "Philips", "Logitech", "D-Link", "Cisco",
    "Asus", "Huawei", "Synology", "QNAP", "Ecobee", "Wyze", "Zyxel", "Xerox",
]


def identify(hostname="", vendor="", model="", services=(), manufacturer="", is_gateway=False):
    """Returns a dict of auto_type/auto_brand/auto_model/auto_os guesses.
    These are only suggestions shown to the device's own owner in the UI -
    they can always be corrected by hand, which is what feeds future accuracy."""
    text = " ".join([hostname, vendor, manufacturer, model, " ".join(services)]).lower()

    category = "router" if is_gateway else next(
        (cat for pattern, cat in CATEGORY_RULES if re.search(pattern, text)), "unknown"
    )
    # Phone hostnames often drop the "Galaxy"/"iPhone" word and leave just a
    # model code (e.g. a Samsung host named "...-S26"); catch that combination.
    if category == "unknown" and "samsung" in text and re.search(r"\bs\d{2}\b", text):
        category = "mobile"

    brand = manufacturer
    if not brand:
        haystack = f"{vendor} {hostname} {model}".lower()
        brand = next(
            (b for b in KNOWN_BRANDS if re.search(rf"\b{re.escape(b.lower())}\b", haystack)), ""
        )
        if not brand and re.search(r"iphone|ipad|macbook|imac|homepod", haystack):
            brand = "Apple"

    os_name = ""
    if re.search(r"iphone|ipad", text):
        os_name = "iOS / iPadOS"
    elif re.search(r"macbook|imac|mac-?mini", text):
        os_name = "macOS"
    elif re.search(r"android|sm-[a-z]\d|pixel|galaxy", text) and category in ("mobile", "tablet"):
        os_name = "Android"
    elif re.search(r"windows|_smb\.|desktop-", text):
        os_name = "Windows"

    return {"auto_type": category, "auto_brand": brand, "auto_model": model, "auto_os": os_name}
