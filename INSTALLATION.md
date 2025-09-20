# OctoPrint PreheatXmin Plugin - Installation Guide

## Installation Methods

### Method 1: Via OctoPrint Plugin Manager (Recommended)

1. Open your OctoPrint web interface
2. Go to **Settings** → **Plugin Manager**
3. Click **"Get More..."** button
4. Click **"...from an uploaded file"**
5. Upload the file: `dist/OctoPrint-PreheatXmin-0.1.3.tar.gz`
6. Click **Install**
7. Restart OctoPrint when prompted

### Method 2: Via URL in Plugin Manager

1. Open your OctoPrint web interface
2. Go to **Settings** → **Plugin Manager**
3. Click **"Get More..."** button
4. In the **"...from URL"** field, enter:
   ```
   https://github.com/yourusername/OctoPrint_PreheatXmin/archive/main.zip
   ```
   (Replace with your actual GitHub repository URL)
5. Click **Install**
6. Restart OctoPrint when prompted

### Method 3: Via SSH to Raspberry Pi

1. SSH into your Raspberry Pi:

   ```bash
   ssh pi@your-octopi-ip
   ```

2. Activate the OctoPrint virtual environment:

   ```bash
   source ~/oprint/bin/activate
   ```

   (Note: The path might be different depending on your installation)

3. Install the plugin:

   ```bash
   pip install https://github.com/yourusername/OctoPrint_PreheatXmin/archive/main.zip
   ```

   Or if you have the tar.gz file locally:

   ```bash
   pip install OctoPrint-PreheatXmin-0.1.3.tar.gz
   ```

4. Restart OctoPrint:
   ```bash
   sudo service octoprint restart
   ```

### Method 4: Manual Installation via File Upload

1. Download the `OctoPrint-PreheatXmin-0.1.3.tar.gz` from the `dist/` folder
2. Transfer it to your Raspberry Pi using SCP:
   ```bash
   scp dist/OctoPrint-PreheatXmin-0.1.3.tar.gz pi@your-octopi-ip:~/
   ```
3. SSH into your Raspberry Pi and install:
   ```bash
   ssh pi@your-octopi-ip
   source ~/oprint/bin/activate
   pip install ~/OctoPrint-PreheatXmin-0.1.3.tar.gz
   sudo service octoprint restart
   ```

## Post-Installation

After installation and restart:

1. The plugin should appear in the sidebar above the "Files" panel
2. Go to **Settings** → **PreheatXmin** to configure:
   - Default temperature and time values
   - Temperature and time ranges
   - Language (German/English)
   - Remember last values option
   - Start behavior (start G-code or preset bed temp)

## Troubleshooting

### Plugin not visible after installation

- Check if the plugin is enabled in Settings → Plugin Manager
- Clear browser cache (Ctrl+Shift+R)
- Check OctoPrint logs for errors: Settings → Logs → octoprint.log

### Temperature not detected from G-code

- The plugin scans the first 1000 lines of G-code for M140 or M190 commands
- Ensure your slicer includes bed temperature commands in the G-code
- Check the logs for detection messages

### Virtual Printer Testing

If you want to test without a real printer:

1. Enable the Virtual Printer plugin
2. Go to Settings → Printer → Connection
3. Select "Virtual Printer" as Serial Port
4. Click Connect

## Requirements

- OctoPrint 1.11.0 or newer
- Python 3.8 or newer

## Support

For issues or feature requests, please create an issue on GitHub.
