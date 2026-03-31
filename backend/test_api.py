import requests
import json
import time

BASE_URL = "http://127.0.0.1:8003"
unique_suffix = str(int(time.time()))

print("=" * 60)
print("           自媒体评论分析系统 - API 测试报告")
print("=" * 60)
print()

results = []

# 1. 注册
print("[TEST 1] 用户注册")
try:
    resp = requests.post(f"{BASE_URL}/api/auth/register", json={
        "username": f"testuser{unique_suffix}",
        "password": "test123"
    })
    if resp.status_code == 201:
        user_id = resp.json()["id"]
        print(f"   PASS - 用户ID: {user_id}")
        results.append(("用户注册", "PASS", f"用户ID: {user_id}"))
    else:
        print(f"   FAIL - {resp.status_code}: {resp.text}")
        results.append(("用户注册", "FAIL", resp.text))
except Exception as e:
    print(f"   ERROR - {e}")
    results.append(("用户注册", "ERROR", str(e)))

# 2. 登录
print()
print("[TEST 2] 用户登录")
try:
    resp = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": f"testuser{unique_suffix}",
        "password": "test123"
    })
    if resp.status_code == 200:
        token = resp.json()["access_token"]
        print(f"   PASS - Token: {token[:30]}...")
        results.append(("用户登录", "PASS", "Token获取成功"))
    else:
        print(f"   FAIL - {resp.status_code}: {resp.text}")
        results.append(("用户登录", "FAIL", resp.text))
        token = None
except Exception as e:
    print(f"   ERROR - {e}")
    results.append(("用户登录", "ERROR", str(e)))
    token = None

if not token:
    print("\nWARNING: 无法获取Token，跳过需要认证的测试")
