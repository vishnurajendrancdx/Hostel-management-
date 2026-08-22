import sys
import datetime
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.seed_data import seed_database

def run_system_verification():
    print("\n========================================================")
    print("      HOSTELIQ - SYSTEM VERIFICATION & TEST SUITE       ")
    print("========================================================")
    
    # Reseed
    seed_database()
    client = TestClient(app)
    
    # 1. Test Auth: Student Login
    print("\n[TEST 1] Testing Student Authentication...")
    res = client.post("/api/v1/auth/login", json={"email": "student@hostel.edu", "password": "password123"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    student_token = res.json()["access_token"]
    student_headers = {"Authorization": f"Bearer {student_token}"}
    student_headers = {"Authorization": f"Bearer {student_token}"}
    print(" -> Student Login SUCCESS. Token received.")

    # 2. Test Student Profile Fetch
    res = client.get("/api/v1/auth/student-profile", headers=student_headers)
    assert res.status_code == 200
    profile = res.json()
    print(f" -> Profile Verified: {profile['full_name']}, Reg: {profile['reg_number']}, Room: {profile['room_number']}, RC: {profile['assigned_rc_name']}")

    # 3. Test Outpass Creation
    print("\n[TEST 2] Testing Outpass Request Creation...")
    now = datetime.datetime.utcnow()
    dep_time = (now + datetime.timedelta(hours=2)).isoformat()
    exp_time = (now + datetime.timedelta(hours=8)).isoformat()
    
    outpass_payload = {
        "destination": "Bangalore Tech Park - Hackathon",
        "reason": "Participating in National Hackathon Finale",
        "outpass_type": "HOME",
        "departure_time": dep_time,
        "expected_return_time": exp_time
    }
    res = client.post("/api/v1/outpasses/request", json=outpass_payload, headers=student_headers)
    assert res.status_code == 200, f"Outpass request failed: {res.text}"
    op_data = res.json()
    outpass_id = op_data["id"]
    outpass_code = op_data["outpass_code"]
    print(f" -> Outpass Created #{outpass_code}, Status: {op_data['status']}, Parent Consent: {op_data['parent_consent_status']}")

    # 4. Test Parent Consent & Fallback RC Routing
    print("\n[TEST 3] Testing Parent Login & Intelligent Fallback Routing...")
    res = client.post("/api/v1/auth/login", json={"email": "parent@hostel.edu", "password": "password123"})
    assert res.status_code == 200
    parent_token = res.json()["access_token"]
    parent_headers = {"Authorization": f"Bearer {parent_token}"}
    parent_headers = {"Authorization": f"Bearer {parent_token}"}

    # Fetch pending consents
    res = client.get("/api/v1/parent/pending-consents", headers=parent_headers)
    assert res.status_code == 200
    consents = res.json()
    assert len(consents) >= 1
    print(f" -> Parent sees {len(consents)} pending consent request(s).")

    # Parent Approves
    res = client.post("/api/v1/parent/consent-action", json={
        "outpass_id": outpass_id,
        "decision": "APPROVED",
        "remarks": "Approved by father for hackathon"
    }, headers=parent_headers)
    assert res.status_code == 200
    routed_op = res.json()
    print(f" -> Parent Consent Granted. New Status: {routed_op['status']}")
    print(f" -> Fallback Routing Triggered: {routed_op['is_fallback_routed']}")
    print(f" -> Assigned Reviewer: {routed_op['assigned_rc_name']}")
    assert routed_op["is_fallback_routed"] == True, "Fallback routing should have triggered because primary RC is unavailable"
    print(" -> Routing Log Trace:\n    " + routed_op["routing_log"].replace("\n", "\n    "))

    # 5. Test Backup RC Approval & QR Code Issuance
    print("\n[TEST 4] Testing Backup RC Approval & Signed QR Pass Generation...")
    res = client.post("/api/v1/auth/login", json={"email": "backup_rc@hostel.edu", "password": "password123"})
    assert res.status_code == 200
    rc_token = res.json()["access_token"]
    rc_headers = {"Authorization": f"Bearer {rc_token}"}
    rc_headers = {"Authorization": f"Bearer {rc_token}"}

    res = client.post("/api/v1/outpasses/rc/approve", json={
        "outpass_id": outpass_id,
        "decision": "APPROVED",
        "remarks": "Approved by Backup RC on duty"
    }, headers=rc_headers)
    assert res.status_code == 200
    approved_op = res.json()
    assert approved_op["status"] == "APPROVED"
    assert approved_op["qr_payload"] is not None
    qr_payload = approved_op["qr_payload"]
    print(f" -> RC Approval SUCCESS. Digital QR Token Generated (Length: {len(qr_payload)} chars).")

    # 6. Test Gatekeeper Exit Scan
    print("\n[TEST 5] Testing Gatekeeper QR Exit Verification...")
    res = client.post("/api/v1/auth/login", json={"email": "gate@hostel.edu", "password": "password123"})
    assert res.status_code == 200
    gate_token = res.json()["access_token"]
    gate_headers = {"Authorization": f"Bearer {gate_token}"}
    gate_headers = {"Authorization": f"Bearer {gate_token}"}

    res = client.post("/api/v1/gate/scan", json={
        "qr_payload": qr_payload,
        "gate_id": "MAIN_GATE_NORTH",
        "scan_type": "AUTO"
    }, headers=gate_headers)
    assert res.status_code == 200, f"Gate scan failed: {res.text}"
    exit_result = res.json()
    print(f" -> Gate Scan Event: {exit_result['event_type']}, Message: {exit_result['message']}")
    assert exit_result["event_type"] == "EXIT"

    # Verify student is now outside
    res = client.get("/api/v1/auth/student-profile", headers=student_headers)
    assert res.json()["is_outside"] == True
    print(" -> Student status updated in database: is_outside = True")

    # 7. Test Gatekeeper Return Scan
    print("\n[TEST 6] Testing Gatekeeper Return Verification...")
    res = client.post("/api/v1/gate/scan", json={
        "qr_payload": qr_payload,
        "gate_id": "MAIN_GATE_NORTH",
        "scan_type": "AUTO"
    }, headers=gate_headers)
    assert res.status_code == 200, f"Return scan failed: {res.text}"
    return_result = res.json()
    print(f" -> Gate Return Event: {return_result['event_type']}, Message: {return_result['message']}")
    assert return_result["event_type"] == "RETURN"

    # Verify student is now inside
    res = client.get("/api/v1/auth/student-profile", headers=student_headers)
    assert res.json()["is_outside"] == False
    print(" -> Student status updated in database: is_outside = False (Hostel Entry Verified)")

    # 8. Test Anti-Replay Protection
    print("\n[TEST 7] Testing Replay Scan Attack Prevention...")
    res = client.post("/api/v1/gate/scan", json={
        "qr_payload": qr_payload,
        "gate_id": "MAIN_GATE_NORTH",
        "scan_type": "AUTO"
    }, headers=gate_headers)
    assert res.status_code == 400
    print(f" -> Replay Protection SUCCESS. Rejected with status 400: {res.json()['detail']}")

    # 9. Test Concurrency-Safe Mess Token Issuance
    print("\n[TEST 8] Testing Fraud-Resistant Mess Tokens (Duplicate & Quota Prevention)...")
    res = client.get("/api/v1/mess/schedules", headers=student_headers)
    assert res.status_code == 200
    schedules = res.json()
    friday_biryani = schedules[0]
    schedule_id = friday_biryani["id"]
    print(f" -> Selected Meal: {friday_biryani['meal_name']}, Initial Capacity: {friday_biryani['remaining_capacity']}/{friday_biryani['total_capacity']}")

    # Claim Token
    res = client.post("/api/v1/mess/request-token", json={"schedule_id": schedule_id}, headers=student_headers)
    assert res.status_code == 200, f"Token claim failed: {res.text}"
    token_data = res.json()
    token_qr = token_data["qr_payload"]
    print(f" -> Mess Token Claimed #{token_data['token_code']}, Status: {token_data['status']}")

    # Attempt Duplicate Claim by same student
    res_dup = client.post("/api/v1/mess/request-token", json={"schedule_id": schedule_id}, headers=student_headers)
    assert res_dup.status_code == 409, "Duplicate token request must be rejected with 409 Conflict"
    print(f" -> Duplicate Claim Blocked: {res_dup.json()['detail']}")

    # 10. Test Mess Counter QR Redemption
    print("\n[TEST 9] Testing Mess Counter Token Redemption...")
    res = client.post("/api/v1/auth/login", json={"email": "mess@hostel.edu", "password": "password123"})
    assert res.status_code == 200
    mess_token = res.json()["access_token"]
    mess_headers = {"Authorization": f"Bearer {mess_token}"}
    mess_headers = {"Authorization": f"Bearer {mess_token}"}

    res = client.post("/api/v1/mess/redeem-token", json={"qr_payload": token_qr}, headers=mess_headers)
    assert res.status_code == 200, f"Redemption failed: {res.text}"
    redeem_res = res.json()
    print(f" -> Token Redeemed for {redeem_res['student']['name']} - {redeem_res['meal']['name']}")

    # Attempt Duplicate Redemption
    res_dup_redeem = client.post("/api/v1/mess/redeem-token", json={"qr_payload": token_qr}, headers=mess_headers)
    assert res_dup_redeem.status_code == 400
    print(f" -> Fraud Re-scan Blocked: {res_dup_redeem.json()['detail']}")

    # 11. Test Exception-Based Night Attendance
    print("\n[TEST 10] Testing Exception-Based Night Attendance Analytics...")
    res = client.get("/api/v1/attendance/summary", headers=rc_headers)
    assert res.status_code == 200
    att_summary = res.json()
    print(f" -> Total Assigned Students: {att_summary['total_assigned_students']}")
    print(f" -> Present Count: {att_summary['present_count']}")
    print(f" -> Outside (Authorized): {att_summary['outside_authorized_count']}")
    print(f" -> Overdue Count: {att_summary['overdue_count']}")
    print(f" -> Accounted Rate: {att_summary['accounted_rate']}%")
    print(f" -> Action-Required Exceptions List ({len(att_summary['exceptions_list'])} item(s)):")
    for exc in att_summary["exceptions_list"]:
        print(f"    - {exc['name']} (Room {exc['room']}) | Status: {exc['status']} | Reason: {exc['action_reason']}")

    print("\n========================================================")
    print("  ALL 10 VERIFICATION TESTS PASSED WITH ZERO FAILURES!  ")
    print("========================================================\n")

if __name__ == "__main__":
    run_system_verification()
