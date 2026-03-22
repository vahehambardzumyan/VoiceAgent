import subprocess
import webbrowser
from livekit.api import AccessToken, VideoGrants, RoomConfiguration, RoomAgentDispatch

# Generate token
token = (
    AccessToken(api_key='devkey', api_secret='secret')
    .with_identity('user')
    .with_grants(VideoGrants(room_join=True, room='my-room'))
    .with_room_config(
        RoomConfiguration(
            agents=[RoomAgentDispatch(agent_name='armenian-bank-agent')]
        )
    )
    .to_jwt()
)

url = f"https://agents-playground.livekit.io/#ws://localhost:7880&token={token}"

print("Opening playground in browser...")
print(f"\nIf browser doesn't open, paste this URL manually:\n{url}\n")

webbrowser.open(url)