# Aparat Video Downloader

A tool to download videos from Aparat by capturing network requests and downloading video segments.

## Features

1. **Network Request Capture**: Captures all network requests from a webpage using Selenium
2. **Interactive Selection**: Allows you to select the video URL using an interactive terminal interface
3. **Automatic Selection**: Automatically select the video URL with the `--auto` flag
4. **Quality Selection**: Choose from available qualities (240p, 360p, 480p, 720p, 1080p)
5. **Segment Downloading**: Downloads video segments by incrementing the segment number
6. **Video Merging**: Merges all downloaded segments into a single MP4 file

## Requirements

- Python 3.6+
- Chrome/Chromium browser
- ChromeDriver
- ffmpeg
- Python packages:
  - selenium
  - requests

## Installation

1. Install ChromeDriver:
   ```bash
   # Ubuntu/Debian
   sudo apt-get install chromium-chromedriver
   
   # Or download from: https://chromedriver.chromium.org/
   ```

2. Install ffmpeg:
   ```bash
   # Ubuntu/Debian
   sudo apt-get install ffmpeg
   
   # macOS
   brew install ffmpeg
   ```

3. Install Python dependencies:
   ```bash
   pip install selenium requests
   ```

## Usage

### Normal Usage
Run the main script:

```bash
python main.py
```

### Automatic Mode
To automatically capture network requests and select the video URL without user interaction, use the `--auto` flag:

```bash
python main.py --auto [URL]
```

For example:
```bash
python main.py --auto https://www.aparat.com/v/VIDEO_ID
```

### Option 1: Network Request Capture

1. Enter a URL to analyze (e.g., an Aparat video page)
2. The tool will capture all network requests
3. Use arrow keys to navigate through the requests
4. Press Enter to select a request
5. The selected URL will be automatically passed to the download phase

### Option 2: Segment Download and Merge

1. Provide a base URL for video segments (e.g., `https://example.com/video/s-1-v1-a1.ts?token=...`)
2. The tool will:
   - Check available qualities (240p, 360p, 480p, 720p, 1080p)
   - Test each quality by requesting the first segment
   - Show only available qualities in an interactive menu
   - Allow you to select quality using arrow keys
   - Replace the segment number (`s-{n}-v1-a1.ts`) starting from 0
   - Download each segment until a 404 response is received
   - Save all segments to a `downloaded_segments_{quality}p` directory
   - Merge all segments into a single MP4 file using ffmpeg

## How It Works

### Network Capture
The tool uses Selenium in headless mode to load a webpage and capture all network requests made by the browser, including those made by JavaScript.

### Automatic Selection
When using the `--auto` flag, the tool automatically identifies Aparat video segment URLs by matching patterns in the captured network requests. It looks for URLs that match the pattern:
```
https://.*aparat\.com/.*/s-\d+-v\d+-a\d+\.\w+.*
```

This flexible pattern works with various file extensions including:
- `.ts` (Transport Stream)
- `.apt` (Aparat's custom extension)
- `.mp4` (MPEG-4)
- And other extensions

### Quality Selection
The tool identifies available video qualities by:
1. Parsing the URL to find the quality identifier in the 4th path part
2. Systematically replacing the quality number (e.g., 360 → 720)
3. Checking availability by requesting the first segment (s-0-v1-a1.ts)
4. Only showing qualities that return a 200 status code

### Segment Downloading
For Aparat videos, the video is split into multiple TS (Transport Stream) segments. The tool:
1. Identifies the pattern in the URL (`s-{number}-v1-a1.ts`)
2. Systematically increments the number to download all segments
3. Stops when a 404 response is received
4. Merges all segments using ffmpeg

## Example URLs

Aparat segment URLs can have various formats:
```
https://hajifirouz34.asset.aparat.com/aparat-video/ABCDE-1080p.mp4/s-21-v1-a1.ts?wmsAuthSign=...
https://persian12.asset.aparat.com/aparat-video/FGHIJ-1080p.mp4/s-22-v1-a1.apt?wmsAuthSign=...
https://caspian13.asset.aparat.com/aparat-video/KLMNO-720p.apt/s-5-v1-a1.mp4?token=...
```

The tool will check for:
- `...-240p.apt/...`
- `...-360p.apt/...` 
- `...-480p.apt/...`
- `...-720p.apt/...`
- `...-1080p.apt/...`

And download segments:
- `s-1-v1-a1.ts`
- `s-2-v1-a1.ts`
- `s-3-v1-a1.ts`
- ...

Until it receives a 404 response.