from dotenv import load_dotenv

import subprocess, os, sys, asyncio
import logging
import re
from datetime import datetime

from livekit import agents
from livekit.agents import AgentSession, Agent, RoomInputOptions
from livekit.plugins import (
    google,
    noise_cancellation,
)
from Jarvis_prompts import behavior_prompts, Reply_prompts
from Jarvis_screenshot import screenshot_tool
from Jarvis_google_search import google_search, get_current_datetime
from memory.jarvis_memory import load_memory, save_memory, get_recent_conversations, add_memory_entry
from memory_interceptor import MEMORY_KEYWORDS
from jarvis_get_whether import get_weather

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Memory interceptor flag - set to True to enable client-side memory injection
ENABLE_MEMORY_INTERCEPTOR = True

def get_time_based_greeting():
    """Get greeting based on current time"""
    hour = datetime.now().hour
    
    if 5 <= hour < 12:
        return "Good morning"
    elif 12 <= hour < 17:
        return "Good afternoon"
    elif 17 <= hour < 21:
        return "Good evening"
    else:
        return "Good evening"


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=behavior_prompts,
                         tools=[
                            google_search,
                            get_current_datetime,
                            get_weather,
                            load_memory, save_memory,
                            get_recent_conversations,
                            add_memory_entry,
                            screenshot_tool,
                         ]
                         )


async def entrypoint(ctx: agents.JobContext):
    """Entry point for LiveKit agent session with improved error handling and auto-greeting"""
    max_retries = 5
    retry_count = 0
    base_wait_time = 3
    
    while retry_count < max_retries:
        try:
            print(f"\n🚀 Starting agent session (attempt {retry_count + 1}/{max_retries})...")
            
            session = AgentSession(
                llm=google.beta.realtime.RealtimeModel(
                    voice="Charon"
                )
            )
            
            await session.start(
                room=ctx.room,
                agent=Assistant(),
                room_input_options=RoomInputOptions(
                    noise_cancellation=noise_cancellation.BVC(),
                    video_enabled=True 
                ),
            )

            await ctx.connect()
            print("✅ Connected to room, waiting for audio input...")

            # ========== AUTO-GREETING FEATURE ==========
            # Send initial greeting when agent connects
            try:
                greeting = get_time_based_greeting()
                time_str = datetime.now().strftime("%I:%M %p")
                
                initial_greeting = f"""
                Jarvis online. {greeting}, sir.
                It's {time_str}. How may I assist you today?
                """
                
                print(f"🎤 Jarvis: {initial_greeting}")
                
                # Send greeting through the agent
                # Note: This will be spoken by the AI
                await session.say(initial_greeting)
                
            except Exception as e:
                print(f"⚠️ Auto-greeting failed: {e}")
            # ==========================================

            # Generate reply with timeout handling
            try:
                instructions = Reply_prompts
                
                if ENABLE_MEMORY_INTERCEPTOR:
                    try:
                        print("🧠 Fetching memory context...")
                        memory_context = await get_recent_conversations(limit=5)
                        
                        if "No conversations are remembered yet" not in memory_context:
                            instructions = f"""{Reply_prompts}

[RECENT CONTEXT]
{memory_context}
[/CONTEXT]"""
                            print("✅ Memory context injected")
                        else:
                            instructions = Reply_prompts
                            print("ℹ️ No previous conversations to inject")
                    except Exception as e:
                        print(f"⚠️ Memory injection skipped: {e}")
                        instructions = Reply_prompts
                
                print("📡 Sending instructions to LLM (this may take a moment)...")
                await session.generate_reply(
                    instructions=instructions
                )
                print("✅ Session completed successfully")
                break
                
            except Exception as e:
                error_msg = str(e).lower()
                print(f"⚠️ Reply generation error (attempt {retry_count + 1}/{max_retries}): {e}")
                
                if any(keyword in error_msg for keyword in ["timed out", "timeout", "connection", "websocket", "closed"]):
                    if retry_count < max_retries - 1:
                        retry_count += 1
                        wait_time = base_wait_time * retry_count
                        print(f"🔄 Connection issue detected. Retrying in {wait_time}s... ({retry_count}/{max_retries})")
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        print("❌ Max retries exceeded after multiple timeouts")
                        raise
                else:
                    raise
            
        except KeyboardInterrupt:
            print("\n⛔ Agent stopped by user")
            break
        except Exception as e:
            print(f"❌ Session error (attempt {retry_count + 1}/{max_retries}): {e}")
            retry_count += 1
            
            if retry_count < max_retries:
                wait_time = base_wait_time * retry_count
                print(f"⏳ Waiting {wait_time}s before retry...")
                await asyncio.sleep(wait_time)
            else:
                print("❌ Max retries exceeded. Shutting down.")
                raise


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  JARVIS VOICE AGENT - WITH AUTO-GREETING")
    print("  Modified to greet you on startup!")
    print("=" * 60 + "\n")
    
    # Try to start the GUI alongside the agent (runs in a separate process)
    try:
        gui_path = os.path.join(os.path.dirname(__file__), "jarvis_gui.py")
        if os.path.exists(gui_path):
            subprocess.Popen([sys.executable, gui_path], stdout=None, stderr=None, stdin=None, close_fds=True)
            print("✅ GUI started")
        else:
            print("ℹ️ jarvis_gui.py not found; GUI will not be started.")
    except Exception as e:
        print(f"⚠️ Failed to start GUI subprocess: {e}")

    print("\n💡 IMPORTANT:")
    print("   The agent will greet you when it connects!")
    print("   Then it will listen for your voice commands.")
    print("   Just start speaking after you hear the greeting!\n")
    
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))