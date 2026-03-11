from cx_Freeze import setup, Executable

setup(
    name="StickerApp",
    version="1.0.0",
    description="Sticker App",
    executables=[Executable("main.py", base=None)],
    options={
        "build_exe": {
            "packages": ["PyQt5", "PIL", "scipy.io.wavfile", "numpy"],
            "include_files": [],
        }
    },
)