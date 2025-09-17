#!/usr/bin/env python3
"""
SirHurt Enhanced Pro Launcher
Complete system launcher with dependency management and error handling
"""

import sys
import os
import subprocess
import importlib.util
import time
from pathlib import Path

def check_and_install_dependencies():
    """Check and install required dependencies"""
    required_packages = {
        'customtkinter': 'customtkinter>=5.2.0',
        'selenium': 'selenium>=4.15.0',
        'requests': 'requests>=2.31.0',
        'PIL': 'Pillow>=10.0.0',
        'psutil': 'psutil>=5.9.0',
        'plyer': 'plyer>=2.1.0',
        'qrcode': 'qrcode>=7.4.2',
        'sqlite3': None  # Built-in module
    }
    
    missing_packages = []
    
    print("🔍 Checking dependencies...")
    
    for package, pip_name in required_packages.items():
        try:
            if package == 'PIL':
                importlib.import_module('PIL')
            else:
                importlib.import_module(package)
            print(f"✅ {package} - OK")
        except ImportError:
            if pip_name:
                missing_packages.append(pip_name)
            print(f"❌ {package} - MISSING")
    
    if missing_packages:
        print(f"\n📦 Installing missing packages: {', '.join(missing_packages)}")
        try:
            for package in missing_packages:
                print(f"Installing {package}...")
                subprocess.check_call([
                    sys.executable, "-m", "pip", "install", package
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print("✅ All dependencies installed successfully!")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install dependencies: {e}")
            print("Please run manually: pip install customtkinter selenium requests Pillow psutil plyer qrcode")
            input("Press Enter to continue anyway...")
    else:
        print("✅ All dependencies are installed!")

def create_directories():
    """Create required directories"""
    directories = ['data', 'backup', 'logs', 'temp']
    
    print("📁 Creating directories...")
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✅ Directory: {directory}")

def check_webdriver():
    """Check for Edge WebDriver"""
    print("🌐 Checking Edge WebDriver...")
    
    common_paths = [
        r"C:\WebDrivers\msedgedriver.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedgedriver.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedgedriver.exe"
    ]
    
    driver_found = False
    for path in common_paths:
        if os.path.exists(path):
            print(f"✅ Edge driver found: {path}")
            driver_found = True
            break
    
    if not driver_found:
        print("⚠️  Edge WebDriver not found in common locations")
        print("📥 The application will attempt automatic WebDriver management")
        print("💡 For best results, download EdgeDriver manually from:")
        print("   https://developer.microsoft.com/en-us/microsoft-edge/tools/webdriver/")

def display_banner():
    """Display application banner"""
    banner = """
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║              🚀 SirHurt Enhanced Pro v3.0 🚀                 ║
║                                                               ║
║         Advanced Discord Monitoring & Auto-Purchase          ║
║                                                               ║
║  ✨ Features:                                                ║
║  • Advanced AUTH_TOKEN auto-refresh & QR login               ║
║  • Enhanced eligibility logic (amount ÷ 0.7 × resend)       ║
║  • Modern scrollable GUI with no bugs                        ║
║  • Real-time Discord monitoring (1s intervals)               ║
║  • Human-like form typing simulation                         ║
║  • Advanced response parsing                                 ║
║  • Comprehensive logging with filtering                      ║
║  • State persistence with atomic saves                       ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
"""
    print(banner)

def run_system_checks():
    """Run comprehensive system checks"""
    print("=" * 60)
    print("🔍 Running System Checks...")
    print("=" * 60)
    
    check_and_install_dependencies()
    create_directories()
    check_webdriver()
    
    print("\n✅ All system checks completed!")
    print("🚀 Starting SirHurt Enhanced Pro...")
    print("=" * 60)

def launch_application():
    """Launch the main application"""
    try:
        # Import and run the main application
        from sirhurt_main_gui import main
        main()
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Please ensure all application files are in the same directory")
        input("Press Enter to exit...")
        sys.exit(1)
        
    except Exception as e:
        print(f"❌ Application error: {e}")
        print("Please check the error details above")
        import traceback
        traceback.print_exc()
        input("Press Enter to exit...")
        sys.exit(1)

def main():
    """Main launcher function"""
    try:
        display_banner()
        run_system_checks()
        time.sleep(2)  # Brief pause before launch
        launch_application()
        
    except KeyboardInterrupt:
        print("\n⚠️  Launch interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Launcher error: {e}")
        input("Press Enter to exit...")
        sys.exit(1)

if __name__ == "__main__":
    main()