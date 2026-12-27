#!/usr/bin/env python3
"""Times clean and incremental builds on a copy of this repository with an empty cache."""
import os, pathlib, shutil, statistics, subprocess, tempfile, time

repo = pathlib.Path(__file__).resolve().parent.parent
work = pathlib.Path(tempfile.mkdtemp(prefix="vein-time-"))
copy = work / "repo"
shutil.copytree(repo, copy, ignore=shutil.ignore_patterns(".git", ".blood", "vein"))
source = copy / "src" / "app.blood"
original = source.read_text()
env = dict(os.environ)


def run(*args):
    start = time.perf_counter()
    done = subprocess.run(["blood", *args], cwd=copy, env=env, capture_output=True, text=True)
    took = time.perf_counter() - start
    if done.returncode:
        raise SystemExit(f"blood {' '.join(args)} failed:\n{done.stdout}{done.stderr}")
    return took


def fresh(n):
    # the cache holds the store, the objects of the C sources and the downloaded packages, only the last are kept
    cache = work / f"cache{n}"
    shutil.copytree(packages, cache, symlinks=True)
    env["XDG_CACHE_HOME"] = str(cache)


def edit(n):
    # another constant in the body of a function, so that the code really changes
    source.write_text(original.replace("- 0.5) * 220.0", f"- 0.5) * {221 + n}.0"))


def show(name, times):
    print(f"{name:34} {statistics.median(times):6.2f} s   ({', '.join(f'{t:.2f}' for t in times)})", flush=True)


packages = work / "packages"
env["XDG_CACHE_HOME"] = str(packages)
run("pkg", "fetch")

BUILDS = {"check": ["check"], "dev build": ["build", "--dev"], "release build": ["build"]}
count = 0
try:
    for name, args in BUILDS.items():
        clean = []
        for _ in range(2):
            count += 1
            fresh(count)
            clean.append(run(*args))
        show(f"clean {name}", clean)
        show(f"{name}, nothing changed", [run(*args) for _ in range(3)])
        changed = []
        for i in range(3):
            edit(count * 10 + i)
            changed.append(run(*args))
        show(f"{name}, one line changed", changed)
finally:
    shutil.rmtree(work)
