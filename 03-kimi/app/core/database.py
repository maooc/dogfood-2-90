import sqlite3
import json
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import contextmanager

from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class Database:
    """SQLite 数据库管理"""
    
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._local = {}
    
    @contextmanager
    def get_connection(self):
        """获取数据库连接（上下文管理器）"""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def init_tables(self):
        """初始化数据库表"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 素材表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS assets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    path TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    extension TEXT NOT NULL,
                    size INTEGER DEFAULT 0,
                    width INTEGER DEFAULT 0,
                    height INTEGER DEFAULT 0,
                    duration INTEGER DEFAULT 0,
                    thumbnail_path TEXT,
                    rating INTEGER DEFAULT 0,
                    is_favorite BOOLEAN DEFAULT 0,
                    tags TEXT DEFAULT '[]',
                    description TEXT,
                    import_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    modified_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_accessed TIMESTAMP,
                    access_count INTEGER DEFAULT 0
                )
            """)
            
            # 标签表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    color TEXT DEFAULT '#6366f1',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 素材-标签关联表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS asset_tags (
                    asset_id INTEGER NOT NULL,
                    tag_id INTEGER NOT NULL,
                    PRIMARY KEY (asset_id, tag_id),
                    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE,
                    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
                )
            """)
            
            # 收藏夹/目录表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS folders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    path TEXT,
                    parent_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (parent_id) REFERENCES folders(id) ON DELETE CASCADE
                )
            """)
            
            # 素材-目录关联表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS asset_folders (
                    asset_id INTEGER NOT NULL,
                    folder_id INTEGER NOT NULL,
                    PRIMARY KEY (asset_id, folder_id),
                    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE,
                    FOREIGN KEY (folder_id) REFERENCES folders(id) ON DELETE CASCADE
                )
            """)
            
            # 创建索引
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_assets_type ON assets(file_type)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_assets_favorite ON assets(is_favorite)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_assets_rating ON assets(rating)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_assets_name ON assets(name)")
            
            logger.info("数据库表初始化完成")
    
    # ==================== 素材操作 ====================
    
    def add_asset(self, asset_data: Dict[str, Any]) -> int:
        """添加素材"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO assets 
                (path, name, file_type, extension, size, width, height, duration, 
                 thumbnail_path, rating, is_favorite, tags, description, modified_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                asset_data.get('path'),
                asset_data.get('name'),
                asset_data.get('file_type'),
                asset_data.get('extension'),
                asset_data.get('size', 0),
                asset_data.get('width', 0),
                asset_data.get('height', 0),
                asset_data.get('duration', 0),
                asset_data.get('thumbnail_path'),
                asset_data.get('rating', 0),
                asset_data.get('is_favorite', False),
                json.dumps(asset_data.get('tags', [])),
                asset_data.get('description', ''),
                datetime.now().isoformat()
            ))
            return cursor.lastrowid
    
    def get_asset(self, asset_id: int) -> Optional[Dict[str, Any]]:
        """获取单个素材"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM assets WHERE id = ?", (asset_id,))
            row = cursor.fetchone()
            if row:
                return self._row_to_dict(row)
            return None
    
    def get_asset_by_path(self, path: str) -> Optional[Dict[str, Any]]:
        """根据路径获取素材"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM assets WHERE path = ?", (path,))
            row = cursor.fetchone()
            if row:
                return self._row_to_dict(row)
            return None
    
    def update_asset(self, asset_id: int, updates: Dict[str, Any]):
        """更新素材信息"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 处理 tags 字段
            if 'tags' in updates and isinstance(updates['tags'], list):
                updates['tags'] = json.dumps(updates['tags'])
            
            updates['modified_date'] = datetime.now().isoformat()
            
            set_clause = ', '.join([f"{k} = ?" for k in updates.keys()])
            values = list(updates.values()) + [asset_id]
            
            cursor.execute(f"UPDATE assets SET {set_clause} WHERE id = ?", values)
    
    def delete_asset(self, asset_id: int):
        """删除素材"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
    
    def search_assets(self, 
                     query: str = "",
                     file_type: str = None,
                     tags: List[str] = None,
                     rating: int = None,
                     is_favorite: bool = None,
                     sort_by: str = "import_date",
                     sort_order: str = "DESC",
                     limit: int = 1000,
                     offset: int = 0) -> List[Dict[str, Any]]:
        """搜索素材"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            conditions = ["1=1"]
            params = []
            
            if query:
                conditions.append("(name LIKE ? OR description LIKE ?)")
                params.extend([f"%{query}%", f"%{query}%"])
            
            if file_type:
                conditions.append("file_type = ?")
                params.append(file_type)
            
            if rating is not None:
                conditions.append("rating = ?")
                params.append(rating)
            
            if is_favorite is not None:
                conditions.append("is_favorite = ?")
                params.append(is_favorite)
            
            where_clause = " AND ".join(conditions)
            
            # 处理排序
            valid_sort_fields = ['name', 'import_date', 'modified_date', 'rating', 'size', 'access_count']
            if sort_by not in valid_sort_fields:
                sort_by = "import_date"
            
            sort_order = "DESC" if sort_order.upper() == "DESC" else "ASC"
            
            cursor.execute(f"""
                SELECT * FROM assets 
                WHERE {where_clause}
                ORDER BY {sort_by} {sort_order}
                LIMIT ? OFFSET ?
            """, params + [limit, offset])
            
            rows = cursor.fetchall()
            return [self._row_to_dict(row) for row in rows]
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            stats = {}
            
            # 总数
            cursor.execute("SELECT COUNT(*) FROM assets")
            stats['total'] = cursor.fetchone()[0]
            
            # 各类型数量
            cursor.execute("SELECT file_type, COUNT(*) FROM assets GROUP BY file_type")
            stats['by_type'] = {row[0]: row[1] for row in cursor.fetchall()}
            
            # 收藏数量
            cursor.execute("SELECT COUNT(*) FROM assets WHERE is_favorite = 1")
            stats['favorites'] = cursor.fetchone()[0]
            
            # 标签数量
            cursor.execute("SELECT COUNT(*) FROM tags")
            stats['tags'] = cursor.fetchone()[0]
            
            return stats
    
    # ==================== 标签操作 ====================
    
    def add_tag(self, name: str, color: str = '#6366f1') -> int:
        """添加标签"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO tags (name, color) VALUES (?, ?)",
                    (name, color)
                )
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                # 标签已存在，返回现有ID
                cursor.execute("SELECT id FROM tags WHERE name = ?", (name,))
                return cursor.fetchone()[0]
    
    def get_tags(self) -> List[Dict[str, Any]]:
        """获取所有标签"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tags ORDER BY name")
            return [dict(row) for row in cursor.fetchall()]
    
    def get_tag_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """根据名称获取标签"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tags WHERE name = ?", (name,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def delete_tag(self, tag_id: int):
        """删除标签"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM tags WHERE id = ?", (tag_id,))
    
    def add_asset_tag(self, asset_id: int, tag_id: int):
        """为素材添加标签关联"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO asset_tags (asset_id, tag_id) VALUES (?, ?)",
                    (asset_id, tag_id)
                )
            except sqlite3.IntegrityError:
                pass  # 关联已存在
    
    def remove_asset_tag(self, asset_id: int, tag_id: int):
        """移除素材的标签关联"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM asset_tags WHERE asset_id = ? AND tag_id = ?",
                (asset_id, tag_id)
            )
    
    def get_asset_tags(self, asset_id: int) -> List[Dict[str, Any]]:
        """获取素材的所有标签"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT t.* FROM tags t
                JOIN asset_tags at ON t.id = at.tag_id
                WHERE at.asset_id = ?
                ORDER BY t.name
            """, (asset_id,))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_assets_by_tag(self, tag_id: int) -> List[int]:
        """获取带有指定标签的所有素材ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT asset_id FROM asset_tags WHERE tag_id = ?",
                (tag_id,)
            )
            return [row[0] for row in cursor.fetchall()]
    
    def get_tag_stats(self) -> List[Dict[str, Any]]:
        """获取标签使用统计"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT t.*, COUNT(at.asset_id) as count
                FROM tags t
                LEFT JOIN asset_tags at ON t.id = at.tag_id
                GROUP BY t.id
                ORDER BY count DESC, t.name
            """)
            return [dict(row) for row in cursor.fetchall()]
    
    # ==================== 目录/文件夹操作 ====================
    
    def add_folder(self, name: str, path: str = None, parent_id: int = None) -> int:
        """添加目录"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO folders (name, path, parent_id) VALUES (?, ?, ?)",
                (name, path, parent_id)
            )
            return cursor.lastrowid
    
    def get_folders(self, parent_id: int = None) -> List[Dict[str, Any]]:
        """获取目录列表"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if parent_id is None:
                cursor.execute(
                    "SELECT * FROM folders WHERE parent_id IS NULL ORDER BY name"
                )
            else:
                cursor.execute(
                    "SELECT * FROM folders WHERE parent_id = ? ORDER BY name",
                    (parent_id,)
                )
            return [dict(row) for row in cursor.fetchall()]
    
    def get_folder_by_path(self, path: str) -> Optional[Dict[str, Any]]:
        """根据路径获取目录"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM folders WHERE path = ?", (path,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def delete_folder(self, folder_id: int):
        """删除目录"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM folders WHERE id = ?", (folder_id,))
    
    def add_asset_to_folder(self, asset_id: int, folder_id: int):
        """将素材添加到目录"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO asset_folders (asset_id, folder_id) VALUES (?, ?)",
                    (asset_id, folder_id)
                )
            except sqlite3.IntegrityError:
                pass
    
    def remove_asset_from_folder(self, asset_id: int, folder_id: int):
        """从目录移除素材"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM asset_folders WHERE asset_id = ? AND folder_id = ?",
                (asset_id, folder_id)
            )
    
    def get_folder_assets(self, folder_id: int) -> List[int]:
        """获取目录中的所有素材ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT asset_id FROM asset_folders WHERE folder_id = ?",
                (folder_id,)
            )
            return [row[0] for row in cursor.fetchall()]
    
    def get_folder_stats(self) -> List[Dict[str, Any]]:
        """获取目录统计"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT f.*, COUNT(af.asset_id) as count
                FROM folders f
                LEFT JOIN asset_folders af ON f.id = af.folder_id
                GROUP BY f.id
                ORDER BY f.name
            """)
            return [dict(row) for row in cursor.fetchall()]
    
    # ==================== 高级搜索 ====================
    
    def search_assets_advanced(self,
                               query: str = "",
                               file_type: str = None,
                               file_types: List[str] = None,
                               tag_ids: List[int] = None,
                               rating_min: int = None,
                               rating_max: int = None,
                               is_favorite: bool = None,
                               date_from: str = None,
                               date_to: str = None,
                               folder_id: int = None,
                               sort_by: str = "import_date",
                               sort_order: str = "DESC",
                               limit: int = 1000,
                               offset: int = 0) -> List[Dict[str, Any]]:
        """高级搜索素材"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            conditions = ["1=1"]
            params = []
            joins = []
            
            if query:
                conditions.append("(a.name LIKE ? OR a.description LIKE ?)")
                params.extend([f"%{query}%", f"%{query}%"])
            
            if file_type:
                conditions.append("a.file_type = ?")
                params.append(file_type)
            
            if file_types:
                placeholders = ','.join(['?' for _ in file_types])
                conditions.append(f"a.file_type IN ({placeholders})")
                params.extend(file_types)
            
            if rating_min is not None:
                conditions.append("a.rating >= ?")
                params.append(rating_min)
            
            if rating_max is not None:
                conditions.append("a.rating <= ?")
                params.append(rating_max)
            
            if is_favorite is not None:
                conditions.append("a.is_favorite = ?")
                params.append(is_favorite)
            
            if date_from:
                conditions.append("a.import_date >= ?")
                params.append(date_from)
            
            if date_to:
                conditions.append("a.import_date <= ?")
                params.append(date_to)
            
            if folder_id is not None:
                joins.append("JOIN asset_folders af ON a.id = af.asset_id")
                conditions.append("af.folder_id = ?")
                params.append(folder_id)
            
            if tag_ids:
                # 需要同时包含所有指定标签
                for tag_id in tag_ids:
                    joins.append(f"JOIN asset_tags at{tag_id} ON a.id = at{tag_id}.asset_id AND at{tag_id}.tag_id = ?")
                    params.append(tag_id)
            
            where_clause = " AND ".join(conditions)
            join_clause = " ".join(joins)
            
            # 处理排序
            valid_sort_fields = ['name', 'import_date', 'modified_date', 'rating', 'size', 'access_count']
            if sort_by not in valid_sort_fields:
                sort_by = "import_date"
            
            sort_order = "DESC" if sort_order.upper() == "DESC" else "ASC"
            
            sql = f"""
                SELECT DISTINCT a.* FROM assets a
                {join_clause}
                WHERE {where_clause}
                ORDER BY a.{sort_by} {sort_order}
                LIMIT ? OFFSET ?
            """
            params.extend([limit, offset])
            
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            return [self._row_to_dict(row) for row in rows]
    
    def get_recent_assets(self, days: int = 7, limit: int = 100) -> List[Dict[str, Any]]:
        """获取最近添加的素材"""
        from datetime import timedelta
        
        date_from = (datetime.now() - timedelta(days=days)).isoformat()
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM assets 
                WHERE import_date >= ?
                ORDER BY import_date DESC
                LIMIT ?
            """, (date_from, limit))
            return [self._row_to_dict(row) for row in cursor.fetchall()]
    
    def get_assets_by_directory(self, directory: str) -> List[Dict[str, Any]]:
        """获取指定目录下的所有素材（基于文件路径）"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM assets 
                WHERE path LIKE ?
                ORDER BY name
            """, (f"{directory}%",))
            return [self._row_to_dict(row) for row in cursor.fetchall()]
    
    def batch_update_assets(self, asset_ids: List[int], updates: Dict[str, Any]):
        """批量更新素材"""
        if not asset_ids:
            return
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 处理 tags 字段
            if 'tags' in updates and isinstance(updates['tags'], list):
                updates['tags'] = json.dumps(updates['tags'])
            
            updates['modified_date'] = datetime.now().isoformat()
            
            set_clause = ', '.join([f"{k} = ?" for k in updates.keys()])
            values = list(updates.values())
            
            placeholders = ','.join(['?' for _ in asset_ids])
            
            cursor.execute(
                f"UPDATE assets SET {set_clause} WHERE id IN ({placeholders})",
                values + asset_ids
            )
    
    def batch_add_tags_to_assets(self, asset_ids: List[int], tag_ids: List[int]):
        """批量为素材添加标签"""
        if not asset_ids or not tag_ids:
            return
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            for asset_id in asset_ids:
                for tag_id in tag_ids:
                    try:
                        cursor.execute(
                            "INSERT INTO asset_tags (asset_id, tag_id) VALUES (?, ?)",
                            (asset_id, tag_id)
                        )
                    except sqlite3.IntegrityError:
                        pass
    
    def batch_add_assets_to_folder(self, asset_ids: List[int], folder_id: int):
        """批量将素材添加到目录"""
        if not asset_ids:
            return
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            for asset_id in asset_ids:
                try:
                    cursor.execute(
                        "INSERT INTO asset_folders (asset_id, folder_id) VALUES (?, ?)",
                        (asset_id, folder_id)
                    )
                except sqlite3.IntegrityError:
                    pass
    
    def get_all_directories(self) -> List[str]:
        """获取所有导入的目录路径（去重）"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT path FROM assets")
            paths = [row[0] for row in cursor.fetchall()]
            
            # 提取目录路径
            directories = set()
            for path in paths:
                from pathlib import Path
                try:
                    dir_path = str(Path(path).parent)
                    directories.add(dir_path)
                except:
                    pass
            
            return sorted(list(directories))
    
    def _row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        """将数据库行转换为字典"""
        result = dict(row)
        # 解析 JSON 字段
        if 'tags' in result and result['tags']:
            try:
                result['tags'] = json.loads(result['tags'])
            except:
                result['tags'] = []
        return result
