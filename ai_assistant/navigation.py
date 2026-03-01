PAGE_NAVIGATION = {
    "学生": {
        "首页": {
            "url": "/student/dashboard/",
            "description": "学生个人仪表盘，展示学习进度和最近记录",
            "actions": ["点击页面右上角头像，选择首页或直接访问 /student/dashboard/"]
        },
        "编程语言选择": {
            "url": "/languages/",
            "description": "选择要学习的编程语言（Python/Java/C++）",
            "actions": ["从首页点击编程语言卡片", "或直接访问 /languages/"]
        },
        "知识点列表": {
            "url": "/languages/{language_id}/",
            "description": "查看某个语言的所有知识点",
            "actions": ["从编程语言选择页点击语言卡片"]
        },
        "知识点详情": {
            "url": "/points/{point_id}/",
            "description": "学习具体知识点的内容",
            "actions": ["从知识点列表页点击知识点标题"]
        },
        "题目列表": {
            "url": "/coding/questions/",
            "description": "查看所有编程练习题",
            "actions": ["从知识点列表页点击练习题入口", "或直接访问 /coding/questions/"]
        },
        "代码编辑页面": {
            "url": "/coding/question/{question_id}/",
            "description": "在线编写和提交代码",
            "actions": ["从题目列表页点击题目进入"]
        },
        "我的班级": {
            "url": "/my-classes/",
            "description": "查看已加入的班级",
            "actions": ["从首页导航进入", "或直接访问 /my-classes/"]
        },
        "加入班级": {
            "url": "/join-class/",
            "description": "搜索并加入新班级",
            "actions": ["从我的班级页点击加入班级按钮"]
        },
        "作业列表": {
            "url": "/my-assignments/",
            "description": "查看所有作业",
            "actions": ["从首页点击作业入口", "或直接访问 /my-assignments/"]
        },
        "作业详情": {
            "url": "/assignments/{assignment_id}/",
            "description": "查看作业详情并完成作业",
            "actions": ["从作业列表页点击作业标题"]
        },
        "个人资料": {
            "url": "/profile/",
            "description": "查看和编辑个人资料",
            "actions": ["点击页面右上角头像，选择个人资料"]
        },
        "登录": {
            "url": "/accounts/login/",
            "description": "用户登录页面",
            "actions": ["从首页点击登录按钮"]
        },
        "注册": {
            "url": "/accounts/register/",
            "description": "新用户注册页面",
            "actions": ["从登录页点击注册链接"]
        }
    },
    "教师": {
        "教师仪表盘": {
            "url": "/teaching/dashboard/",
            "description": "教师首页，展示班级统计和作业统计",
            "actions": ["登录后自动跳转", "或直接访问 /teaching/dashboard/"]
        },
        "班级管理": {
            "url": "/teaching/classes/",
            "description": "管理所有班级",
            "actions": ["从教师仪表盘点击班级管理"]
        },
        "创建班级": {
            "url": "/teaching/classes/create/",
            "description": "创建新班级",
            "actions": ["从班级管理页点击创建班级按钮"]
        },
        "班级详情": {
            "url": "/teaching/classes/{class_id}/",
            "description": "查看班级详细信息和学生列表",
            "actions": ["从班级管理页点击班级名称"]
        },
        "班级统计": {
            "url": "/teaching/classes/{class_id}/statistics/",
            "description": "查看班级学习统计数据",
            "actions": ["从班级详情页点击统计按钮"]
        },
        "作业管理": {
            "url": "/teaching/assignments/",
            "description": "管理所有作业",
            "actions": ["从教师仪表盘点击作业管理"]
        },
        "发布作业": {
            "url": "/teaching/assignments/create/",
            "description": "创建新作业",
            "actions": ["从作业管理页点击创建作业按钮"]
        },
        "作业批改": {
            "url": "/teaching/assignments/{assignment_id}/submissions/",
            "description": "查看学生作业提交情况",
            "actions": ["从作业管理页点击提交详情按钮"]
        },
        "个人资料": {
            "url": "/profile/",
            "description": "查看和编辑个人资料",
            "actions": ["点击页面右上角头像，选择个人资料"]
        }
    },
    "通用": {
        "首页": {
            "url": "/",
            "description": "平台首页，未登录时显示",
            "actions": ["点击页面左上角logo"]
        },
        "个人资料": {
            "url": "/profile/",
            "description": "查看和编辑个人资料",
            "actions": ["点击页面右上角头像，选择个人资料"]
        },
        "退出登录": {
            "url": "/accounts/logout/",
            "description": "退出当前账户",
            "actions": ["点击页面右上角头像，选择退出登录"]
        }
    }
}

