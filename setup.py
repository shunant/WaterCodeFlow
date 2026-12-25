
import glob
import os
import shutil
import subprocess
import sys
import hashlib

from setuptools import Extension, setup

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
C_FILE = os.path.join(BASE_DIR, "protect_variables.c")
HASH_FILE = os.path.join(BASE_DIR, "protect_variables.sha256")

def get_file_hash(filepath):
    with open(filepath, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def needs_rebuild():
    if not os.path.exists(HASH_FILE):
        return True

    if not os.path.exists(C_FILE):
        raise FileNotFoundError(C_FILE)

    with open(HASH_FILE, "r") as f:
        compiled_hash = f.read().strip()

    return get_file_hash(C_FILE) != compiled_hash


def record_build_hash():
    with open(HASH_FILE, "w") as f:
        f.write(get_file_hash(C_FILE))


def rebuild():
    shutil.rmtree(os.path.join(BASE_DIR, "build"), ignore_errors=True)

    for path in glob.glob(os.path.join(BASE_DIR, "*.egg-info")):
        shutil.rmtree(path, ignore_errors=True)

    for so_file in glob.glob(
        os.path.join(BASE_DIR, "protect_variables*.so")
    ):
        os.remove(so_file)

    try:
        subprocess.run(
            [
                sys.executable,
                __file__,
                "build_ext",
                "--inplace",
                "--force"
            ],
            cwd=BASE_DIR,
            check=True
        )

        record_build_hash()

    finally:
        shutil.rmtree(
            os.path.join(BASE_DIR, "build"),
            ignore_errors=True
        )


def rebuild_if_needed():
    if needs_rebuild():
        print("Rebuilding protect_variables...")
        rebuild()
    else:
        print("protect_variables is already up to date.")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        setup(
            name="protect_variables",
            ext_modules=[
                Extension(
                    "protect_variables",
                    [C_FILE],
                )
            ],
        )
    else:
        rebuild_if_needed()