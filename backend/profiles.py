import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
PROFILE_FILE = DATA_DIR / "profile.json"
SKINS_DIR = DATA_DIR / "skins"


DEFAULT_PROFILE = {
    "profile": {
        "name": "YelluPlayer",
        "uuid": "00000000-0000-0000-0000-000000000000"
    },

    "skin": {
        "enabled": False,
        "file": None,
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


def ensure_directories():

    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    SKINS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


def create_profile():

    ensure_directories()

    if not PROFILE_FILE.exists():

        with open(
            PROFILE_FILE,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                DEFAULT_PROFILE,
                file,
                indent=4,
                ensure_ascii=False
            )


def load_profile():

    create_profile()

    with open(
        PROFILE_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


def save_profile(profile):

    ensure_directories()

    with open(
        PROFILE_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            profile,
            file,
            indent=4,
            ensure_ascii=False
        )


def set_username(username):

    profile = load_profile()

    username = username.strip()

    if not username:
        username = "YelluPlayer"

    username = username[:16]

    profile["profile"]["name"] = username

    save_profile(profile)


def set_skin(filename, model="classic"):

    profile = load_profile()

    profile["skin"]["enabled"] = True
    profile["skin"]["file"] = f"skins/{filename}"
    profile["skin"]["model"] = model

    save_profile(profile)


def remove_skin():

    profile = load_profile()

    profile["skin"]["enabled"] = False
    profile["skin"]["file"] = None

    save_profile(profile)


def get_skin_path():

    profile = load_profile()

    skin = profile.get("skin", {})

    if not skin.get("enabled"):
        return None

    filename = skin.get("file")

    if not filename:
        return None

    path = DATA_DIR / filename

    if not path.exists():
        return None

    return path