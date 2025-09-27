from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime
import json
import os

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

# Simple in-memory database (replace with real database in production)
users_db = {}
todos_db = {}
user_id_counter = 1
todo_id_counter = 1

# Helper functions
def find_user_by_username(username):
    for user_id, user_data in users_db.items():
        if user_data['username'] == username:
            return user_data, user_id
    return None, None

def get_user_todos(user_id):
    return [todo for todo in todos_db.values() if todo['user_id'] == user_id]

# Authentication endpoints
@app.route('/api/auth/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        
        if not data or not data.get('username') or not data.get('password'):
            return jsonify({'error': 'Username and password are required'}), 400
        
        # Check if username exists
        existing_user, _ = find_user_by_username(data['username'])
        if existing_user:
            return jsonify({'error': 'Username already exists'}), 400
        
        # Create new user
        global user_id_counter
        user_id = user_id_counter
        users_db[user_id] = {
            'id': user_id,
            'username': data['username'],
            'password': data['password'],  # In production, hash this!
            'created_at': datetime.now().isoformat()
        }
        user_id_counter += 1
        
        return jsonify({
            'message': 'User registered successfully',
            'user': {
                'id': user_id,
                'username': data['username']
            }
        }), 201
        
    except Exception as e:
        return jsonify({'error': 'Server error: ' + str(e)}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        
        if not data or not data.get('username') or not data.get('password'):
            return jsonify({'error': 'Username and password are required'}), 400
        
        # Find user
        user, user_id = find_user_by_username(data['username'])
        if not user or user['password'] != data['password']:
            return jsonify({'error': 'Invalid username or password'}), 401
        
        # Simple token (use JWT in production)
        token = f"user_{user_id}_{datetime.now().timestamp()}"
        
        return jsonify({
            'message': 'Login successful',
            'token': token,
            'user': {
                'id': user_id,
                'username': user['username']
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Server error: ' + str(e)}), 500

# Todo endpoints
@app.route('/api/todos', methods=['GET'])
def get_todos():
    try:
        # Simple authentication check (use proper JWT in production)
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('user_'):
            return jsonify({'error': 'Authentication required'}), 401
        
        # Extract user ID from token
        user_id = int(auth_header.split('_')[1])
        
        if user_id not in users_db:
            return jsonify({'error': 'User not found'}), 404
        
        todos = get_user_todos(user_id)
        return jsonify({'todos': todos}), 200
        
    except Exception as e:
        return jsonify({'error': 'Server error: ' + str(e)}), 500

@app.route('/api/todos', methods=['POST'])
def create_todo():
    try:
        # Authentication check
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('user_'):
            return jsonify({'error': 'Authentication required'}), 401
        
        user_id = int(auth_header.split('_')[1])
        
        if user_id not in users_db:
            return jsonify({'error': 'User not found'}), 404
        
        data = request.get_json()
        if not data or not data.get('title'):
            return jsonify({'error': 'Title is required'}), 400
        
        # Create new todo
        global todo_id_counter
        todo_id = todo_id_counter
        todos_db[todo_id] = {
            'id': todo_id,
            'title': data['title'],
            'description': data.get('description', ''),
            'completed': False,
            'user_id': user_id,
            'created_at': datetime.now().isoformat()
        }
        todo_id_counter += 1
        
        return jsonify({
            'message': 'Todo created successfully',
            'todo': todos_db[todo_id]
        }), 201
        
    except Exception as e:
        return jsonify({'error': 'Server error: ' + str(e)}), 500

@app.route('/api/todos/<int:todo_id>', methods=['PUT'])
def update_todo(todo_id):
    try:
        # Authentication check
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('user_'):
            return jsonify({'error': 'Authentication required'}), 401
        
        user_id = int(auth_header.split('_')[1])
        
        if todo_id not in todos_db or todos_db[todo_id]['user_id'] != user_id:
            return jsonify({'error': 'Todo not found'}), 404
        
        data = request.get_json()
        todo = todos_db[todo_id]
        
        # Update fields
        if 'title' in data:
            todo['title'] = data['title']
        if 'description' in data:
            todo['description'] = data['description']
        if 'completed' in data:
            todo['completed'] = data['completed']
        
        return jsonify({
            'message': 'Todo updated successfully',
            'todo': todo
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Server error: ' + str(e)}), 500

@app.route('/api/todos/<int:todo_id>', methods=['DELETE'])
def delete_todo(todo_id):
    try:
        # Authentication check
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('user_'):
            return jsonify({'error': 'Authentication required'}), 401
        
        user_id = int(auth_header.split('_')[1])
        
        if todo_id not in todos_db or todos_db[todo_id]['user_id'] != user_id:
            return jsonify({'error': 'Todo not found'}), 404
        
        # Delete todo
        deleted_todo = todos_db.pop(todo_id)
        
        return jsonify({
            'message': 'Todo deleted successfully',
            'todo': deleted_todo
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Server error: ' + str(e)}), 500

# Health check endpoint
@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'message': 'To-Do List API is running'})

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)