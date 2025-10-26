# app/parse_excel.py
# ---
# - يحتوي على منطق معالجة ملفات Excel باستخدام pandas.
# - استراتيجية المعالجة:
#   1. يقرأ الملف ويتأكد من وجود الأعمدة الإلزامية (`id`, `name`).
#   2. يتعرف ديناميكياً على أعمدة الدرجات (مثل `Quiz*`, `Assignment*`).
#   3. يكرر عبر الصفوف (الطلاب) وينظف البيانات (يتعامل مع الخلايا الفارغة).
#   4. يجمع الدرجات الجزئية في حقل `details` (JSON) ويحسب المجموع `total`.
#   5. يبني ملخصاً بالعمليات (تمت إضافته، تم تحديثه، أخطاء) لإعادته للمستخدم.

import pandas as pd
from typing import IO, List, Dict, Any

REQUIRED_COLS = ['id', 'name']

def parse_student_results(file: IO[bytes]) -> (Dict[str, Any], List[Dict[str, Any]]):
    """
    Parses an Excel file to extract student results.

    Returns:
        A tuple containing:
        - a summary dictionary (added, updated, errors)
        - a list of data dictionaries ready for DB insertion/update
    """
    summary = {"added": 0, "updated": 0, "errors": []}
    parsed_data = []

    try:
        df = pd.read_excel(file)
        df.columns = df.columns.str.lower().str.strip()

        # 1. Check for required columns
        for col in REQUIRED_COLS:
            if col not in df.columns:
                summary["errors"].append(f"Missing required column: '{col}'")
                return summary, []

        # 2. Identify grade columns dynamically
        grade_cols = [
            col for col in df.columns
            if col.startswith('quiz') or col.startswith('assignment') or col.startswith('midterm') or col.startswith('final')
        ]
        if not grade_cols:
            summary["errors"].append("No grade columns found (e.g., 'quiz 1', 'assignment 1').")
            return summary, []

        # 3. Iterate over student rows
        for index, row in df.iterrows():
            student_id = str(row['id']).strip()
            student_name = str(row['name']).strip()
            
            if not student_id or not student_name:
                summary["errors"].append(f"Row {index+2}: Missing student ID or name.")
                continue

            details = {"quizzes": {}, "assignments": {}, "other": {}}
            total = 0
            
            # Fill details and calculate total
            for col in grade_cols:
                score = pd.to_numeric(row.get(col, 0), errors='coerce')
                score = 0 if pd.isna(score) else float(score)

                col_name = col.capitalize()
                if 'quiz' in col:
                    details["quizzes"][col_name] = score
                elif 'assignment' in col:
                    details["assignments"][col_name] = score
                else:
                    details["other"][col_name] = score
                total += score

            parsed_data.append({
                "student_id": student_id,
                "student_name": student_name,
                "details": details,
                "total": total,
            })

    except Exception as e:
        summary["errors"].append(f"Failed to process Excel file: {str(e)}")

    return summary, parsed_data