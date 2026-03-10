import sqlite3
from contextlib import contextmanager
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import config

@contextmanager
def get_db():
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def init_db():
    with get_db() as conn:
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS authorized_groups (
                group_id INTEGER PRIMARY KEY,
                group_name TEXT,
                is_shared BOOLEAN DEFAULT 0,
                authorized_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS global_tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tag_name TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS group_tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER,
                tag_name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(group_id, tag_name)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                first_name TEXT,
                group_id INTEGER,
                tag_id INTEGER,
                is_global BOOLEAN DEFAULT 0,
                tagged_by INTEGER,
                tagged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, group_id, tag_id, is_global)
            )
        ''')
        
        conn.commit()

def authorize_group(group_id: int, group_name: str, is_shared: bool) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO authorized_groups (group_id, group_name, is_shared)
                VALUES (?, ?, ?)
            ''', (group_id, group_name, is_shared))
            return True
        except Exception:
            return False

def unauthorize_group(group_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM authorized_groups WHERE group_id = ?', (group_id,))
        cursor.execute('DELETE FROM group_tags WHERE group_id = ?', (group_id,))
        cursor.execute('DELETE FROM user_tags WHERE group_id = ?', (group_id,))
        return True

def is_group_authorized(group_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT 1 FROM authorized_groups WHERE group_id = ?', (group_id,))
        return cursor.fetchone() is not None

def is_group_shared(group_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT is_shared FROM authorized_groups WHERE group_id = ?', (group_id,))
        row = cursor.fetchone()
        return row['is_shared'] if row else False

def get_all_authorized_groups() -> List[Dict]:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM authorized_groups ORDER BY authorized_at DESC')
        return [dict(row) for row in cursor.fetchall()]

def add_global_tag(tag_name: str) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO global_tags (tag_name) VALUES (?)', (tag_name,))
            return True
        except sqlite3.IntegrityError:
            return False

def delete_global_tag(tag_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM user_tags WHERE tag_id = ? AND is_global = 1', (tag_id,))
        cursor.execute('DELETE FROM global_tags WHERE id = ?', (tag_id,))
        return True

def get_all_global_tags() -> List[Dict]:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM global_tags ORDER BY tag_name')
        return [dict(row) for row in cursor.fetchall()]

def add_group_tag(group_id: int, tag_name: str) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO group_tags (group_id, tag_name) VALUES (?, ?)', (group_id, tag_name))
            return True
        except sqlite3.IntegrityError:
            return False

def delete_group_tag(tag_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM user_tags WHERE tag_id = ? AND is_global = 0', (tag_id,))
        cursor.execute('DELETE FROM group_tags WHERE id = ?', (tag_id,))
        return True

def get_group_tags(group_id: int) -> List[Dict]:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM group_tags WHERE group_id = ? ORDER BY tag_name', (group_id,))
        return [dict(row) for row in cursor.fetchall()]

def get_available_tags_for_group(group_id: int) -> List[Dict]:
    tags = []
    with get_db() as conn:
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, tag_name, 1 as is_global FROM global_tags ORDER BY tag_name')
        for row in cursor.fetchall():
            tags.append(dict(row))
        
        if not is_group_shared(group_id):
            cursor.execute('SELECT id, tag_name, 0 as is_global FROM group_tags WHERE group_id = ? ORDER BY tag_name', (group_id,))
            for row in cursor.fetchall():
                tags.append(dict(row))
    
    return tags

def tag_user(user_id: int, username: Optional[str], first_name: Optional[str],
             group_id: int, tag_id: int, is_global: bool, tagged_by: int) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO user_tags 
                (user_id, username, first_name, group_id, tag_id, is_global, tagged_by)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, username, first_name, group_id, tag_id, is_global, tagged_by))
            return True
        except Exception:
            return False

def untag_user(user_id: int, group_id: int, tag_id: int, is_global: bool) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            DELETE FROM user_tags 
            WHERE user_id = ? AND group_id = ? AND tag_id = ? AND is_global = ?
        ''', (user_id, group_id, tag_id, is_global))
        return True

def get_user_tags(user_id: int, group_id: int) -> List[Dict]:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT ut.*, 
                   COALESCE(gt.tag_name, gtt.tag_name) as tag_name
            FROM user_tags ut
            LEFT JOIN global_tags gt ON ut.tag_id = gt.id AND ut.is_global = 1
            LEFT JOIN group_tags gtt ON ut.tag_id = gtt.id AND ut.is_global = 0
            WHERE ut.user_id = ? AND ut.group_id = ?
        ''', (user_id, group_id))
        return [dict(row) for row in cursor.fetchall()]

def get_all_user_tags_for_group(group_id: int) -> List[Dict]:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT ut.*, 
                   COALESCE(gt.tag_name, gtt.tag_name) as tag_name
            FROM user_tags ut
            LEFT JOIN global_tags gt ON ut.tag_id = gt.id AND ut.is_global = 1
            LEFT JOIN group_tags gtt ON ut.tag_id = gtt.id AND ut.is_global = 0
            WHERE ut.group_id = ?
            ORDER BY ut.user_id, ut.tagged_at DESC
        ''', (group_id,))
        return [dict(row) for row in cursor.fetchall()]

def get_tag_by_id(tag_id: int, is_global: bool) -> Optional[Dict]:
    with get_db() as conn:
        cursor = conn.cursor()
        if is_global:
            cursor.execute('SELECT * FROM global_tags WHERE id = ?', (tag_id,))
        else:
            cursor.execute('SELECT * FROM group_tags WHERE id = ?', (tag_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
