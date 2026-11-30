"""
A frontend szerveroldali része szándékosan minimális: csak HTML-vázat,
a Web App Manifestet és a Service Workert szolgálja ki. Üzleti logika
és hitelesítés nincs benne: a hitelesítést a kliens JWT-vel végzi az API felé.
"""
import json
from pathlib import Path

from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.template.loader import render_to_string
from django.views.decorators.cache import never_cache

# A Service Worker által előre gyorsítótárazott statikus fájlok: a `static/courier_pwa/`
# alatti css/, js/, icons/ és vendor/ mappák tartalma, automatikusan felderítve.
_STATIC_ROOT = Path(__file__).resolve().parent / "static" / "courier_pwa"
_PRECACHE_DIRS = ("css", "js", "icons", "vendor")
_PRECACHE_EXT = {".css", ".js", ".png", ".svg", ".woff2"}


def _precache_static():
    for folder in _PRECACHE_DIRS:
        for path in sorted((_STATIC_ROOT / folder).rglob("*")):
            if path.is_file() and path.suffix in _PRECACHE_EXT:
                yield path.relative_to(_STATIC_ROOT).as_posix()


# A cache-verzió növelésével a régi gyorsítótár törlődik az új SW aktiválásakor.
CACHE_VERSION = getattr(settings, "COURIER_PWA_CACHE_VERSION", "v1")


def _static(path):
    return static(f"courier_pwa/{path}")


def auth_shell(request):
    return render(request, "courier_pwa/auth.html")

def app_shell(request):
    return render(
        request,
        "courier_pwa/app.html",
        # Web Push VAPID PUBLIKUS kulcs (nem titkos). A privát kulcs kizárólag a backendnél lehet.
        {"vapid_public_key": getattr(settings, "VAPID_PUBLIC_KEY", "")},
    )


def offline_page(request):
    return render(request, "courier_pwa/offline.html")


@never_cache
def manifest(request):
    body = render_to_string(
        "courier_pwa/manifest.webmanifest",
        {
            "start_url": "/app/",
            "icon_192": _static("icons/icon-192.png"),
            "icon_512": _static("icons/icon-512.png"),
            "icon_maskable": _static("icons/icon-maskable-512.png"),
        },
        request=request,
    )
    return HttpResponse(body, content_type="application/manifest+json")


@never_cache
def service_worker(request):
    precache = [_static(p) for p in _precache_static()]
    precache += ["/app/", "/offline/"]
    body = render_to_string(
        "courier_pwa/sw.js",
        {
            # JSON-ként adjuk át: a sablonban autoescape nélkül kerül a JS-be.
            "config_json": json.dumps(
                {
                    "cacheVersion": CACHE_VERSION,
                    "precache": precache,
                    "staticPrefix": static("courier_pwa/"),
                    "iconUrl": _static("icons/icon-192.png"),
                    "debug": settings.DEBUG,
                }
            ),
        },
        request=request,
    )
    response = HttpResponse(body, content_type="application/javascript")
    # Engedi, hogy a /sw.js a teljes origint (scope: "/") irányítsa.
    response["Service-Worker-Allowed"] = "/"
    return response
