import os
import sys
import django
import asyncio
import json

# Set up django environment
sys.path.append('d:\\CinemaProject')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from bookings.consumers import SeatMapConsumer

class DummyChannelLayer:
    async def group_add(self, group, channel):
        pass
    async def group_discard(self, group, channel):
        pass
    async def group_send(self, group, message):
        print(f"Group send called: group={group}, message={message}")

async def test():
    consumer = SeatMapConsumer()
    consumer.scope = {
        'url_route': {'kwargs': {'showtime_id': '1'}},
        'query_string': b'session_id=test_session_123'
    }
    consumer.channel_layer = DummyChannelLayer()
    consumer.channel_name = 'test_channel'
    
    # Mock base_send and send methods
    async def mock_base_send(message):
        print(f"Base send called: {message}")
    async def mock_send(text_data):
        print(f"Send called: {text_data}")
        
    consumer.base_send = mock_base_send
    consumer.send = mock_send
    
    # Connect
    await consumer.connect()
    
    # Send select action
    print("Testing select seat 'A1'...")
    await consumer.receive(json.dumps({
        'action': 'select',
        'seat_id': 'A1'
    }))

if __name__ == '__main__':
    asyncio.run(test())
