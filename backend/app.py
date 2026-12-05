
import os
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv
from sqlalchemy import text

load_dotenv()

app = Flask(__name__)
CORS(app)

app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


@app.route("/")
def home():
    return jsonify({
        "project": "WorkPulse",
        "message": "WorkPulse API is running successfully!"
    })


@app.route("/api/health")
def health():
    return jsonify({
        "status": "success",
        "message": "WorkPulse backend is healthy"
    })


@app.route("/api/db-check")
def db_check():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({
            "status": "success",
            "message": "WorkPulse database connected!"
        })
    except Exception:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Database connection failed"
        }), 500


@app.route("/api/employees", methods=["GET"])
def get_employees():
    from models import Employee

    employees = Employee.query.order_by(
        Employee.id.desc()
    ).all()

    return jsonify([
        {
            "id": employee.id,
            "name": employee.name,
            "email": employee.email,
            "department": employee.department,
            "designation": employee.designation
        }
        for employee in employees
    ])


@app.route("/api/employees", methods=["POST"])
def add_employee():
    from models import Employee

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()

    if not name or not email:
        return jsonify({
            "status": "error",
            "message": "Name and email are required"
        }), 400

    if Employee.query.filter_by(email=email).first():
        return jsonify({
            "status": "error",
            "message": "Email already exists"
        }), 409

    employee = Employee(
        name=name,
        email=email,
        department=data.get("department"),
        designation=data.get("designation")
    )

    db.session.add(employee)
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Employee added successfully",
        "employee_id": employee.id
    }), 201
@app.route("/api/dashboard-stats", methods=["GET"])
def dashboard_stats():
    from models import Employee, Task

    total_employees = Employee.query.count()
    total_tasks = Task.query.count()

    pending_tasks = Task.query.filter_by(
        status="Pending"
    ).count()

    completed_tasks = Task.query.filter_by(
        status="Completed"
    ).count()

    in_progress_tasks = Task.query.filter_by(
        status="In Progress"
    ).count()

    return jsonify({
        "total_employees": total_employees,
        "total_tasks": total_tasks,
        "pending_tasks": pending_tasks,
        "in_progress_tasks": in_progress_tasks,
        "completed_tasks": completed_tasks
    })
@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    from models import Task, Employee

    tasks = Task.query.order_by(Task.id.desc()).all()

    return jsonify([
        {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "priority": task.priority,
            "status": task.status,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "employee_id": task.employee_id,
            "employee_name": Employee.query.get(task.employee_id).name
        }
        for task in tasks
    ])


@app.route("/api/tasks", methods=["POST"])
def add_task():
    from models import Task, Employee
    from datetime import date

    data = request.get_json(silent=True) or {}

    title = data.get("title", "").strip()
    employee_id = data.get("employee_id")

    if not title or not employee_id:
        return jsonify({
            "status": "error",
            "message": "Task title and employee are required"
        }), 400

    employee = db.session.get(Employee, employee_id)

    if not employee:
        return jsonify({
            "status": "error",
            "message": "Employee not found"
        }), 404

    priority = data.get("priority", "Medium")
    if priority not in ["Low", "Medium", "High"]:
        return jsonify({
            "status": "error",
            "message": "Invalid priority"
        }), 400

    due_date = None
    if data.get("due_date"):
        try:
            due_date = date.fromisoformat(data["due_date"])
        except ValueError:
            return jsonify({
                "status": "error",
                "message": "Invalid due date. Use YYYY-MM-DD"
            }), 400

    task = Task(
        title=title,
        description=data.get("description", ""),
        priority=priority,
        status="Pending",
        due_date=due_date,
        employee_id=employee.id
    )

    db.session.add(task)
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Task assigned successfully",
        "task_id": task.id
    }), 201
@app.route("/api/tasks/<int:task_id>", methods=["PUT"])
def update_task_status(task_id):
    from models import Task

    data = request.get_json(silent=True) or {}
    new_status = data.get("status")

    allowed_statuses = ["Pending", "In Progress", "Completed"]

    if new_status not in allowed_statuses:
        return jsonify({
            "status": "error",
            "message": "Invalid task status"
        }), 400

    task = db.session.get(Task, task_id)

    if not task:
        return jsonify({
            "status": "error",
            "message": "Task not found"
        }), 404

    task.status = new_status
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Task status updated successfully",
        "task_id": task.id,
        "new_status": task.status
    })
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
