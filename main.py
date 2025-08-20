#!/usr/bin/env python3

import sys
import os
import subprocess

def check_dependencies():
    """Check if required packages are installed"""
    try:
        import selenium
        import requests
        print("Required packages are installed.")
        return True
    except ImportError as e:
        print(f"Missing package: {e}")
        print("Please install required packages:")
        print("pip install selenium requests")
        return False

def main():
    print("APARAT VIDEO DOWNLOADER")
    print("=" * 30)
    
    # Check dependencies
    if not check_dependencies():
        return
    
    # Ask user what they want to do
    print("\nSelect an option:")
    print("1. Capture network requests from a webpage and download video")
    print("2. Download video segments from a URL and merge to MP4")
    
    choice = input("Enter your choice (1 or 2): ").strip()
    
    if choice == "1":
        # Run network capture script
        network_capture_path = os.path.join(os.path.dirname(__file__), "network_capture.py")
        if os.path.exists(network_capture_path):
            try:
                subprocess.run([sys.executable, network_capture_path] + sys.argv[1:])
            except Exception as e:
                print(f"Error running network capture script: {e}")
        else:
            print("Network capture script not found.")
            
    elif choice == "2":
        # Run segment download script
        segment_download_path = os.path.join(os.path.dirname(__file__), "download_segments.py")
        if os.path.exists(segment_download_path):
            # Check if URL was provided as argument
            if len(sys.argv) > 1 and sys.argv[1].startswith(('http://', 'https://')):
                url = sys.argv[1]
            else:
                # Ask for URL
                url = input("Enter the segment URL: ").strip()
                if not url.startswith(('http://', 'https://')):
                    print("Invalid URL. Please include http:// or https://")
                    return
            
            try:
                subprocess.run([sys.executable, segment_download_path, url])
            except Exception as e:
                print(f"Error running segment download script: {e}")
        else:
            print("Segment download script not found.")
    else:
        print("Invalid choice.")

if __name__ == "__main__":
    main()