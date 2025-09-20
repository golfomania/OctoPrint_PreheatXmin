# OctoPrint PreheatXmin Plugin

A plugin for OctoPrint that allows you to preheat the printer bed for a specified duration before automatically starting a print job.

## Features

- **Automatic Bed Preheating**: Set a bed temperature and preheat duration before print starts
- **G-code Temperature Detection**: Automatically detects bed temperature from loaded G-code files
- **Customizable Controls**: Adjust temperature (±1°C) and time (±1 minute) with buttons or manual input
- **Visual Countdown**: Shows remaining preheat time in the UI
- **Cancel Option**: Stop preheating at any time and reset bed temperature to 0°C
- **Safety Features**: Disabled during active prints or when printer is paused
- **Configurable Ranges**: Set min/max limits for temperature (0-120°C) and time (0-120 min)
- **Multi-language Support**: German and English interface
- **Remember Settings**: Option to remember last used temperature and time values
- **Virtual Printer Support**: Works with both real printers and OctoPrint's virtual printer for testing

## Screenshot

The plugin adds a new panel to the sidebar with temperature and time controls, plus a start/cancel button with countdown display.

## Installation

### Via OctoPrint Plugin Manager (Recommended)

1. Open OctoPrint web interface
2. Go to **Settings** → **Plugin Manager**
3. Click **"Get More..."**
4. Upload the file `dist/OctoPrint-PreheatXmin-0.1.3.tar.gz`
5. Restart OctoPrint when prompted

### Manual Installation

See [INSTALLATION.md](INSTALLATION.md) for detailed installation instructions including SSH methods.

## Configuration

After installation, configure the plugin in **Settings** → **PreheatXmin**:

- **Default Temperature**: Initial bed temperature (default: 55°C)
- **Default Time**: Initial preheat duration (default: 10 minutes)
- **Remember Last Values**: Save and restore last used settings
- **Temperature Range**: Min/max allowed temperatures (default: 0-120°C)
- **Time Range**: Min/max allowed preheat duration (default: 0-120 minutes)
- **Language**: Choose between German (default) and English
- **Start Behavior**:
  - "Start G-code handles temp": Let the print's start G-code manage final temperature
  - "Preset bed temp": Set bed to detected first layer temperature before starting

## Usage

1. **Load a G-code file**: Select the file you want to print
2. **Set Temperature**:
   - Use +/- buttons to adjust by 1°C
   - Or type directly in the input field
   - If G-code contains bed temperature, it will be auto-detected
3. **Set Preheat Duration**:
   - Use +/- buttons to adjust by 1 minute
   - Or type directly in the input field
4. **Start Preheating**: Click "Drucken mit Vorheizen" (Print with Preheat)
5. **Monitor Progress**: Watch the countdown timer
6. **Cancel if Needed**: Click "Vorheizen abbrechen" (Cancel Preheat) to stop

## How It Works

1. When you click start, the plugin:

   - Sets bed temperature (M140 S[temp])
   - Waits for bed to reach temperature (M190 S[temp])
   - Holds temperature for specified duration (countdown visible)
   - Automatically starts the selected print job

2. The plugin is automatically disabled when:
   - No file is loaded
   - Printer is currently printing
   - Printer is paused
   - Printer is not connected

## Requirements

- OctoPrint 1.11.0 or newer
- Python 3.8 or newer

## License

This project is licensed under the AGPLv3 License - see the [LICENSE](LICENSE) file for details.

## Support

For issues, feature requests, or questions, please create an issue on GitHub.

## Development

To set up a development environment:

```bash
# Clone the repository
git clone https://github.com/yourusername/OctoPrint_PreheatXmin.git
cd OctoPrint_PreheatXmin

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install in development mode
pip install -e .

# Start OctoPrint in debug mode
octoprint serve --debug
```

## Changelog

### Version 0.1.3

- Initial release
- Core preheat functionality
- G-code temperature detection
- German/English language support
- Virtual printer compatibility for testing
