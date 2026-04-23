import json
import requests
import time
import os
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
import exercise_db
import prompts

script_dir = os.path.dirname(os.path.abspath(__file__))
config_path = os.path.join(script_dir, "temp_data", "config.json")

with open(config_path, "r", encoding="utf-8") as f:
    config = json.load(f)

API_KEY = config.get("api_key")
BASE_URL = config.get("base_url")
MODEL = config.get("model")
GENERATION_RULE = config.get("user_rule", "")

if not GENERATION_RULE:
    rule_path = os.path.join(script_dir, "rules", "jump_rule.csv")
    if os.path.exists(rule_path):
        with open(rule_path, "r", encoding="utf-8") as f:
            GENERATION_RULE = f.read()

def strip_json_code_fence(text):
    text = text.strip()
    pattern = r'^```json\s*\n?(.*?)\n?```$'
    match = re.match(pattern, text, re.DOTALL)
    if match:
        return match.group(1)
    pattern = r'^```\s*\n?(.*?)\n?```$'
    match = re.match(pattern, text, re.DOTALL)
    if match:
        return match.group(1)
    return text

def call_llm_api(prompt):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7
    }
    response = requests.post(f"{BASE_URL}/chat/completions", headers=headers, json=payload, timeout=60)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]

def call_llm_with_retry(prompt, max_retries=3):
    for attempt in range(max_retries):
        try:
            raw_response = call_llm_api(prompt)
            cleaned_response = strip_json_code_fence(raw_response)
            return json.loads(cleaned_response)
        except json.JSONDecodeError as e:
            print(f"  [重试 {attempt + 1}/{max_retries}] JSON解析失败: {e}")
            if attempt == max_retries - 1:
                raise
        except Exception as e:
            print(f"  [重试 {attempt + 1}/{max_retries}] API调用失败: {e}")
            if attempt == max_retries - 1:
                raise
        time.sleep(2)
    return None

def process_single_student(student, api_key, base_url, model, user_rule):
    try:
        weakness_tags = prompts.analyze_weakness(student)
    except Exception as e:
        print(f"  [错误] 分析弱项失败: {e}")
        weakness_tags = []

    try:
        hw_materials = exercise_db.get_homework_materials(weakness_tags)
    except Exception as e:
        print(f"  [错误] 获取作业素材失败: {e}")
        hw_materials = []

    try:
        final_prompt = prompts.build_comprehensive_prompt(student, hw_materials, user_rule)
    except Exception as e:
        print(f"  [错误] 构建综合Prompt失败: {e}")
        student["素质报告"] = "生成失败"
        student["家庭作业"] = "生成失败"
        student["安全提示"] = "生成失败"
        student["教师补充"] = "生成失败"
        return student

    try:
        ai_result = call_llm_with_retry(final_prompt, max_retries=3)
        if ai_result:
            student["素质报告"] = ai_result.get("素质报告", "生成失败")
            student["家庭作业"] = ai_result.get("家庭作业", "生成失败")
            student["安全提示"] = ai_result.get("安全提示", "生成失败")
            student["教师补充"] = ai_result.get("教师补充", "生成失败")
        else:
            raise ValueError("AI返回为空")
    except Exception as e:
        print(f"  [错误] AI生成失败: {e}")
        student["素质报告"] = "生成失败"
        student["家庭作业"] = "生成失败"
        student["安全提示"] = "生成失败"
        student["教师补充"] = "生成失败"

    return student

def main():
    print("=" * 60)
    print("全量数据大模型诊断引擎启动 (多线程模式, 最大并发: 5)")
    print("=" * 60)

    step2_path = os.path.join(script_dir, "temp_data", "step2_grouped.json")
    with open(step2_path, "r", encoding="utf-8") as f:
        students = json.load(f)

    print(f"共读取 {len(students)} 名学生")
    print("-" * 60)

    processed_students = []
    total = len(students)

    with ThreadPoolExecutor(max_workers=5) as executor:
        future_to_student = {
            executor.submit(process_single_student, student, API_KEY, BASE_URL, MODEL, GENERATION_RULE): student
            for student in students
        }

        for future in as_completed(future_to_student):
            student = future_to_student[future]
            try:
                result = future.result()
                processed_students.append(result)
                if result.get("素质报告") == "生成失败":
                    print(f"[失败] {student.get('姓名', student.get('Student_ID', '未知'))} 处理完毕")
                else:
                    print(f"[成功] {student.get('姓名', student.get('Student_ID', '未知'))} 处理完毕")
            except Exception as e:
                print(f"[失败] {student.get('姓名', student.get('Student_ID', '未知'))} 处理完毕 (异常: {e})")
                student["素质报告"] = "生成失败"
                student["家庭作业"] = "生成失败"
                student["安全提示"] = "生成失败"
                student["教师补充"] = "生成失败"
                processed_students.append(student)

    output_path = os.path.join(script_dir, "temp_data", "step3_ai_plans.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(processed_students, f, ensure_ascii=False, indent=2)

    success_count = sum(1 for r in processed_students if r.get("素质报告") != "生成失败")
    print("-" * 60)
    print(f"处理完成! 共 {len(processed_students)} 名学生, 成功 {success_count} 名, 失败 {len(processed_students) - success_count} 名")
    print(f"结果已保存至: {output_path}")
    print("=" * 60)

if __name__ == "__main__":
    main()