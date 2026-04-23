import os
import re
import pandas as pd
import uuid
import json


def parse_time_to_seconds(val):
    if val is None or (isinstance(val, str) and val.strip() == ''):
        return None

    if isinstance(val, (int, float)):
        if pd.isna(val):
            return None
        num = float(val)
        if num >= 60:
            return num
        if 0 <= num < 60:
            parts = str(num).split('.')
            minutes = int(parts[0])
            if len(parts) > 1:
                seconds = round(float('0.' + parts[1]) * 60, 1)
            else:
                seconds = 0
            return minutes * 60 + seconds
        return num

    val_str = str(val).strip()

    if val_str == '' or val_str.lower() == 'nan':
        return None

    if re.match(r'^-?\d+$', val_str):
        return float(val_str)

    patterns = [
        r'^(\d+)分(\d+(?:\.\d+)?)秒?$',
        r'^(\d+):(\d+(?:\.\d+)?)$',
        r"^(\d+)['\u2018\u2019](\d+(?:\.\d+)?)$",
    ]

    for pattern in patterns:
        match = re.match(pattern, val_str)
        if match:
            minutes = int(match.group(1))
            seconds = float(match.group(2))
            return minutes * 60 + seconds

    if re.match(r"^-?\d+['\u2018\u2019]?\d+(?:\.\d+)?$", val_str):
        num = float(val_str)
        if num >= 60:
            return num
        if 0 <= num < 60:
            parts = val_str.split('.')
            minutes = int(parts[0])
            if len(parts) > 1:
                seconds = round(float('0.' + parts[1]) * 60, 1)
            else:
                seconds = 0
            return minutes * 60 + seconds
        return num

    try:
        return float(val_str)
    except ValueError:
        return None


def parse_50m_time(val):
    if val is None or (isinstance(val, str) and val.strip() == ''):
        return None

    if isinstance(val, (int, float)):
        if pd.isna(val):
            return None
        return float(val)

    val_str = str(val).strip()

    if val_str == '' or val_str.lower() == 'nan':
        return None

    match = re.search(r'(-?\d+(?:\.\d+)?)', val_str)
    if match:
        return float(match.group(1))

    return None


def clean_numeric_field(val):
    if val is None or (isinstance(val, str) and val.strip() == ''):
        return None

    if isinstance(val, (int, float)):
        if pd.isna(val):
            return None
        return float(val)

    val_str = str(val).strip()

    if val_str == '' or val_str.lower() == 'nan':
        return None

    try:
        return float(val_str)
    except ValueError:
        return None


def load_data(file_path: str) -> pd.DataFrame:
    df = pd.read_excel(file_path)
    return df


def generate_student_ids(df: pd.DataFrame) -> pd.DataFrame:
    df['Student_ID'] = [str(uuid.uuid4()) for _ in range(len(df))]
    return df


def create_name_mapping(df: pd.DataFrame) -> dict:
    name_mapping = {
        row['Student_ID']: row['姓名']
        for _, row in df.iterrows()
    }
    return name_mapping


def remove_name_column(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop(columns=['姓名'])
    return df


def clean_row(row: dict, gender: str) -> dict:
    cleaned = {}

    for key, value in row.items():
        if key == 'Student_ID':
            cleaned[key] = value
            continue

        if pd.isna(value) or value == '' or (isinstance(value, str) and value.strip() == ''):
            cleaned[key] = None
            continue

        cleaned[key] = value

    if gender == '男':
        cleaned['800米跑'] = None
        cleaned['一分钟仰卧起坐'] = None
    elif gender == '女':
        cleaned['1000米跑'] = None
        cleaned['引体向上'] = None

    if '50米跑' in cleaned and cleaned['50米跑'] is not None:
        cleaned['50米跑'] = parse_50m_time(cleaned['50米跑'])

    if '800米跑' in cleaned and cleaned['800米跑'] is not None:
        cleaned['800米跑'] = parse_time_to_seconds(cleaned['800米跑'])

    if '1000米跑' in cleaned and cleaned['1000米跑'] is not None:
        cleaned['1000米跑'] = parse_time_to_seconds(cleaned['1000米跑'])

    numeric_fields = ['身高', '体重', '肺活量', '立定跳远', '坐位体前屈', '一分钟仰卧起坐', '引体向上']
    for field in numeric_fields:
        if field in cleaned:
            cleaned[field] = clean_numeric_field(cleaned[field])

    height = cleaned.get('身高')
    weight = cleaned.get('体重')
    if height is not None and weight is not None and height > 0 and weight > 0:
        try:
            bmi = weight / ((height / 100) ** 2)
            cleaned['BMI'] = round(bmi, 1)
        except ZeroDivisionError:
            cleaned['BMI'] = None

    return cleaned


def process_data(df: pd.DataFrame) -> list:
    records = []
    for _, row in df.iterrows():
        record = row.to_dict()
        gender = record.get('性别', '男')
        cleaned_record = clean_row(record, gender)
        records.append(cleaned_record)
    return records


def save_name_mapping(mapping: dict, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)


def save_cleaned_data(records: list, output_path: str) -> None:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    input_file = os.path.join(script_dir, 'temp_data', 'raw_data.xlsx')
    name_mapping_file = os.path.join(script_dir, 'temp_data', 'name_mapping.json')
    cleaned_data_file = os.path.join(script_dir, 'temp_data', 'step1_cleaned.json')

    df = load_data(input_file)

    df = generate_student_ids(df)

    name_mapping = create_name_mapping(df)
    save_name_mapping(name_mapping, name_mapping_file)

    df = remove_name_column(df)

    records = process_data(df)

    save_cleaned_data(records, cleaned_data_file)

    print(f"Name mapping saved to: {name_mapping_file}")
    print(f"Cleaned data saved to: {cleaned_data_file}")
    print(f"Total records processed: {len(records)}")

    none_800m_female = sum(1 for r in records if r.get('性别') == '女' and r.get('800米跑') is None)
    none_1000m_male = sum(1 for r in records if r.get('性别') == '男' and r.get('1000米跑') is None)
    print(f"Female records with 800m = None: {none_800m_female}")
    print(f"Male records with 1000m = None: {none_1000m_male}")

    sample_800m = [r['800米跑'] for r in records if r.get('性别') == '女' and r.get('800米跑') is not None][:3]
    sample_1000m = [r['1000米跑'] for r in records if r.get('性别') == '男' and r.get('1000米跑') is not None][:3]
    print(f"Sample female 800m values: {sample_800m}")
    print(f"Sample male 1000m values: {sample_1000m}")


if __name__ == '__main__':
    main()