#!/usr/bin/env python3
"""
JARVIS Local LiveKit Client - No Browser Required!
Connects directly to your LiveKit agent and uses local microphone/speakers
Run: python jarvis_local_client.py
"""

import asyncio
import os
import sys
from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import tokenize, tts
import wave

# Suppress ALSA warnings
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "1"
import warnings
warnings.filterwarnings("ignore", category=RuntimeWarning)

# Redirect stderr to suppress ALSA errors
import contextlib

@contextlib.contextmanager
def suppress_alsa_errors():
    """Suppress ALSA error messages"""
    import ctypes
    ERROR_HANDLER_FUNC = ctypes.CFUNCTYPE(None, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p)
    
    def py_error_handler(filename, line, function, err, fmt):
        pass
    
    try:
        asound = ctypes.cdll.LoadLibrary('libasound.so.2')
        c_error_handler = ERROR_HANDLER_FUNC(py_error_handler)
        asound.snd_lib_error_set_handler(c_error_handler)
        yield
        asound.snd_lib_error_set_handler(None)
    except:
        yield

# Now import pyaudio with suppressed errors
with suppress_alsa_errors():
    import pyaudio

load_dotenv()

class JarvisLocalClient:
    def __init__(self):
        self.room = None
        self.audio_stream = None
        self.is_running = False
        
        # Get LiveKit credentials from .env
        self.livekit_url = os.getenv("LIVEKIT_URL")
        self.livekit_api_key = os.getenv("LIVEKIT_API_KEY")
        self.livekit_api_secret = os.getenv("LIVEKIT_API_SECRET")
        
        if not all([self.livekit_url, self.livekit_api_key, self.livekit_api_secret]):
            raise ValueError("Missing LiveKit credentials in .env file")
        
        print("=" * 60)
        print("  JARVIS - LiveKit Local Client")
        print("  No Browser Required!")
        print("=" * 60)
        print(f"\n📡 Connecting to: {self.livekit_url}")
    
    async def connect(self):
        """Connect to LiveKit room"""
        from livekit import api
        
        # Generate access token
        token = api.AccessToken(self.livekit_api_key, self.livekit_api_secret)
        token.with_identity("local-user").with_name("Local User").with_grants(
            api.VideoGrants(
                room_join=True,
                room="jarvis-room",  # You can change this room name
            )
        )
        
        # Create room
        self.room = rtc.Room()
        
        # Set up event handlers
        @self.room.on("track_subscribed")
        def on_track_subscribed(track: rtc.Track, publication, participant):
            print(f"🔊 Jarvis is speaking...")
            if track.kind == rtc.TrackKind.KIND_AUDIO:
                asyncio.create_task(self.play_audio_track(track))
        
        @self.room.on("participant_connected")
        def on_participant_connected(participant):
            print(f"👤 Participant connected: {participant.identity}")
        
        @self.room.on("data_received")
        def on_data_received(data, participant):
            message = data.decode('utf-8')
            print(f"💬 Received: {message}")
        
        # Connect to room
        print("🔗 Connecting to LiveKit room...")
        await self.room.connect(self.livekit_url, token.to_jwt())
        print("✅ Connected to LiveKit room!")
        print("🎤 Listening for Jarvis greeting...")
        print("💡 Speak after you hear Jarvis greet you!\n")
        
        # Start publishing local audio
        await self.publish_microphone()
    
    async def publish_microphone(self):
        """Publish local microphone to room"""
        # Create audio source
        source = rtc.AudioSource(48000, 1)  # 48kHz, mono
        track = rtc.LocalAudioTrack.create_audio_track("microphone", source)
        
        # Publish track
        options = rtc.TrackPublishOptions()
        options.source = rtc.TrackSource.SOURCE_MICROPHONE
        
        await self.room.local_participant.publish_track(track, options)
        print("✅ Microphone connected and ready\n")
        
        # Start capturing audio from microphone
        asyncio.create_task(self.capture_microphone(source))
    
    async def capture_microphone(self, source: rtc.AudioSource):
        """Capture audio from local microphone and send to LiveKit"""
        with suppress_alsa_errors():
            p = pyaudio.PyAudio()
            
            # Find the USB audio device (C-Media)
            device_index = None
            for i in range(p.get_device_count()):
                info = p.get_device_info_by_index(i)
                if 'USB Audio' in info['name'] or 'C-Media' in info['name']:
                    device_index = i
                    print(f"🎤 Using microphone: {info['name']}")
                    break
            
            # Open microphone stream
            stream = p.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=48000,
                input=True,
                input_device_index=device_index,
                frames_per_buffer=480,  # 10ms at 48kHz
                stream_callback=None
            )
        
        print("🎙️ Microphone active - you can speak now!")
        print("=" * 60 + "\n")
        
        try:
            while self.is_running:
                # Read audio data
                with suppress_alsa_errors():
                    data = stream.read(480, exception_on_overflow=False)
                
                # Convert to AudioFrame
                frame = rtc.AudioFrame(
                    data=data,
                    sample_rate=48000,
                    num_channels=1,
                    samples_per_channel=480
                )
                
                # Send to LiveKit
                await source.capture_frame(frame)
                
        except Exception as e:
            print(f"❌ Microphone error: {e}")
        finally:
            with suppress_alsa_errors():
                stream.stop_stream()
                stream.close()
                p.terminate()
    
    async def play_audio_track(self, track: rtc.AudioTrack):
        """Play audio from Jarvis (agent response)"""
        with suppress_alsa_errors():
            p = pyaudio.PyAudio()
            
            # Open speaker stream
            stream = p.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=48000,
                output=True
            )
        
        try:
            async for frame in rtc.AudioStream(track):
                # Play audio frame
                with suppress_alsa_errors():
                    stream.write(bytes(frame.data))
        except Exception as e:
            print(f"⚠️ Audio playback error: {e}")
        finally:
            with suppress_alsa_errors():
                stream.stop_stream()
                stream.close()
                p.terminate()
    
    async def run(self):
        """Main run loop"""
        self.is_running = True
        
        try:
            await self.connect()
            
            # Keep running until interrupted
            while self.is_running:
                await asyncio.sleep(0.1)
                
        except KeyboardInterrupt:
            print("\n⛔ Interrupted by user")
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            await self.cleanup()
    
    async def cleanup(self):
        """Clean up resources"""
        self.is_running = False
        if self.room:
            await self.room.disconnect()
        print("👋 Disconnected from LiveKit")