else:
    headers = {"Authorization": f"Bearer {token}"}

    # 3. 获取用户信息
    print()
    print("[TEST 3] 获取当前用户信息")
    try:
        resp = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
        if resp.status_code == 200:
            user = resp.json()
            print(f"   PASS - 用户名: {user['username']}, ID: {user['id']}")
            results.append(("获取用户信息", "PASS", f"用户: {user['username']}"))
        else:
            print(f"   FAIL - {resp.status_code}: {resp.text}")
            results.append(("获取用户信息", "FAIL", resp.text))
    except Exception as e:
        print(f"   ERROR - {e}")
        results.append(("获取用户信息", "ERROR", str(e)))

    # 4. 获取任务列表
    print()
    print("[TEST 4] 获取任务列表")
    try:
        resp = requests.get(f"{BASE_URL}/api/tasks", headers=headers)
        if resp.status_code == 200:
            tasks = resp.json()
            print(f"   PASS - 任务数量: {len(tasks)}")
            results.append(("获取任务列表", "PASS", f"共 {len(tasks)} 个任务"))
        else:
            print(f"   FAIL - {resp.status_code}: {resp.text}")
            results.append(("获取任务列表", "FAIL", resp.text))
    except Exception as e:
        print(f"   ERROR - {e}")
        results.append(("获取任务列表", "ERROR", str(e)))

    # 5. 创建任务
    print()
    print("[TEST 5] 创建任务")
    try:
        resp = requests.post(f"{BASE_URL}/api/tasks", headers=headers, json={
            "task_name": "美妆产品测评",
            "search_session_id": "session_beauty_001"
        })
        if resp.status_code == 201:
            task = resp.json()
            task_id = task["id"]
            print(f"   PASS - 任务ID: {task_id}, 名称: {task['task_name']}")
            results.append(("创建任务", "PASS", f"任务ID: {task_id}"))
        else:
            print(f"   FAIL - {resp.status_code}: {resp.text}")
            results.append(("创建任务", "FAIL", resp.text))
            task_id = None
    except Exception as e:
        print(f"   ERROR - {e}")
        results.append(("创建任务", "ERROR", str(e)))
        task_id = None

    # 6. 获取任务详情
    if task_id:
        print()
        print("[TEST 6] 获取任务详情")
        try:
            resp = requests.get(f"{BASE_URL}/api/tasks/{task_id}", headers=headers)
            if resp.status_code == 200:
                task = resp.json()
                print(f"   PASS - 状态: {task['status']}, 总数: {task['total_count']}")
                results.append(("获取任务详情", "PASS", f"状态: {task['status']}"))
            else:
                print(f"   FAIL - {resp.status_code}: {resp.text}")
                results.append(("获取任务详情", "FAIL", resp.text))
        except Exception as e:
            print(f"   ERROR - {e}")
            results.append(("获取任务详情", "ERROR", str(e)))

        # 7. 获取任务统计
        print()
        print("[TEST 7] 获取任务统计")
        try:
            resp = requests.get(f"{BASE_URL}/api/tasks/{task_id}/stats", headers=headers)
            if resp.status_code == 200:
                stats = resp.json()
                print(f"   PASS - 总数:{stats['total_count']}, 好评:{stats['positive_count']}")
                results.append(("获取任务统计", "PASS", f"总评论数: {stats['total_count']}"))
            else:
                print(f"   FAIL - {resp.status_code}: {resp.text}")
                results.append(("获取任务统计", "FAIL", resp.text))
        except Exception as e:
            print(f"   ERROR - {e}")
            results.append(("获取任务统计", "ERROR", str(e)))

        # 8. 获取关键词
        print()
        print("[TEST 8] 获取任务关键词")
        try:
            resp = requests.get(f"{BASE_URL}/api/tasks/{task_id}/keywords", headers=headers)
            if resp.status_code == 200:
                keywords = resp.json()["keywords"]
                print(f"   PASS - 关键词数量: {len(keywords)}")
                results.append(("获取关键词", "PASS", f"{len(keywords)} 个关键词"))
            else:
                print(f"   FAIL - {resp.status_code}: {resp.text}")
                results.append(("获取关键词", "FAIL", resp.text))
        except Exception as e:
            print(f"   ERROR - {e}")
            results.append(("获取关键词", "ERROR", str(e)))

        # 9. 获取评论列表
        print()
        print("[TEST 9] 获取评论列表")
        try:
            resp = requests.get(f"{BASE_URL}/api/tasks/{task_id}/comments", headers=headers)
            if resp.status_code == 200:
                comments = resp.json()
                print(f"   PASS - 评论总数: {comments['total']}, 本次: {len(comments['items'])}")
                results.append(("获取评论列表", "PASS", f"总评论: {comments['total']}"))
            else:
                print(f"   FAIL - {resp.status_code}: {resp.text}")
                results.append(("获取评论列表", "FAIL", resp.text))
        except Exception as e:
            print(f"   ERROR - {e}")
            results.append(("获取评论列表", "ERROR", str(e)))

    # 10. 获取设置
    print()
    print("[TEST 10] 获取用户设置")
    try:
        resp = requests.get(f"{BASE_URL}/api/settings", headers=headers)
        if resp.status_code == 200:
            settings = resp.json()
            print(f"   PASS - 模型: {settings['llm_model']}, 情感分析: {settings['enable_sentiment']}")
            results.append(("获取用户设置", "PASS", f"模型: {settings['llm_model']}"))
        else:
            print(f"   FAIL - {resp.status_code}: {resp.text}")
            results.append(("获取用户设置", "FAIL", resp.text))
    except Exception as e:
        print(f"   ERROR - {e}")
        results.append(("获取用户设置", "ERROR", str(e)))

    # 11. 更新设置
    print()
    print("[TEST 11] 更新用户设置")
    try:
        resp = requests.put(f"{BASE_URL}/api/settings", headers=headers, json={
            "llm_model": "gpt-4",
            "enable_sentiment": True
        })
        if resp.status_code == 200:
            settings = resp.json()
            print(f"   PASS - 更新后模型: {settings['llm_model']}")
            results.append(("更新用户设置", "PASS", f"更新为: {settings['llm_model']}"))
        else:
            print(f"   FAIL - {resp.status_code}: {resp.text}")
            results.append(("更新用户设置", "FAIL", resp.text))
    except Exception as e:
        print(f"   ERROR - {e}")
        results.append(("更新用户设置", "ERROR", str(e)))

    # 12. 登出
    print()
    print("[TEST 12] 用户登出")
    try:
        resp = requests.post(f"{BASE_URL}/api/auth/logout", headers=headers)
        if resp.status_code == 200:
            print(f"   PASS - {resp.json()['message']}")
            results.append(("用户登出", "PASS", resp.json()['message']))
        else:
            print(f"   FAIL - {resp.status_code}: {resp.text}")
            results.append(("用户登出", "FAIL", resp.text))
    except Exception as e:
        print(f"   ERROR - {e}")
        results.append(("用户登出", "ERROR", str(e)))

# 统计
print()
print("=" * 60)
print("                      测试汇总")
print("=" * 60)

passed = sum(1 for r in results if "PASS" in r[1])
failed = sum(1 for r in results if "FAIL" in r[1] or "ERROR" in r[1])

print(f"总测试数: {len(results)}")
print(f"通过: {passed}")
print(f"失败: {failed}")
print(f"成功率: {passed/len(results)*100:.1f}%")
print()

print("-" * 60)
print(f"{'测试项':<20} {'状态':<10} {'详情'}")
print("-" * 60)
for name, status, detail in results:
    print(f"{name:<20} {status:<10} {detail}")
print("-" * 60)
