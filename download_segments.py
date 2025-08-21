import re
import os
import requests
from urllib.parse import urljoin, urlparse
import subprocess
import sys
import curses
from pathlib import Path

# Available qualities
QUALITIES = [240, 360, 480, 720, 1080]

def check_quality_availability(base_url, quality):
    """
    Check if a specific quality is available by sending a request to the URL
    We check the first segment (s-0-v1-a1.ts) of each quality to verify availability
    """
    try:
        # Parse the URL to get the path components
        parsed_url = urlparse(base_url)
        path_parts = parsed_url.path.split('/')
        
        # Make sure we have at least 4 parts
        if len(path_parts) < 4:
            return False
            
        # Find and replace the quality part in the 4th path component
        third_part = path_parts[2]  # 4th part (0-indexed)
        
        # Look for pattern like -360p or -360.ts in the 4th part
        quality_pattern = r'-(\d+)(p|\.ts|\.apt|\.mp4)'
        match = re.search(quality_pattern, third_part)
        
        if not match:
            return False
            
        # Replace the quality in the 4th part
        old_quality = match.group(1)
        quality_suffix = match.group(2)  # p, .ts, .apt, .mp4, etc.
        
        # Create new 4th part with the target quality
        if quality_suffix == 'p':
            new_third_part = third_part.replace(f"-{old_quality}p", f"-{quality}p")
        else:
            # For .ts, .apt, .mp4, etc.
            new_third_part = third_part.replace(f"-{old_quality}{quality_suffix}", f"-{quality}{quality_suffix}")
            
        # Update the path parts
        path_parts[2] = new_third_part
        
        # Reconstruct the path
        new_path = '/'.join(path_parts)
        
        # Replace segment pattern to check first segment (s-0-v1-a1.ts)
        segment_pattern = r's-(\d+)-v\d+-a\d+\.ts'
        new_path = re.sub(segment_pattern, 's-1-v1-a1.ts', new_path)
        
        # Reconstruct the full URL
        new_url = parsed_url._replace(path=new_path).geturl()
        
        # Send a HEAD request to check availability of first segment
        response = requests.head(new_url, timeout=10)
        # Consider quality available only if status code is 200 (OK)
        return response.status_code == 200
        
    except requests.RequestException as e:
        # If there's a network error, consider quality unavailable
        return False
    except Exception as e:
        # Any other error
        return False

def select_quality_curses(base_url):
    """
    Allow user to select quality using curses interface
    """
    print("Checking available qualities...")
    
    # Check which qualities are available
    available_qualities = []
    for quality in QUALITIES:
        if check_quality_availability(base_url, quality):
            available_qualities.append(quality)
            print(f"  {quality}p: Available")
        else:
            print(f"  {quality}p: Not available")
    
    if not available_qualities:
        print("No available qualities found.")
        return None
    
    # Simple selection without curses if only one quality available
    if len(available_qualities) == 1:
        print(f"Only {available_qualities[0]}p quality is available.")
        return available_qualities[0]
    
    # Use curses for selection
    selected_index = 0
    
    def display_menu(stdscr):
        nonlocal selected_index
        curses.curs_set(0)  # Hide cursor
        curses.start_color()
        curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_WHITE)  # Selected item
        curses.init_pair(2, curses.COLOR_CYAN, curses.COLOR_BLACK)   # Header
        
        while True:
            stdscr.clear()
            
            # Header
            stdscr.addstr(0, 0, "SELECT VIDEO QUALITY", curses.color_pair(2) | curses.A_BOLD)
            stdscr.addstr(1, 0, "=" * 30)
            stdscr.addstr(2, 0, "Use UP/DOWN arrows to navigate, ENTER to select, 'q' to quit")
            stdscr.addstr(3, 0, "=" * 30)
            
            # Display qualities
            for i, quality in enumerate(available_qualities):
                y_pos = 5 + i
                if i == selected_index:
                    stdscr.addstr(y_pos, 0, f"> {quality}p", curses.color_pair(1))
                else:
                    stdscr.addstr(y_pos, 0, f"  {quality}p")
            
            stdscr.refresh()
            
            # Handle input
            key = stdscr.getch()
            
            if key == curses.KEY_UP:
                selected_index = max(0, selected_index - 1)
            elif key == curses.KEY_DOWN:
                selected_index = min(len(available_qualities) - 1, selected_index + 1)
            elif key == ord('\n'):  # Enter key
                return available_qualities[selected_index]
            elif key == ord('q') or key == ord('Q'):
                return None
    
    # Run curses interface
    try:
        selected_quality = curses.wrapper(display_menu)
        return selected_quality
    except Exception as e:
        print(f"Error in quality selection: {e}")
        # Fallback to simple selection
        print("Available qualities:")
        for i, quality in enumerate(available_qualities):
            print(f"{i+1}. {quality}p")
        try:
            choice = int(input("Select quality (enter number): ")) - 1
            if 0 <= choice < len(available_qualities):
                return available_qualities[choice]
        except ValueError:
            pass
        return None

