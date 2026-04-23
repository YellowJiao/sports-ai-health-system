import json
import os
import pandas as pd


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    step3_path = os.path.join(script_dir, "temp_data", "step3_ai_plans.json")
    name_mapping_path = os.path.join(script_dir, "temp_data", "name_mapping.json")

    with open(step3_path, "r", encoding="utf-8") as f:
        students = json.load(f)

    with open(name_mapping_path, "r", encoding="utf-8") as f:
        name_mapping = json.load(f)

    records = []
    for student in students:
        student_id = student.get("Student_ID", "")
        name = name_mapping.get(student_id, student_id)

        record = {k: v for k, v in student.items() if k != "Student_ID"}
        record["姓名"] = name

        records.append(record)

    df = pd.DataFrame(records)

    core_cols = ['年级', '班级名称', '姓名', '性别', '身高', '体重', 'BMI', 'BMI_等级']
    ai_report_cols = ['素质报告', '家庭作业', '安全提示', '教师补充']

    all_cols = df.columns.tolist()
    first_cols = [col for col in core_cols if col in all_cols]
    last_cols = [col for col in ai_report_cols if col in all_cols]
    middle_cols = [col for col in all_cols if col not in first_cols and col not in last_cols]

    ordered_cols = first_cols + middle_cols + last_cols
    df = df[ordered_cols]

    output_excel = os.path.join(script_dir, "temp_data", "最终备课报告_全量综合诊断.xlsx")
    df.to_excel(output_excel, index=False, engine="openpyxl")
    print(f"已导出 {len(df)} 条记录到 {output_excel}")
    return output_excel


if __name__ == "__main__":
    main()