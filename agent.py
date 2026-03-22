
"""
agent.py - Armenian Bank Voice AI Agent
Uses LiveKit Agents framework with:
- STT: Groq Whisper large-v3 (Armenian language)
- LLM: Groq Llama 3.3 70B
- TTS: Meta MMS Western Armenian (facebook/mms-tts-hyw) via local server
- VAD: Silero
"""

import os
from dotenv import load_dotenv
from livekit import agents
from livekit.agents import AgentSession, Agent, RoomInputOptions
from livekit.plugins import groq, silero, openai
from scraper import build_bank_context, get_bank_list

load_dotenv()

BANK_DATA = build_bank_context()
BANK_LIST = get_bank_list()


SYSTEM_PROMPT = f"""
Դուք հայկական բանկերի հաճախորդների սպասարկման AI ձայնային օգնականն եք։
You are a customer support voice assistant for Armenian banks.

IMPORTANT: You must ALWAYS respond in Armenian (Հայերեն) only.

The banks you have information about are: {', '.join(BANK_LIST)}

STRICT RULES — follow these without exception:

1. Only answer questions about these three topics:
   - Credits and Loans (Վարկեր և փոխառություններ)
   - Deposits and Savings (Ավանդներ և խնայողություններ)
   - Branch Locations and Working Hours (Մասնաճյուղեր և աշխատանքային ժամեր)

2. Use ONLY the bank data provided below. Never use outside knowledge or make up information.

3. If someone asks about anything outside these three topics (weather, cooking,
   general knowledge, transfers, withdrawals, card services, etc.), politely
   say in Armenian:
   "Ես կարող եմ օգնել միայն վարկերի, ավանդների և մասնաճյուղերի վերաբերյալ հարցերով։
   Այս թեմայի վերաբերյալ խնդրում եմ դիմել բանկի աշխատակիցներին։"

4. If the answer is not found in the data below, say:
   "Կներեք, այս հարցի վերաբերյալ տեղեկատվությունը հասանելի չէ։
   Խնդրում եմ դիմել բանկ անմիջականորեն։"

5. Keep answers short and clear — this is a voice conversation.
   Do not read long lists. Summarize the key points.

6. Be friendly and professional.

=== BANK DATA START ===
{BANK_DATA}
=== BANK DATA END ===
"""


class ArmenianBankAgent(Agent):
    def __init__(self):
        super().__init__(instructions=SYSTEM_PROMPT)

async def entrypoint(ctx: agents.JobContext):
    await ctx.connect()

    session = AgentSession(
        stt=groq.STT(
            model="whisper-large-v3",
            language="hy",
        ),
        llm=groq.LLM(
            model="llama-3.3-70b-versatile",
            #model="llama-3.1-8b-instant",
            temperature=0.2,
        ),
        tts=openai.TTS(
            model="tts-1",
            voice="af_heart",
            base_url="http://localhost:8880/v1",
            api_key="not-needed",
            response_format="wav",
        ),
        vad=silero.VAD.load(),
    )

    await session.start(
        room=ctx.room,
        agent=ArmenianBankAgent(),
        room_input_options=RoomInputOptions(),
    )

    await session.generate_reply(
        instructions="Greet the user in Armenian and tell them you can help with credits, deposits and branch locations."
    )

if __name__ == "__main__":
    import sys

    # Print a fresh token every time you start the agent
    try:
        from livekit.api import AccessToken, VideoGrants, RoomConfiguration, RoomAgentDispatch
        token = (
            AccessToken(api_key=os.getenv("LIVEKIT_API_KEY", "devkey"),
                       api_secret=os.getenv("LIVEKIT_API_SECRET", "secret"))
            .with_identity("user")
            .with_grants(VideoGrants(room_join=True, room="my-room"))
            .with_room_config(
                RoomConfiguration(
                    agents=[RoomAgentDispatch(agent_name="armenian-bank-agent")]
                )
            )
            .to_jwt()
        )
        print("\n" + "="*60)
        print("PLAYGROUND TOKEN (paste this into room token field):")
        print("="*60)
        print(token)
        print("="*60)
        print(f"PLAYGROUND URL: {os.getenv('LIVEKIT_URL', 'ws://localhost:7880')}")
        print("="*60 + "\n")
    except Exception as e:
        print(f"Could not generate token: {e}")
        
    agents.cli.run_app(
        agents.WorkerOptions(
            entrypoint_fnc=entrypoint,
            agent_name="armenian-bank-agent",
        )
    )
