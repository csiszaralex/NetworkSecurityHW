from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2
import redis
import json
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend communication

# Database configurations
POSTGRES_CONFIG = {
    'host': os.getenv('POSTGRES_HOST', 'postgres'),
    'database': os.getenv('POSTGRES_DB', 'notesdb'),
    'user': os.getenv('POSTGRES_USER', 'postgres'),
    'password': os.getenv('POSTGRES_PASSWORD', 'password'),
    'port': os.getenv('POSTGRES_PORT', 5432)
}

REDIS_CONFIG = {
    'host': os.getenv('REDIS_HOST', 'redis'),
    'port': os.getenv('REDIS_PORT', 6379),
    'password': os.getenv('REDIS_PASSWORD', None),
    'decode_responses': True
}

def get_db_connection():
    """Get PostgreSQL connection"""
    return psycopg2.connect(**POSTGRES_CONFIG)

def get_redis_connection():
    """Get Redis connection"""
    return redis.Redis(**REDIS_CONFIG)

def init_database():
    """Initialize PostgreSQL database with notes table"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Create notes table if it doesn't exist
        cur.execute('''
            CREATE TABLE IF NOT EXISTS notes (
                id SERIAL PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        cur.close()
        conn.close()
        print("Database initialized successfully!")
        
    except Exception as e:
        print(f"Database initialization error: {e}")

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Test PostgreSQL connection
        conn = get_db_connection()
        conn.close()
        
        # Test Redis connection
        r = get_redis_connection()
        r.ping()
        
        return jsonify({"status": "healthy", "databases": "connected"}), 200
    except Exception as e:
        return jsonify({"status": "unhealthy", "error": str(e)}), 500

@app.route('/api/notes', methods=['GET'])
def get_notes():
    """Get all notes with Redis caching"""
    try:
        r = get_redis_connection()
        
        # Try to get from Redis cache first
        cached_notes = r.get('recent_notes')
        if cached_notes:
            print("Serving from Redis cache")
            return jsonify(json.loads(cached_notes)), 200
        
        # If not in cache, get from PostgreSQL
        print("Fetching from PostgreSQL")
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute('''
            SELECT id, title, content, created_at, updated_at 
            FROM notes 
            ORDER BY updated_at DESC 
            LIMIT 20
        ''')
        
        notes = []
        for row in cur.fetchall():
            notes.append({
                'id': row[0],
                'title': row[1],
                'content': row[2],
                'created_at': row[3].isoformat() if row[3] else None,
                'updated_at': row[4].isoformat() if row[4] else None
            })
        
        # Cache the results in Redis for 5 minutes
        r.setex('recent_notes', 300, json.dumps(notes))
        
        cur.close()
        conn.close()
        
        return jsonify(notes), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/notes', methods=['POST'])
def create_note():
    """Create a new note"""
    try:
        data = request.get_json()
        
        if not data or not data.get('title') or not data.get('content'):
            return jsonify({"error": "Title and content are required"}), 400
        
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute('''
            INSERT INTO notes (title, content) 
            VALUES (%s, %s) 
            RETURNING id, created_at
        ''', (data['title'], data['content']))
        
        note_id, created_at = cur.fetchone()
        conn.commit()
        
        # Clear Redis cache to force refresh
        r = get_redis_connection()
        r.delete('recent_notes')
        
        # Increment total notes counter
        r.incr('total_notes')
        
        cur.close()
        conn.close()
        
        return jsonify({
            "id": note_id,
            "title": data['title'],
            "content": data['content'],
            "created_at": created_at.isoformat(),
            "message": "Note created successfully"
        }), 201
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/notes/<int:note_id>', methods=['GET'])
def get_note(note_id):
    """Get a specific note by ID"""
    try:
        r = get_redis_connection()
        
        # Try Redis cache first
        cached_note = r.get(f'note:{note_id}')
        if cached_note:
            print(f"Serving note {note_id} from Redis cache")
            # Increment view count
            r.incr(f'note_views:{note_id}')
            return jsonify(json.loads(cached_note)), 200
        
        # Get from PostgreSQL
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute('''
            SELECT id, title, content, created_at, updated_at 
            FROM notes 
            WHERE id = %s
        ''', (note_id,))
        
        row = cur.fetchone()
        if not row:
            return jsonify({"error": "Note not found"}), 404
        
        note = {
            'id': row[0],
            'title': row[1],
            'content': row[2],
            'created_at': row[3].isoformat() if row[3] else None,
            'updated_at': row[4].isoformat() if row[4] else None
        }
        
        # Cache the note for 10 minutes
        r.setex(f'note:{note_id}', 600, json.dumps(note))
        
        # Increment view count
        r.incr(f'note_views:{note_id}')
        
        cur.close()
        conn.close()
        
        return jsonify(note), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/notes/<int:note_id>', methods=['PUT'])
def update_note(note_id):
    """Update a note"""
    try:
        data = request.get_json()
        
        if not data or not data.get('title') or not data.get('content'):
            return jsonify({"error": "Title and content are required"}), 400
        
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute('''
            UPDATE notes 
            SET title = %s, content = %s, updated_at = CURRENT_TIMESTAMP 
            WHERE id = %s 
            RETURNING updated_at
        ''', (data['title'], data['content'], note_id))
        
        result = cur.fetchone()
        if not result:
            return jsonify({"error": "Note not found"}), 404
        
        conn.commit()
        
        # Clear caches
        r = get_redis_connection()
        r.delete('recent_notes')
        r.delete(f'note:{note_id}')
        
        cur.close()
        conn.close()
        
        return jsonify({
            "id": note_id,
            "title": data['title'],
            "content": data['content'],
            "updated_at": result[0].isoformat(),
            "message": "Note updated successfully"
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/notes/<int:note_id>', methods=['DELETE'])
def delete_note(note_id):
    """Delete a note"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute('DELETE FROM notes WHERE id = %s', (note_id,))
        
        if cur.rowcount == 0:
            return jsonify({"error": "Note not found"}), 404
        
        conn.commit()
        
        # Clear caches
        r = get_redis_connection()
        r.delete('recent_notes')
        r.delete(f'note:{note_id}')
        r.delete(f'note_views:{note_id}')
        
        # Decrement total notes counter
        r.decr('total_notes')
        
        cur.close()
        conn.close()
        
        return jsonify({"message": "Note deleted successfully"}), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get application statistics from Redis"""
    try:
        r = get_redis_connection()
        
        # Get total notes count
        total_notes = r.get('total_notes') or 0
        
        # Get total views across all notes
        view_keys = r.keys('note_views:*')
        total_views = sum(int(r.get(key) or 0) for key in view_keys)
        
        # Get cache hit info (simple example)
        cache_info = {
            'cached_notes_exist': r.exists('recent_notes'),
            'individual_cached_notes': len(r.keys('note:*'))
        }
        
        return jsonify({
            'total_notes': int(total_notes),
            'total_views': total_views,
            'cache_info': cache_info
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    init_database()
    app.run(host='0.0.0.0', port=5000, debug=True)