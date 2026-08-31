import json
import os
import signal
import subprocess
import sys
import threading
import time
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    from backend.downloader import install_version, list_versions
except ModuleNotFoundError:
    from downloader import install_version, list_versions

BASE_DIR = Path(__file__).resolve().parent.parent
PROFILE_FILE = BASE_DIR / "data" / "profile.json"

DEFAULT_PROFILE = {
    "profile": {
        "name": "YelluPlayer",
        "uuid": "00000000-0000-0000-0000-000000000000"
    },
    "skin": {
        "enabled": True,
        "file": "skins/skin.png",
        "model": "classic"
    },
    "cape": {
        "enabled": False,
        "file": None
    },
    "launcher": {
        "selectedVersion": "1.8.9",
        "memory": {
            "min": "512M",
            "max": "2G"
        }
    }
}

try:
    from backend.config import DEFAULT_INSTANCES, DEFAULT_SELECTED_INSTANCE_ID
except ModuleNotFoundError:
    from config import DEFAULT_INSTANCES, DEFAULT_SELECTED_INSTANCE_ID


# Estado do launcher em memória (usa valores padrão de `backend/config.py`).
LAUNCHER_STATE = {
    "instances": list(DEFAULT_INSTANCES),
    "selectedInstanceId": DEFAULT_SELECTED_INSTANCE_ID,
    "lastLaunch": None,
    "status": "idle"
}

# Instalações em progresso / progresso de download
LAUNCH_INSTALL = {
    "running": False,
    "version": None,
    "instanceName": None,
    "percent": 0,
    "message": None,
    "error": None
}


