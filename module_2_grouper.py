import json
import os
import glob

INVERTED_ITEMS = ["50米跑", "800米跑", "1000米跑"]

def parse_time_to_minutes(time_str):
    if ":" in time_str:
        try:
            parts = time_str.split(":")
            minutes = float(parts[0])
            seconds = float(parts[1])
            return minutes + seconds / 60.0
        except (ValueError, IndexError):
            return None
    try:
        return float(time_str)
    except ValueError:
        return None

def parse_bmi_range(range_str):
    range_str = range_str.strip()
    if range_str.startswith("≤"):
        try:
            upper = float(range_str[1:])
            return (None, upper, "le")
        except ValueError:
            return None
    elif range_str.startswith("≥"):
        try:
            lower = float(range_str[1:])
            return (lower, None, "ge")
        except ValueError:
            return None
    elif "~" in range_str:
        try:
            parts = range_str.split("~")
            lower = float(parts[0])
            upper = float(parts[1])
            return (lower, upper, "range")
        except ValueError:
            return None
    else:
        try:
            val = float(range_str)
            return (val, val, "exact")
        except ValueError:
            return None

def parse_threshold_with_type(threshold_str):
    threshold_str = threshold_str.strip()
    if threshold_str.startswith("≤"):
        try:
            return (float(threshold_str[1:]), "le")
        except ValueError:
            return None
    elif threshold_str.startswith("≥"):
        try:
            return (float(threshold_str[1:]), "ge")
        except ValueError:
            return None
    elif "~" in threshold_str:
        try:
            parts = threshold_str.split("~")
            return ((float(parts[0]), float(parts[1])), "range")
        except ValueError:
            return None
    else:
        try:
            return (float(threshold_str), "exact")
        except ValueError:
            return None

def load_rules_from_csv(csv_path):
    rules = {}
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        if not lines or len(lines) < 2:
            print(f"[警告] CSV文件为空或仅有一行表头: {csv_path}")
            return rules

        header = lines[0].strip().split(",")
        expected_header = ["年级", "性别", "等级", "得分", "成绩"]
        if header[:4] != expected_header[:4]:
            print(f"[警告] CSV文件表头格式不符合预期: {csv_path}, 表头: {header}")
            return rules

        is_bmi = os.path.splitext(os.path.basename(csv_path))[0].strip() == "BMI"

        for line in lines[1:]:
            parts = line.strip().split(",")
            if len(parts) < 5:
                continue
            try:
                grade = parts[0]
                gender = parts[1]
                level = parts[2]
                score = int(parts[3])
                threshold_str = parts[4]

                if is_bmi:
                    parsed = parse_bmi_range(threshold_str)
                    if parsed is None:
                        print(f"[警告] 无法解析BMI范围值: {threshold_str}, 行: {line.strip()}")
                        continue
                    threshold = parsed
                    threshold_type = "bmi"
                else:
                    parsed = parse_threshold_with_type(threshold_str)
                    if parsed is None:
                        print(f"[警告] 无法解析成绩值: {threshold_str}, 行: {line.strip()}")
                        continue
                    threshold, threshold_type = parsed

                key = (grade, gender)
                if key not in rules:
                    rules[key] = []
                rules[key].append((score, level, threshold, threshold_type))
            except (ValueError, IndexError) as e:
                print(f"[警告] 解析CSV行失败: {line.strip()}, 错误: {e}")
                continue

        for key in rules:
            if rules[key]:
                first_item = rules[key][0]
                if len(first_item) >= 4 and first_item[3] == "bmi":
                    rules[key].sort(key=lambda x: x[2][0] if x[2][0] is not None else float('-inf'))
                else:
                    rules[key].sort(key=lambda x: x[2] if isinstance(x[2], (int, float)) else (x[2][0] if isinstance(x[2], tuple) else float('-inf')))

    except FileNotFoundError:
        print(f"[错误] 找不到CSV文件: {csv_path}")
    except Exception as e:
        print(f"[错误] 读取CSV文件时发生异常: {csv_path}, 错误: {e}")

    return rules

def load_all_rules(rules_dir):
    all_rules = {}
    csv_files = glob.glob(os.path.join(rules_dir, "*.csv"))

    if not csv_files:
        print(f"[错误] 在 {rules_dir} 中未找到任何CSV规则文件")
        return all_rules

    print(f"[信息] 找到 {len(csv_files)} 个CSV规则文件:")
    for csv_path in csv_files:
        base_name = os.path.splitext(os.path.basename(csv_path))[0]
        item_name = base_name.strip()
        rules = load_rules_from_csv(csv_path)
        if rules:
            all_rules[item_name] = rules
            print(f"  - {item_name}: 已加载 {len(rules)} 个(年级,性别)组合")
        else:
            print(f"  - {item_name}: 加载失败或规则为空")

    return all_rules

