
import os
import subprocess
import logging
import sys
import asyncio
from fuzzywuzzy import process

try:
    from livekit.agents import function_tool
except ImportError:
    def function_tool(func): 
        return func

# Setup encoding and logger
sys.stdout.reconfigure(encoding='utf-8')
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Linux App command map (adjust paths for your system)
APP_MAPPINGS = {
    "notepad": "kate",  # KDE text editor
    "gedit": "gedit",   # GNOME text editor
    "calculator": "kcalc",  # KDE calculator or 'gnome-calculator'
    "chrome": "google-chrome-stable",
    "firefox": "firefox",
    "brave": "brave",
    "vlc": "vlc",
    "terminal": "kitty",  # Your terminal
    "konsole": "konsole",
    "file manager": "dolphin",  # KDE file manager
    "files": "dolphin",
    "vs code": "code",
    "vscode": "code",
    "spotify": "spotify",
    "discord": "discord",
    "telegram": "telegram-desktop",
    # Add more apps as needed
}

# -------------------------
# Linux Window Management using wmctrl/xdotool
# -------------------------
async def focus_window_linux(title_keyword: str) -> bool:
    """Focus a window by title using wmctrl on Linux"""
    try:
        # List all windows and find matching title
        result = subprocess.run(
            ['wmctrl', '-l'],
            capture_output=True,
            text=True,
            check=True
        )
        
        title_keyword = title_keyword.lower().strip()
        
        for line in result.stdout.split('\n'):
            if title_keyword in line.lower():
                # Extract window ID (first column)
                window_id = line.split()[0]
                
                # Activate window
                subprocess.run(
                    ['wmctrl', '-ia', window_id],
                    check=True
                )
                logger.info(f"✅ Focused window: {title_keyword}")
                return True
        
        return False
        
    except FileNotFoundError:
        logger.warning("⚠️ wmctrl not installed. Install: sudo pacman -S wmctrl")
        return False
    except Exception as e:
        logger.error(f"❌ Error focusing window: {e}")
        return False

# Index files/folders
async def index_items(base_dirs):
    """Index files and folders in given directories"""
    item_index = []
    for base_dir in base_dirs:
        if not os.path.exists(base_dir):
            logger.warning(f"⚠️ Directory doesn't exist: {base_dir}")
            continue
            
        for root, dirs, files in os.walk(base_dir):
            for d in dirs:
                item_index.append({
                    "name": d,
                    "path": os.path.join(root, d),
                    "type": "folder"
                })
            for f in files:
                item_index.append({
                    "name": f,
                    "path": os.path.join(root, f),
                    "type": "file"
                })
    
    logger.info(f"✅ Indexed {len(item_index)} items.")
    return item_index

async def search_item(query, index, item_type):
    """Search for an item in the index using fuzzy matching"""
    filtered = [item for item in index if item["type"] == item_type]
    choices = [item["name"] for item in filtered]
    
    if not choices:
        return None
    
    best_match, score = process.extractOne(query, choices)
    logger.info(f"🔍 Matched '{query}' to '{best_match}' with score {score}")
    
    if score > 70:
        for item in filtered:
            if item["name"] == best_match:
                return item
    
    return None

# File/folder actions
async def open_folder(path):
    """Open a folder in the file manager"""
    try:
        subprocess.Popen(['xdg-open', path])
        await asyncio.sleep(0.5)
        await focus_window_linux(os.path.basename(path))
        logger.info(f"✅ Opened folder: {path}")
    except Exception as e:
        logger.error(f"❌ Error opening folder: {e}")

async def play_file(path):
    """Open a file with default application"""
    try:
        subprocess.Popen(['xdg-open', path])
        await asyncio.sleep(0.5)
        await focus_window_linux(os.path.basename(path))
        logger.info(f"✅ Opened file: {path}")
    except Exception as e:
        logger.error(f"❌ Error opening file: {e}")

async def create_folder(path):
    """Create a new folder"""
    try:
        os.makedirs(path, exist_ok=True)
        return f"✅ Folder created: {path}"
    except Exception as e:
        return f"❌ Error creating folder: {e}"

