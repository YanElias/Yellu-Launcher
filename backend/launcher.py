import json
import os
import subprocess
import sys
import uuid
import time
import hashlib
import mimetypes
import urllib.request
import urllib.error
from pathlib import Path


# Simple, import-safe launcher module for Yellu
# - When imported nothing runs
# - When executed as __main__ it supports:
#    --validate  -> prints JSON {ok: true} or {ok: false, errors: [...]}
#    (no flags)  -> attempts to update Mineskin and run the game


BASE_DIR = Path(__file__).resolve().parent.parent

GAME_DIR = Path(os.environ.get("YELLU_GAME_DIR", str(BASE_DIR / "games"))).expanduser()
LIB_DIR = BASE_DIR / "lib" / "game"
VERSION_JSON = GAME_DIR / "version.json"
PROFILE_FILE = BASE_DIR / "data" / "profile.json"
SKIN_FILE = BASE_DIR / "data" / "skins" / "skin.png"
ASSETS_DIR = BASE_DIR / "assets"


def find_java_executable():
    candidates = [
        Path.home() / ".local/share/PrismLauncher/java/jre-legacy/bin/java",
        Path.home() / ".local/share/PrismLauncher/java" / "bin" / "java",
        Path("/usr/bin/java"),
        Path("/usr/lib/jvm/default/bin/java"),
        Path("/usr/lib/jvm/java-17-openjdk-amd64/bin/java"),
        Path("/usr/lib/jvm/java-11-openjdk-amd64/bin/java"),
    ]

    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return str(candidate)

    # fallback to system `java`
    return "java"


def get_java_bin():
    env = os.environ.get("YELLU_JAVA_BIN")
    if env:
        return str(Path(env).expanduser())
    return find_java_executable()


JAVA = get_java_bin()

# Mineskin
MINESKIN_API_KEY = os.environ.get("MINESKIN_API_KEY")
MINESKIN_QUEUE_URL = "https://api.mineskin.org/v2/queue"


DEFAULT_PROFILE = {
    "profile": {"name": "YelluPlayer", "uuid": str(uuid.uuid4())},
    "skin": {"enabled": True, "file": "skins/skin.png", "model": "classic", "mineskin": {"enabled": True, "skinHash": None, "texture": {"value": None, "signature": None}}},
    "launcher": {"selectedVersion": "1.8.9", "memory": {"min": "512M", "max": "2G"}},
}


def save_profile(profile):
    PROFILE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = PROFILE_FILE.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(profile, fh, indent=4, ensure_ascii=False)
    tmp.replace(PROFILE_FILE)


def load_profile():
    if not PROFILE_FILE.exists():
        save_profile(DEFAULT_PROFILE)
        return DEFAULT_PROFILE.copy()
    try:
        with open(PROFILE_FILE, "r", encoding="utf-8") as fh:
            profile = json.load(fh)
            # merge defaults
            merged = json.loads(json.dumps(DEFAULT_PROFILE))
            if isinstance(profile, dict):
                merged.update(profile)
                if isinstance(profile.get("profile"), dict):
                    merged["profile"].update(profile["profile"])
                if isinstance(profile.get("skin"), dict):
                    merged["skin"].update(profile["skin"])
            return merged
    except Exception:
        return DEFAULT_PROFILE.copy()


