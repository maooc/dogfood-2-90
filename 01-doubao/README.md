# Doubao 模型实现

基于 PySide6 的素材库管理应用实现。

## 功能特性

- 素材库扫描与管理
- 缩略图生成与缓存
- 深色主题支持
- 多线程处理

## 项目结构

```
01-doubao/
├── src/
│   ├── database/      # 数据库模型与操作
│   ├── ui/            # 用户界面组件
│   ├── utils/         # 工具函数
│   └── workers/       # 后台工作线程
├── main.py            # 应用入口
└── requirements.txt   # 依赖项
```

## 运行方式

```bash
pip install -r requirements.txt
python main.py
```
