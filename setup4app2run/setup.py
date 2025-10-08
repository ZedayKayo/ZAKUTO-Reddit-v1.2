from setuptools import setup, find_packages
import subprocess
import sys
import os

def run_command(command):
    """Run a command and print its output in real-time"""
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        shell=True
    )
    
    for line in process.stdout:
        print(line, end='')
    
    process.wait()
    return process.returncode

def setup_environment():
    print("Setting up the environment...")
    
    # Upgrade pip, setuptools, and wheel first
    print("\n1. Upgrading pip, setuptools, and wheel...")
    if run_command(f"{sys.executable} -m pip install --upgrade pip setuptools wheel") != 0:
        print("Error upgrading pip, setuptools, and wheel")
        return

    # Install base requirements first
    print("\n2. Installing base requirements...")
    base_packages = [
        "numpy>=2.0.2",
        "colorlog>=6.9.0",
        "espeakng-loader>=0.2.4",
        "protobuf>=4.25.1",
        "onnxruntime>=1.20.1"
    ]
    
    # Install base packages one by one to handle errors better
    for package in base_packages:
        print(f"\nInstalling {package}...")
        if run_command(f"{sys.executable} -m pip install {package}") != 0:
            print(f"Error installing {package}")
            return

    # Install main requirements
    print("\n3. Installing main requirements...")
    if run_command(f"{sys.executable} -m pip install -r requirements.txt") != 0:
        print("Error installing main requirements")
        return

    # Install Playwright browser
    print("\n4. Installing Playwright browser...")
    if run_command("playwright install chromium") != 0:
        print("Error installing Playwright browser")
        return

    print("\nSetup completed successfully!")

# Package setup for development install
setup(
    name="my-video",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "numpy>=2.0.2",
        "colorlog>=6.9.0",
        "espeakng-loader>=0.2.4",
        "protobuf>=4.25.1",
        "onnxruntime>=1.20.1",
        "pygame",
        "soundfile"
    ],
)

if __name__ == "__main__":
    setup_environment()