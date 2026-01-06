#!/usr/bin/env python3
"""
Simple Standalone Jarvis - Works WITHOUT LiveKit
Direct voice recognition + TTS + memory
This WILL work on Linux without issues!
Run: python simple_jarvis.py
"""

import sys
import os
from datetime import datetime
import subprocess

# Add the memory module to path
sys.path.insert(0, os.path.dirname(__file__))

# Suppress ALSA warnings
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "1"

try:
    from memory.jarvis_memory import (
        speak_linux as speak, 
        take_command, 
        load_memory_sync, 
        process_command
    )
except ImportError:
    print("❌ Error: Can't import jarvis_memory")
    print("Make sure memory/jarvis_memory.py exists and is properly configured")
    sys.exit(1)

def get_greeting():
    """Get time-based greeting"""
    hour = datetime.now().hour
    
    if 5 <= hour < 12:
        return "Good morning"
    elif 12 <= hour < 17:
        return "Good afternoon"
    elif 17 <= hour < 21:
        return "Good evening"
    else:
        return "Good evening"

def print_banner():
    """Print startup banner"""
    print("\n" + "=" * 60)
    print("  ░░░░░  ░░░░░░  ░░░░░░  ░░    ░░ ░░ ░░░░░░")
    print("     ░░  ░░   ░░ ░░   ░░ ░░    ░░ ░░ ░░     ")
    print("     ░░  ░░░░░░  ░░░░░░  ░░    ░░ ░░ ░░░░░░ ")
    print("░░   ░░  ░░   ░░ ░░   ░░  ░░  ░░  ░░     ░░ ")
    print(" ░░░░   ░░   ░░ ░░   ░░   ░░░░   ░░ ░░░░░░  ")
    print()
    print("  Standalone Voice Assistant - Linux Version")
    print("  No LiveKit Required - Direct Microphone Access")
    print("=" * 60)

def check_requirements():
    """Check if all requirements are installed"""
    print("\n🔧 Checking requirements...")
    
    # Check espeak-ng
    try:
        subprocess.run(['espeak-ng', '--version'], 
                      stdout=subprocess.DEVNULL, 
                      stderr=subprocess.DEVNULL, 
                      check=True)
        print("✅ espeak-ng installed")
    except:
        print("❌ espeak-ng not found")
        print("   Install with: sudo pacman -S espeak-ng")
        return False
    
    # Check speech_recognition
    try:
        import speech_recognition as sr
        print("✅ speech_recognition installed")
    except ImportError:
        print("❌ speech_recognition not installed")
        print("   Install with: pip install SpeechRecognition pyaudio")
        return False
    
    # Check pyaudio
    try:
        import pyaudio
        print("✅ pyaudio installed")
    except ImportError:
        print("❌ pyaudio not installed")
        print("   Install with: pip install pyaudio")
        return False
    
    # Check microphone
    try:
        p = pyaudio.PyAudio()
        device_count = p.get_device_count()
        
        # Find USB Audio device
        mic_found = False
        for i in range(device_count):
            info = p.get_device_info_by_index(i)
            if info['maxInputChannels'] > 0:
                if 'USB' in info['name'] or 'C-Media' in info['name']:
                    print(f"✅ Microphone found: {info['name']}")
                    mic_found = True
                    break
        
        if not mic_found:
            print("⚠️  USB microphone not detected, using default")
        
        p.terminate()
    except Exception as e:
        print(f"⚠️  Microphone check failed: {e}")
    
    return True

def main():
    """Main function - Simple Jarvis with greetings"""
    
    # Print banner
    print_banner()
    
    # Check requirements
    if not check_requirements():
        print("\n❌ Missing requirements. Please install them and try again.")
        return
    
    print("\n✅ All requirements met!")
    print("\n" + "=" * 60)
    print("  STARTING JARVIS...")
    print("=" * 60 + "\n")
    
    # Get greeting based on time
    greeting = get_greeting()
    time_str = datetime.now().strftime("%I:%M %p")
    
    # Greet the user
    print("🎤 Jarvis is speaking...")
    speak(f"Jarvis online. {greeting}, sir.")
    speak(f"It's {time_str}. How may I assist you?")
    
    # Load memory
    memory_data = load_memory_sync()
    
    print("\n" + "=" * 60)
    print("  ✅ JARVIS IS READY!")
    print("  🎤 Listening for your voice commands...")
    print("  💡 Say 'exit' or 'goodbye' to quit")
    print("=" * 60 + "\n")
    
    # Main loop
    command_count = 0
    while True:
        try:
            print(f"\n[Command #{command_count + 1}] Listening...")
            query = take_command()
            
            if query == "None":
                continue
            
            command_count += 1
            print(f"📝 You said: {query}")
            
            # Process the command
            should_continue = process_command(query, memory_data)
            
            if not should_continue:
                print("\n" + "=" * 60)
                print("  👋 JARVIS SHUTTING DOWN...")
                print("=" * 60)
                break
                
        except KeyboardInterrupt:
            print("\n\n⛔ Interrupted by user")
            speak("Goodbye sir, shutting down.")
            break
        except Exception as e:
            print(f"❌ Error: {e}")
            continue
    
    print("\n✅ Jarvis has been shut down successfully.")
    print("Thank you for using JARVIS!\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⛔ Interrupted")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)