async def main():
    """Main entry point"""
    # Check requirements
    try:
        with suppress_alsa_errors():
            import pyaudio
    except ImportError:
        print("❌ pyaudio not installed")
        print("Install with: pip install pyaudio")
        return
    
    try:
        from livekit import rtc, api
    except ImportError:
        print("❌ livekit not installed")
        print("Install with: pip install livekit")
        return
    
    # Create and run client
    client = JarvisLocalClient()
    await client.run()


if __name__ == "__main__":
    print("\n🚀 Starting JARVIS Local Client...\n")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⛔ Shutting down...")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        sys.exit(1)

class JarvisLocalClient:
    def __init__(self):
        self.room = None
        self.audio_stream = None
        self.is_running = False
        
        # Get LiveKit credentials from .env
        self.livekit_url = os.getenv("LIVEKIT_URL")
        self.livekit_api_key = os.getenv("LIVEKIT_API_KEY")
        self.livekit_api_secret = os.getenv("LIVEKIT_API_SECRET")
        
        if not all([self.livekit_url, self.livekit_api_key, self.livekit_api_secret]):
            raise ValueError("Missing LiveKit credentials in .env file")
        
        print("=" * 60)
        print("  JARVIS - LiveKit Local Client")
        print("  No Browser Required!")
        print("=" * 60)
        print(f"\n📡 Connecting to: {self.livekit_url}")
    
    async def connect(self):
        """Connect to LiveKit room"""
        from livekit import api
        
        # Generate access token
        token = api.AccessToken(self.livekit_api_key, self.livekit_api_secret)
        token.with_identity("local-user").with_name("Local User").with_grants(
            api.VideoGrants(
                room_join=True,
                room="jarvis-room",  # You can change this room name
            )
        )
        
        # Create room
        self.room = rtc.Room()
        
        # Set up event handlers
        @self.room.on("track_subscribed")
        def on_track_subscribed(track: rtc.Track, publication, participant):
            print(f"📥 Track subscribed: {track.kind}")
            if track.kind == rtc.TrackKind.KIND_AUDIO:
                asyncio.create_task(self.play_audio_track(track))
        
        @self.room.on("participant_connected")
        def on_participant_connected(participant):
            print(f"👤 Participant connected: {participant.identity}")
        
        @self.room.on("data_received")
        def on_data_received(data, participant):
            message = data.decode('utf-8')
            print(f"💬 Received: {message}")
        
        # Connect to room
        print("🔗 Connecting to LiveKit room...")
        await self.room.connect(self.livekit_url, token.to_jwt())
        print("✅ Connected to LiveKit room!")
        print("🎤 Jarvis is ready! Start speaking...")
        
        # Start publishing local audio
        await self.publish_microphone()
    
    async def publish_microphone(self):
        """Publish local microphone to room"""
        # Create audio source
        source = rtc.AudioSource(48000, 1)  # 48kHz, mono
        track = rtc.LocalAudioTrack.create_audio_track("microphone", source)
        
        # Publish track
        options = rtc.TrackPublishOptions()
        options.source = rtc.TrackSource.SOURCE_MICROPHONE
        
        await self.room.local_participant.publish_track(track, options)
        print("🎤 Microphone published")
        
        # Start capturing audio from microphone
        asyncio.create_task(self.capture_microphone(source))
    
    async def capture_microphone(self, source: rtc.AudioSource):
        """Capture audio from local microphone and send to LiveKit"""
        p = pyaudio.PyAudio()
        
        # Open microphone stream
        stream = p.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=48000,
            input=True,
            frames_per_buffer=480  # 10ms at 48kHz
        )
        
        print("🎙️ Microphone active - speak now!")
        
        try:
            while self.is_running:
                # Read audio data
                data = stream.read(480, exception_on_overflow=False)
                
                # Convert to AudioFrame
                frame = rtc.AudioFrame(
                    data=data,
                    sample_rate=48000,
                    num_channels=1,
                    samples_per_channel=480
                )
                
                # Send to LiveKit
                await source.capture_frame(frame)
                
        except Exception as e:
            print(f"❌ Microphone error: {e}")
        finally:
            stream.stop_stream()
            stream.close()
            p.terminate()
    
    async def play_audio_track(self, track: rtc.AudioTrack):
        """Play audio from Jarvis (agent response)"""
        p = pyaudio.PyAudio()
        
        # Open speaker stream
        stream = p.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=48000,
            output=True
        )
        
        print("🔊 Playing Jarvis response...")
        
        async for frame in rtc.AudioStream(track):
            # Play audio frame
            stream.write(bytes(frame.data))
        
        stream.stop_stream()
        stream.close()
        p.terminate()
    
    async def run(self):
        """Main run loop"""
        self.is_running = True
        
        try:
            await self.connect()
            
            # Keep running until interrupted
            while self.is_running:
                await asyncio.sleep(0.1)
                
        except KeyboardInterrupt:
            print("\n⛔ Interrupted by user")
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            await self.cleanup()
    
    async def cleanup(self):
        """Clean up resources"""
        self.is_running = False
        if self.room:
            await self.room.disconnect()
        print("👋 Disconnected from LiveKit")


async def main():
    """Main entry point"""
    # Check requirements
    try:
        import pyaudio
    except ImportError:
        print("❌ pyaudio not installed")
        print("Install with: pip install pyaudio")
        return
    
    try:
        from livekit import rtc, api
    except ImportError:
        print("❌ livekit not installed")
        print("Install with: pip install livekit")
        return
    
    # Create and run client
    client = JarvisLocalClient()
    await client.run()


if __name__ == "__main__":
    print("\n🚀 Starting JARVIS Local Client...\n")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⛔ Shutting down...")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        sys.exit(1)