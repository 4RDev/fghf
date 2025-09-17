"""
Discord configuration and token management
"""
import os
from typing import Optional

class DiscordConfig:
    def __init__(self):
        # Default token from original code - user should replace with their own
        self.AUTH_TOKEN = 'NzQ3ODA4OTk1MzMwMjI4Mjc0.GnqJuH.VAJk3I9Tv23CF3yj-nJXyHTh9HXfzIxOIZZ3xg'
        self.CHANNEL_ID = '1364173983695765565'
        self.BASE_URL = 'https://discord.com/api/v9'
        
    def get_headers(self) -> dict:
        """Get Discord API headers"""
        return {'authorization': self.AUTH_TOKEN}
    
    def get_channel_url(self) -> str:
        """Get Discord channel messages URL"""
        return f"{self.BASE_URL}/channels/{self.CHANNEL_ID}/messages?limit=1"
    
    def set_token(self, token: str) -> None:
        """Update Discord token"""
        self.AUTH_TOKEN = token
        
    def set_channel_id(self, channel_id: str) -> None:
        """Update Discord channel ID"""
        self.CHANNEL_ID = channel_id