def update_url_for_quality(base_url, quality):
    """
    Update the URL to point to the selected quality by modifying the 4th path part
    """
    # Parse the URL to get the path components
    parsed_url = urlparse(base_url)
    path_parts = parsed_url.path.split('/')
    
    # Make sure we have at least 4 parts
    if len(path_parts) < 4:
        return base_url
        
    # Find and replace the quality part in the 4th path component
    third_part = path_parts[2]
    
    # Look for pattern like -360p or -360.ts in the 4th part
    quality_pattern = r'-(\d+)(p|\.ts|\.apt|\.mp4)'
    match = re.search(quality_pattern, third_part)
    
    if not match:
        return base_url
        
    # Replace the quality in the 4th part
    old_quality = match.group(1)
    quality_suffix = match.group(2)  # p, .ts, .apt, .mp4, etc.
    
    # Create new 4th part with the target quality
    if quality_suffix == 'p':
        new_third_part = third_part.replace(f"-{old_quality}p", f"-{quality}p")
    else:
        # For .ts, .apt, .mp4, etc.
        new_third_part = third_part.replace(f"-{old_quality}{quality_suffix}", f"-{quality}{quality_suffix}")
        
    # Update the path parts
    path_parts[2] = new_third_part
    
    # Reconstruct the path
    new_path = '/'.join(path_parts)
    
    # Reconstruct the full URL
    new_url = parsed_url._replace(path=new_path).geturl()
    return new_url

def download_segment_files(base_url, output_dir):
    """
    Download segment files by incrementing the number in the URL
    until we get a 404 response
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Extract the base pattern from the URL
    # Looking for pattern like s-{number}-v1-a1.ts
    pattern = r's-(\d+)-v\d+-a\d+\.ts'
    match = re.search(pattern, base_url)
    
    if not match:
        print("Error: Could not find the expected pattern in URL")
        return []
    
    # Get the initial number
    current_number = int(match.group(1))
    base_pattern = match.group(0)
    
    downloaded_files = []
    index = 1
    
    print(f"Starting download from index {index}...")
    
    while True:
        # Create the new URL with the current index
        new_pattern = f"s-{index}-v1-a1.ts"
        new_url = base_url.replace(base_pattern, new_pattern)
        
        print(f"Downloading {new_url}...")
        
        try:
            # Download the file
            response = requests.get(new_url, timeout=30)
            
            # Check if we got a valid response
            if response.status_code == 200:
                # Create filename
                filename = f"segment_{index:04d}.ts"
                filepath = os.path.join(output_dir, filename)
                
                # Save the file
                with open(filepath, 'wb') as f:
                    f.write(response.content)
                
                downloaded_files.append(filepath)
                print(f"  Saved as {filename}")
                index += 1
            elif response.status_code == 404:
                print(f"  Reached end of segments (404 response)")
                break
            else:
                print(f"  Unexpected status code: {response.status_code}")
                break
                
        except requests.RequestException as e:
            print(f"  Error downloading {new_url}: {e}")
            break
    
    print(f"Downloaded {len(downloaded_files)} segments")
    return downloaded_files

def merge_segments(segment_files, output_file):
    """
    Merge TS segments into a single MP4 file using ffmpeg
    """
    if not segment_files:
        print("No segments to merge")
        return False
    
    print(f"Merging {len(segment_files)} segments into {output_file}...")
    
    try:
        # Create a temporary file with the list of segments
        with open("file_list.txt", "w") as f:
            for segment in segment_files:
                f.write(f"file '{segment}'\n")
        
        # Use ffmpeg to concatenate the segments
        cmd = [
            "ffmpeg",
            "-f", "concat",
            "-safe", "0",
            "-i", "file_list.txt",
            "-c", "copy",
            output_file
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        # Clean up temporary file
        if os.path.exists("file_list.txt"):
            os.remove("file_list.txt")
        
        if result.returncode == 0:
            print("Successfully merged segments into MP4 file")
            return True
        else:
            print(f"Error merging segments: {result.stderr}")
            return False
            
    except FileNotFoundError:
        print("Error: ffmpeg not found. Please install ffmpeg to merge the segments.")
        return False
    except Exception as e:
        print(f"Error merging segments: {e}")
        return False

def main():
    # Get URL from command line argument or user input
    if len(sys.argv) > 1:
        base_url = sys.argv[1]
    else:
        base_url = input("Enter the base URL to download segments from: ").strip()
    
    if not base_url:
        print("No URL provided. Exiting.")
        return
    
    # Validate URL format
    if not base_url.startswith(('http://', 'https://')):
        print("Invalid URL format. Please include http:// or https://")
        return
    
    # Let user select quality
    selected_quality = select_quality_curses(base_url)
    
    if selected_quality is None:
        print("No quality selected. Exiting.")
        return
    
    # Update URL for selected quality
    quality_url = update_url_for_quality(base_url, selected_quality)
    print(f"Selected quality: {selected_quality}p")
    print(f"Using URL: {quality_url}")
    
    # Create output directory with quality info
    output_dir = f"downloaded_segments_{selected_quality}p"
    print(f"Saving segments to: {output_dir}")
    
    # Download all segments
    print(f"Qualty url:{quality_url}")
    segment_files = download_segment_files(quality_url, output_dir)
    
    if not segment_files:
        print("No segments were downloaded. Exiting.")
        return
    
    # Ask user for output filename
    output_filename = input("Enter the output MP4 filename (without extension): ").strip()
    if not output_filename:
        output_filename = f"video_{selected_quality}p"
    
    output_file = f"{output_filename}.mp4"
    
    # Merge segments into MP4
    if merge_segments(segment_files, output_file):
        print(f"\nSuccessfully downloaded and merged video!")
        print(f"Output file: {output_file}")
        print(f"Segments directory: {output_dir} (you can delete this if you don't need the individual segments)")
    else:
        print("Failed to merge segments into MP4 file")

if __name__ == "__main__":
    main()