from bookings.models import Room, Seat
import django
import os

def seed():
    r_data = [
        ('Phòng 01 (Standard)', 100),
        ('Phòng 02 (3D)', 100),
        ('Phòng 03 (IMAX)', 120),
        ('Phòng Premium (Couple)', 40)
    ]
    
    rows = 'ABCDEFGHIJ'
    
    for name, cap in r_data:
        r, created = Room.objects.get_or_create(
            name=name, 
            defaults={'total_seats': cap}
        )
        if r.seats.exists():
            print(f"Room {name} already has seats.")
            continue
            
        print(f"Generating seats for {name}...")
        r.seats.all().delete() # Clear existing
        seats_to_create = []
        max_rows = 10 if cap > 50 else 5
        max_cols = 10 if cap > 50 else 8
        
        for r_idx in range(max_rows):
            row_label = rows[r_idx]
            for num in range(1, max_cols + 1):
                stype = 'REGULAR'
                if row_label in 'DEFG': stype = 'VIP'
                if row_label == 'J' or (cap < 50 and row_label == 'E'):
                    stype = 'COUPLE'
                
                seats_to_create.append(Seat(
                    room=r,
                    row=row_label,
                    number=num,
                    seat_type=stype
                ))
        
        Seat.objects.bulk_create(seats_to_create)
        print(f"Created {len(seats_to_create)} seats for {name}.")

if __name__ == "__main__":
    seed()
