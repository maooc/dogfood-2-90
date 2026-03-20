# GLM 模型实现

基于 PySide6 的资产管理应用实现。

## 功能特性

- 资产扫描与索引
- 缩略图生成
- 详情面板展示
- 对话框交互
- 侧边栏导航

## 项目结构

```
02-glm/
├── asset_manager/
│   ├── core/          # 核心扫描功能
│   ├── database/      # 数据模型
│   ├── ui/            # 用户界面组件
│   ├── utils/         # 工具函数
│   └── workers/       # 后台工作线程
├── main.py            # 应用入口
└── requirements.txt   # 依赖项
```

## 运行方式

```bash
pip install -r requirements.txt
python -m asset_manager.main
```
