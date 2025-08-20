import re
import os
import requests
from urllib.parse import urljoin, urlparse
import subprocess
import sys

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
    
    print(f"Starting download from index {current_number}...")
    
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
    
    # Create output directory
    output_dir = "downloaded_segments"
    print(f"Saving segments to: {output_dir}")
    
    # Download all segments
    segment_files = download_segment_files(base_url, output_dir)
    
    if not segment_files:
        print("No segments were downloaded. Exiting.")
        return
    
    # Ask user for output filename
    output_filename = input("Enter the output MP4 filename (without extension): ").strip()
    if not output_filename:
        output_filename = "output"
    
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