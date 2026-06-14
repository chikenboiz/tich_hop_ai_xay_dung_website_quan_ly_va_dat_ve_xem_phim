import json
from channels.generic.websocket import AsyncWebsocketConsumer
from django.core.cache import cache
from asgiref.sync import sync_to_async
from channels.db import database_sync_to_async

class SeatMapConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.showtime_id = self.scope['url_route']['kwargs']['showtime_id']
        self.group_name = f"showtime_{self.showtime_id}"
        
        # Parse query params to get session_id
        query_params = self.scope.get('query_string', b'').decode('utf-8')
        params = {}
        for item in query_params.split('&'):
            if '=' in item:
                k, v = item.split('=', 1)
                params[k] = v
        self.session_id = params.get('session_id', 'unknown_session')

        # Join showtime room group
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        await self.accept()

        # Send list of currently held seats by other users to the newly connected user
        held_seats = await self.get_held_seats()
        await self.send(text_data=json.dumps({
            "type": "init_state",
            "held_seats": held_seats
        }))

    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

        # Automatically release all seats held by this session
        released_seats = await self.release_all_seats()
        if released_seats:
            await self.channel_layer.group_send(
                self.group_name,
                {
                    "type": "seats_released",
                    "session_id": self.session_id,
                    "seat_ids": released_seats
                }
            )

    async def receive(self, text_data):
        try:
            try:
                data = json.loads(text_data)
            except json.JSONDecodeError:
                return

            action = data.get('action')
            seat_id = data.get('seat_id')

            if action == 'select' and seat_id:
                success = await self.hold_seat(seat_id)
                if success:
                    await self.channel_layer.group_send(
                        self.group_name,
                        {
                            "type": "seat_held",
                            "session_id": self.session_id,
                            "seat_id": seat_id
                        }
                    )
                else:
                    await self.send(text_data=json.dumps({
                        "type": "error",
                        "message": f"Ghế {seat_id} đã bị giữ hoặc đặt bởi người khác!"
                    }))
            elif action == 'deselect' and seat_id:
                await self.release_seat(seat_id)
                await self.channel_layer.group_send(
                    self.group_name,
                    {
                        "type": "seat_released",
                        "session_id": self.session_id,
                        "seat_id": seat_id
                    }
                )
        except Exception as e:
            import traceback
            print(f"Error in receive: {str(e)}")
            traceback.print_exc()
            try:
                await self.send(text_data=json.dumps({
                    "type": "error",
                    "message": "Có hệ thống đang bận, vui lòng thử lại sau giây lát!"
                }))
            except Exception:
                pass

    # State management helpers (using Django cache backend)
    async def get_held_seats(self):
        def _get():
            cache_key = f"held_seats_{self.showtime_id}"
            state = cache.get(cache_key) or {}
            # Flatten lists of seats held by other sessions
            other_held = []
            for sess_id, seats in state.items():
                if sess_id != self.session_id:
                    other_held.extend(seats)
            return other_held
        return await sync_to_async(_get)()

    @database_sync_to_async
    def hold_seat_db(self, seat_id):
        from django.db import close_old_connections
        from bookings.models import Booking
        try:
            close_old_connections()
            try:
                showtime_id_int = int(self.showtime_id)
            except (ValueError, TypeError):
                return False
            
            booked_bookings = Booking.objects.filter(
                showtime_id=showtime_id_int
            ).exclude(status='CANCELLED')
            
            for b in booked_bookings:
                seats_list = [s.strip() for s in b.seats.split(',')]
                if seat_id in seats_list:
                    return False
            return True
        except Exception as e:
            import traceback
            print(f"Database error in hold_seat_db: {str(e)}")
            traceback.print_exc()
            return False

    async def hold_seat(self, seat_id):
        is_available = await self.hold_seat_db(seat_id)
        if not is_available:
            return False

        def _hold():
            cache_key = f"held_seats_{self.showtime_id}"
            state = cache.get(cache_key) or {}

            # Check if seat is held by someone else
            for sess_id, seats in state.items():
                if sess_id != self.session_id and seat_id in seats:
                    return False

            # Hold seat for this session
            if self.session_id not in state:
                state[self.session_id] = []
            if seat_id not in state[self.session_id]:
                state[self.session_id].append(seat_id)
            
            cache.set(cache_key, state, timeout=300) # Hold for 5 minutes
            return True
        return await sync_to_async(_hold)()

    async def release_seat(self, seat_id):
        def _release():
            cache_key = f"held_seats_{self.showtime_id}"
            state = cache.get(cache_key) or {}
            if self.session_id in state and seat_id in state[self.session_id]:
                state[self.session_id].remove(seat_id)
                cache.set(cache_key, state, timeout=300)
        await sync_to_async(_release)()

    async def release_all_seats(self):
        def _release_all():
            cache_key = f"held_seats_{self.showtime_id}"
            state = cache.get(cache_key) or {}
            released = state.pop(self.session_id, [])
            if released:
                cache.set(cache_key, state, timeout=300)
            return released
        return await sync_to_async(_release_all)()

    # Channel Group Event Handlers
    async def seat_held(self, event):
        # Notify client that a seat was held by another session
        if event["session_id"] != self.session_id:
            await self.send(text_data=json.dumps({
                "type": "seat_held",
                "seat_id": event["seat_id"]
            }))

    async def seat_released(self, event):
        # Notify client that a seat was released by another session
        if event["session_id"] != self.session_id:
            await self.send(text_data=json.dumps({
                "type": "seat_released",
                "seat_id": event["seat_id"]
            }))

    async def seats_released(self, event):
        # Notify client that multiple seats were released by another session
        if event["session_id"] != self.session_id:
            await self.send(text_data=json.dumps({
                "type": "seats_released",
                "seat_ids": event["seat_ids"]
            }))

    async def seats_booked(self, event):
        # Notify client that seats are permanently booked
        await self.send(text_data=json.dumps({
            "type": "seats_booked",
            "seat_ids": event["seat_ids"]
        }))
