import json
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.models import User, ValidationRule


def seed_initial_data(db: Session) -> None:
    # Seed demo users if none exist
    if db.query(User).count() == 0:
        demo_users = [
            User(
                username="admin",
                email="admin@flowpilot.ai",
                full_name="Alex Morgan (Admin)",
                hashed_password=hash_password("admin123"),
                role="ADMIN",
            ),
            User(
                username="operator",
                email="operator@flowpilot.ai",
                full_name="Jordan Lee (Operator)",
                hashed_password=hash_password("operator123"),
                role="OPERATOR",
            ),
            User(
                username="reviewer",
                email="reviewer@flowpilot.ai",
                full_name="Taylor Chen (Reviewer)",
                hashed_password=hash_password("reviewer123"),
                role="REVIEWER",
            ),
        ]
        db.add_all(demo_users)
        db.commit()

    # Seed default validation rules if none exist
    if db.query(ValidationRule).count() == 0:
        default_rules = [
            ValidationRule(
                name="Unique Employee ID",
                description="Ensure Employee_ID is unique in attendance records.",
                domain="attendance",
                column_name="Employee_ID",
                rule_type="unique",
                parameters_json=json.dumps({}),
                severity="High",
            ),
            ValidationRule(
                name="Valid Hours Worked Range",
                description="Hours_Worked must be between 0 and 16 per day.",
                domain="attendance",
                column_name="Hours_Worked",
                rule_type="min_max",
                parameters_json=json.dumps({"min": 0, "max": 16}),
                severity="Critical",
            ),
            ValidationRule(
                name="Allowed Attendance Status",
                description="Status must be Present, Absent, Remote, or Leave.",
                domain="attendance",
                column_name="Status",
                rule_type="allowed_values",
                parameters_json=json.dumps({"values": ["Present", "Absent", "Remote", "Leave"]}),
                severity="Medium",
            ),
            ValidationRule(
                name="Unique SKU",
                description="Ensure SKU is unique in inventory records.",
                domain="inventory",
                column_name="SKU",
                rule_type="unique",
                parameters_json=json.dumps({}),
                severity="High",
            ),
            ValidationRule(
                name="Non-Negative Stock Quantity",
                description="Quantity must be >= 0 and <= 100000.",
                domain="inventory",
                column_name="Quantity",
                rule_type="min_max",
                parameters_json=json.dumps({"min": 0, "max": 100000}),
                severity="Critical",
            ),
            ValidationRule(
                name="Positive Unit Price",
                description="Unit_Price must be > 0 and <= 50000.",
                domain="inventory",
                column_name="Unit_Price",
                rule_type="min_max",
                parameters_json=json.dumps({"min": 0.01, "max": 50000}),
                severity="High",
            ),
        ]
        db.add_all(default_rules)
        db.commit()
