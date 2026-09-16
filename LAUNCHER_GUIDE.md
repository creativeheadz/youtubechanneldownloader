# YouTube Downloader - Launcher Guide

This guide explains the different ways to launch the YouTube Downloader GUI application.

## Quick Launch Options

### Option 1: Batch File (Shows Console)
Double-click `launch_gui.bat`
- Opens a console window showing Python output
- Useful for debugging
- Console stays open if there's an error

### Option 2: VBS Silent Launcher (No Console)
Double-click `launch_gui_silent.vbs`
- Launches the GUI without any console window
- Clean experience, just like a regular application
- Best for day-to-day use

### Option 3: Create EXE (Standalone Application)
Run `build_exe.bat` to compile the application into a standalone .exe file:

1. Double-click `build_exe.bat`
2. Wait for the build process (2-5 minutes)
3. Find the executable at `dist\YouTube_Downloader.exe`

The .exe file:
- No Python installation needed on other computers
- Can be moved anywhere
- No console window
- Single file, easy to distribute

## Creating a Desktop Shortcut

### For Batch/VBS Files:
1. Right-click on `launch_gui_silent.vbs`
2. Click "Create shortcut"
3. Drag the shortcut to your Desktop
4. (Optional) Right-click the shortcut → Properties → Change Icon

### For EXE File:
1. After building, go to the `dist` folder
2. Right-click `YouTube_Downloader.exe`
3. Click "Create shortcut"
4. Drag the shortcut to your Desktop

## Pinning to Taskbar

### For EXE File:
1. Navigate to `dist\YouTube_Downloader.exe`
2. Right-click and select "Pin to taskbar"

### For VBS File:
1. Create a shortcut (see above)
2. Right-click the shortcut and select "Pin to taskbar"

## Adding a Custom Icon (Optional)

To add a custom icon to your launcher:

1. Find or create an `.ico` file for YouTube Downloader
2. Save it as `icon.ico` in the project folder
3. Edit `youtube_downloader.spec` and change:
   ```python
   icon=None
   ```
   to:
   ```python
   icon='icon.ico'
   ```
4. Run `build_exe.bat` again

## Troubleshooting

### "Python is not recognized"
- Make sure Python is installed and in your PATH
- Or edit the batch/vbs files to use the full path to python.exe

### VBS file doesn't work
- Make sure you have Python in your system PATH
- Try the batch file version to see error messages

### EXE build fails
- Run `pip install -r requirements.txt` first
- Make sure you have enough disk space (build needs ~200MB)
- Check the console output for specific errors

### EXE is very large
- This is normal, it includes Python and all dependencies
- Typical size: 50-150 MB
- Use UPX compression (already enabled in spec file)

## Recommended Setup

For the best user experience:

1. **Build the EXE** using `build_exe.bat`
2. **Copy the EXE** to a permanent location (like `C:\Program Files\YouTube Downloader\`)
3. **Create a desktop shortcut** to the EXE
4. **Pin to taskbar** for quick access

Now you can launch YouTube Downloader just like any other Windows application!
