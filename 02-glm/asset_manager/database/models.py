import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field, asdict
from contextlib import contextmanager

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DB_PATH, THUMBNAIL_DIR


@dataclass
class Folder:
    id: Optional[int] = None
    path: str = ""
    name: str = ""
    added_at: str = ""
    last_scanned: str = ""
    file_count: int = 0
    is_active: bool = True
    
    def __post_init__(self):
        if not self.name:
            self.name = Path(self.path).name
        if not self.added_at:
            self.added_at = datetime.now().isoformat()


@dataclass
class Asset:
    id: Optional[int] = None
    folder_id: int = 0
    filename: str = ""
    filepath: str = ""
    file_size: int = 0
    file_hash: str = ""
    asset_type: str = "other"
    mime_type: str = ""
    extension: str = ""
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[float] = None
    thumbnail_path: Optional[str] = None
    has_thumbnail: bool = False
    rating: int = 0
    is_favorite: bool = False
    is_deleted: bool = False
    created_at: str = ""
    modified_at: str = ""
    indexed_at: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.indexed_at:
            self.indexed_at = datetime.now().isoformat()
        if isinstance(self.metadata, str):
            self.metadata = json.loads(self.metadata) if self.metadata else {}
        if isinstance(self.tags, str):
            self.tags = json.loads(self.tags) if self.tags else []


@dataclass
class Tag:
    id: Optional[int] = None
    name: str = ""
    color: str = "#0078d4"
    usage_count: int = 0
    created_at: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()


@dataclass
class Collection:
    id: Optional[int] = None
    name: str = ""
    description: str = ""
    color: str = "#0078d4"
    icon: str = "folder"
    asset_count: int = 0
    created_at: str = ""
    updated_at: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.updated_at:
            self.updated_at = datetime.now().isoformat()


