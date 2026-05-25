# 视频去水印下载器

一个支持多平台的短视频去水印下载工具，前端 Vue3 + 后端 Python (FastAPI)。

## 支持平台

- 抖音
- B站
- YouTube
- 西瓜视频
- 微博
- 快手
- 小红书
- 知乎
- Instagram
- Twitter/X
- Facebook

## 功能特性

- 视频链接解析
- 多清晰度选择
- 音频提取
- 批量下载
- 无水印下载

## 快速开始

### 1. 安装依赖

```bash
# 后端
cd backend
pip install -r requirements.txt

# 前端
cd frontend
npm install
```

### 2. 启动服务

```bash
# 启动后端 (默认端口 8000)
cd backend
uvicorn main:app --reload

# 启动前端 (默认端口 5173)
cd frontend
npm run dev
```

### 3. 访问应用

打开浏览器访问 http://localhost:5173

## API 接口

### 解析视频信息

```
POST /api/video/parse
Content-Type: application/json

{
  "url": "视频链接"
}
```

### 下载视频

```
POST /api/video/download
Content-Type: application/json

{
  "url": "视频链接",
  "title": "视频标题",
  "format_id": "格式ID",
  "audio_only": false
}
```

### 批量下载

```
POST /api/video/batch-download
Content-Type: application/json

{
  "items": [
    {
      "url": "视频链接1",
      "title": "标题1",
      "format_id": "格式ID",
      "audio_only": false
    },
    {
      "url": "视频链接2",
      "title": "标题2",
      "audio_only": true
    }
  ]
}
```

### 获取支持的平台

```
GET /api/video/platforms
```

## 项目结构

```
.
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── requirements.txt     # Python 依赖
│   ├── parser/
│   │   ├── __init__.py
│   │   └── video_parser.py  # 视频解析核心逻辑
│   └── routers/
│       ├── __init__.py
│       └── video.py         # API 路由
└── frontend/
    ├── src/
    │   ├── App.vue          # 主应用
    │   ├── main.js          # 入口文件
    │   ├── api/
    │   │   └── index.js     # API 封装
    │   └── components/
    │       ├── SingleDownload.vue  # 单个下载组件
    │       └── BatchDownload.vue   # 批量下载组件
    └── package.json
```

## 注意事项

1. 需要安装 FFmpeg 用于音频提取
2. 部分平台可能需要登录才能获取高清视频
3. 请遵守各平台的使用条款，仅用于个人学习用途
