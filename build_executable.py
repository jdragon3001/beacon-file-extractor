#!/usr/bin/env python3
"""
Build script to create an executable for the Beacon Property File Extractor GUI
"""

import os
import sys
import subprocess
from pathlib import Path

def build_executable():
    """Build the executable using PyInstaller"""
    
    print("🔨 Building Beacon Property File Extractor executable...")
    print("=" * 60)
    
    # Get the current directory
    current_dir = Path(__file__).parent
    src_dir = current_dir / "src"
    gui_script = src_dir / "beacon_gui.py"
    
    if not gui_script.exists():
        print(f"❌ Error: GUI script not found at {gui_script}")
        return False
    
    # PyInstaller command
    cmd = [
        "pyinstaller",
        "--onefile",  # Single executable file
        "--windowed",  # No console window (for GUI)
        "--name", "BeaconExtractor",  # Name of the executable
        "--icon", "NONE",  # No icon for now
        "--add-data", f"{src_dir};src",  # Include src directory
        "--hidden-import", "undetected_chromedriver",
        "--hidden-import", "selenium",
        "--hidden-import", "requests",
        "--clean",  # Clean cache
        str(gui_script)
    ]
    
    try:
        print(f"📁 Working directory: {current_dir}")
        print(f"🎯 Target script: {gui_script}")
        print(f"🏗️  Running: {' '.join(cmd)}")
        print()
        
        # Run PyInstaller
        result = subprocess.run(cmd, cwd=current_dir, capture_output=True, text=True)
        
        if result.returncode == 0:
            exe_path = current_dir / "dist" / "BeaconExtractor.exe"
            if exe_path.exists():
                print("✅ Build successful!")
                print(f"📦 Executable created: {exe_path}")
                print(f"📏 File size: {exe_path.stat().st_size / (1024*1024):.1f} MB")
                print()
                print("🚀 You can now run the executable without Python installed!")
                return True
            else:
                print("❌ Build completed but executable not found")
                return False
        else:
            print("❌ Build failed!")
            print("STDOUT:", result.stdout)
            print("STDERR:", result.stderr)
            return False
            
    except Exception as e:
        print(f"❌ Error during build: {e}")
        return False

if __name__ == "__main__":
    success = build_executable()
    if not success:
        sys.exit(1)
    print("\n✅ Build complete! Check the 'dist' folder for your executable.") 