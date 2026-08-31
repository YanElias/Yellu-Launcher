import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

HOST = os.environ.get("YELLU_HOST", "127.0.0.1")
PORT = int(os.environ.get("YELLU_PORT", "8765"))

PROFILE_FILE = BASE_DIR / "data" / "profile.json"
DATA_DIR = BASE_DIR / "data"
GAMES_DIR = Path(os.environ.get("YELLU_GAME_DIR", str(BASE_DIR / "games"))).expanduser()
SKINS_DIR = DATA_DIR / "skins"

DEFAULT_INSTANCES = [
    {
        "id": "yellu-1.8.9",
        "name": "Yellu 1.8.9",
        "version": "1.8.9",
        "loader": "Vanilla",
        "memory": 2048,
        "mods": []
    },
    {
        "id": "yellu-1.12.2",
        "name": "Yellu 1.12.2",
        "version": "1.12.2",
        "loader": "Vanilla",
        "memory": 2048,
        "mods": []
    },
    {
        "id": "yellu-1.20.1",
        "name": "Yellu 1.20.1",
        "version": "1.20.1",
        "loader": "Vanilla",
        "memory": 2048,
        "mods": []
    }
]

DEFAULT_SELECTED_INSTANCE_ID = "yellu-1.8.9"

JAVA_CANDIDATES = [
    Path.home() / ".local/share/PrismLauncher/java/jre-legacy/bin/java",
    Path.home() / ".local/share/PrismLauncher/java" / "bin" / "java",
    Path("/usr/bin/java"),
    Path("/usr/lib/jvm/default/bin/java"),
    Path("/usr/lib/jvm/java-21-openjdk-amd64/bin/java"),
    Path("/usr/lib/jvm/java-17-openjdk-amd64/bin/java"),
    Path("/usr/lib/jvm/java-11-openjdk-amd64/bin/java")
]

DEFAULT_MEMORY = {
    "min": "512M",
    "max": "2G"
}
