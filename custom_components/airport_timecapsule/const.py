"""Konstanten für AirPort Time Capsule."""
DOMAIN = "airport_timecapsule"

# Eigenschaften, die bei jedem Abruf gelesen werden
POLL_PROPS = ["syNm", "syVs", "syAP", "syUT", "sySN", "raSL", "dSpn", "MaSt", "sySt", "syDs", "raDS", "raNA", "SUEn", "leAc", "WiFi"]

# Diese Eigenschaften enthalten Passwörter und werden nie ausgelesen.
SECRET_PROPS = {"syPW", "WiFi", "usrd", "wbHP", "wbHU", "auNP", "pePW", "raSe", "raS2", "bsSK"}

# Werte der WiFi-Eigenschaft, die ohne Passwortrisiko angezeigt werden dürfen.
WIFI_SAFE_KEYS = {"raNm", "raCl", "raKT", "raRO", "raWC", "raMu", "raMd", "raPo", "raSt", "dWDS"}

# Kandidaten für den Diagnose-Dump. Weitere Namen können in probe.txt
# (eine Zeile pro Name, oder `scan:xx` für alle xx?-Namen) stehen.
PROBE_PROPS = [
    "MaSt", "sySt", "sySN", "syDs", "syRe", "time", "timz", "isAC", "leAc",
    "DRes", "fire", "waSM", "waRA", "waDC", "waDN", "laSM", "dhBg", "dhEn", "dhLe",
    "raDS", "raNA", "SUEn", "SUFq", "6cfg", "6Lad", "wbEn", "auRR", "prnI", "tACL",
    "raSL", "dSpn", "usbF", "syFl",
]