def evaluate_score(item_name, grade, gender, score, rules):
    if score is None:
        return None, None

    if isinstance(score, float) and (score != score or score == float('inf') or score == float('-inf')):
        return None, None

    if item_name not in rules:
        return None, None

    item_rules = rules[item_name]
    key = (grade, gender)
    if key not in item_rules:
        return None, None

    rule_list = item_rules[key]
    if not rule_list:
        return None, None

    if item_name == "BMI":
        for score_val, level, threshold, threshold_type in rule_list:
            lower, upper, bmi_type = threshold
            if bmi_type == "range":
                if lower <= score <= upper:
                    return score_val, level
            elif bmi_type == "le":
                if score <= upper:
                    return score_val, level
            elif bmi_type == "ge":
                if score >= lower:
                    return score_val, level
            elif bmi_type == "exact":
                if score == lower:
                    return score_val, level
        return None, None

    is_inverted = item_name in INVERTED_ITEMS

    if is_inverted:
        for score_val, level, threshold, threshold_type in rule_list:
            if threshold_type == "le":
                if score <= threshold:
                    return score_val, level
            elif threshold_type == "ge":
                if score <= threshold:
                    return score_val, level
            elif threshold_type == "exact":
                if score <= threshold:
                    return score_val, level
        return 0, "不及格"
    else:
        first_rule = rule_list[0]
        min_threshold = first_rule[2] if isinstance(first_rule[2], (int, float)) else first_rule[2][0]

        for score_val, level, threshold, threshold_type in reversed(rule_list):
            if threshold_type == "ge":
                if score >= threshold:
                    return score_val, level
            elif threshold_type == "le":
                if score >= threshold:
                    return score_val, level
            elif threshold_type == "exact":
                if score >= threshold:
                    return score_val, level

        if score < min_threshold:
            return rule_list[0][0], rule_list[0][1]
        return rule_list[-1][0], rule_list[-1][1]

def normalize_item_name(name):
    return name.strip()

def match_rule_key(student_keys, rule_keys):
    matched_rules = {}
    for rule_key in rule_keys:
        rule_key_normalized = normalize_item_name(rule_key)
        if rule_key_normalized in student_keys:
            matched_rules[rule_key_normalized] = rule_keys[rule_key]
    return matched_rules

def process_student_data(input_file, rules_dir, output_file):
    if not os.path.exists(input_file):
        print(f"[错误] 输入文件不存在: {input_file}")
        return

    print(f"[信息] 正在加载规则库: {rules_dir}")
    all_rules = load_all_rules(rules_dir)

    if not all_rules:
        print(f"[错误] 规则库为空，无法进行成绩评定")
        return

    print(f"[信息] 成功加载 {len(all_rules)} 个项目的规则")
    print()

    with open(input_file, "r", encoding="utf-8") as f:
        students = json.load(f)

    print(f"[信息] 开始处理 {len(students)} 名学生...")

    processed_count = 0
    warning_count = 0

    for student in students:
        grade = student.get("年级")
        gender = student.get("性别")

        if not grade or not gender:
            print(f"[警告] 学生缺少年级或性别信息: {student.get('Student_ID', '未知ID')}")
            warning_count += 1
            continue

        student_keys = set(normalize_item_name(k) for k in student.keys())
        student_warnings = []

        for item_name in all_rules.keys():
            if item_name in student_keys:
                score = student.get(item_name)
                if score is not None:
                    result_score, result_level = evaluate_score(item_name, grade, gender, score, all_rules)

                    if result_score is not None:
                        student[f"{item_name}_得分"] = result_score
                        student[f"{item_name}_等级"] = result_level
                        processed_count += 1
                    else:
                        key = (grade, gender)
                        item_rules = all_rules[item_name]
                        if key not in item_rules:
                            student_warnings.append(f"{item_name}(找不到年级性别组合: {grade}-{gender})")
                        else:
                            student_warnings.append(f"{item_name}(成绩评定失败)")

        if student_warnings:
            print(f"[警告] 学生 {student.get('Student_ID', '未知ID')} 部分项目评定失败: {', '.join(student_warnings)}")
            warning_count += 1

    print()
    print(f"[信息] 处理完成: 共处理 {processed_count} 条成绩记录")
    if warning_count > 0:
        print(f"[警告] 共有 {warning_count} 条警告信息")

    output_dir = os.path.dirname(output_file)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"[信息] 创建输出目录: {output_dir}")

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(students, f, ensure_ascii=False, indent=2)

    print(f"[信息] 结果已保存至: {output_file}")

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    input_path = os.path.join(script_dir, "temp_data", "step1_cleaned.json")
    rules_dir = os.path.join(script_dir, "rules")
    output_path = os.path.join(script_dir, "temp_data", "step2_grouped.json")

    print("=" * 60)
    print("体育成绩动态规则评定系统")
    print("=" * 60)
    print(f"[信息] 输入文件: {input_path}")
    print(f"[信息] 规则目录: {rules_dir}")
    print(f"[信息] 输出文件: {output_path}")
    print(f"[信息] 逆向指标项目: {INVERTED_ITEMS}")
    print("=" * 60)
    print()

    process_student_data(input_path, rules_dir, output_path)

    print()
    print("=" * 60)
    print("处理完成")
    print("=" * 60)

if __name__ == "__main__":
    main()