class Database:
    SCHEMA_VERSION = 1
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or str(DB_PATH)
        self._init_database()
    
    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def _init_database(self):
        with self.get_connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS schema_version (
                    version INTEGER PRIMARY KEY
                );
                
                CREATE TABLE IF NOT EXISTS folders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    path TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    added_at TEXT NOT NULL,
                    last_scanned TEXT,
                    file_count INTEGER DEFAULT 0,
                    is_active INTEGER DEFAULT 1
                );
                
                CREATE TABLE IF NOT EXISTS assets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    folder_id INTEGER NOT NULL,
                    filename TEXT NOT NULL,
                    filepath TEXT UNIQUE NOT NULL,
                    file_size INTEGER DEFAULT 0,
                    file_hash TEXT,
                    asset_type TEXT DEFAULT 'other',
                    mime_type TEXT,
                    extension TEXT,
                    width INTEGER,
                    height INTEGER,
                    duration REAL,
                    thumbnail_path TEXT,
                    has_thumbnail INTEGER DEFAULT 0,
                    rating INTEGER DEFAULT 0,
                    is_favorite INTEGER DEFAULT 0,
                    is_deleted INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    modified_at TEXT,
                    indexed_at TEXT NOT NULL,
                    metadata TEXT DEFAULT '{}',
                    FOREIGN KEY (folder_id) REFERENCES folders(id) ON DELETE CASCADE
                );
                
                CREATE TABLE IF NOT EXISTS tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    color TEXT DEFAULT '#0078d4',
                    usage_count INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL
                );
                
                CREATE TABLE IF NOT EXISTS asset_tags (
                    asset_id INTEGER NOT NULL,
                    tag_id INTEGER NOT NULL,
                    PRIMARY KEY (asset_id, tag_id),
                    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE,
                    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
                );
                
                CREATE TABLE IF NOT EXISTS collections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT,
                    color TEXT DEFAULT '#0078d4',
                    icon TEXT DEFAULT 'folder',
                    asset_count INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                
                CREATE TABLE IF NOT EXISTS asset_collections (
                    asset_id INTEGER NOT NULL,
                    collection_id INTEGER NOT NULL,
                    added_at TEXT NOT NULL,
                    PRIMARY KEY (asset_id, collection_id),
                    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE,
                    FOREIGN KEY (collection_id) REFERENCES collections(id) ON DELETE CASCADE
                );
                
                CREATE INDEX IF NOT EXISTS idx_assets_folder ON assets(folder_id);
                CREATE INDEX IF NOT EXISTS idx_assets_type ON assets(asset_type);
                CREATE INDEX IF NOT EXISTS idx_assets_favorite ON assets(is_favorite);
                CREATE INDEX IF NOT EXISTS idx_assets_rating ON assets(rating);
                CREATE INDEX IF NOT EXISTS idx_assets_deleted ON assets(is_deleted);
                CREATE INDEX IF NOT EXISTS idx_assets_filename ON assets(filename);
                CREATE INDEX IF NOT EXISTS idx_asset_tags_asset ON asset_tags(asset_id);
                CREATE INDEX IF NOT EXISTS idx_asset_tags_tag ON asset_tags(tag_id);
                CREATE INDEX IF NOT EXISTS idx_tags_name ON tags(name);
            """)
            
            cursor = conn.execute("SELECT version FROM schema_version")
            row = cursor.fetchone()
            if not row:
                conn.execute("INSERT INTO schema_version (version) VALUES (?)", (self.SCHEMA_VERSION,))
    
    def add_folder(self, folder: Folder) -> int:
        with self.get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO folders (path, name, added_at, last_scanned, file_count, is_active)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (folder.path, folder.name, folder.added_at, folder.last_scanned, 
                  folder.file_count, folder.is_active))
            return cursor.lastrowid
    
    def get_folder(self, folder_id: int) -> Optional[Folder]:
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM folders WHERE id = ?", (folder_id,))
            row = cursor.fetchone()
            return Folder(**dict(row)) if row else None
    
    def get_folder_by_path(self, path: str) -> Optional[Folder]:
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM folders WHERE path = ?", (path,))
            row = cursor.fetchone()
            return Folder(**dict(row)) if row else None
    
    def get_all_folders(self, active_only: bool = True) -> List[Folder]:
        with self.get_connection() as conn:
            if active_only:
                cursor = conn.execute("SELECT * FROM folders WHERE is_active = 1 ORDER BY added_at DESC")
            else:
                cursor = conn.execute("SELECT * FROM folders ORDER BY added_at DESC")
            return [Folder(**dict(row)) for row in cursor.fetchall()]
    
    def update_folder(self, folder: Folder) -> bool:
        with self.get_connection() as conn:
            cursor = conn.execute("""
                UPDATE folders SET name = ?, last_scanned = ?, file_count = ?, is_active = ?
                WHERE id = ?
            """, (folder.name, folder.last_scanned, folder.file_count, folder.is_active, folder.id))
            return cursor.rowcount > 0
    
    def delete_folder(self, folder_id: int) -> bool:
        with self.get_connection() as conn:
            conn.execute("DELETE FROM assets WHERE folder_id = ?", (folder_id,))
            cursor = conn.execute("DELETE FROM folders WHERE id = ?", (folder_id,))
            return cursor.rowcount > 0
    
    def add_asset(self, asset: Asset) -> int:
        with self.get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO assets (
                    folder_id, filename, filepath, file_size, file_hash, asset_type,
                    mime_type, extension, width, height, duration, thumbnail_path,
                    has_thumbnail, rating, is_favorite, is_deleted, created_at,
                    modified_at, indexed_at, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                asset.folder_id, asset.filename, asset.filepath, asset.file_size,
                asset.file_hash, asset.asset_type, asset.mime_type, asset.extension,
                asset.width, asset.height, asset.duration, asset.thumbnail_path,
                asset.has_thumbnail, asset.rating, asset.is_favorite, asset.is_deleted,
                asset.created_at, asset.modified_at, asset.indexed_at,
                json.dumps(asset.metadata)
            ))
            return cursor.lastrowid
    
    def get_asset(self, asset_id: int) -> Optional[Asset]:
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,))
            row = cursor.fetchone()
            if row:
                asset = Asset(**dict(row))
                asset.tags = self.get_asset_tags(asset.id)
                return asset
        return None
    
    def get_asset_by_path(self, filepath: str) -> Optional[Asset]:
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM assets WHERE filepath = ?", (filepath,))
            row = cursor.fetchone()
            if row:
                asset = Asset(**dict(row))
                asset.tags = self.get_asset_tags(asset.id)
                return asset
        return None
    
    def get_assets(self, folder_id: int = None, asset_type: str = None, 
                   favorites_only: bool = False, min_rating: int = 0,
                   search_query: str = None, tags: List[str] = None,
                   offset: int = 0, limit: int = 100,
                   order_by: str = "indexed_at", order_desc: bool = True) -> List[Asset]:
        with self.get_connection() as conn:
            query = "SELECT DISTINCT a.* FROM assets a"
            params = []
            conditions = ["a.is_deleted = 0"]
            
            if tags:
                placeholders = ",".join("?" * len(tags))
                query += f" JOIN asset_tags at ON a.id = at.asset_id JOIN tags t ON at.tag_id = t.id"
                conditions.append(f"t.name IN ({placeholders})")
                params.extend(tags)
            
            if folder_id:
                conditions.append("a.folder_id = ?")
                params.append(folder_id)
            
            if asset_type:
                conditions.append("a.asset_type = ?")
                params.append(asset_type)
            
            if favorites_only:
                conditions.append("a.is_favorite = 1")
            
            if min_rating > 0:
                conditions.append("a.rating >= ?")
                params.append(min_rating)
            
            if search_query:
                conditions.append("a.filename LIKE ?")
                params.append(f"%{search_query}%")
            
            query += " WHERE " + " AND ".join(conditions)
            
            order_dir = "DESC" if order_desc else "ASC"
            valid_order_fields = {"indexed_at", "filename", "file_size", "rating", "created_at", "modified_at"}
            if order_by not in valid_order_fields:
                order_by = "indexed_at"
            query += f" ORDER BY a.{order_by} {order_dir}"
            
            query += " LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            cursor = conn.execute(query, params)
            assets = []
            for row in cursor.fetchall():
                asset = Asset(**dict(row))
                asset.tags = self.get_asset_tags(asset.id)
                assets.append(asset)
            return assets
    
    def get_asset_count(self, folder_id: int = None, asset_type: str = None,
                        favorites_only: bool = False, min_rating: int = 0,
                        search_query: str = None, tags: List[str] = None) -> int:
        with self.get_connection() as conn:
            query = "SELECT COUNT(DISTINCT a.id) FROM assets a"
            params = []
            conditions = ["a.is_deleted = 0"]
            
            if tags:
                placeholders = ",".join("?" * len(tags))
                query += f" JOIN asset_tags at ON a.id = at.asset_id JOIN tags t ON at.tag_id = t.id"
                conditions.append(f"t.name IN ({placeholders})")
                params.extend(tags)
            
            if folder_id:
                conditions.append("a.folder_id = ?")
                params.append(folder_id)
            
            if asset_type:
                conditions.append("a.asset_type = ?")
                params.append(asset_type)
            
            if favorites_only:
                conditions.append("a.is_favorite = 1")
            
            if min_rating > 0:
                conditions.append("a.rating >= ?")
                params.append(min_rating)
            
            if search_query:
                conditions.append("a.filename LIKE ?")
                params.append(f"%{search_query}%")
            
            query += " WHERE " + " AND ".join(conditions)
            cursor = conn.execute(query, params)
            return cursor.fetchone()[0]
    
    def update_asset(self, asset: Asset) -> bool:
        with self.get_connection() as conn:
            cursor = conn.execute("""
                UPDATE assets SET
                    filename = ?, filepath = ?, file_size = ?, file_hash = ?,
                    asset_type = ?, mime_type = ?, extension = ?, width = ?,
                    height = ?, duration = ?, thumbnail_path = ?, has_thumbnail = ?,
                    rating = ?, is_favorite = ?, is_deleted = ?, modified_at = ?,
                    metadata = ?
                WHERE id = ?
            """, (
                asset.filename, asset.filepath, asset.file_size, asset.file_hash,
                asset.asset_type, asset.mime_type, asset.extension, asset.width,
                asset.height, asset.duration, asset.thumbnail_path, asset.has_thumbnail,
                asset.rating, asset.is_favorite, asset.is_deleted, datetime.now().isoformat(),
                json.dumps(asset.metadata), asset.id
            ))
            return cursor.rowcount > 0
    
    def set_asset_rating(self, asset_id: int, rating: int) -> bool:
        with self.get_connection() as conn:
            cursor = conn.execute("UPDATE assets SET rating = ? WHERE id = ?", (rating, asset_id))
            return cursor.rowcount > 0
    
    def set_asset_favorite(self, asset_id: int, is_favorite: bool) -> bool:
        with self.get_connection() as conn:
            cursor = conn.execute("UPDATE assets SET is_favorite = ? WHERE id = ?", (is_favorite, asset_id))
            return cursor.rowcount > 0
    
    def delete_asset(self, asset_id: int, soft_delete: bool = True) -> bool:
        with self.get_connection() as conn:
            if soft_delete:
                cursor = conn.execute("UPDATE assets SET is_deleted = 1 WHERE id = ?", (asset_id,))
            else:
                cursor = conn.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
            return cursor.rowcount > 0
    
    def add_tag(self, tag: Tag) -> int:
        with self.get_connection() as conn:
            try:
                cursor = conn.execute("""
                    INSERT INTO tags (name, color, usage_count, created_at)
                    VALUES (?, ?, ?, ?)
                """, (tag.name, tag.color, tag.usage_count, tag.created_at))
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                cursor = conn.execute("SELECT id FROM tags WHERE name = ?", (tag.name,))
                row = cursor.fetchone()
                return row[0] if row else None
    
    def get_tag(self, tag_id: int) -> Optional[Tag]:
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM tags WHERE id = ?", (tag_id,))
            row = cursor.fetchone()
            return Tag(**dict(row)) if row else None
    
    def get_tag_by_name(self, name: str) -> Optional[Tag]:
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM tags WHERE name = ?", (name,))
            row = cursor.fetchone()
            return Tag(**dict(row)) if row else None
    
    def get_all_tags(self, min_usage: int = 0) -> List[Tag]:
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM tags WHERE usage_count >= ? ORDER BY usage_count DESC, name ASC",
                (min_usage,)
            )
            return [Tag(**dict(row)) for row in cursor.fetchall()]
    
    def add_asset_tag(self, asset_id: int, tag_name: str) -> bool:
        with self.get_connection() as conn:
            tag = self.get_tag_by_name(tag_name)
            if not tag:
                tag = Tag(name=tag_name)
                tag.id = self.add_tag(tag)
            
            try:
                conn.execute("""
                    INSERT INTO asset_tags (asset_id, tag_id)
                    VALUES (?, ?)
                """, (asset_id, tag.id))
                conn.execute("UPDATE tags SET usage_count = usage_count + 1 WHERE id = ?", (tag.id,))
                return True
            except sqlite3.IntegrityError:
                return False
    
    def remove_asset_tag(self, asset_id: int, tag_name: str) -> bool:
        with self.get_connection() as conn:
            tag = self.get_tag_by_name(tag_name)
            if not tag:
                return False
            
            cursor = conn.execute("""
                DELETE FROM asset_tags WHERE asset_id = ? AND tag_id = ?
            """, (asset_id, tag.id))
            
            if cursor.rowcount > 0:
                conn.execute("UPDATE tags SET usage_count = usage_count - 1 WHERE id = ?", (tag.id,))
                return True
            return False
    
    def get_asset_tags(self, asset_id: int) -> List[str]:
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT t.name FROM tags t
                JOIN asset_tags at ON t.id = at.tag_id
                WHERE at.asset_id = ?
                ORDER BY t.name
            """, (asset_id,))
            return [row[0] for row in cursor.fetchall()]
    
    def set_asset_tags(self, asset_id: int, tag_names: List[str]) -> bool:
        with self.get_connection() as conn:
            current_tags = set(self.get_asset_tags(asset_id))
            new_tags = set(tag_names)
            
            for tag in new_tags - current_tags:
                self.add_asset_tag(asset_id, tag)
            
            for tag in current_tags - new_tags:
                self.remove_asset_tag(asset_id, tag)
            
            return True
    
    def add_collection(self, collection: Collection) -> int:
        with self.get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO collections (name, description, color, icon, asset_count, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (collection.name, collection.description, collection.color, collection.icon,
                  collection.asset_count, collection.created_at, collection.updated_at))
            return cursor.lastrowid
    
    def get_collection(self, collection_id: int) -> Optional[Collection]:
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM collections WHERE id = ?", (collection_id,))
            row = cursor.fetchone()
            return Collection(**dict(row)) if row else None
    
    def get_all_collections(self) -> List[Collection]:
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM collections ORDER BY name ASC")
            return [Collection(**dict(row)) for row in cursor.fetchall()]
    
    def update_collection(self, collection: Collection) -> bool:
        with self.get_connection() as conn:
            cursor = conn.execute("""
                UPDATE collections SET name = ?, description = ?, color = ?, icon = ?, updated_at = ?
                WHERE id = ?
            """, (collection.name, collection.description, collection.color, collection.icon,
                  datetime.now().isoformat(), collection.id))
            return cursor.rowcount > 0
    
    def delete_collection(self, collection_id: int) -> bool:
        with self.get_connection() as conn:
            conn.execute("DELETE FROM asset_collections WHERE collection_id = ?", (collection_id,))
            cursor = conn.execute("DELETE FROM collections WHERE id = ?", (collection_id,))
            return cursor.rowcount > 0
    
    def add_asset_to_collection(self, asset_id: int, collection_id: int) -> bool:
        with self.get_connection() as conn:
            try:
                conn.execute("""
                    INSERT INTO asset_collections (asset_id, collection_id, added_at)
                    VALUES (?, ?, ?)
                """, (asset_id, collection_id, datetime.now().isoformat()))
                conn.execute("""
                    UPDATE collections SET asset_count = asset_count + 1, updated_at = ?
                    WHERE id = ?
                """, (datetime.now().isoformat(), collection_id))
                return True
            except sqlite3.IntegrityError:
                return False
    
    def remove_asset_from_collection(self, asset_id: int, collection_id: int) -> bool:
        with self.get_connection() as conn:
            cursor = conn.execute("""
                DELETE FROM asset_collections WHERE asset_id = ? AND collection_id = ?
            """, (asset_id, collection_id))
            if cursor.rowcount > 0:
                conn.execute("""
                    UPDATE collections SET asset_count = asset_count - 1, updated_at = ?
                    WHERE id = ?
                """, (datetime.now().isoformat(), collection_id))
                return True
            return False
    
    def get_collection_assets(self, collection_id: int, offset: int = 0, limit: int = 100) -> List[Asset]:
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT a.* FROM assets a
                JOIN asset_collections ac ON a.id = ac.asset_id
                WHERE ac.collection_id = ? AND a.is_deleted = 0
                ORDER BY ac.added_at DESC
                LIMIT ? OFFSET ?
            """, (collection_id, limit, offset))
            assets = []
            for row in cursor.fetchall():
                asset = Asset(**dict(row))
                asset.tags = self.get_asset_tags(asset.id)
                assets.append(asset)
            return assets
    
    def get_statistics(self) -> Dict[str, Any]:
        with self.get_connection() as conn:
            stats = {}
            
            cursor = conn.execute("SELECT COUNT(*) FROM folders WHERE is_active = 1")
            stats['total_folders'] = cursor.fetchone()[0]
            
            cursor = conn.execute("SELECT COUNT(*) FROM assets WHERE is_deleted = 0")
            stats['total_assets'] = cursor.fetchone()[0]
            
            cursor = conn.execute("""
                SELECT asset_type, COUNT(*) FROM assets 
                WHERE is_deleted = 0 GROUP BY asset_type
            """)
            stats['by_type'] = {row[0]: row[1] for row in cursor.fetchall()}
            
            cursor = conn.execute("SELECT COUNT(*) FROM assets WHERE is_favorite = 1 AND is_deleted = 0")
            stats['favorites'] = cursor.fetchone()[0]
            
            cursor = conn.execute("SELECT COUNT(*) FROM tags")
            stats['total_tags'] = cursor.fetchone()[0]
            
            cursor = conn.execute("SELECT COUNT(*) FROM collections")
            stats['total_collections'] = cursor.fetchone()[0]
            
            cursor = conn.execute("SELECT SUM(file_size) FROM assets WHERE is_deleted = 0")
            stats['total_size'] = cursor.fetchone()[0] or 0
            
            return stats


db = Database()
