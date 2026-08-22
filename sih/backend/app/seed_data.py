import datetime
from sqlalchemy.orm import Session
from . import models, security
from .database import engine, Base, SessionLocal
from .security import generate_signed_qr_payload

def seed_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    db: Session = SessionLocal()
    try:
        print("[SEED] Seeding Hostels, Blocks and Rooms...")
        
        # 1. Hostels
        h_nilgiri = models.Hostel(name="Nilgiri Boys Hostel", code="H-NILGIRI", gender="MALE", description="Senior Men's Residence")
        h_kaveri = models.Hostel(name="Kaveri Girls Hostel", code="H-KAVERI", gender="FEMALE", description="Women's Residence")
        db.add_all([h_nilgiri, h_kaveri])
        db.flush()

        # 2. Blocks
        b_a = models.Block(hostel_id=h_nilgiri.id, block_name="Block A", total_floors=4)
        b_b = models.Block(hostel_id=h_nilgiri.id, block_name="Block B", total_floors=4)
        b_c = models.Block(hostel_id=h_kaveri.id, block_name="Block C", total_floors=3)
        b_d = models.Block(hostel_id=h_kaveri.id, block_name="Block D", total_floors=3)
        db.add_all([b_a, b_b, b_c, b_d])
        db.flush()

        # 3. Rooms
        rooms = {}
        for block, prefix in [(b_a, "A"), (b_b, "B"), (b_c, "C"), (b_d, "D")]:
            for floor in [1, 2, 3]:
                for r_num in [1, 2, 3, 4]:
                    room_str = f"{floor}0{r_num}"
                    rm = models.Room(block_id=block.id, room_number=room_str, floor_number=floor, capacity=2, occupancy_count=0)
                    db.add(rm)
                    db.flush()
                    rooms[f"{prefix}-{room_str}"] = rm

        # 4. Users (Staff & Admins)
        password_hash = security.get_password_hash("password123")

        u_admin = models.User(
            email="admin@hostel.edu",
            hashed_password=password_hash,
            full_name="Dr. Arvind Sharma (Dean/Admin)",
            role=models.UserRole.ADMIN,
            phone="+91 9876543200",
            avatar_url="https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150"
        )
        u_warden = models.User(
            email="warden@hostel.edu",
            hashed_password=password_hash,
            full_name="Prof. K. Narayanan",
            role=models.UserRole.WARDEN,
            phone="+91 9876543201",
            avatar_url="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150"
        )
        u_rc_assigned = models.User(
            email="rc@hostel.edu",
            hashed_password=password_hash,
            full_name="Dr. Senthil Kumar (Block A RC)",
            role=models.UserRole.RC,
            phone="+91 9876543202",
            avatar_url="https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150"
        )
        u_rc_backup = models.User(
            email="backup_rc@hostel.edu",
            hashed_password=password_hash,
            full_name="Prof. Ramesh Iyer (Backup RC)",
            role=models.UserRole.RC,
            phone="+91 9876543203",
            avatar_url="https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=150"
        )
        u_gate = models.User(
            email="gate@hostel.edu",
            hashed_password=password_hash,
            full_name="Suresh Kumar (North Gate)",
            role=models.UserRole.GATEKEEPER,
            phone="+91 9876543204",
            avatar_url="https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?w=150"
        )
        u_mess = models.User(
            email="mess@hostel.edu",
            hashed_password=password_hash,
            full_name="Chef Murugan (Mess Incharge)",
            role=models.UserRole.MESS_STAFF,
            phone="+91 9876543205",
            avatar_url="https://images.unsplash.com/photo-1577219491135-ce391730fb2c?w=150"
        )

        db.add_all([u_admin, u_warden, u_rc_assigned, u_rc_backup, u_gate, u_mess])
        db.flush()

        # RC Profiles
        # Note: Dr. Senthil Kumar is UNAVAILABLE by default to showcase intelligent fallback routing in the demo!
        rc_prof_assigned = models.RCProfile(
            user_id=u_rc_assigned.id,
            hostel_id=h_nilgiri.id,
            block_id=b_a.id,
            is_available=False, # Set to False for realistic fallback demonstration
            on_duty=False,
            backup_rc_id=u_rc_backup.id,
            workload_count=4
        )
        rc_prof_backup = models.RCProfile(
            user_id=u_rc_backup.id,
            hostel_id=h_nilgiri.id,
            block_id=b_b.id,
            is_available=True,
            on_duty=True,
            backup_rc_id=u_warden.id,
            workload_count=2
        )
        db.add_all([rc_prof_assigned, rc_prof_backup])
        db.flush()

        # Parents
        u_parent1 = models.User(
            email="parent@hostel.edu",
            hashed_password=password_hash,
            full_name="Mr. Rajesh Sharma",
            role=models.UserRole.PARENT,
            phone="+91 9444123456",
            avatar_url="https://images.unsplash.com/photo-1560250097-0b93528c311a?w=150"
        )
        u_parent2 = models.User(
            email="parent2@hostel.edu",
            hashed_password=password_hash,
            full_name="Mr. Alok Gupta",
            role=models.UserRole.PARENT,
            phone="+91 9444789012",
            avatar_url="https://images.unsplash.com/photo-1566492031773-4f4e44671857?w=150"
        )
        db.add_all([u_parent1, u_parent2])
        db.flush()

        parent_profile1 = models.Parent(user_id=u_parent1.id, emergency_contact="+91 9444123456", relationship_type="Father")
        parent_profile2 = models.Parent(user_id=u_parent2.id, emergency_contact="+91 9444789012", relationship_type="Father")
        db.add_all([parent_profile1, parent_profile2])
        db.flush()

        # Students
        # Student 1: Vishnu Sharma (Primary Demo Student)
        u_std1 = models.User(
            email="student@hostel.edu",
            hashed_password=password_hash,
            full_name="Vishnu Sharma",
            role=models.UserRole.STUDENT,
            phone="+91 9123456780",
            avatar_url="https://images.unsplash.com/photo-1539571696357-5a69c17a67c6?w=150"
        )
        # Student 2: Aditya Verma
        u_std2 = models.User(
            email="student2@hostel.edu",
            hashed_password=password_hash,
            full_name="Aditya Verma",
            role=models.UserRole.STUDENT,
            phone="+91 9123456781",
            avatar_url="https://images.unsplash.com/photo-1501196354995-cbb51c65aaea?w=150"
        )
        # Student 3: Rohan Gupta (Overdue demo student)
        u_std3 = models.User(
            email="student3@hostel.edu",
            hashed_password=password_hash,
            full_name="Rohan Gupta",
            role=models.UserRole.STUDENT,
            phone="+91 9123456782",
            avatar_url="https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=150"
        )
        # Student 4: Kavya Iyer (Kaveri Hostel)
        u_std4 = models.User(
            email="student4@hostel.edu",
            hashed_password=password_hash,
            full_name="Kavya Iyer",
            role=models.UserRole.STUDENT,
            phone="+91 9123456783",
            avatar_url="https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=150"
        )

        db.add_all([u_std1, u_std2, u_std3, u_std4])
        db.flush()

        std_profile1 = models.Student(
            user_id=u_std1.id,
            reg_number="22BCE1042",
            hostel_id=h_nilgiri.id,
            block_id=b_a.id,
            room_id=rooms["A-304"].id,
            parent_id=parent_profile1.id,
            assigned_rc_id=u_rc_assigned.id,
            course="B.Tech Computer Science",
            batch="2022-2026",
            photo_url="https://images.unsplash.com/photo-1539571696357-5a69c17a67c6?w=150",
            is_outside=False
        )
        std_profile2 = models.Student(
            user_id=u_std2.id,
            reg_number="22BCE1088",
            hostel_id=h_nilgiri.id,
            block_id=b_a.id,
            room_id=rooms["A-304"].id,
            parent_id=parent_profile1.id,
            assigned_rc_id=u_rc_assigned.id,
            course="B.Tech Artificial Intelligence",
            batch="2022-2026",
            photo_url="https://images.unsplash.com/photo-1501196354995-cbb51c65aaea?w=150",
            is_outside=False
        )
        std_profile3 = models.Student(
            user_id=u_std3.id,
            reg_number="22ECE1120",
            hostel_id=h_nilgiri.id,
            block_id=b_a.id,
            room_id=rooms["A-301"].id,
            parent_id=parent_profile2.id,
            assigned_rc_id=u_rc_assigned.id,
            course="B.Tech Electronics",
            batch="2022-2026",
            photo_url="https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=150",
            is_outside=True # Currently outside
        )
        std_profile4 = models.Student(
            user_id=u_std4.id,
            reg_number="22BCE2015",
            hostel_id=h_kaveri.id,
            block_id=b_c.id,
            room_id=rooms["C-201"].id,
            parent_id=parent_profile1.id,
            assigned_rc_id=u_rc_backup.id,
            course="B.Tech Information Tech",
            batch="2022-2026",
            photo_url="https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=150",
            is_outside=False
        )

        db.add_all([std_profile1, std_profile2, std_profile3, std_profile4])
        db.flush()

        # Update room occupancy counts
        rooms["A-304"].occupancy_count = 2
        rooms["A-301"].occupancy_count = 1
        rooms["C-201"].occupancy_count = 1

        # Populate additional synthetic residents for realistic Block A attendance matrix (45 students total)
        for i in range(5, 48):
            u_synth = models.User(
                email=f"resident{i}@hostel.edu",
                hashed_password=password_hash,
                full_name=f"Resident Student {i}",
                role=models.UserRole.STUDENT,
                phone=f"+91 91234000{i:02d}",
                avatar_url="https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=150"
            )
            db.add(u_synth)
            db.flush()

            fl = ((i % 3) + 1)
            rm_idx = ((i % 4) + 1)
            target_rm = rooms.get(f"A-{fl}0{rm_idx}", rooms["A-101"])
            
            s_synth = models.Student(
                user_id=u_synth.id,
                reg_number=f"22BCE9{i:03d}",
                hostel_id=h_nilgiri.id,
                block_id=b_a.id,
                room_id=target_rm.id,
                parent_id=parent_profile1.id,
                assigned_rc_id=u_rc_assigned.id,
                course="B.Tech Engineering",
                batch="2022-2026",
                photo_url="https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=150",
                is_outside=False
            )
            db.add(s_synth)
            target_rm.occupancy_count = min(target_rm.capacity, target_rm.occupancy_count + 1)
            
        db.flush()

        print("[SEED] Seeding Meals & Menus...")
        # 5. Meals
        m_biryani = models.Meal(name="Special Chicken Dum Biryani", category="NON_VEG", description="Fragrant basmati rice cooked with spiced chicken, boiled egg, onion raita & mirchi ka salan.")
        m_butter_chicken = models.Meal(name="Butter Chicken & Butter Naan", category="NON_VEG", description="Tandoori chicken in velvety tomato gravy with garlic naan and gulab jamun.")
        m_paneer = models.Meal(name="Shahi Paneer Deluxe", category="SPECIAL_VEG", description="Cottage cheese cubes in rich cashew gravy with butter naan and jeera rice.")
        m_fish = models.Meal(name="Chettinad Fish Fry & Meals", category="NON_VEG", description="Crispy spiced kingfish fry served with hot south Indian rice and rasam.")
        db.add_all([m_biryani, m_butter_chicken, m_paneer, m_fish])
        db.flush()

        # Meal Schedules (Today & Upcoming)
        today_str = datetime.date.today().strftime('%Y-%m-%d')
        tomorrow_str = (datetime.date.today() + datetime.timedelta(days=1)).strftime('%Y-%m-%d')
        sunday_str = (datetime.date.today() + datetime.timedelta(days=2)).strftime('%Y-%m-%d')

        sch1 = models.MealSchedule(meal_id=m_biryani.id, meal_date=today_str, meal_time="LUNCH", total_capacity=50, remaining_capacity=49, is_active=True)
        sch2 = models.MealSchedule(meal_id=m_butter_chicken.id, meal_date=today_str, meal_time="DINNER", total_capacity=60, remaining_capacity=60, is_active=True)
        sch3 = models.MealSchedule(meal_id=m_fish.id, meal_date=tomorrow_str, meal_time="LUNCH", total_capacity=45, remaining_capacity=45, is_active=True)
        sch4 = models.MealSchedule(meal_id=m_paneer.id, meal_date=sunday_str, meal_time="DINNER", total_capacity=80, remaining_capacity=80, is_active=True)
        db.add_all([sch1, sch2, sch3, sch4])
        db.flush()

        # Pre-issue 1 token to Aditya Verma (Student 2) for today's lunch
        tkn_seed = models.MessToken(
            token_code=f"TKN-{today_str.replace('-', '')}-DEMO01",
            student_id=std_profile2.id,
            schedule_id=sch1.id,
            status=models.MessTokenStatus.ISSUED,
            issued_at=datetime.datetime.utcnow()
        )
        db.add(tkn_seed)
        db.flush()
        qr_tkn_data = {
            "tkn_id": tkn_seed.id,
            "code": tkn_seed.token_code,
            "std_id": std_profile2.id,
            "sch_id": sch1.id,
            "meal": m_biryani.name,
            "date": today_str,
            "type": "MESS_TOKEN"
        }
        tkn_seed.qr_signature = generate_signed_qr_payload(qr_tkn_data)

        print("[SEED] Seeding Outpasses & Overdue Scenarios...")
        # 6. Outpasses
        # Scenario 2 Seed: Rohan Gupta has an OVERDUE Outpass
        now = datetime.datetime.utcnow()
        overdue_dep = now - datetime.timedelta(hours=6)
        overdue_exp = now - datetime.timedelta(hours=2) # 2 hours overdue!
        
        op_overdue = models.Outpass(
            outpass_code=f"OP-{now.strftime('%y%m%d')}-ROH001",
            student_id=std_profile3.id,
            destination="City Center / Phoenix Marketcity",
            reason="Medical consultation & shopping",
            outpass_type="LOCAL",
            departure_time=overdue_dep,
            expected_return_time=overdue_exp,
            actual_exit_time=overdue_dep + datetime.timedelta(minutes=5),
            status=models.OutpassStatus.OVERDUE,
            parent_consent_status=models.ConsentStatus.APPROVED,
            parent_remarks="Approved by Mr. Alok Gupta",
            parent_action_time=overdue_dep - datetime.timedelta(hours=1),
            assigned_rc_id=u_rc_backup.id,
            approved_by_rc_id=u_rc_backup.id,
            rc_remarks="Approved for medical reason",
            rc_action_time=overdue_dep - datetime.timedelta(minutes=30),
            is_fallback_routed=True,
            routing_log=f"[{overdue_dep.strftime('%Y-%m-%d %H:%M')}] Assigned RC was unavailable -> Auto-routed to Backup RC ({u_rc_backup.full_name}).\n[{now.strftime('%Y-%m-%d %H:%M')}] Marked OVERDUE. Return deadline elapsed.",
            created_at=overdue_dep - datetime.timedelta(hours=2)
        )
        db.add(op_overdue)
        db.flush()

        op_overdue_qr = {
            "op_id": op_overdue.id,
            "code": op_overdue.outpass_code,
            "std_id": std_profile3.id,
            "reg": std_profile3.reg_number,
            "dep": overdue_dep.isoformat(),
            "exp": overdue_exp.isoformat(),
            "type": "OUTPASS_GATE_PASS"
        }
        op_overdue.qr_signature = generate_signed_qr_payload(op_overdue_qr)

        # Gate event for exit
        ge_exit = models.GateEvent(
            outpass_id=op_overdue.id,
            student_id=std_profile3.id,
            event_type="EXIT",
            gate_id="MAIN_GATE_NORTH",
            scanned_by_id=u_gate.id,
            timestamp=op_overdue.actual_exit_time,
            verification_method="SECURE_QR_SCAN"
        )
        db.add(ge_exit)
        std_profile3.current_outpass_id = op_overdue.id

        print("[SEED] Seeding Complaints, Fees and Notifications...")
        # 7. Complaints
        c1 = models.Complaint(
            complaint_code="CMP-260822-WIFI01",
            student_id=std_profile1.id,
            category="INTERNET",
            title="High packet loss & slow Wi-Fi in Room 304",
            description="Wi-Fi signal frequently drops between 8 PM and 11 PM during project submissions.",
            location="Room 304, Block A",
            priority="HIGH",
            status="IN_PROGRESS",
            assigned_to_id=u_rc_assigned.id,
            resolution_notes="IT network team dispatched to replace floor switch.",
            created_at=now - datetime.timedelta(days=1)
        )
        c2 = models.Complaint(
            complaint_code="CMP-260822-PLMB02",
            student_id=std_profile2.id,
            category="PLUMBING",
            title="Water tap leaking continuously",
            description="Bathroom sink faucet has a steady leak wasting water.",
            location="Room 304 Bathroom",
            priority="MEDIUM",
            status="SUBMITTED",
            assigned_to_id=u_rc_assigned.id,
            created_at=now - datetime.timedelta(hours=4)
        )
        db.add_all([c1, c2])

        # 8. Fees
        f1 = models.Fee(
            student_id=std_profile1.id,
            fee_type="HOSTEL_RENT",
            amount=45000.0,
            due_date=now + datetime.timedelta(days=14),
            status="UNPAID",
            academic_term="Autumn 2026"
        )
        f2 = models.Fee(
            student_id=std_profile1.id,
            fee_type="MESS_ADVANCE",
            amount=22500.0,
            due_date=now + datetime.timedelta(days=14),
            status="PAID",
            paid_at=now - datetime.timedelta(days=5),
            payment_ref="PAY-MOCK-7A89B201",
            academic_term="Autumn 2026"
        )
        db.add_all([f1, f2])

        # 9. Notifications
        n1 = models.Notification(
            user_id=u_parent2.id,
            title="CRITICAL ALERT: Student Overdue",
            message=f"Rohan Gupta has not returned through the hostel gate by the expected return time ({overdue_exp.strftime('%b %d, %I:%M %p')}). Hostel RC has been alerted.",
            category="ALERT",
            priority="CRITICAL",
            is_read=False,
            created_at=now - datetime.timedelta(minutes=30)
        )
        n2 = models.Notification(
            user_id=u_rc_backup.id,
            title="[OVERDUE ALERT] Resident Exceeded Return Window",
            message=f"Student Rohan Gupta (Room A-301) on Outpass #{op_overdue.outpass_code} is 2 hours overdue.",
            category="ALERT",
            priority="CRITICAL",
            is_read=False,
            created_at=now - datetime.timedelta(minutes=30)
        )
        n3 = models.Notification(
            user_id=u_std1.id,
            title="Special Friday Biryani Menu Available",
            message="Mess tokens for Special Chicken Dum Biryani (Lunch) are now open for claiming. Limited capacity.",
            category="MESS",
            priority="INFO",
            is_read=False,
            created_at=now - datetime.timedelta(hours=2)
        )
        db.add_all([n1, n2, n3])

        # 10. Audit Logs
        audit1 = models.AuditLog(
            user_id=u_admin.id,
            actor_name="Dr. Arvind Sharma (Dean/Admin)",
            actor_role="ADMIN",
            action="SYSTEM_INITIALIZATION",
            entity_name="System",
            entity_id="1",
            details="HostelIQ system booted, hostel hierarchy and demo personas seeded.",
            timestamp=now - datetime.timedelta(days=2)
        )
        audit2 = models.AuditLog(
            user_id=u_rc_backup.id,
            actor_name="Prof. Ramesh Iyer (Backup RC)",
            actor_role="RC",
            action="OUTPASS_ROUTED_AND_APPROVED",
            entity_name="Outpass",
            entity_id=str(op_overdue.id),
            old_state="PENDING_RC",
            new_state="APPROVED",
            details=f"Fallback routed outpass #{op_overdue.outpass_code} approved after primary RC was unavailable.",
            timestamp=overdue_dep - datetime.timedelta(minutes=30)
        )
        db.add_all([audit1, audit2])

        db.commit()
        print("[SEED] Successfully seeded database with complete demo ecosystem!")
        
    except Exception as e:
        db.rollback()
        print(f"[SEED ERROR] Error seeding database: {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
