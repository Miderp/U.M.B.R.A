#!/usr/bin/env python3
"""
Generate LiveKit connection URL with token
Run this to get a URL you can open in your browser
"""

import os
from dotenv import load_dotenv
from livekit import api

load_dotenv()

# Get credentials from .env
LIVEKIT_URL = os.getenv("LIVEKIT_URL")
LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY")
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET")

if not all([LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET]):
    print("❌ Error: Missing LiveKit credentials in .env file")
    exit(1)

# Remove quotes if present
LIVEKIT_URL = LIVEKIT_URL.strip("'\"")
LIVEKIT_API_KEY = LIVEKIT_API_KEY.strip("'\"")
LIVEKIT_API_SECRET = LIVEKIT_API_SECRET.strip("'\"")

# Room name
ROOM_NAME = "jarvis-room"

# Generate access token
token = api.AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
token.with_identity("user") \
     .with_name("User") \
     .with_grants(api.VideoGrants(
         room_join=True,
         room=ROOM_NAME,
     ))

jwt_token = token.to_jwt()

print("\n" + "=" * 70)
print("  JARVIS - Browser Connection URL Generator")
print("=" * 70)
print()
print("✅ Token generated successfully!")
print()
print("🌐 OPEN THIS URL IN YOUR BROWSER:")
print()
print(f"https://meet.livekit.io/custom?liveKitUrl={LIVEKIT_URL}&token={jwt_token}")
print()
print("=" * 70)
print()
print("📝 Instructions:")
print("1. Copy the URL above")
print("2. Paste it in your browser (Chrome/Firefox)")
print("3. Allow microphone access when prompted")
print("4. Jarvis will greet you!")
print("5. Start speaking - Jarvis will respond")
print()
print("💡 Tips:")
print("- Make sure 'python agent.py dev' is running in another terminal")
print("- The token expires after 6 hours - run this script again if needed")
print()
print("=" * 70)
print()

# Also print individual components if needed
print("🔧 Manual Connection Info (if needed):")
print(f"   LiveKit URL: {LIVEKIT_URL}")
print(f"   Room Name: {ROOM_NAME}")
print(f"   Token: {jwt_token[:50]}...")
print()