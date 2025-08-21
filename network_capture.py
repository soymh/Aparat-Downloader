import time
import json
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import sys
import curses
import math
import os
import re

class NetworkCapture:
    def __init__(self):
        self.network_requests = []
        self.selected_index = 0

    def setup_driver(self):
        """Setup Chrome driver with network logging enabled"""
        chrome_options = Options()
        chrome_options.add_argument("--headless")  # Run in background
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--log-level=3")  # Suppress logging
        
        # Enable performance logging
        chrome_options.set_capability('goog:loggingPrefs', {'performance': 'ALL'})
        
        self.driver = webdriver.Chrome(options=chrome_options)
        
        # Enable network domain for logging
        self.driver.execute_cdp_cmd('Network.enable', {})

    def capture_requests(self, url):
        """Navigate to URL and capture network requests"""
        print(f"Navigating to {url}...")
        self.driver.get(url)
        
        # Wait for page to load and JS to execute
        time.sleep(5)
        
        # Get all network logs
        logs = self.driver.get_log('performance')
        
        # Filter and extract URLs from network requests
        for log in logs:
            try:
                message = json.loads(log['message'])
                if message['message']['method'] == 'Network.requestWillBeSent':
                    url = message['message']['params']['request']['url']
                    # Filter out non-http requests
                    if url.startswith(('http://', 'https://')) and url not in self.network_requests:
                        self.network_requests.append(url)
            except (json.JSONDecodeError, KeyError):
                # Skip malformed messages
                continue
        
        print(f"Captured {len(self.network_requests)} network requests")

    def display_menu_curses(self, stdscr):
        """Display requests with curses-based selection"""
        curses.curs_set(0)  # Hide cursor
        curses.start_color()
        curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_WHITE)  # Selected item
        curses.init_pair(2, curses.COLOR_CYAN, curses.COLOR_BLACK)   # Header
        
        max_y, max_x = stdscr.getmaxyx()
        
        while True:
            stdscr.clear()
            
            # Header
            stdscr.addstr(0, 0, "NETWORK REQUEST CAPTURE", curses.color_pair(2) | curses.A_BOLD)
            stdscr.addstr(1, 0, "=" * min(50, max_x-1))
            stdscr.addstr(2, 0, "Use UP/DOWN arrows to navigate, ENTER to select, 'q' to quit")
            stdscr.addstr(3, 0, "=" * min(50, max_x-1))
            
            if not self.network_requests:
                stdscr.addstr(5, 0, "No network requests found.")
                stdscr.refresh()
                stdscr.getch()
                return None
            
            # Calculate visible items
            max_visible = max_y - 8  # Leave space for header and footer
            start_idx = max(0, self.selected_index - max_visible // 2)
            end_idx = min(len(self.network_requests), start_idx + max_visible)
            
            # Display requests
            for i in range(start_idx, end_idx):
                y_pos = 5 + (i - start_idx)
                if y_pos >= max_y - 1:  # Prevent writing past screen
                    break
                    
                url = self.network_requests[i]
                display_url = url[:max_x-10] + "..." if len(url) > max_x-10 else url
                
                if i == self.selected_index:
                    stdscr.addstr(y_pos, 0, f"> {i+1:3d}. {display_url}", curses.color_pair(1))
                else:
                    stdscr.addstr(y_pos, 0, f"  {i+1:3d}. {display_url}")
            
            # Footer with pagination info
            if len(self.network_requests) > max_visible:
                stdscr.addstr(max_y-2, 0, f"Showing {start_idx+1}-{end_idx} of {len(self.network_requests)} requests")
            
            stdscr.refresh()
            
            # Handle input
            key = stdscr.getch()
            
            if key == curses.KEY_UP:
                self.selected_index = max(0, self.selected_index - 1)
            elif key == curses.KEY_DOWN:
                self.selected_index = min(len(self.network_requests) - 1, self.selected_index + 1)
            elif key == ord('\n'):  # Enter key
                return self.network_requests[self.selected_index]
            elif key == ord('q') or key == ord('Q'):
                return None

    def auto_select_url(self):
        """Automatically select the video URL from captured requests"""
        # More flexible pattern for Aparat video segments
        # This pattern matches URLs with various extensions (.ts, .apt, .mp4, etc.)
        patterns = [
            r'https://.*aparat\.com/.*/s-\d+-v\d+-a\d+\.\w+.*',  # General pattern for any extension
            r'https://.*aparat\.com/.*/s-\d+-v\d+-a\d+\.(ts|apt|mp4).*'  # Specific extensions
        ]
        
        # Look for matching URLs
        for pattern in patterns:
            matching_urls = [url for url in self.network_requests if re.match(pattern, url)]
            if matching_urls:
                # Return the first matching URL (they should all be part of the same video)
                return matching_urls[0]
        
        return None

    def run(self, url, auto_mode=False):
        """Main execution method"""
        try:
            self.setup_driver()
            self.capture_requests(url)
            
            if auto_mode:
                # Auto-select the URL
                selected_url = self.auto_select_url()
                if selected_url:
                    print(f"AUTO_SELECTED_URL:{selected_url}")
                    return selected_url
                else:
                    print("AUTO_SELECTED_URL:")
                    return None
            else:
                # Use curses for the interactive menu
                selected_url = curses.wrapper(self.display_menu_curses)
                
                if selected_url:
                    print(f"\nSelected URL: {selected_url}")
                    return selected_url
                else:
                    print("\nNo URL selected.")
                    return None
                
        finally:
            if hasattr(self, 'driver'):
                self.driver.quit()

def is_auto_mode():
    """Check if --auto flag is present in arguments"""
    return "--auto" in sys.argv

def get_user_input():
    """Get URL from user input"""
    print("NETWORK REQUEST CAPTURE TOOL")
    print("=" * 30)
    
    # Get URL from command line argument or ask user for input
    # Skip --auto argument if present
    url_args = [arg for arg in sys.argv[1:] if arg != "--auto"]
    if url_args:
        url = url_args[0]
        print(f"Analyzing URL: {url}")
    else:
        url = input("Enter a URL to analyze: ").strip()
        
    # Validate URL format
    if not url:
        print("No URL provided. Exiting.")
        sys.exit(1)
        
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    
    return url

if __name__ == "__main__":
    auto_mode = is_auto_mode()
    if auto_mode:
        print("Auto mode enabled")
    
    url = get_user_input()
    capture = NetworkCapture()
    selected_url = capture.run(url, auto_mode)
    
    if selected_url and not auto_mode:
        print(f"\nSelected URL: {selected_url}")
        
        # Automatically proceed to download phase
        print("\nProceeding to download segments...")
        
        # Save the URL to a temporary file
        with open("selected_url.txt", "w") as f:
            f.write(selected_url)
        
        # Run the download script with the selected URL
        import subprocess
        import sys
        download_script = os.path.join(os.path.dirname(__file__), "download_segments.py")
        if os.path.exists(download_script):
            try:
                subprocess.run([sys.executable, download_script, selected_url])
            except Exception as e:
                print(f"Error running download script: {e}")
                print("You can manually run the download script with:")
                print(f"python download_segments.py {selected_url}")
        else:
            print("Download script not found.")
            print("Save this URL and use it with the download script:")
            print(selected_url)
    elif not selected_url and auto_mode:
        print("No URL found in auto mode.")
    elif not selected_url:
        print("No URL selected. Exiting.")