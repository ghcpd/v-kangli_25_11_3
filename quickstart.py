#!/usr/bin/env python3
"""
CollabDocs - Quick Start Script
One-command setup and launch
"""

import os
import sys
import subprocess
import platform


def print_banner():
    """Print welcome banner"""
    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║                                                               ║
    ║                    CollabDocs Quick Start                     ║
    ║                                                               ║
    ║         Real-time Collaborative Document Editing              ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """)


def check_python():
    """Check if Python version is sufficient"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 7):
        print("❌ Python 3.7 or higher is required")
        print(f"   Current version: {version.major}.{version.minor}.{version.micro}")
        return False
    print(f"✓ Python {version.major}.{version.minor}.{version.micro} detected")
    return True


def check_venv():
    """Check if virtual environment exists"""
    if os.path.exists('venv'):
        print("✓ Virtual environment found")
        return True
    print("⚠ Virtual environment not found")
    return False


def create_venv():
    """Create virtual environment"""
    print("\n📦 Creating virtual environment...")
    try:
        subprocess.run([sys.executable, '-m', 'venv', 'venv'], check=True)
        print("✓ Virtual environment created")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to create virtual environment")
        return False


def get_pip_command():
    """Get pip command based on OS"""
    if platform.system() == 'Windows':
        return os.path.join('venv', 'Scripts', 'pip.exe')
    return os.path.join('venv', 'bin', 'pip')


def get_python_command():
    """Get python command based on OS"""
    if platform.system() == 'Windows':
        return os.path.join('venv', 'Scripts', 'python.exe')
    return os.path.join('venv', 'bin', 'python')


def install_dependencies():
    """Install required dependencies"""
    print("\n📥 Installing dependencies...")
    pip_cmd = get_pip_command()
    
    try:
        # Upgrade pip
        subprocess.run([pip_cmd, 'install', '--upgrade', 'pip'], 
                      check=True, stdout=subprocess.DEVNULL)
        
        # Install requirements
        subprocess.run([pip_cmd, 'install', '-r', 'requirements.txt'],
                      check=True)
        print("✓ Dependencies installed")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to install dependencies")
        return False


def check_files():
    """Check if all required files exist"""
    print("\n📁 Checking files...")
    required_files = [
        'app.py',
        'requirements.txt',
        'templates/index.html',
        'templates/login.html',
        'templates/register.html',
        'static/client.js'
    ]
    
    all_present = True
    for file in required_files:
        if os.path.exists(file):
            print(f"  ✓ {file}")
        else:
            print(f"  ❌ {file} missing")
            all_present = False
    
    return all_present


def start_server():
    """Start the CollabDocs server"""
    print("\n" + "=" * 65)
    print("🚀 Starting CollabDocs Server...")
    print("=" * 65)
    print("\n📍 Server will be available at: http://localhost:5000")
    print("📖 Press Ctrl+C to stop the server\n")
    print("=" * 65 + "\n")
    
    python_cmd = get_python_command()
    
    try:
        subprocess.run([python_cmd, 'app.py'])
    except KeyboardInterrupt:
        print("\n\n✓ Server stopped gracefully")
    except Exception as e:
        print(f"\n❌ Server error: {e}")


def main():
    """Main setup and launch sequence"""
    print_banner()
    
    # Step 1: Check Python version
    print("Step 1: Checking Python version...")
    if not check_python():
        sys.exit(1)
    
    # Step 2: Check/Create virtual environment
    print("\nStep 2: Setting up virtual environment...")
    if not check_venv():
        if not create_venv():
            sys.exit(1)
    
    # Step 3: Install dependencies
    print("\nStep 3: Installing dependencies...")
    if not install_dependencies():
        sys.exit(1)
    
    # Step 4: Verify files
    print("\nStep 4: Verifying project files...")
    if not check_files():
        print("\n⚠ Some files are missing. Please ensure all files are present.")
        sys.exit(1)
    
    # Step 5: Ready to launch
    print("\n" + "=" * 65)
    print("✅ Setup complete! All systems ready.")
    print("=" * 65)
    
    # Ask user if they want to start now
    response = input("\n🚀 Start CollabDocs server now? (Y/n): ").strip().lower()
    
    if response in ['', 'y', 'yes']:
        start_server()
    else:
        print("\n💡 To start the server later, run:")
        print(f"   {get_python_command()} app.py")
        print("\n📚 For more information, see README.md")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n✓ Setup cancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
