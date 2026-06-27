import os
import sys
import subprocess
import shutil

def run_cmd(cmd_args):
    print(f"Executing: {' '.join(cmd_args)}")
    result = subprocess.run(cmd_args, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"[ERROR] Command failed with return code {result.returncode}")
        print("Stdout:")
        print(result.stdout)
        print("Stderr:")
        print(result.stderr)
        return False
    print("[SUCCESS] Command succeeded")
    return True

def main():
    desktop_dir = os.path.dirname(os.path.abspath(__file__))
    workspace_dir = os.path.dirname(desktop_dir)
    os.chdir(workspace_dir)

    print("=" * 60)
    print("COMICCRAFT AI EXECUTABLE BUILD SCRIPT")
    print("=" * 60)

    # 1. Locate Python path inside .venv
    venv_python = os.path.join(workspace_dir, ".venv", "Scripts", "python.exe")
    if not os.path.exists(venv_python):
        print(f"[ERROR] Python executable not found in .venv: {venv_python}")
        sys.exit(1)
    print(f"[INFO] Found virtual environment Python: {venv_python}")

    # 2. Check and install PyInstaller if missing
    print("[INFO] Checking if PyInstaller is installed...")
    check_cmd = [venv_python, "-c", "import PyInstaller"]
    result = subprocess.run(check_cmd, capture_output=True)
    
    if result.returncode != 0:
        print("[INFO] Installing PyInstaller inside the virtual environment...")
        install_cmd = [venv_python, "-m", "pip", "install", "pyinstaller"]
        if not run_cmd(install_cmd):
            print("[ERROR] Failed to install PyInstaller!")
            sys.exit(1)
        print("[SUCCESS] PyInstaller installed successfully.")
    else:
        print("[INFO] PyInstaller is already installed.")

    # 3. Compile executable using PyInstaller
    # PyInstaller arguments
    pyinstaller_bin = os.path.join(workspace_dir, ".venv", "Scripts", "pyinstaller.exe")
    
    # Paths to source files
    main_script = os.path.join("desktop", "main.py")
    backend_path = os.path.abspath(os.path.join("backend", "api_base_public"))
    yolo_model = os.path.join("backend", "api_base_public", "app", "services", "ai", "yolov8n.pt")
    face_xml = os.path.join("backend", "api_base_public", "app", "services", "ai", "lbpcascade_animeface.xml")

    # Build the PyInstaller command arguments
    py_args = [
        pyinstaller_bin,
        "--name=ComicCraft_AI",
        "--onefile",
        "--noconsole",
        f"--paths={backend_path}",
    ]

    # Add yolo model and anime face xml as data files if they exist
    if os.path.exists(yolo_model):
        yolo_abs = os.path.abspath(yolo_model)
        # Windows format: src;dest
        py_args.append(f"--add-data={yolo_abs};app/services/ai")
        print(f"[INFO] Adding data asset: {yolo_model}")
    else:
        print(f"[WARN] Warning: YOLO model file '{yolo_model}' not found. Smart crop face detection might be affected.")

    if os.path.exists(face_xml):
        xml_abs = os.path.abspath(face_xml)
        py_args.append(f"--add-data={xml_abs};app/services/ai")
        print(f"[INFO] Adding data asset: {face_xml}")

    py_args.append(main_script)

    # 4. Clean previous builds
    print("[INFO] Cleaning old build files...")
    for folder in ["build", "dist"]:
        if os.path.exists(folder):
            try:
                shutil.rmtree(folder)
                print(f"[INFO] Removed old '{folder}' folder.")
            except Exception as e:
                print(f"[WARN] Could not remove '{folder}': {e}")

    spec_file = "ComicCraft_AI.spec"
    if os.path.exists(spec_file):
        try:
            os.remove(spec_file)
            print("[INFO] Removed old spec file.")
        except:
            pass

    # 5. Run PyInstaller
    print("\n[INFO] Compiling desktop application (this might take a minute)...")
    success = run_cmd(py_args)
    
    if success:
        print("\n" + "=" * 60)
        print("EXECUTABLE COMPILED SUCCESSFULLY!")
        dist_exe = os.path.abspath(os.path.join("dist", "ComicCraft_AI.exe"))
        print(f"Stand-alone app path: {dist_exe}")
        print("=" * 60)
    else:
        print("\n❌ PyInstaller compilation failed. See logs above.")
        sys.exit(1)

if __name__ == "__main__":
    main()
