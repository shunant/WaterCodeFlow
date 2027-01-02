import glob
import os
import shutil
import subprocess
import sys
import hashlib

from setuptools import Extension, setup

os.makedirs("SHA", exist_ok=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(BASE_DIR, "SHA"), exist_ok=True)

C_FILE = os.path.join(BASE_DIR, "protect_variables.c")
C_HASH_FILE = os.path.join(BASE_DIR, "SHA/protect_variables.sha256")

CPP_FILE = os.path.join(BASE_DIR, "line_filter.cpp")
CPP_HASH_FILE = os.path.join(BASE_DIR, "SHA/line_filter.sha256")

# Sentinel passed via argv so the setup() branch knows which single
# module to build for this subprocess invocation.
BUILD_TARGET_ENV_VAR = "NATIVE_EXT_BUILD_TARGET"


def get_file_hash(filepath):
    with open(filepath, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def needs_rebuild(source_file, hash_file):
    if not os.path.exists(hash_file):
        return True

    if not os.path.exists(source_file):
        raise FileNotFoundError(source_file)

    with open(hash_file, "r") as f:
        compiled_hash = f.read().strip()

    return get_file_hash(source_file) != compiled_hash


def record_build_hash(source_file, hash_file):
    with open(hash_file, "w") as f:
        f.write(get_file_hash(source_file))


def _rebuild_one(module_name):
    shutil.rmtree(os.path.join(BASE_DIR, "build"), ignore_errors=True)

    for path in glob.glob(os.path.join(BASE_DIR, "*.egg-info")):
        shutil.rmtree(path, ignore_errors=True)

    for so_file in glob.glob(os.path.join(BASE_DIR, f"{module_name}*.so")):
        os.remove(so_file)

    try:
        env = os.environ.copy()
        env[BUILD_TARGET_ENV_VAR] = module_name

        subprocess.run(
            [sys.executable, __file__, "build_ext", "--inplace", "--force"],
            cwd=BASE_DIR,
            check=True,
            env=env,
        )
    finally:
        shutil.rmtree(os.path.join(BASE_DIR, "build"), ignore_errors=True)


def setup_protect_variables_if_needed():
    if needs_rebuild(C_FILE, C_HASH_FILE):
        print("Rebuilding protect_variables...")
        _rebuild_one("protect_variables")
        record_build_hash(C_FILE, C_HASH_FILE)
    else:
        print("protect_variables is already up to date.")


def setup_line_filter_if_needed():
    if needs_rebuild(CPP_FILE, CPP_HASH_FILE):
        print("Rebuilding line_filter...")
        _rebuild_one("line_filter")
        record_build_hash(CPP_FILE, CPP_HASH_FILE)
    else:
        print("line_filter is already up to date.")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        target = os.environ.get(BUILD_TARGET_ENV_VAR)

        if target == "protect_variables":
            ext_modules = [Extension("protect_variables", [C_FILE])]
        elif target == "line_filter":
            ext_modules = [
                Extension(
                    "line_filter",
                    [CPP_FILE],
                    extra_compile_args=["-std=c++17"],
                    language="c++",
                )
            ]
        else:
            raise RuntimeError(
                f"{BUILD_TARGET_ENV_VAR} must be set to 'protect_variables' "
                f"or 'line_filter' when invoking build_ext directly"
            )

        setup(name="native_extensions", ext_modules=ext_modules)
    else:
        # Running the script directly with no build args does nothing by
        # itself now — call setup_protect_variables_if_needed() and/or
        # setup_line_filter_if_needed() from your own code instead.
        pass