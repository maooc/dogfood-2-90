from typing import List, Dict, Any, Optional
from datetime import datetime
from .database import Database

class BaseModel:
    table_name = ''
    db = Database()
    
    @classmethod
    def create(cls, data: Dict[str, Any]) -> int:
        return cls.db.insert(cls.table_name, data)
    
    @classmethod
    def update(cls, data: Dict[str, Any], where: Dict[str, Any]) -> int:
        return cls.db.update(cls.table_name, data, where)
    
    @classmethod
    def delete(cls, where: Dict[str, Any]) -> int:
        return cls.db.delete(cls.table_name, where)
    
    @classmethod
    def get_by_id(cls, id: int) -> Optional[Dict[str, Any]]:
        return cls.db.fetch_one(f'SELECT * FROM {cls.table_name} WHERE id = ?', (id,))
    
    @classmethod
    def get_all(cls) -> List[Dict[str, Any]]:
        return cls.db.fetch_all(f'SELECT * FROM {cls.table_name}')

class Folder(BaseModel):
    table_name = 'folders'
    
    @classmethod
    def get_by_path(cls, path: str) -> Optional[Dict[str, Any]]:
        return cls.db.fetch_one('SELECT * FROM folders WHERE path = ?', (path,))
    
    @classmethod
    def get_monitored(cls) -> List[Dict[str, Any]]:
        return cls.db.fetch_all('SELECT * FROM folders WHERE is_monitored = 1')

class Asset(BaseModel):
    table_name = 'assets'
    
    @classmethod
    def get_by_path(cls, file_path: str) -> Optional[Dict[str, Any]]:
        return cls.db.fetch_one('SELECT * FROM assets WHERE file_path = ?', (file_path,))
    
    @classmethod
    def get_by_folder(cls, folder_id: int) -> List[Dict[str, Any]]:
        return cls.db.fetch_all('SELECT * FROM assets WHERE folder_id = ?', (folder_id,))
    
    @classmethod
    def get_by_type(cls, file_type: str) -> List[Dict[str, Any]]:
        return cls.db.fetch_all('SELECT * FROM assets WHERE file_type = ?', (file_type,))
    
    @classmethod
    def get_favorites(cls) -> List[Dict[str, Any]]:
        return cls.db.fetch_all('SELECT * FROM assets WHERE is_favorite = 1')
    
    @classmethod
    def get_by_rating(cls, min_rating: int) -> List[Dict[str, Any]]:
        return cls.db.fetch_all('SELECT * FROM assets WHERE rating >= ?', (min_rating,))
    
    @classmethod
    def search(cls, keyword: str, file_type: str = None, folder_id: int = None, 
               is_favorite: bool = None, min_rating: int = None) -> List[Dict[str, Any]]:
        query = 'SELECT * FROM assets WHERE (file_name LIKE ? OR description LIKE ?)'
        params = [f'%{keyword}%', f'%{keyword}%']
        
        if file_type:
            query += ' AND file_type = ?'
            params.append(file_type)
        
        if folder_id:
            query += ' AND folder_id = ?'
            params.append(folder_id)
        
        if is_favorite is not None:
            query += ' AND is_favorite = ?'
            params.append(1 if is_favorite else 0)
        
        if min_rating:
            query += ' AND rating >= ?'
            params.append(min_rating)
        
        return cls.db.fetch_all(query, tuple(params))
    
    @classmethod
    def add_tag(cls, asset_id: int, tag_id: int):
        cls.db.execute('INSERT OR IGNORE INTO asset_tags (asset_id, tag_id) VALUES (?, ?)', 
                      (asset_id, tag_id))
    
    @classmethod
    def remove_tag(cls, asset_id: int, tag_id: int):
        cls.db.execute('DELETE FROM asset_tags WHERE asset_id = ? AND tag_id = ?', 
                      (asset_id, tag_id))
    
    @classmethod
    def get_tags(cls, asset_id: int) -> List[Dict[str, Any]]:
        return cls.db.fetch_all('''
            SELECT t.* FROM tags t 
            JOIN asset_tags at ON t.id = at.tag_id 
            WHERE at.asset_id = ?
        ''', (asset_id,))
    
    @classmethod
    def get_by_tag(cls, tag_id: int) -> List[Dict[str, Any]]:
        return cls.db.fetch_all('''
            SELECT a.* FROM assets a 
            JOIN asset_tags at ON a.id = at.asset_id 
            WHERE at.tag_id = ?
        ''', (tag_id,))

class Tag(BaseModel):
    table_name = 'tags'
    
    @classmethod
    def get_by_name(cls, name: str) -> Optional[Dict[str, Any]]:
        return cls.db.fetch_one('SELECT * FROM tags WHERE name = ?', (name,))

class Setting(BaseModel):
    table_name = 'settings'
    
    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        result = cls.db.fetch_one('SELECT value FROM settings WHERE key = ?', (key,))
        return result['value'] if result else default
    
    @classmethod
    def set(cls, key: str, value: Any):
        cls.db.execute('INSERT OR REPLACE INTO settings (key, value, updated_at) VALUES (?, ?, ?)',
                      (key, str(value), datetime.now()))
