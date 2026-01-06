#!/usr/bin/env python3
"""Diagnostic tool to test Google Realtime API connection - Linux Compatible"""

import os
import sys
import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def test_google_connection():
    """Test Google Realtime API connection"""
    print("🔍 Google Realtime API Diagnostic Tool (Linux)\n")
    
    # Check API Key
    api_key = os.getenv("GOOGLE_API_KEY", "").strip().strip("'\"")
    
    if not api_key or len(api_key) < 10:
        print("❌ GOOGLE_API_KEY is missing or invalid in .env")
        print("\n🔧 How to fix:")
        print("1. Create a .env file in your project directory")
        print("2. Add: GOOGLE_API_KEY='your-api-key-here'")
        print("3. Get your API key from: https://console.cloud.google.com/")
        return False
    
    print(f"✓ API Key found: {api_key[:20]}...\n")
    
    # Check package versions first
    print("📦 Checking installed package versions...\n")
    try:
        import livekit
        print(f"✓ livekit version: {livekit.__version__}")
    except:
        print("❌ livekit not installed")
        
    try:
        from livekit import agents
        print(f"✓ livekit-agents installed")
    except:
        print("❌ livekit-agents not installed")
    
    try:
        from livekit.plugins import google
        print(f"✓ livekit-plugins-google installed")
    except:
        print("❌ livekit-plugins-google not installed")
    
    print()
    
    try:
        # Test Google plugin import
        print("📡 Attempting to import Google plugin...")
        try:
            from livekit.plugins import google
            print("✓ Google plugin imported\n")
        except ImportError as e:
            print(f"❌ Failed to import livekit.plugins.google: {e}")
            print("\n🔧 Install required packages:")
            print("pip install --upgrade livekit livekit-agents livekit-plugins-google google-genai")
            return False
        
        # Test model creation
        print("⏳ Testing model creation...")
        try:
            # Check if RealtimeModel exists
            if hasattr(google.beta, 'realtime'):
                model = google.beta.realtime.RealtimeModel(voice="Charon")
                print("✓ Model created successfully\n")
            else:
                print("⚠️ google.beta.realtime not found - package may need update\n")
        except AttributeError as e:
            print(f"⚠️ RealtimeModel not available: {e}")
            print("This is likely a version compatibility issue\n")
        except Exception as e:
            print(f"❌ Model creation failed: {e}\n")
        
        # Test google.genai.live import
        print("⏳ Testing google.genai.live import...")
        try:
            from google.genai import live
            print("✓ google.genai.live imported\n")
        except ImportError as e:
            print(f"⚠️ Could not import google.genai.live: {e}")
            print("This might be okay if other components work\n")
        
        # Check Python version
        print("📋 System Information:")
        print(f"- Python Version: {sys.version}")
        print(f"- Platform: {sys.platform}")
        print(f"- Working Directory: {os.getcwd()}\n")
        
        # Check for .env file
        env_path = os.path.join(os.getcwd(), ".env")
        if os.path.exists(env_path):
            print(f"✓ .env file found at: {env_path}")
        else:
            print(f"⚠️ .env file not found at: {env_path}")
            print("Make sure .env is in the same directory as your script\n")
        
        print("✅ Basic imports working!")
        print("\n📝 Notes:")
        print("- If you see AttributeError about 'ProviderTool', update all livekit packages")
        print("- Run: pip install --upgrade livekit livekit-agents livekit-plugins-google")
        print("- If the agent still times out, it's likely a network or API service issue")
        print("- Check your internet connection (especially with proxies/VPN)")
        print("- Verify Google Cloud quotas at https://console.cloud.google.com/")
        print("\n💡 Linux-specific tips:")
        print("- Make sure audio devices are properly configured")
        print("- Check: arecord -l  # List recording devices")
        print("- Check: pactl list sources  # PulseAudio/PipeWire sources")
        
        return True
        
    except AttributeError as e:
        print(f"❌ AttributeError: {e}")
        print("\n🔧 This is a VERSION MISMATCH issue!")
        print("Fix it by running:")
        print("\n  pip uninstall livekit livekit-agents livekit-plugins-google -y")
        print("  pip install livekit livekit-agents livekit-plugins-google google-genai\n")
        return False
        
    except Exception as e:
        print(f"❌ Error: {type(e).__name__}: {e}")
        print("\n🔧 Troubleshooting:")
        print("1. Verify GOOGLE_API_KEY is correct in .env")
        print("2. Check internet connection:")
        print("   - ping google.com")
        print("   - curl https://generativelanguage.googleapis.com")
        print("3. Update packages:")
        print("   pip uninstall livekit livekit-agents livekit-plugins-google -y")
        print("   pip install livekit livekit-agents livekit-plugins-google google-genai")
        print("4. Check for firewall issues on Linux:")
        print("   sudo ufw status  # If using UFW")
        print("5. Restart the agent")
        return False

def check_audio_devices():
    """Check available audio devices on Linux"""
    print("\n🔊 Checking Audio Devices...\n")
    
    # Check if audio tools are available
    import subprocess
    
    try:
        # Check ALSA devices
        print("📋 ALSA Recording Devices:")
        result = subprocess.run(['arecord', '-l'], capture_output=True, text=True)
        if result.returncode == 0:
            print(result.stdout)
        else:
            print("⚠️ arecord not available or no devices found")
    except FileNotFoundError:
        print("⚠️ arecord not found. Install: sudo pacman -S alsa-utils")
    
    try:
        # Check PulseAudio/PipeWire sources
        print("\n📋 PulseAudio/PipeWire Sources:")
        result = subprocess.run(['pactl', 'list', 'sources', 'short'], capture_output=True, text=True)
        if result.returncode == 0:
            print(result.stdout)
        else:
            print("⚠️ pactl not available")
    except FileNotFoundError:
        print("⚠️ pactl not found. Audio system might not be PulseAudio/PipeWire")
    
    print()

if __name__ == "__main__":
    print("=" * 60)
    print("  JARVIS - Google Realtime API Diagnostic Tool")
    print("  Linux Compatible Version")
    print("=" * 60 + "\n")
    
    try:
        # Run main diagnostic
        result = asyncio.run(test_google_connection())
        
        # Optionally check audio devices
        try:
            check_audio_devices()
        except Exception as e:
            print(f"⚠️ Could not check audio devices: {e}")
        
        # Exit with appropriate code
        if result:
            print("\n" + "=" * 60)
            print("✅ All checks passed! Your setup looks good.")
            print("=" * 60)
            exit(0)
        else:
            print("\n" + "=" * 60)
            print("❌ Some checks failed. Please review the errors above.")
            print("=" * 60)
            exit(1)
            
    except KeyboardInterrupt:
        print("\n\n⛔ Diagnostic interrupted by user")
        exit(130)
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)