async def rename_item(old_path, new_path):
    """Rename a file or folder"""
    try:
        os.rename(old_path, new_path)
        return f"✅ Renamed to: {new_path}"
    except Exception as e:
        return f"❌ Rename failed: {e}"

async def delete_item(path):
    """Delete a file or folder"""
    try:
        if os.path.isdir(path):
            os.rmdir(path)
        else:
            os.remove(path)
        return f"🗑️ Deleted: {path}"
    except Exception as e:
        return f"❌ Delete failed: {e}"

# App control
@function_tool
async def open(app_title: str) -> str:
    """Open an application by name (Linux version)"""
    app_title = app_title.lower().strip()
    app_command = APP_MAPPINGS.get(app_title, app_title)
    
    try:
        # Launch the application
        subprocess.Popen([app_command], 
                        stdout=subprocess.DEVNULL, 
                        stderr=subprocess.DEVNULL)
        
        # Give time for window to appear
        await asyncio.sleep(1.0)
        
        # Try to focus the window
        focused = await focus_window_linux(app_title)
        
        if focused:
            return f"🚀 App launched and focused: {app_title}"
        else:
            return f"🚀 {app_title} launched, but couldn't focus window"
            
    except FileNotFoundError:
        return f"❌ App not found: {app_title}. Please check if it's installed."
    except Exception as e:
        return f"❌ Failed to launch {app_title}: {e}"

@function_tool
async def close(window_title: str) -> str:
    """Close a window by title (Linux version)"""
    try:
        # Find and close window using wmctrl
        result = subprocess.run(
            ['wmctrl', '-l'],
            capture_output=True,
            text=True,
            check=True
        )
        
        window_title = window_title.lower().strip()
        
        for line in result.stdout.split('\n'):
            if window_title in line.lower():
                # Extract window ID
                window_id = line.split()[0]
                
                # Close window
                subprocess.run(
                    ['wmctrl', '-ic', window_id],
                    check=True
                )
                logger.info(f"✅ Closed window: {window_title}")
                return f"✅ Window closed: {window_title}"
        
        return f"⚠️ Window not found: {window_title}"
        
    except FileNotFoundError:
        return "❌ wmctrl not installed. Install: sudo pacman -S wmctrl"
    except Exception as e:
        return f"❌ Error closing window: {e}"

# Jarvis command logic
@function_tool
async def folder_file(command: str) -> str:
    """Handle folder and file operations (Linux version)"""
    # Adjust base directories for Linux
    folders_to_index = [
        os.path.expanduser("~/Documents"),
        os.path.expanduser("~/Downloads"),
        os.path.expanduser("~/Desktop"),
        os.path.expanduser("~/"),
    ]
    
    index = await index_items(folders_to_index)
    command_lower = command.lower()

    # Create folder
    if "create folder" in command_lower:
        folder_name = command.replace("create folder", "").strip()
        path = os.path.join(os.path.expanduser("~/Documents"), folder_name)
        return await create_folder(path)

    # Rename
    if "rename" in command_lower:
        parts = command_lower.replace("rename", "").strip().split("to")
        if len(parts) == 2:
            old_name = parts[0].strip()
            new_name = parts[1].strip()
            item = await search_item(old_name, index, "folder")
            if item:
                new_path = os.path.join(os.path.dirname(item["path"]), new_name)
                return await rename_item(item["path"], new_path)
        return "❌ Invalid rename command format"

    # Delete
    if "delete" in command_lower:
        item = await search_item(command, index, "folder") or await search_item(command, index, "file")
        if item:
            return await delete_item(item["path"])
        return "❌ Item not found for deletion"

    # Open folder
    if "folder" in command_lower or "open folder" in command_lower:
        item = await search_item(command, index, "folder")
        if item:
            await open_folder(item["path"])
            return f"✅ Folder opened: {item['name']}"
        return "❌ Folder not found"

    # Open file
    item = await search_item(command, index, "file")
    if item:
        await play_file(item["path"])
        return f"✅ File opened: {item['name']}"

    return "⚠️ No matching file or folder found"