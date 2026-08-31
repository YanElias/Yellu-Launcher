import hashlib
import json
import os
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    from backend.config import BASE_DIR, DATA_DIR, GAMES_DIR, JAVA_CANDIDATES, DEFAULT_MEMORY
except ModuleNotFoundError:
    from config import BASE_DIR, DATA_DIR, GAMES_DIR, JAVA_CANDIDATES, DEFAULT_MEMORY


MOJANG_VERSION_MANIFEST = "https://launchermeta.mojang.com/mc/game/version_manifest_v2.json"
MINECRAFT_RESOURCES = "https://resources.download.minecraft.net"


def fetch_json(url):
    request = urllib.request.Request(url, headers={
        "User-Agent": "YelluLauncher/1.0"
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def sha1sum(path):
    digest = hashlib.sha1()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_dir(path):
    path.mkdir(parents=True, exist_ok=True)


def download_file(url, destination, progress_callback=None):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    request = urllib.request.Request(url, headers={
        "User-Agent": "YelluLauncher/1.0"
    })

    with urllib.request.urlopen(request, timeout=60) as response, open(destination, "wb") as file:
        total = None
        try:
            total = int(response.getheader("Content-Length") or 0) or None
        except Exception:
            total = None

        downloaded = 0
        chunk_size = 65536
        while True:
            chunk = response.read(chunk_size)
            if not chunk:
                break
            file.write(chunk)
            downloaded += len(chunk)
            if progress_callback:
                try:
                    progress_callback(downloaded, total, url)
                except Exception:
                    pass

    return destination


def get_version_manifest():
    data = fetch_json(MOJANG_VERSION_MANIFEST)
    return data.get("versions", [])


def list_versions():
    versions = get_version_manifest()
    result = []
    for entry in versions:
        result.append({
            "id": entry.get("id"),
            "type": entry.get("type"),
            "url": entry.get("url"),
            "releaseTime": entry.get("releaseTime"),
            "time": entry.get("time")
        })
    return result


def find_version_entry(version_id):
    for entry in get_version_manifest():
        if entry.get("id") == version_id:
            return entry
    return None


def resolve_version_json(version_id):
    entry = find_version_entry(version_id)
    if not entry:
        raise FileNotFoundError(f"Versão {version_id} não encontrada no manifest.")
    return fetch_json(entry["url"])


def download_library_jar(library, target_root, progress_callback=None):
    downloads = library.get("downloads", {})
    artifact = downloads.get("artifact")
    if not artifact:
        return None

    url = artifact.get("url")
    path = artifact.get("path")
    if not url or not path:
        return None

    file_path = target_root / path
    if file_path.exists():
        return file_path

    download_file(url, file_path, progress_callback=progress_callback)
    return file_path


def download_native_library(library, target_root, progress_callback=None):
    downloads = library.get("downloads", {})
    natives = library.get("natives", {})
    if not natives:
        return None

    os_name = sys.platform
    native_key = None
    if os_name.startswith("linux"):
        native_key = natives.get("linux")
    elif os_name.startswith("darwin"):
        native_key = natives.get("osx")
    elif os_name.startswith("win"):
        native_key = natives.get("windows")

    if not native_key:
        return None

    native_url = downloads.get("classifiers", {}).get(native_key)
    if not native_url:
        return None

    native_path = target_root / native_url["path"]
    if not native_path.exists():
        download_file(native_url["url"], native_path, progress_callback=progress_callback)

    return native_path


def prepare_instance(version_id, instance_name=None, progress_callback=None):
    version = resolve_version_json(version_id)
    instance_name = instance_name or version_id

    instance_dir = GAMES_DIR / instance_name
    instance_dir.mkdir(parents=True, exist_ok=True)

    client = version.get("downloads", {}).get("client")
    jar_path = instance_dir / "minecraft.jar"
    if client and client.get("url"):
        if not jar_path.exists():
            download_file(client["url"], jar_path, progress_callback=progress_callback)
    else:
        if not jar_path.exists():
            raise FileNotFoundError(f"Cliente MCP do jogo não encontrado para a versão {version_id}.")

    libraries_root = BASE_DIR / "lib" / "game"
    libraries_root.mkdir(parents=True, exist_ok=True)

    library_names = []
    for library in version.get("libraries", []):
        lib_name = library.get("name")
        if lib_name:
            library_names.append(lib_name)

        jar = download_library_jar(library, libraries_root, progress_callback=progress_callback)
        if jar is not None:
            continue

        native = download_native_library(library, libraries_root, progress_callback=progress_callback)
        if native is not None:
            continue

    asset_index = version.get("assetIndex")
    if asset_index and asset_index.get("url"):
        asset_dir = BASE_DIR / "assets"
        asset_dir.mkdir(parents=True, exist_ok=True)
        index_file = asset_dir / "indexes" / f"{version_id}.json"
        index_file.parent.mkdir(parents=True, exist_ok=True)
        if not index_file.exists():
            download_file(asset_index["url"], index_file, progress_callback=progress_callback)

    version_meta = {
        "minecraftVersion": version.get("id"),
        "forgeVersion": "",
        "mainClass": version.get("mainClass"),
        "tweakClass": version.get("tweakClass", "net.minecraftforge.fml.common.launcher.FMLTweaker"),
        "gameJar": "minecraft.jar",
        "libraries": library_names,
        "natives": [
            lib.get("name") for lib in version.get("libraries", [])
            if lib.get("natives")
        ],
        "instanceName": instance_name,
        "downloadedAt": __import__("datetime").datetime.utcnow().isoformat() + "Z"
    }

    with open(instance_dir / "version.json", "w", encoding="utf-8") as file:
        json.dump(version_meta, file, indent=4, ensure_ascii=False)

    return {
        "instanceDir": str(instance_dir),
        "version": version_id,
        "jar": str(jar_path),
        "versionJson": str(instance_dir / "version.json")
    }


def install_version(version_id, instance_name=None, progress_callback=None):
    return prepare_instance(version_id, instance_name, progress_callback=progress_callback)


if __name__ == "__main__":
    version_id = sys.argv[1] if len(sys.argv) > 1 else "1.8.9"
    try:
        result = install_version(version_id)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as exc:
        print(f"ERRO: {exc}")
        raise