NAVIGATION_KEYWORDS = {
    "首页": ["首页", "主页", "dashboard", "仪表盘", "开始", "主页"],
    "编程语言": ["编程语言", "语言选择", "python", "java", "c++", "选择语言"],
    "知识点": ["知识点", "学习", "教程", "内容", "概念", "讲解"],
    "题目": ["题目", "练习", "刷题", "编程题", "代码题", "作业题"],
    "代码编辑": ["写代码", "编辑代码", "coding", "代码", "提交代码"],
    "班级": ["班级", "加入班级", "我的班级", "class"],
    "作业": ["作业", "assignment", "布置作业", "做作业"],
    "教师端": ["教师", "教学", "管理班级", "批改作业"],
    "登录": ["登录", "login", "登陆", "sign in"],
    "注册": ["注册", "register", "signup", "sign up"],
    "个人资料": ["资料", "个人信息", "profile", "设置"],
}

def get_navigation_help(user_intent, user_role="学生"):
    """根据用户意图返回导航帮助"""
    import re
    
    intent_lower = user_intent.lower()
    
    for page_name, keywords in NAVIGATION_KEYWORDS.items():
        for keyword in keywords:
            if keyword.lower() in intent_lower:
                for page_title, page_info in PAGE_NAVIGATION.get(user_role, {}).items():
                    if page_name in page_title or keyword in page_title:
                        return {
                            "page": page_title,
                            "url": page_info["url"],
                            "description": page_info["description"],
                            "actions": page_info["actions"]
                        }
    
    for page_title, page_info in PAGE_NAVIGATION.get(user_role, {}).items():
        if page_title in user_intent or user_intent in page_title:
            return {
                "page": page_title,
                "url": page_info["url"],
                "description": page_info["description"],
                "actions": page_info["actions"]
            }
    
    return None

def format_navigation_response(nav_info):
    """格式化导航响应"""
    if not nav_info:
        return None
    
    response = f"📍 前往【{nav_info['page']}】\n\n"
    response += f"📝 页面说明：{nav_info['description']}\n\n"
    response += "🧭 操作步骤：\n"
    for i, action in enumerate(nav_info["actions"], 1):
        response += f"{i}. {action}\n"
    
    if nav_info["url"].startswith("http"):
        response += f"\n🔗 直接访问：{nav_info['url']}"
    else:
        response += f"\n🔗 完整路径：{nav_info['url']}"
    
    return response

def get_all_pages_by_role(role):
    """获取某个角色的所有页面"""
    pages = []
    for page_title, page_info in PAGE_NAVIGATION.get(role, {}).items():
        pages.append({
            "title": page_title,
            "url": page_info["url"],
            "description": page_info["description"]
        })
    return pages

def search_pages(keyword, role="学生"):
    """搜索页面"""
    results = []
    for page_title, page_info in PAGE_NAVIGATION.get(role, {}).items():
        if (keyword in page_title or 
            keyword in page_info["description"] or
            any(keyword in action for action in page_info["actions"])):
            results.append({
                "title": page_title,
                "url": page_info["url"],
                "description": page_info["description"]
            })
    return results
