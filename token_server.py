import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from livekit.api import AccessToken, VideoGrants, RoomConfiguration, RoomAgentDispatch

class TokenHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/token':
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
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({'token': token}).encode())
        
    def log_message(self, format, *args):
        pass  # silence logs

print("Token server running on http://localhost:8765")
HTTPServer(('localhost', 8765), TokenHandler).serve_forever()