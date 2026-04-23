def analyze_weakness(student_data):
    weakness_tags = set()

    for item, rating in student_data.items():
        if item in ["1000米跑", "800米跑"]:
            if rating in ["及格", "不及格"]:
                weakness_tags.add("心肺耐力")
        elif item in ["立定跳远", "50米跑"]:
            if rating in ["及格", "不及格"]:
                weakness_tags.add("下肢力量与爆发")
        elif item in ["引体向上", "一分钟仰卧起坐"]:
            if rating in ["及格", "不及格"]:
                weakness_tags.add("核心与上肢力量")
        elif item == "坐位体前屈":
            if rating in ["及格", "不及格"]:
                weakness_tags.add("柔韧性")
        elif item == "BMI":
            if rating in ["超重", "肥胖"]:
                weakness_tags.add("体重管理")

    if not weakness_tags:
        weakness_tags.add("核心与下肢爆发力")

    return list(weakness_tags)


def filter_none_and_rating(student_data):
    filtered_items = []
    exclude_keys = ["grade", "gender", "年级", "性别"]

    for key, value in student_data.items():
        if value is None or value == "" or key in exclude_keys:
            continue
        if "_评级" not in key:
            rating_key = f"{key}_评级"
            rating = student_data.get(rating_key, "")
            if rating:
                filtered_items.append(f"{key}: {value}({rating})")
            else:
                filtered_items.append(f"{key}: {value}")
    return "；".join(filtered_items)


def build_comprehensive_prompt(student_data, hw_materials, user_rule):
    grade = student_data.get("grade") or student_data.get("年级", "未知")
    gender = student_data.get("gender") or student_data.get("性别", "未知")
    weakness_tags = analyze_weakness(student_data)
    weak_tags_str = "、".join(weakness_tags) if weakness_tags else "暂无明显薄弱项"
    data_snapshot = filter_none_and_rating(student_data)
    hw_materials_str = "、".join(hw_materials) if hw_materials else "暂无可用素材"

    invalid_user_rule = not user_rule or user_rule.strip() in ["", "无", "预设", "不适用", "null", "None"]

    if invalid_user_rule:
        teacher_section = ""
        teacher_supplement_instruction = "结合该生的体能现状，以主教练的口吻生成一句极简的个性化鼓励与期许。"
        teacher_supplement_output = "极简的个性化鼓励与期许（不超过20字）"
    else:
        teacher_section = f"""[教师特殊指令]
{user_rule}"""
        teacher_supplement_output = f"严格落实【教师特殊指令】：{user_rule}。如果教师特殊指令存在医学或安全冲突，内容首句先用【安全预警：...】点出风险，然后再继续执行。"

    prompt = f"""你是国家级中学生体能诊断专家。请根据以下机体数据扫描报告，输出四段式 JSON。

[学生综合档案]
年级/性别：{grade} {gender}
薄弱素质项扫描：{weak_tags_str}
（附全量数据快照：{data_snapshot}）

{teacher_section}

[可用的 10 分钟家庭作业素材]
{hw_materials_str}

[输出任务与严格 JSON 格式]
绝对禁止输出 Markdown 标记。必须包含以下四个键：
{{
"素质报告": "综合该生各项数据，用一句话总结其当前的木桶短板与体能现状。",
"家庭作业": "针对其核心薄弱项，从[素材]中挑选动作，严格设计一个仅需 10 分钟、适合室内完成的具体微训练计划（明确动作、组次、时间占比）。",
"安全提示": "针对上述挑选的动作和该生的身体状态，给出精炼的伤病预防警告。",
"教师补充": "{teacher_supplement_output}"
}}

请直接给出完整的 JSON："""

    return prompt