# Telegram群成员标签机器人

一个用于管理Telegram群成员标签的机器人，支持Web管理界面、数据隔离/互通、授权管理等功能。

## 功能特性

- 🔖 为群成员添加标签
- 🌐 Web管理界面（标签管理、群授权、标签记录查看）
- 🔒 群授权机制（未授权群机器人自动退出）
- 📦 数据隔离/互通可选
- 🎯 多种标注方式（@用户名、转发消息、UID）

## 项目结构

```
Tele_bot/
├── config.py              # 配置文件
├── bot.py                 # Telegram机器人主程序
├── app.py                 # Flask Web管理页面
├── database.py            # 数据库操作
├── requirements.txt       # 依赖包列表
├── data/                  # 数据目录
│   └── bot.db            # SQLite数据库文件
└── templates/             # Web页面模板
    └── index.html
```

## 部署前准备

### 1. 获取Telegram Bot Token

1. 在Telegram中搜索 @BotFather
2. 发送 `/newbot` 命令
3. 按照提示设置机器人名称和用户名
4. 保存获取到的Token

### 2. 获取你的Telegram ID

1. 在Telegram中搜索 @userinfobot
2. 发送任意消息，获取你的ID

### 3. 宝塔面板环境要求

- Python 3.7+
- 已安装宝塔面板

## 宝塔面板部署步骤

### 第一步：上传项目文件

1. 在宝塔面板中创建一个网站目录，例如 `/www/wwwroot/tele_bot`
2. 将所有项目文件上传到该目录

### 第二步：配置环境变量

编辑 `config.py` 文件，修改以下内容：

```python
BOT_TOKEN = '你的机器人Token'
OWNER_ID = 你的Telegram ID
WEB_SECRET_KEY = '自定义一个密钥字符串'
WEB_HOST = '0.0.0.0'
WEB_PORT = 5000
```

### 第三步：安装Python依赖

1. 在宝塔面板中安装「Python项目管理器」插件
2. 创建一个新的Python项目：
   - 项目路径：选择 `/www/wwwroot/tele_bot`
   - Python版本：选择 3.7+
   - 框架：无
   - 点击「确定」创建
3. 在项目的「模块」中，点击「安装模块」，输入以下内容：
   ```
   python-telegram-bot==20.7
   Flask==3.0.0
   ```
   或者直接上传 `requirements.txt` 并安装

### 第四步：启动机器人

#### 方式一：使用Python项目管理器（推荐）

1. 在Python项目管理器中，添加两个守护进程：

**进程1 - Telegram机器人：**
- 名称：telegram_bot
- 启动文件：bot.py
- 端口：无

**进程2 - Web管理界面：**
- 名称：web_admin
- 启动文件：app.py
- 端口：5000

2. 点击「启动」两个进程

#### 方式二：使用宝塔计划任务（备用）

如果Python项目管理器有问题，可以使用计划任务：

1. 在宝塔面板「计划任务」中添加两个「Shell脚本」任务：

**任务1 - 启动机器人：**
- 类型：Shell脚本
- 任务名称：启动Telegram机器人
- 执行周期：N分钟（每1分钟）
- 脚本内容：
```bash
cd /www/wwwroot/tele_bot
if ! pgrep -f "python bot.py" > /dev/null; then
    nohup python bot.py > bot.log 2>&1 &
fi
```

**任务2 - 启动Web管理：**
- 类型：Shell脚本
- 任务名称：启动Web管理
- 执行周期：N分钟（每1分钟）
- 脚本内容：
```bash
cd /www/wwwroot/tele_bot
if ! pgrep -f "python app.py" > /dev/null; then
    nohup python app.py > web.log 2>&1 &
fi
```

### 第五步：配置Web管理界面访问

1. 在宝塔面板「网站」中，添加一个新站点或使用反向代理
2. 如果使用反向代理：
   - 目标URL：`http://127.0.0.1:5000`
   - 发送域名：填写你的域名或服务器IP
3. 访问配置的地址即可进入Web管理界面

## 使用说明

### 机器人命令（私聊机器人）

| 命令 | 说明 |
|------|------|
| `/start` | 开始使用 |
| `/help` | 显示帮助 |
| `/authorize <群ID> <0/1>` | 授权群（0=隔离，1=互通） |
| `/unauthorize <群ID>` | 取消授权群 |
| `/listgroups` | 查看已授权群列表 |

### 群内标注方式

1. **@用户名**：在群内发送 `@用户名`
2. **转发消息**：转发用户的消息到群里
3. **UID**：直接发送用户的数字ID

机器人会回复标签按钮，点击即可标注。

### Web管理界面功能

- 全局标签管理（添加/删除）
- 群授权管理（授权/取消授权、添加群标签）
- 成员标签记录查看（支持按群筛选）

## 获取群ID的方法

1. 将机器人拉入群（授权前会自动退出，但可以先拉一下）
2. 或者使用 @getidsbot 获取群ID

## 注意事项

1. 机器人需要管理员权限才能读取群消息
2. Web管理界面建议设置访问密码或IP限制（宝塔面板可配置）
3. 定期备份 `data/bot.db` 数据库文件
4. 不要将 `config.py` 中的Token和ID泄露给他人

## 常见问题

**Q: 机器人不回复消息？**
A: 确认机器人已被授权、是群管理员、且没有被静音。

**Q: 如何查看日志？**
A: 在项目目录下查看 `bot.log` 和 `web.log` 文件。

**Q: 数据库备份？**
A: 直接复制 `data/bot.db` 文件即可。