def load_profile_from_disk():
    if not PROFILE_FILE.exists():
        profile = json.loads(json.dumps(DEFAULT_PROFILE))
        save_profile_to_disk(profile)
        return profile

    try:
        with open(PROFILE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        if isinstance(data, dict):
            merged = json.loads(json.dumps(DEFAULT_PROFILE))
            merged.update(data)
            if isinstance(data.get("profile"), dict):
                merged["profile"].update(data["profile"])
            if isinstance(data.get("skin"), dict):
                merged["skin"].update(data["skin"])
            if isinstance(data.get("launcher"), dict):
                merged["launcher"].update(data["launcher"])
            return merged
        return json.loads(json.dumps(DEFAULT_PROFILE))
    except Exception:
        return json.loads(json.dumps(DEFAULT_PROFILE))


def save_profile_to_disk(profile):
    PROFILE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(PROFILE_FILE, "w", encoding="utf-8") as file:
        json.dump(profile, file, indent=4, ensure_ascii=False)


def load_state_from_disk():
    global LAUNCHER_STATE

    if not PROFILE_FILE.exists():
        return

    try:
        with open(PROFILE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if isinstance(data, dict):
            if isinstance(data.get("instances"), list):
                LAUNCHER_STATE["instances"] = data["instances"]

            if data.get("selectedInstanceId"):
                LAUNCHER_STATE["selectedInstanceId"] = data["selectedInstanceId"]

    except Exception:
        pass


def save_state_to_disk():
    PROFILE_FILE.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "instances": LAUNCHER_STATE["instances"],
        "selectedInstanceId": LAUNCHER_STATE["selectedInstanceId"],
        "lastLaunch": LAUNCHER_STATE["lastLaunch"],
        "status": LAUNCHER_STATE["status"]
    }

    # Salva também o perfil e o restante das config em um mesmo arquivo.
    existing = load_profile_from_disk()
    existing["instances"] = payload["instances"]
    existing["selectedInstanceId"] = payload["selectedInstanceId"]
    existing["lastLaunch"] = payload["lastLaunch"]
    existing["status"] = payload["status"]

    with open(PROFILE_FILE, "w", encoding="utf-8") as file:
        json.dump(existing, file, indent=4, ensure_ascii=False)


load_state_from_disk()


def detect_game_dir():
    candidates = [
        BASE_DIR / "games",
        BASE_DIR / "games" / "Yellu Client 1.8.9",
        Path.home() / ".minecraft",
        Path("/opt/minecraft")
    ]

    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return str(BASE_DIR / "games")


def detect_java_bin():
    candidates = [
        Path.home() / ".local/share/PrismLauncher/java/jre-legacy/bin/java",
        Path.home() / ".local/share/PrismLauncher/java" / "bin" / "java",
        Path("/usr/bin/java"),
        Path("/usr/lib/jvm/default/bin/java")
    ]

    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return str(candidate)
    return "java"


def launch_game(instance_id=None):
    if instance_id:
        LAUNCHER_STATE["selectedInstanceId"] = instance_id

    selected = None
    for instance in LAUNCHER_STATE["instances"]:
        if instance.get("id") == LAUNCHER_STATE["selectedInstanceId"]:
            selected = instance
            break

    if selected is None and LAUNCHER_STATE["instances"]:
        selected = LAUNCHER_STATE["instances"][0]

    if selected is None:
        return {"ok": False, "message": "Nenhuma instância disponível."}

    game_dir = os.environ.get("YELLU_GAME_DIR", detect_game_dir())
    java_bin = os.environ.get("YELLU_JAVA_BIN", detect_java_bin())

    launcher_path = BASE_DIR / "backend" / "launcher.py"
    if not launcher_path.exists():
        return {"ok": False, "message": "launcher.py não encontrado."}

    env = os.environ.copy()
    env["YELLU_GAME_DIR"] = str(game_dir)
    env["YELLU_JAVA_BIN"] = str(java_bin)

    profile = load_profile_from_disk()

    env["YELLU_PROFILE_NAME"] = str(profile.get("profile", {}).get("name", "YelluPlayer"))[:16]
    env["YELLU_PROFILE_UUID"] = str(profile.get("profile", {}).get("uuid", ""))
    env["YELLU_MEMORY_MIN"] = "512M"
    env["YELLU_MEMORY_MAX"] = "2G"

    LAUNCHER_STATE["status"] = "launching"
    LAUNCHER_STATE["lastLaunch"] = {
        "instanceId": selected["id"],
        "time": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    save_state_to_disk()

    try:
        # Validate launcher environment by calling launcher.py --validate
        try:
            proc = subprocess.run(
                [sys.executable, str(launcher_path), "--validate"],
                cwd=str(BASE_DIR),
                env=env,
                capture_output=True,
                text=True,
                timeout=10
            )
            if proc.returncode != 0:
                # Try parse JSON from stdout
                msg = proc.stdout.strip() or proc.stderr.strip()
                try:
                    data = json.loads(msg)
                    return {"ok": False, "message": data.get("errors") or data}
                except Exception:
                    return {"ok": False, "message": f"Validação falhou: {msg}"}
        except subprocess.TimeoutExpired:
            # validation timed out — proceed with caution
            pass

        subprocess.Popen(
            [sys.executable, str(launcher_path)],
            cwd=str(BASE_DIR),
            env=env,
            start_new_session=True
        )
        LAUNCHER_STATE["status"] = "running"
        save_state_to_disk()
        return {"ok": True, "message": f"Minecraft {selected['version']} foi iniciado."}
    except Exception as exc:
        LAUNCHER_STATE["status"] = "error"
        save_state_to_disk()
        return {"ok": False, "message": f"Erro ao iniciar: {exc}"}


class LauncherHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_cors_headers()
        self.end_headers()

    def do_GET(self):
        # CORS headers are added when sending a response (send_json / static files).
        print("[backend] GET", self.path)
        # Serve API endpoints
        if self.path == "/api/state":
            self.send_json({
                "instances": LAUNCHER_STATE["instances"],
                "selectedInstanceId": LAUNCHER_STATE["selectedInstanceId"],
                "status": LAUNCHER_STATE["status"],
                "lastLaunch": LAUNCHER_STATE["lastLaunch"]
            })
            return

        if self.path == "/api/profile":
            self.send_json(load_profile_from_disk())
            return

        if self.path.startswith("/api/launch-preview"):
            # Return the environment and JVM properties that would be used to launch the selected instance
            profile = load_profile_from_disk()
            env = {
                "YELLU_PROFILE_NAME": str(profile.get("profile", {}).get("name", "YelluPlayer"))[:16],
                "YELLU_PROFILE_UUID": str(profile.get("profile", {}).get("uuid", "")),
                "YELLU_MEMORY_MIN": "512M",
                "YELLU_MEMORY_MAX": "2G"
            }
            skin_texture = (profile.get("skin", {}).get("mineskin") or {}).get("texture") or {}
            jvm_props = {
                "-Dyellu.skin.value": skin_texture.get("value") or "",
                "-Dyellu.skin.signature": skin_texture.get("signature") or ""
            }

            self.send_json({"env": env, "jvmProps": jvm_props, "selectedInstanceId": LAUNCHER_STATE.get("selectedInstanceId")})
            return

        if self.path == "/api/versions":
            self.send_json({
                "versions": list_versions()[:20],
                "installed": LAUNCHER_STATE["instances"]
            })
            return
        # Status de instalação (background)
        if self.path == "/api/install-status":
            print('[backend] returning install-status', LAUNCH_INSTALL)
            self.send_json({
                "running": LAUNCH_INSTALL.get("running"),
                "version": LAUNCH_INSTALL.get("version"),
                "instanceName": LAUNCH_INSTALL.get("instanceName"),
                "percent": LAUNCH_INSTALL.get("percent"),
                "message": LAUNCH_INSTALL.get("message"),
                "error": LAUNCH_INSTALL.get("error")
            })
            return

        

        # Serve static files from workspace (data/, assets/, index.html)
        requested = self.path.split("?", 1)[0]

        if requested == "/" or requested == "" or requested == "/index.html":
            file_path = BASE_DIR / "index.html"
        else:
            # prevent path traversal
            safe_path = requested.lstrip("/")
            file_path = BASE_DIR / safe_path

        try:
            if file_path.exists() and file_path.is_file():
                ctype = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
                with open(file_path, "rb") as fh:
                    data = fh.read()

                self.send_response(200)
                self.send_cors_headers()
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
        except Exception:
            pass

        self.send_error(404)

    def do_POST(self):
        # CORS headers are added when sending a response (send_json).
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"

        try:
            payload = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            payload = {}

        if self.path == "/api/launch":
            instance_id = payload.get("instanceId")
            result = launch_game(instance_id)
            self.send_json(result)
            return

        if self.path == "/api/upload-skin":

            # Expect JSON: { "filename": "skin.png", "data": "data:image/png;base64,..." }
            filename = payload.get("filename")
            data = payload.get("data")

            if not filename or not data:
                self.send_json({"ok": False, "message": "filename e data são necessários."})
                return

            # strip data URL prefix if present
            if isinstance(data, str) and data.startswith("data:"):
                try:
                    data = data.split(",", 1)[1]
                except Exception:
                    pass

            try:
                binary = bytes()
                import base64
                binary = base64.b64decode(data)

                # Basic validation: require reasonable file size and PNG dimensions
                if len(binary) < 200:
                    self.send_json({"ok": False, "message": "Imagem muito pequena. Use uma skin PNG válida (ex.: 64x64)."})
                    return

                # If PNG, parse IHDR for dimensions
                def parse_png_size(bts):
                    try:
                        if bts[:8] != b"\x89PNG\r\n\x1a\n":
                            return None
                        # IHDR chunk starts at byte 8: length(4) + 'IHDR'(4) + data
                        ihdr = bts[8:8+8+13]
                        if len(ihdr) < 8+13:
                            return None
                        # skip length (4), check 'IHDR'
                        if ihdr[4:8] != b"IHDR":
                            return None
                        width = int.from_bytes(ihdr[8:12], 'big')
                        height = int.from_bytes(ihdr[12:16], 'big')
                        return (width, height)
                    except Exception:
                        return None

                size = parse_png_size(binary)
                if size:
                    w, h = size
                    if w < 16 or h < 16:
                        self.send_json({"ok": False, "message": f"Imagem pequena demais ({w}x{h}). Use ao menos 16x16 ou preferencialmente 64x64."})
                        return

                target_dir = BASE_DIR / "data" / "skins"
                target_dir.mkdir(parents=True, exist_ok=True)

                target_file = target_dir / filename
                with open(target_file, "wb") as fh:
                    fh.write(binary)

                # Update profile to point to the skin
                profile = load_profile_from_disk()
                profile.setdefault("skin", {})
                profile["skin"]["file"] = f"skins/{filename}"
                save_profile_to_disk(profile)

                self.send_json({"ok": True, "file": f"data/skins/{filename}", "profile": profile})
                return

            except Exception as exc:
                self.send_json({"ok": False, "message": str(exc)})
                return

        if self.path == "/api/instances":
            if isinstance(payload.get("instances"), list):
                LAUNCHER_STATE["instances"] = payload["instances"]

            if payload.get("selectedInstanceId"):
                LAUNCHER_STATE["selectedInstanceId"] = payload["selectedInstanceId"]

            save_state_to_disk()
            self.send_json({"ok": True, "instances": LAUNCHER_STATE["instances"]})
            return

        if self.path == "/api/create-instance":
            # Create a custom instance entry without performing install
            inst = payload if isinstance(payload, dict) else {}
            name = inst.get("name") or inst.get("instanceName") or f"Custom {inst.get('version', '')}"
            version = inst.get("version") or inst.get("versionId") or "1.20.1"
            loader = inst.get("loader") or "Vanilla"
            memory = int(inst.get("memory") or 2048)
            instance_id = inst.get("id") or f"custom-{version}-{abs(hash(name))}".lower().replace(" ", "-")

            instance = {
                "id": instance_id,
                "name": name,
                "version": version,
                "loader": loader,
                "memory": memory,
                "mods": [],
            }

            # avoid duplicates
            if not any(item.get("id") == instance["id"] for item in LAUNCHER_STATE["instances"]):
                LAUNCHER_STATE["instances"].append(instance)
            LAUNCHER_STATE["selectedInstanceId"] = instance["id"]
            save_state_to_disk()

            self.send_json({"ok": True, "instance": instance})
            return

        if self.path == "/api/profile":
            profile = payload if isinstance(payload, dict) else {}
            merged = load_profile_from_disk()
            if isinstance(profile.get("profile"), dict):
                merged["profile"].update(profile["profile"])
            if isinstance(profile.get("skin"), dict):
                merged["skin"].update(profile["skin"])
            if isinstance(profile.get("cape"), dict):
                merged["cape"].update(profile["cape"])
            if isinstance(profile.get("launcher"), dict):
                merged["launcher"].update(profile["launcher"])
            save_profile_to_disk(merged)
            self.send_json({"ok": True, "profile": merged})
            return

        if self.path == "/api/install":
            version_id = payload.get("versionId") or payload.get("id")
            instance_name = payload.get("instanceName") or version_id

            if not version_id:
                self.send_json({"ok": False, "message": "Versão não informada."})
                return

            # Se já estiver em execução, recuse
            if LAUNCH_INSTALL.get("running"):
                self.send_json({"ok": False, "message": "Outra instalação já está em andamento."})
                return

            # Run install in background thread and update LAUNCH_INSTALL
            def run_install(version_id_local, instance_name_local):
                try:
                    LAUNCH_INSTALL["running"] = True
                    LAUNCH_INSTALL["version"] = version_id_local
                    LAUNCH_INSTALL["instanceName"] = instance_name_local
                    LAUNCH_INSTALL["percent"] = 0
                    LAUNCH_INSTALL["message"] = "Resolvendo manifest..."
                    LAUNCH_INSTALL["error"] = None

                    # Stage 1
                    time.sleep(0.5)
                    LAUNCH_INSTALL["percent"] = 10
                    LAUNCH_INSTALL["message"] = "Baixando metadados..."

                    # Progress callback updates LAUNCH_INSTALL during downloads
                    def progress_cb(downloaded, total, url=None):
                        try:
                            sub = float(downloaded) / float(total) if total else 0.0
                        except Exception:
                            sub = 0.0
                        percent = 10 + int(sub * 80)
                        if percent > 90:
                            percent = 90
                        LAUNCH_INSTALL["percent"] = percent
                        if url:
                            LAUNCH_INSTALL["message"] = f"Baixando {url} ({percent}%)"

                    result = install_version(version_id_local, instance_name_local, progress_callback=progress_cb)

                    # Stage finish
                    LAUNCH_INSTALL["percent"] = 100
                    LAUNCH_INSTALL["message"] = "Instalação concluída"

                    instance = {
                        "id": f"yellu-{version_id_local}",
                        "name": instance_name_local,
                        "version": version_id_local,
                        "loader": "Vanilla",
                        "memory": 2048,
                        "mods": []
                    }

                    if not any(item.get("id") == instance["id"] for item in LAUNCHER_STATE["instances"]):
                        LAUNCHER_STATE["instances"].append(instance)
                        LAUNCHER_STATE["selectedInstanceId"] = instance["id"]
                        save_state_to_disk()

                except Exception as exc:
                    LAUNCH_INSTALL["error"] = str(exc)
                    LAUNCH_INSTALL["message"] = f"Erro: {exc}"
                finally:
                    LAUNCH_INSTALL["running"] = False

            thread = threading.Thread(target=run_install, args=(version_id, instance_name), daemon=True)
            thread.start()

            self.send_json({"ok": True, "message": f"Instalação de {version_id} iniciada."})
            return

        if self.path == "/api/install-status":
            self.send_json({
                "running": LAUNCH_INSTALL.get("running"),
                "version": LAUNCH_INSTALL.get("version"),
                "instanceName": LAUNCH_INSTALL.get("instanceName"),
                "percent": LAUNCH_INSTALL.get("percent"),
                "message": LAUNCH_INSTALL.get("message"),
                "error": LAUNCH_INSTALL.get("error")
            })
            return

        self.send_error(404)

    def send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Accept")

    def send_json(self, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


def run_server(host=None, port=None):
    host = host or os.environ.get("YELLU_HOST", "127.0.0.1")
    port = int(os.environ.get("YELLU_PORT", port or 8765))

    try:
        server = ThreadingHTTPServer((host, port), LauncherHandler)
    except OSError as exc:
        if exc.errno == 98:
            print(f"A porta {port} já está em uso em {host}.")
            print("O backend já pode estar rodando em outra sessão.")
            print("Para reiniciar, use: pkill -f 'python backend/main.py' ou lsof -i :8765")
            return False
        raise

    print(f"Yellu Launcher backend rodando em http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

    return True


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--launch":
        instance_id = sys.argv[2] if len(sys.argv) > 2 else None
        print(json.dumps(launch_game(instance_id), ensure_ascii=False))
    else:
        sys.exit(0 if run_server() else 1)