def get_skin_hash():
    if not SKIN_FILE.exists():
        return None
    sha = hashlib.sha256()
    with open(SKIN_FILE, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            sha.update(chunk)
    return sha.hexdigest()


def create_multipart(field_name, filename, file_data, content_type):
    boundary = "----YelluClient" + uuid.uuid4().hex
    body = bytearray()
    body.extend(("--" + boundary + "\r\n").encode())
    body.extend((f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n').encode())
    body.extend(("Content-Type: " + content_type + "\r\n\r\n").encode())
    body.extend(file_data)
    body.extend(("\r\n--" + boundary + "--\r\n").encode())
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def wait_for_mineskin_job(job_id, timeout=60):
    url = f"https://api.mineskin.org/v2/queue/{job_id}"
    for _ in range(int(timeout / 2)):
        try:
            req = urllib.request.Request(url, method="GET")
            req.add_header("Authorization", "Bearer " + (MINESKIN_API_KEY or ""))
            req.add_header("Accept", "application/json")
            with urllib.request.urlopen(req, timeout=10) as resp:
                res = json.loads(resp.read().decode("utf-8"))
            status = str(res.get("status", "")).lower()
            if res.get("skin"):
                return res
            if status in ("failed", "error"):
                return None
        except Exception:
            pass
        time.sleep(2)
    return None


def upload_skin_to_mineskin():
    if not SKIN_FILE.exists() or not MINESKIN_API_KEY:
        return None
    try:
        with open(SKIN_FILE, "rb") as fh:
            data = fh.read()
        body, content_type = create_multipart("file", "skin.png", data, "image/png")
        req = urllib.request.Request(MINESKIN_QUEUE_URL, data=body, method="POST")
        req.add_header("Authorization", "Bearer " + MINESKIN_API_KEY)
        req.add_header("Content-Type", content_type)
        req.add_header("Accept", "application/json")
        with urllib.request.urlopen(req, timeout=30) as resp:
            res = json.loads(resp.read().decode("utf-8"))
        if res.get("skin") and res["skin"].get("texture"):
            return res
        job_id = res.get("jobId") or res.get("job") or res.get("id")
        if job_id:
            return wait_for_mineskin_job(job_id)
        return None
    except Exception:
        return None


def extract_texture(result):
    try:
        skin = result["skin"]
        texture = skin["texture"]["data"]
        return {"value": texture["value"], "signature": texture["signature"]}
    except Exception:
        return None


def update_mineskin(profile):
    try:
        if not profile.get("skin", {}).get("enabled", True):
            return profile
        if not SKIN_FILE.exists() or not MINESKIN_API_KEY:
            return profile
        skin_hash = get_skin_hash()
        cached = profile.get("skin", {}).get("mineskin", {}).get("skinHash")
        texture = profile.get("skin", {}).get("mineskin", {}).get("texture", {})
        if cached == skin_hash and texture.get("value") and texture.get("signature"):
            return profile
        res = upload_skin_to_mineskin()
        if not res:
            return profile
        t = extract_texture(res)
        if not t:
            return profile
        profile.setdefault("skin", {}).setdefault("mineskin", {})["skinHash"] = skin_hash
        profile["skin"]["mineskin"]["texture"] = t
        save_profile(profile)
        return profile
    except Exception:
        return profile


def maven_to_path(name):
    parts = name.split(":")
    if len(parts) < 3:
        return None
    group, artifact, version = parts[0], parts[1], parts[2]
    classifier = parts[3] if len(parts) >= 4 else None
    group_path = group.replace(".", "/")
    base_dir = LIB_DIR / group_path / artifact / version
    if classifier:
        filename = f"{artifact}-{version}-{classifier}.jar"
    else:
        filename = f"{artifact}-{version}.jar"
    return base_dir / filename


def find_library(name):
    normal = maven_to_path(name)
    if normal and normal.exists():
        return normal
    if normal:
        parent = normal.parent
        if parent.exists():
            jars = list(parent.glob("*.jar"))
            if "net.minecraftforge:forge:" in name:
                for j in jars:
                    if "-universal.jar" in j.name:
                        return j
            if len(jars) == 1:
                return jars[0]
    return None


def build_classpath_and_args(version_meta, profile):
    mc_version = version_meta.get("minecraftVersion")
    libraries = version_meta.get("libraries", [])
    natives = version_meta.get("natives", [])
    classpath = []
    for lib in libraries:
        p = find_library(lib)
        if p:
            classpath.append(str(p))
    game_jar = Path(version_meta.get("instanceDir", "")) / version_meta.get("gameJar", "minecraft.jar")
    if not game_jar.exists():
        # try standard location
        possible = LIB_DIR / "com" / "mojang" / "minecraft" / mc_version / version_meta.get("gameJar", "minecraft.jar")
        if possible.exists():
            game_jar = possible
    classpath.append(str(game_jar))
    cp = os.pathsep.join(classpath)
    # game args: use any provided 'gameArguments' or 'arguments'
    game_args = []
    # prepare skin props
    skin_props = []
    if profile.get("skin") and profile["skin"].get("mineskin"):
        tex = profile["skin"]["mineskin"].get("texture", {})
        skin_props = [f"-Dyellu.skin.value={tex.get('value','')}", f"-Dyellu.skin.signature={tex.get('signature','')}"]
    return cp, skin_props, game_args


def run_game(profile):
    # Load version.json
    if not VERSION_JSON.exists():
        raise FileNotFoundError(f"version.json not found: {VERSION_JSON}")
    with open(VERSION_JSON, "r", encoding="utf-8") as fh:
        version = json.load(fh)
    cp, skin_props, game_args = build_classpath_and_args(version, profile)
    java = get_java_bin()
    mem_min = os.environ.get("YELLU_MEMORY_MIN", "512M")
    mem_max = os.environ.get("YELLU_MEMORY_MAX", "2G")
    cmd = [java, f"-Xmx{mem_max}", f"-Xms{mem_min}", f"-Djava.library.path={GAME_DIR / 'natives'}", "-cp", cp, version.get("mainClass")] + skin_props + game_args
    try:
        result = subprocess.run(cmd, cwd=GAME_DIR)
        return result.returncode
    except FileNotFoundError:
        raise


def validate_environment():
    problems = []
    if not GAME_DIR.exists():
        problems.append(f"game_dir_missing: {GAME_DIR}")
    if not get_java_bin():
        problems.append("java_not_found")
    if not VERSION_JSON.exists():
        problems.append(f"version_json_missing: {VERSION_JSON}")
    return problems


def main():
    profile = load_profile()
    if "--validate" in sys.argv:
        problems = validate_environment()
        if problems:
            print(json.dumps({"ok": False, "errors": problems}))
            sys.exit(1)
        print(json.dumps({"ok": True}))
        sys.exit(0)
    # Normal run
    profile = update_mineskin(profile)
    rc = run_game(profile)
    sys.exit(rc or 0)


if __name__ == "__main__":
    main()
