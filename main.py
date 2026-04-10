from flask import Flask, jsonify, render_template, request, redirect, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Boolean
import random
import json
from flask_wtf import FlaskForm
from wtforms import StringField, BooleanField, SubmitField, IntegerField
from wtforms.validators import DataRequired
from flask_bootstrap import Bootstrap4
app = Flask(__name__)
app.config['SECRET_KEY'] = 'some-secret-key'
Bootstrap4(app)

class TaskForm(FlaskForm):
    text = StringField('Text', validators=[DataRequired()])
    is_checked = BooleanField('Is finished')
    list_id = IntegerField('List Id', validators=[DataRequired()])
    order_index = IntegerField('Order Index', validators=[DataRequired()])
    submit = SubmitField('Add Task')
    delete = SubmitField('Delete Task')
    
# CREATE DB
class Base(DeclarativeBase): pass
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tasks.db'
db = SQLAlchemy(model_class=Base)
db.init_app(app)
selected_task=None

class TodoList(db.Model):
    __tablename__ = "todo_lists"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # Relationship: Connects the list to its tasks
    tasks = db.relationship("Task", backref="parent_list", cascade="all, delete-orphan")

class Task(db.Model):
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    text: Mapped[str] = mapped_column(String(250), nullable=False)
    is_checked: Mapped[bool] = mapped_column(Boolean, default=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0) # For drag/reorder
    # Foreign Key: Links this task to a specific TodoList
    list_id: Mapped[int] = mapped_column(Integer, db.ForeignKey("todo_lists.id"))
    
with app.app_context():  
    db.create_all()
    if not db.session.execute(db.select(TodoList)).first():  # fill db
        for listname in ["Work", "Home", "Hobbies", "Shopping"]:
            new_list = TodoList(name=listname)
            db.session.add(new_list)
            db.session.commit()   # Commit here so new_list.id is generated
            colors = ["red","blue","green","yellow"]
            for i, txt in enumerate(colors):
                new_task = Task(
                    text=listname + " - " + txt,
                    is_checked=False,
                    order_index=i,
                    list_id=new_list.id)
                db.session.add(new_task)
            db.session.commit()

@app.route("/",methods=["GET"])
def home():
    all_lists = db.session.execute(db.select(TodoList)).scalars().all()
    return render_template("index.html",selected_task=selected_task,lists=all_lists) 

@app.route("/add_task/<int:list_id>", methods=["POST"])
def add_task(list_id):
    task_content = request.form.get("task_text")
    if task_content:
        # Get current max order_index for this list to put new task at bottom
        current_tasks = db.session.execute(db.select(Task).where(Task.list_id == list_id)).scalars().all()
        new_order = len(current_tasks)
        new_task = Task(
            text=task_content,
            list_id=list_id,
            order_index=new_order,
            is_checked=False
        )
        db.session.add(new_task)
        db.session.commit()
    return redirect(url_for('home'))

@app.route("/check_task/<int:task_id>")
def check_task(task_id):
    task = db.get_or_404(Task, task_id)
    task.is_checked = not task.is_checked
    db.session.commit()
    print(f"{task.text} -> {task.is_checked}")
    return jsonify(success=True, new_state=task.is_checked)

@app.route("/move_task/<int:task_id>")
def move_task(task_id):
    new_index = request.args.get('new_index', type=int)
    new_list_id = request.args.get('new_list_id', type=int)
    task_to_move = db.get_or_404(Task, task_id)
    old_list_id = task_to_move.list_id
    if old_list_id != new_list_id:        # CASE A: MOVING BETWEEN COLUMNS
        old_column = db.session.execute(db.select(Task).where(Task.list_id == old_list_id, Task.id != task_id).order_by(Task.order_index)).scalars().all()
        for i, task in enumerate(old_column): task.order_index = i
        task_to_move.list_id = new_list_id
        new_column = db.session.execute(db.select(Task).where(Task.list_id == new_list_id, Task.id != task_id).order_by(Task.order_index)).scalars().all()
        new_column.insert(new_index, task_to_move)
        for i, task in enumerate(new_column): task.order_index = i
    else:                                 # CASE B: MOVING WITHIN SAME COLUMN
        old_column = db.session.execute(db.select(Task).where(Task.list_id == task_to_move.list_id).order_by(Task.order_index)).scalars().all()
        old_column.insert(new_index, old_column.pop(task_to_move.order_index))
        for i, task in enumerate(old_column): task.order_index = i
    db.session.commit()
    return jsonify(success=True)

@app.route("/update_task_text/<int:task_id>", methods=["POST"])
def update_task_text(task_id):
    task = db.get_or_404(Task, task_id)
    task.text = request.form.get("text")
    db.session.commit()
    return jsonify(success=True)

@app.route("/delete_task/<int:task_id>")
def delete_task(task_id):                                 
    task_to_delete = db.get_or_404(Task, task_id)
    db.session.delete(task_to_delete)
    db.session.commit()
    return redirect(url_for('home'))

@app.route("/delete-list/<int:list_id>")
def delete_list(list_id):
    list_to_delete = db.get_or_404(TodoList, list_id)
    db.session.delete(list_to_delete)
    db.session.commit()
    return redirect(url_for('home'))

@app.route("/add-list", methods=["POST"])
def add_list():
    name = request.form.get("list_name")
    if name:
        new_list = TodoList(name=name)
        db.session.add(new_list)
        db.session.commit()
    return redirect(url_for('home'))

@app.route("/rename-list/<int:list_id>", methods=["POST"])
def rename_list(list_id):
    todo_list = db.get_or_404(TodoList, list_id)
    new_name = request.form.get("name")
    if new_name:
        todo_list.name = new_name
        db.session.commit()
    return jsonify(success=True)

if __name__ == '__main__':
    app.run(debug=True)
