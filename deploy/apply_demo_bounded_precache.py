"""Limit Demo offline warm-up requests without changing admission or response handling."""
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = "c7b14528972304b2a87ade5273d546cfad9c9fde683a8221d89c6e62ce76cfe6"
PREVIOUS_CACHE = "ui162-demo-work-rest-hr-tab"
CACHE = "ui162-demo-bounded-precache"

OLD = "self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(ASSETS)).then(()=>self.skipWaiting())));"
NEW = """async function installDemoShell() {
  const existed = await caches.has(CACHE);
  const cache = await caches.open(CACHE);
  // Each release has a new cache name. If the same revision is being repaired,
  // keep any already-published entries intact while filling its missing files.
  const existing = existed ? await cache.keys() : [];
  const saved = new Set(existing.map(request => request.url));
  const missing = ASSETS.filter(path => !saved.has(new URL(path, self.location.href).href));
  const added = [];
  try {
    // addAll commits each small batch together, including response validation.
    // Leave upstream capacity available for foreground screens and other visits.
    const batchSize = 4;
    for (let first = 0; first < missing.length; first += batchSize) {
      const batch = missing.slice(first, first + batchSize);
      await cache.addAll(batch);
      added.push(...batch);
    }
  } catch (error) {
    if (existed) {
      for (const path of added) await cache.delete(path);
    } else {
      await caches.delete(CACHE);
    }
    throw error;
  }
  await self.skipWaiting();
}
self.addEventListener('install', event => event.waitUntil(installDemoShell()));"""


def install(source):
    if source.count(OLD) != 1:
        raise ValueError("Unexpected Demo service-worker installer")
    return source.replace(OLD, NEW)


def transforms():
    return {"app/static/sw.js": install}


if __name__ == "__main__":
    runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"](
        Path(sys.argv[1]), parent=PARENT, overlays=(Path(__file__).name,),
        previous_cache=PREVIOUS_CACHE, cache=CACHE, suffix="demo-bounded-precache",
        scope="Limit concurrent Demo offline-shell preparation and preserve the last complete cache on failure.")
