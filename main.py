#!/usr/bin/env python3

import sys
import os
import subprocess
import re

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

def is_auto_mode():
    """Check if --auto flag is present in arguments"""
    return "--auto" in sys.argv

def find_video_url(network_requests):
    """Automatically find the video URL from network requests"""
    # Pattern for Aparat video segments
    pattern = r'https://.*aparat\.com/.*/s-\d+-v\d+-a\d+\.ts.*'
    
    # Look for matching URLs
    matching_urls = [url for url in network_requests if re.match(pattern, url)]
    
    if matching_urls:
        # Return the first matching URL (they should all be part of the same video)
        return matching_urls[0]
    
    return None

def main():
    print("APARAT VIDEO DOWNLOADER")
    print("=" * 30)
    
    # Check dependencies
    if not check_dependencies():
        return
    
    # Check if auto mode is enabled
    auto_mode = is_auto_mode()
    
    if auto_mode:
        print("Auto mode enabled")
        # Remove --auto from arguments for processing
        args_without_auto = [arg for arg in sys.argv if arg != "--auto"]
        
        # Run network capture in auto mode
        network_capture_path = os.path.join(os.path.dirname(__file__), "network_capture.py")
        if os.path.exists(network_capture_path):
            try:
                # Pass the --auto flag and other arguments to network capture
                result = subprocess.run([sys.executable, network_capture_path, "--auto"] + args_without_auto[1:], 
                                      capture_output=True, text=True)
                
                if result.returncode == 0 and result.stdout:
                    # Look for the selected URL in the output
                    lines = result.stdout.strip().split('\n')
                    for line in lines:
                        if line.startswith("AUTO_SELECTED_URL:"):
                            url = line.split(":", 1)[1].strip()
                            if url:
                                print(f"Auto-selected URL: {url}")
                                
                                # Run download script with the auto-selected URL
                                segment_download_path = os.path.join(os.path.dirname(__file__), "download_segments.py")
                                if os.path.exists(segment_download_path):
                                    try:
                                        subprocess.run([sys.executable, segment_download_path, url])
                                    except Exception as e:
                                        print(f"Error running segment download script: {e}")
                                    return
                print("Failed to auto-select URL")
            except Exception as e:
                print(f"Error running network capture script: {e}")
        else:
            print("Network capture script not found.")
    else:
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